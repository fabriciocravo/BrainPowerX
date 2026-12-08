import numpy as np
from scipy import stats
from utils import calculate_power_fwer
from joblib import Parallel, delayed
import matplotlib.pyplot as plt
from true_effect_models import NormalEffects


# Variances from the main paper (True Power Model section)
main_paper_model_dict = {
    'tau_0.00088': NormalEffects(0.00088),  
    'tau_0.017': NormalEffects(0.017),      
    'tau_0.025': NormalEffects(0.025),      
}


def subject_noise_model(TE, n_dataset):
    rng = np.random.default_rng()
    subject_data = TE + rng.standard_normal((n_dataset, TE.size))
    return subject_data


def get_subsampling_power(subject_data, n_sample, alpha, repetitions=1000):
    rng = np.random.default_rng()
    n_dataset, n_variables = subject_data.shape
    sig_times = np.zeros(n_variables)

    for _ in range(repetitions):
        idx = rng.choice(n_dataset, size=n_sample, replace=True)
        t = one_sample_t_stats(subject_data[idx])
        sig_times += fwer_significance(t, n_sample, alpha)

    power = sig_times/repetitions
    return power


def one_sample_t_stats(sub_data):
    n_sample = sub_data.shape[0]
    mean = sub_data.mean(axis=0, dtype=np.float64)
    sd = sub_data.std(axis=0, ddof=1, dtype=np.float64)
    t = np.sqrt(n_sample) * mean / sd
    return t


def fwer_significance(t, n_sample, alpha):

    # Two-sided Bonferroni critical value of the one-sample t-test
    m = len(t)
    t_crit = stats.t.ppf(1 - alpha / (2 * m), n_sample - 1)

    sig_results = np.abs(t) > t_crit
    return sig_results


def subsampling_pilot_error(
        model_dict,
        n_dataset,
        n_subjects,
        quantile_list,
        alpha,
        n_subsamples,
        verbose
):

    results = {}
    # Loop over models and labels
    for label, model in model_dict.items():

        # Draw true effects
        TE = model()
        n_variables = model.n_variables

        # True power, sorted (largest power at the end)
        power_true_array = calculate_power_fwer(
            e_mat=TE,
            n_variables=n_variables,
            N=n_subjects,
            alpha=alpha
        )
        power_true_array = np.sort(power_true_array)

        # Reference dataset of n_dataset subjects 
        subject_data = subject_noise_model(
            TE=TE,
            n_dataset=n_dataset
        )

        # Estimated power by subsampling repetition, sorted separately
        power_est_array = get_subsampling_power(
            subject_data=subject_data,
            n_sample=n_subjects,
            alpha=alpha,
            repetitions=n_subsamples
        )
        power_est_array = np.sort(power_est_array)

        results[label] = {}
        for q in quantile_list:

            q_index = int(q * n_variables)

            # Get top quantile (largest power values are at the end)
            power_true = np.mean(power_true_array[-q_index:])
            power_est = np.mean(power_est_array[-q_index:])

            # Estimate error
            error = np.abs(power_est - power_true)

            # Store results in results with proper label
            # Here only the error is stored. One error per quantile
            results[label][q] = error

    print(verbose)
    return results


def quantile_error_plot(model_dict):

    # Define hard coded constansts
    N_SUBJECTS = 40
    F_DATASET = [0.1, 0.25, 0.5, 1, 2, 5]
    N_DATASET = [int(round(f*N_SUBJECTS)) for f in F_DATASET]
    Q = [1, 0.5, 0.3, 0.1]
    ALPHA = 0.05
    N_SUBSAMPLES = 100
    REPS = 1000

    # Create empty list for f pilot values
    avg_errors = {
        label: {q: np.full(len(F_DATASET), np.nan) for q in Q}
        for label in model_dict
    }

    # Loop over pilot sizes
    for j, n_dataset in enumerate(N_DATASET):

        # Parallel call for quantiles
        rep_results = Parallel(n_jobs=10)(
            delayed(subsampling_pilot_error)(
                model_dict,
                n_dataset,
                N_SUBJECTS,
                Q,
                ALPHA,
                N_SUBSAMPLES,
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

    # For each plot, plot the quantile power error with x-n_dataset/n_subject
    # versus y-error - label quantiles
    for ax, label in zip(axes, model_dict):
        for q in Q:
            ax.plot(
                F_DATASET,
                avg_errors[label][q],
                marker="o",
                label=f"Quantile {q}"
            )
        ax.set_ylim(0, 1)
        ax.set_xlabel(r"Reference dataset size ($n_{dataset}$ / $n_{sample}$)")
        ax.set_ylabel("Power error")
        ax.set_title(f"Quantile error: $\\tau_A$ = \
                     {label.replace('tau_', '')}")
        ax.legend()

    fig.tight_layout()
    plt.show()

    return avg_errors


if __name__ == '__main__':

    quantile_error_plot(main_paper_model_dict)