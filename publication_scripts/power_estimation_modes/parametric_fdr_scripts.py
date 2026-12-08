import numpy as np
from scipy.stats import norm
from utils import(
    calculate_power_fwer_z_stats,
    calculate_power_fwer_z_effects
)
from joblib import Parallel, delayed
import matplotlib.pyplot as plt
from true_effect_models import normal_model_dict


def z_noise_model(z_TE):
    rng = np.random.default_rng()
    z = z_TE + rng.standard_normal(z_TE.shape)
    return z


def get_fdr_power(e_vector, n_sample, q, repetitions=1000):

    rng = np.random.default_rng()

    # Initial vector plus significance tracker
    z_center = np.sqrt(n_sample)*e_vector
    sig_times = np.zeros(np.shape(z_center))

    for _ in range(repetitions):

        # Need to add scale
        z = z_center + rng.standard_normal(z_center.shape)
        sig_times += fdr_significance(z, q)

    power = sig_times/repetitions
    return power


def fdr_significance(z, q):

    sig_results = np.zeros(np.shape(z))
    p_two_sided_un = 2 * norm.sf(np.abs(z))

    # Sort for FDR
    m = len(p_two_sided_un)
    org_i = np.argsort(p_two_sided_un)[::-1]
    p_two_sided_un = p_two_sided_un[org_i]

    # Zip and enumerate to loop over p-values
    for k, p_un in enumerate(p_two_sided_un):
        i = m - k

        if p_un <= q * i / m:
            # Whatever is here is considered significant
            sig_results[org_i[k:]] += 1
            break

    return sig_results


def fdr_first_sig_experiment(
        TE,
        n_sample,
        q,
        max_sig_iteration=10000
):

    rng = np.random.default_rng()
    TZ = np.sqrt(n_sample)*TE

    i_b = 0
    while i_b < max_sig_iteration:
        i_b += 1

        # Draw noisy effects - with scale
        z = TZ + rng.standard_normal(TE.shape)
        sig_r = fdr_significance(z, q=q)

        if sig_r.any():
            return z, sig_r, i_b
 
    # Just return something with None - there will be some error here
    # if max_sig_iteration is low enough
    return z, None, max_sig_iteration


def fdr_sig_effect_error(model_dict, n_subjects, alpha, verbose):

    results = {}
    # Loop over models and labels
    for label, model in model_dict.items():

        # Draw true effects
        TE = model()
        n_variables = model.n_variables

        # Get first experiment where an edge is significant
        # Returns (t_array, r, _): t_array is the noise draw at the stopping
        z_array, r, _ = fdr_first_sig_experiment(
            TE,
            n_subjects,
            q=alpha,
        )

        # No significant edge within max_sig_iteration
        if r is None:
            results[label] = np.nan
            continue

        # Get significant edges
        r = np.asarray(r, dtype=bool)
        sig_t = z_array[r]

        # Get respective true effects
        sig_TE = TE[r]

        # Calculate average power from significant edges
        power_est = calculate_power_fwer_z_stats(
            z_mat=sig_t,
            n_variables=n_variables,
            alpha=alpha
        )
        power_est = np.mean(power_est)

        # Calculate average power from true effects
        # ASSUMPTION: first argument name is "effect_sizes"; rename to match the utility
        power_true = calculate_power_fwer_z_effects(
            e_mat=sig_TE,
            n_variables=n_variables,
            N=n_subjects,
            alpha=alpha
        )
        power_true = np.mean(power_true)

        # Estimate error
        error = np.abs(power_est - power_true)

        # Store results in results with proper label
        results[label] = {
            "error": error,
            "power_est": power_est,
            "power_true": power_true,
        }

    print(verbose)
    return results


