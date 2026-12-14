import numpy as np
from utils import calculate_power_fwer, solve_average_power
from joblib import Parallel, delayed
import matplotlib.pyplot as plt 
from true_effect_models import NormalEffects


normal_model_paper = {
    'tau_0.00088': NormalEffects(0.00088),
    'tau_0.017': NormalEffects(0.017),
    'tau_0.025': NormalEffects(0.025),
}


def subject_noise_model(TE, n_pilot):
    rng = np.random.default_rng()
    subject_data = TE + rng.standard_normal((n_pilot, TE.size))
    return subject_data


def subsampling_pilot_error(
        model,
        pilot_size_list,
        n_subjects,
        quantile_list,
        alpha,
        verbose=False
):

    max_pilot_size = max(pilot_size_list)

    # Draw true effects
    TE = model()
    n_variables = model.n_variables

    # Add noise
    subject_data = subject_noise_model(
        TE=TE,
        n_pilot=max_pilot_size
    )

    results = {}

    # True power, sorted (largest power at the end)
    # Does not depend on pilot size, so computed once outside the loop
    power_true_array = calculate_power_fwer(
        e_mat=TE,
        n_variables=n_variables,
        N=n_subjects,
        alpha=alpha
    )
    power_true_array = np.sort(power_true_array)

    for p_size in pilot_size_list:

        # Calculate mean and rescale for new observed variance
        pilot_data = subject_data[:p_size]
        pilot_effect = pilot_data.mean(axis=0) / pilot_data.std(axis=0, ddof=1)

        # Get estimated power
        power_est_array = calculate_power_fwer(
            e_mat=pilot_effect,
            n_variables=n_variables,
            N=n_subjects,
            alpha=alpha,
        )
        power_est_array = np.sort(power_est_array)

        for q in quantile_list:

            # Get top quantile (largest power values are at the end)
            q_index = max(1, int(q * n_variables))
            power_true = np.mean(power_true_array[-q_index:])
            power_est = np.mean(power_est_array[-q_index:])

            # Estimate error
            error = np.abs(power_est - power_true)

            # Store results - true power, estimated power, and error with pilot size
            results[(p_size, q)] = {
                "true_power": power_true,
                "estimated_power": power_est,
                "error": error,
            }

            if verbose:
                print(verbose)

    return results


def pilot_curve_estimation(model_dict, n_subs):

    # Define hard coded constansts
    N_SUBJECTS = n_subs
    PILOT_SIZE_LIST = [5, 10, 15, 20, 25]
    Q = [1, 0.01]
    ALPHA = 0.05
    REPS = 1000

    # Create list to store avg whiles to compare
    avg_errors = {}
    avg_true_power = {}
    avg_est_power = {}
    for model in model_dict.values():
        label = str(model)
        avg_errors[label] = {q: np.full(len(PILOT_SIZE_LIST), np.nan)
                             for q in Q}
        avg_true_power[label] = {q: np.full(len(PILOT_SIZE_LIST), np.nan)
                                 for q in Q}
        avg_est_power[label] = {q: np.full(len(PILOT_SIZE_LIST), np.nan)
                                for q in Q}

    # Loop over models
    for model in model_dict.values():

        # Parallel call for quantiles
        rep_results = Parallel(n_jobs=10)(
            delayed(subsampling_pilot_error)(
                model,
                PILOT_SIZE_LIST,
                N_SUBJECTS,
                Q,
                ALPHA,
                verbose=i_r
            )
            for i_r in range(REPS)
        )

        # Compute average error for each parameter of the model
        for q in Q:
            for i, p_size in enumerate(PILOT_SIZE_LIST):
                errors = [res[(p_size, q)]["error"]
                          for res in rep_results]
                avg_errors[str(model)][q][i] = np.nanmean(errors)

                true_powers = [res[(p_size, q)]["true_power"]
                               for res in rep_results]
                avg_true_power[str(model)][q][i] = np.nanmean(true_powers)

                est_powers = [res[(p_size, q)]["estimated_power"]
                              for res in rep_results]
                avg_est_power[str(model)][q][i] = np.nanmean(est_powers)

    # Create 3 plots in one figure - all model dictionaries have 3 parameters
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)

    # For each plot, plot the quantile power error with x-n_dataset/n_subject
    # versus y-error - label quantiles
    for ax, model in zip(axes, model_dict.values()):
        for q in Q:
            if q == 1:
                plot_label = 'Average'
                color = 'tab:blue'
            if q == 0.01:
                plot_label = 'Top 1%'
                color = 'tab:orange'

            ax.plot(
                PILOT_SIZE_LIST,
                avg_true_power[str(model)][q],
                linestyle="--",
                color=color,
                label=f"{plot_label} (True)"
            )

            ax.plot(
                PILOT_SIZE_LIST,
                avg_est_power[str(model)][q],
                linestyle="-",
                color=color,
                label=f"{plot_label} (Est)"
            )

        ax.set_ylim(0, 1)
        ax.set_xlabel(r"Pilot Size")
        ax.set_ylabel("Power")
        ax.set_title(f"Pilot Power\n$\\tau_A$ = {model.tau}")
        ax.legend()

    fig.tight_layout()
    plt.show()

    return avg_errors


