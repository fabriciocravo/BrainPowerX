from significance_planning_strats import get_exp_t_array
from effect_model import draw_experiement_variance
import numpy as np
from utils import (
    pvalues_from_t,
    significance_map,
    calculate_power_fwer,
    calculate_t_power_fwer
)
from joblib import Parallel, delayed
from true_effect_models import *
import matplotlib.pyplot as plt


# Addapted first sig exp noise function
# This function was actually useless here 
# I had to separate the covariate noise model
# It is not valid for the chi-squared variance draw
def first_sig_exp_noise_argument(
        TE,
        noise_model,
        sample_size,
        n_variables,
        alpha,
        max_sig_iteration=10000
):

    i_b = 0
    while i_b < max_sig_iteration:
        i_b += 1

        # Draw true effects from TE model
        t_array = noise_model(
            TE=TE,
            n_subs=sample_size
        )

        r = significance_map(
            pvalues_from_t(t_array, sample_size),
            n_variables=n_variables,
            alpha=alpha
        )

        if r.any():
            return t_array, r, i_b
 
    # Just return something with None - there will be some error here
    # if max_sig_iteration is low enough
    return t_array, None, max_sig_iteration


def avg_sig_effect_error(model_dict, noise_model, n_subjects, alpha, verbose):

    results = {}
    # Loop over models and labels
    for label, model in model_dict.items():

        # Draw true effects
        TE = model()

        # Get first experiment where an edge is significant
        # Returns (t_array, r, _): t_array is the noise draw at the stopping
        t_array, r, _ = first_sig_exp_noise_argument(
            TE,
            noise_model,
            n_subjects,
            n_variables=model.n_variables,
            alpha=alpha,
        )

        # No significant edge within max_sig_iteration
        if r is None:
            results[label] = np.nan
            continue

        # Get significant edges
        r = np.asarray(r, dtype=bool)
        sig_t = t_array[r]

        # Get respective true effects
        sig_TE = TE[r]

        # Calculate average power from significant edges
        power_est = calculate_t_power_fwer(
            t_mat=sig_t,
            n_variables=TE.size,
            N=n_subjects,
            alpha=alpha
        )
        power_est = np.mean(power_est)

        # Calculate average power from true effects
        # ASSUMPTION: first argument name is "effect_sizes"; rename to match the utility
        power_true = calculate_power_fwer(
            e_mat=sig_TE,
            n_variables=TE.size,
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


def average_sig_error_plot(model_dict, noise_model):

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
        rep_results = Parallel(n_jobs=5)(
            delayed(avg_sig_effect_error)(
                model_dict,
                noise_model,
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


def pilot_sig_error(
        model_dict,
        noise_model,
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
        TE = model()
        TE = np.sort(TE)

        t_array = noise_model(
            TE=TE,
            n_subs=n_pilot
        )

        e_est_array = t_array/np.sqrt(n_pilot)
        e_est_array = np.sort(e_est_array)

        results[label] = {}
        for q in quantile_list:

            q_index = int(q * model.n_variables)

            # Get top quantile (largest t values are at the end of the sorted array)
            q_TE = TE[-q_index:]
            q_e = e_est_array[-q_index:]

            # Calculate average power from top t quantile
            power_est = calculate_power_fwer(
                e_mat=q_e,
                n_variables=TE.size,
                N=n_subjects,
                alpha=alpha
            )
            power_est = np.mean(power_est)

            # Calculate average power from true effects
            power_true = calculate_power_fwer(
                e_mat=q_TE,
                n_variables=TE.size,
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


def quantile_error_plot(model_dict, noise_model):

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
        rep_results = Parallel(n_jobs=5)(
            delayed(pilot_sig_error)(
                model_dict,
                noise_model,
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
        ax.set_title(f"Quantile error: $\\tau_A$ = {label.replace('tau_', '')}")
        ax.legend()

    fig.tight_layout()
    plt.show()


if __name__ == '__main__':

    # average_sig_error_plot(heavy_tail_models_dict, get_exp_t_array)
    # quantile_error_plot(heavy_tail_models_dict, get_exp_t_array)
    # average_sig_error_plot(center_misture_models_dict, get_exp_t_array)
    # quantile_error_plot(center_misture_models_dict, get_exp_t_array)
    # average_sig_error_plot(network_model_dict, get_exp_t_array)
    # quantile_error_plot(network_model_dict, get_exp_t_array)

    pass