def fdr_sig_error_plot(model_dict):

    # Define hard coded constansts
    N_SUBJECTS = 120
    ALPHA_VALUES = [0.1, 0.05, 0.01, 0.001]
    REPS = 10000

    # All model dictionaries have 3 parameters
    assert len(model_dict) == 3

    # Create empty alpha numpy list
    avg_errors = {label: np.full(len(ALPHA_VALUES), np.nan) for label in model_dict}
    avg_power =  {label: np.full(len(ALPHA_VALUES), np.nan) for label in model_dict}

    # alpha in Alpha_values
    for i, alpha in enumerate(ALPHA_VALUES):

        # Parallel call for REP numbers
        rep_results = Parallel(n_jobs=10)(
            delayed(fdr_sig_effect_error)(
                model_dict,
                N_SUBJECTS,
                alpha,
                verbose=i_r
            )
            for i_r in range(REPS)
        )

        # Compute average error for each parameter of the model
        # Replications with no significant edges are NaN and are skipped
        for label in model_dict:
            errors = [res[label]['error'] for res in rep_results]
            power = [res[label]['power_true'] for res in rep_results]

            avg_errors[label][i] = np.nanmean(errors)
            avg_power[label][i] = np.nanmean(power)

    # Create 3 figures - all model dictionaries have 3 parameters
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)

    # For each figure plot alpha and average error
    for ax, label in zip(axes, model_dict):
        ax.plot(
            ALPHA_VALUES,
            avg_errors[label],
            marker="o",
            color="#D55E00",
            label="Average absolute error"
        )
        ax.plot(
            ALPHA_VALUES,
            avg_power[label],
            marker="s",
            color="#0072B2",
            label="True power"
        )
        ax.set_ylim(0, 1)
        ax.invert_xaxis()  # largest alpha on the left

        # Label figures etc
        ax.set_ylabel("Proportion")
        ax.set_title(f"Average error vs alpha: {label}")
        ax.set_xlabel(r"Significance threshold $\alpha$")
        ax.legend()

    fig.tight_layout()
    plt.show()


def fdr_pilot_error(
        model_dict,
        n_pilot,
        n_subjects,
        quantile_list,
        alpha,
        verbose
    ):

    results = {}
    # Loop over models and labels
    for label, model in model_dict.items():

        # Draw true effects
        ZE = model()
        ZE = np.sort(ZE)
        n_variables = model.n_variables

        ZE_pilot = np.sqrt(n_pilot)*ZE
        z_array = z_noise_model(
            z_TE=ZE_pilot
        )

        e_est_array = z_array/np.sqrt(n_pilot)
        e_est_array = np.sort(e_est_array)

        results[label] = {}
        for q in quantile_list:

            q_index = int(q * model.n_variables)

            # Get top quantile (largest t values are at the end of the sorted array)
            q_ZE = ZE[-q_index:]
            q_e = e_est_array[-q_index:]

            # Calculate average power from top t quantile
            power_est = calculate_power_fwer_z_effects(
                e_mat=q_e,
                n_variables=n_variables,
                N=n_subjects,
                alpha=alpha
            )
            power_est = np.mean(power_est)

            # Calculate average power from true effects
            power_true = calculate_power_fwer_z_effects(
                e_mat=q_ZE,
                n_variables=n_variables,
                N=n_subjects,
                alpha=alpha
            )
            power_true = np.mean(power_true)

            # Estimate error
            error = np.abs(power_est - power_true)

            # Store results in results with proper label
            # Here only the error is stored. One error per quantile
            results[label][q] = error

    print(verbose)
    return results


def quantile_error_plot(model_dict):

    # Define hard coded constansts
    N_SUBJECTS = 120
    F_PILOT = [0.1, 0.25, 0.5, 1, 2, 5]
    N_PILOT = [int(f*N_SUBJECTS) for f in F_PILOT]
    Q = [1, 0.5, 0.3, 0.1]
    ALPHA = 0.05
    REPS = 5000

    # Create empty list for f pilot values 
    avg_errors = {
        label: {q: np.full(len(F_PILOT), np.nan) for q in Q}
        for label in model_dict
    }

    # Loop over pilot sizes
    for j, n_pilot in enumerate(N_PILOT):

        # Parallel call for quantiles
        rep_results = Parallel(n_jobs=10)(
            delayed(fdr_pilot_error)(
                model_dict,
                n_pilot,
                N_SUBJECTS,
                Q,
                ALPHA,
                verbose=i_r
            )
            for i_r in range(REPS)
        )

        # Compute average error for each parameter of the model
        for label in model_dict:
            for q in Q:
                errors = [res[label][q] for res in rep_results]
                avg_errors[label][q][j] = np.nanmean(errors)

    # Create 3 plots in one figure - all model dictionaries have 3 parameters
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)

    # For each plot, plot the quantile power error with x-n_pilot/n_subject
    # versus y-error - label quantiles
    for ax, label in zip(axes, model_dict):
        for q in Q:
            ax.plot(
                F_PILOT,
                avg_errors[label][q],
                marker="o",
                label=f"Quantile {q}"
            )
        ax.set_ylim(0, 1)
        ax.set_xlabel(r"Pilot sample size ($n_{pilot}$ / $n_{sample}$)")
        ax.set_ylabel("Power error")
        ax.set_title(f"Quantile error: $\\tau_A$ = \
                     {label.replace('tau_', '')}")
        ax.legend()

    fig.tight_layout()
    plt.show()


if __name__ == '__main__':

    # fdr_sig_error_plot(normal_model_dict)
    quantile_error_plot(normal_model_dict)

    pass