def pilot_sample_estimation(
        model,
        pilot_size_list,
        quantile_list,
        power_percentage=0.8,
        verbose=False
):
    results = {}
    max_pilot_size = max(pilot_size_list)

    # Draw true effects
    TE = np.sort(model())
    n_variables = model.n_variables

    for q in quantile_list:
        q_index = max(1, int(q * TE.size))
        top_effects = np.sort(np.abs(TE))[-q_index:]

        # Find the true average number of subjects
        nt_avg = solve_average_power(
            e_mat=top_effects,
            power_percentage=power_percentage,
            n_variables=n_variables
        )

        results[q_index] = {'true_n': nt_avg}

    # Add noise
    subject_data = subject_noise_model(
        TE=TE,
        n_pilot=max_pilot_size
    )

    for p_size in pilot_size_list:

        # Get subjects for the specific pilot
        pilot_data = subject_data[:p_size]

        # Estimate effects by dividing by observed standard deviation
        pilot_effect = pilot_data.mean(axis=0) /\
            pilot_data.std(axis=0, ddof=1)
        pilot_effect = np.sort(pilot_effect)

        for q in quantile_list:
            q_index = max(1, int(q * TE.size))
            top_effects = np.sort(np.abs(pilot_effect))[-q_index:]

            # Solve for n for average power
            nest_avg = solve_average_power(
                e_mat=top_effects,
                power_percentage=power_percentage,
                n_variables=n_variables
            )

            # Add to results
            results[q_index][p_size] = nest_avg

    if verbose:
        print(verbose)

    return results


def pilot_sample_estimation_curve(model):

    # Define hard coded constants
    PILOT_SIZE_LIST = [5, 10, 15, 20, 25]
    Q = [1, 0.01]
    POWER = 0.8
    REPS = 1000

    # Create dictionaries to store avg results to compare
    avg_true_n = {q: np.nan for q in Q}
    avg_est_n = {q: np.full(len(PILOT_SIZE_LIST), np.nan) for q in Q}

    # Parallel call for repetitions
    rep_results = Parallel(n_jobs=10)(
        delayed(pilot_sample_estimation)(
            model,
            PILOT_SIZE_LIST,
            Q,
            POWER,
            verbose=i_r
        )
        for i_r in range(REPS)
    )

    # Compute average required n for each quantile
    for q in Q:
        q_index = max(1, int(q * model.n_variables))

        true_ns = [res[q_index]["true_n"] for res in rep_results]
        avg_true_n[q] = np.nanmean(np.array(true_ns, dtype=float))

        for i, p_size in enumerate(PILOT_SIZE_LIST):
            est_ns = [res[q_index][p_size] for res in rep_results]
            avg_est_n[q][i] = np.nanmean(np.array(est_ns, dtype=float))

    # Create one plot for this model
    fig, ax = plt.subplots(figsize=(6, 4))

    # Plot estimated n against pilot size, with the true n as a dashed line
    for q in Q:
        if q == 1:
            plot_label = 'Average'
            color = 'tab:blue'
        if q == 0.01:
            plot_label = 'Top 1%'
            color = 'tab:orange'

        ax.plot(
            PILOT_SIZE_LIST,
            avg_est_n[q],
            linestyle="-",
            marker="o",
            color=color,
            label=f"{plot_label} (Est)"
        )

        ax.axhline(
            avg_true_n[q],
            linestyle="--",
            color=color,
            label=f"{plot_label} (True)"
        )

    ax.set_yscale("log")
    ax.set_xlabel(r"Pilot Size")
    ax.set_ylabel("Subjects n for average power")
    ax.set_title(f"Pilot Sample Estimation\n$\\tau_A$ = {model.tau}")
    ax.legend()

    fig.tight_layout()
    plt.show()

    return avg_est_n
        

if __name__ == '__main__':
    # pilot_curve_estimation(normal_model_paper, 40)
    # pilot_curve_estimation(normal_model_paper, 80)
    # pilot_curve_estimation(normal_model_paper, 120)

    # pilot_sample_estimation_curve(normal_model_paper['tau_0.00088'])
    # pilot_sample_estimation_curve(normal_model_paper['tau_0.017'])
    # pilot_sample_estimation_curve(normal_model_paper['tau_0.025'])

    pass
