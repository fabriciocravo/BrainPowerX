import numpy as np
import matplotlib.pyplot as plt
from joblib import Parallel, delayed

from utils import (
    calculate_power_fwer,
    calculate_t_power_fwer
)
from effect_model import (
    draw_t_array_group_level
)
from true_effect_models import (
    normal_true_effects
)


def pilot_study_error_est(
        TE_model,
        n_variables,
        n_pilots,
        n_samples,
        seed=None
):
    """
    One run: draw one set of true effects, then loop over every
    (pilot size, target sample size) pair.

    TE_model: true effect model, called as TE_model(n_variables, rng)
    n_variables: number of variables (e.g. edges)
    n_pilots: pilot sizes in subjects
    n_samples: target sample sizes power is estimated for

    Returns
    -------
    power_est: array (n_pilots, n_samples), average power estimated
        from the pilot t-statistics rescaled to each target sample size
    true_power: array (n_samples,), average power from the true effects
    """

    power_est = np.zeros((len(n_pilots), len(n_samples)))
    true_power = np.zeros(len(n_samples))

    rng_np = np.random.default_rng(seed)

    # Draw one set of true effects for this run
    TE = np.abs(TE_model(n_variables, rng_np))

    # True average power: deterministic given TE and sample size
    for i_s, n_s in enumerate(n_samples):
        true_power[i_s] = calculate_power_fwer(
            TE,
            n_variables,
            n_s
        ).mean()

    for i_p, n_p in enumerate(n_pilots):

        # One pilot draw per pilot size, reused for every sample size
        t_array = draw_t_array_group_level(
            TE=TE,
            n_subs=n_p,
            tau_mu=0
        )
        t_array = np.abs(t_array)

        for i_s, n_s in enumerate(n_samples):

            # Rescale pilot t-statistics to the target sample size
            t_rescaled = t_array * np.sqrt(n_s / n_p)

            power_est[i_p, i_s] = calculate_t_power_fwer(
                t_rescaled,
                n_variables,
                n_s,
            ).mean()

    return power_est, true_power


def plot_error_heatmap(
        err_mean,
        n_pilots,
        n_samples,
        title,
        cmap="RdBu_r",
        figsize=(6, 4),
):
    """
    err_mean: array (n_pilots, n_samples). Rows of the plot are sample
    sizes, columns are pilot sizes.
    """
    data = err_mean.T
    vmax = np.max(np.abs(data))
    if vmax == 0:
        vmax = 1e-12

    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(
        data,
        cmap=cmap,
        vmin=-vmax,
        vmax=vmax,
        aspect="auto",
    )

    ax.set_xticks(range(len(n_pilots)))
    ax.set_xticklabels(n_pilots)
    ax.set_yticks(range(len(n_samples)))
    ax.set_yticklabels(n_samples)
    ax.set_xlabel("Pilot sample size")
    ax.set_ylabel("N")
    ax.set_title(title)

    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            ax.text(
                j, i, f"{data[i, j]:.2f}",
                ha="center", va="center", fontsize=9
            )

    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("Estimated - True power")
    fig.tight_layout()

    return fig, ax


def plot_error_curve(
        abs_err_runs,
        n_pilots,
        n_samples,
        n_sample_plot,
        tau_A,
        figsize=(6, 4),
):
    """
    abs_err_runs: array (n_reps, n_pilots, n_samples) of |estimated - true|.
    Plots mean absolute error vs pilot size at one sample size, with
    standard error of the mean across reps.
    """
    i_s = list(n_samples).index(n_sample_plot)
    errs = abs_err_runs[:, :, i_s]
    mean = errs.mean(axis=0)
    sem = errs.std(axis=0, ddof=1) / np.sqrt(errs.shape[0])

    fig, ax = plt.subplots(figsize=figsize)
    ax.errorbar(
        n_pilots, mean, yerr=sem,
        marker="o", capsize=3
    )
    ax.set_xlabel("Pilot sample size")
    ax.set_ylabel("Power error |estimated - true|")
    ax.set_title(rf"Power planning at N={n_sample_plot}, $\tau_A$ = {tau_A:g}")
    ax.set_ylim(bottom=0)
    fig.tight_layout()

    return fig, ax


if __name__ == "__main__":

    N_NODES = 268
    N_VARIABLES = N_NODES * (N_NODES - 1) // 2

    # Controllable parameters
    PILOT_SIZES = [5, 10, 20, 40]
    SAMPLE_SIZES = [40, 80, 120]
    N_SAMPLE_CURVE = 80

    TAU_A = 0.00088
    TAU_S = 1.0

    N_REPS = 5000
    N_JOBS = 10
    SEED = 0

    def TE_normal(n_var, rng):
        return normal_true_effects(
            n_variables=n_var,
            tau_A=TAU_A,
            tau_S=TAU_S,
            rng_np=rng
        )

    # Independent, reproducible seed per run
    child_seeds = np.random.SeedSequence(SEED).spawn(N_REPS)

    outputs = Parallel(n_jobs=N_JOBS, verbose=5)(
        delayed(pilot_study_error_est)(
            TE_model=TE_normal,
            n_variables=N_VARIABLES,
            n_pilots=PILOT_SIZES,
            n_samples=SAMPLE_SIZES,
            seed=s,
        )
        for s in child_seeds
    )

    # Shapes: (n_reps, n_pilots, n_samples) and (n_reps, n_samples)
    power_est_runs = np.stack([o[0] for o in outputs])
    true_power_runs = np.stack([o[1] for o in outputs])

    # Signed difference per run, broadcast true power over pilot axis
    diff_runs = power_est_runs - true_power_runs[:, None, :]
    abs_err_runs = np.abs(diff_runs)

    # Average over reps -> (n_pilots, n_samples)
    signed_err_mean = diff_runs.mean(axis=0)
    abs_err_mean = abs_err_runs.mean(axis=0)

    fig_hm, _ = plot_error_heatmap(
        signed_err_mean,
        PILOT_SIZES,
        SAMPLE_SIZES,
        title="Estimated - True power",
    )

    fig_curve, _ = plot_error_curve(
        abs_err_runs,
        PILOT_SIZES,
        SAMPLE_SIZES,
        n_sample_plot=N_SAMPLE_CURVE,
        tau_A=TAU_A,
    )

    plt.show()