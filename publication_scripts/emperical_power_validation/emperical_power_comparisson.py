from pathlib import Path
import numpy as np
import scipy.io as sio
from scipy import stats

GT_DIR_HCP = (
    Path(__file__).resolve().parent
    / "effect_resampling_hcp"
    / "ground_truth"
)

REP_DIR_HCP = (
    Path(__file__).resolve().parent
    / "effect_resampling_hcp"
    / "effect_resamples"
)

RNG = np.random.default_rng()


def get_ground_truth_effects(task_name, dataset='hcp'):
    # Get effect sizes from task name for ground truth files
    # GT directory is hardcoded
    if dataset == 'hcp':
        fname = (
            GT_DIR_HCP
            / f"effect_resampling_hcp-{task_name}-t-Ground_Truth.mat"
        )

        mat = sio.loadmat(fname, variable_names=['edge_level_stats'])
        return np.asarray(mat['edge_level_stats'], dtype=float).flatten()

    raise ValueError(f"Unsupported dataset: {dataset}")


def get_effect_reps(task_name, n_subs, dataset='hcp'):
    # Same for repetitions
    if dataset == 'hcp':
        fname = (
            REP_DIR_HCP
            / f"effect_resampling_hcp-{task_name}-t-subs_{n_subs}.mat"
        )
        
        mat = sio.loadmat(fname, variable_names=['edge_level_stats'])
        return np.asarray(mat['edge_level_stats'], dtype=float)
    
    raise ValueError(f"Unsupported dataset: {dataset}")


def draw_noise(true_effect, n_subs):

    noise = RNG.normal(0, 1, size=(n_subs, true_effect))

    return noise


def power_vec_effect_size(effect_size, n, alpha=0.05):
    """Converting effect sizes into power per one sample t-test with FWER correction"""
    n_edges = effect_size.size
    df = n - 1
    ncp = effect_size * np.sqrt(n)                        
    t_crit = stats.t.ppf(1 - (alpha / n_edges) / 2, df)
    return stats.nct.sf(t_crit, df, ncp) + stats.nct.cdf(-t_crit, df, ncp)


def rep_power_est_comp(
        gt_effects,
        experimental_effect,
        sample_size_list,
        quantiles
):
    '''
    Paralellizable power estimation
    Experimental effect is a list with experimentally measured effect sizes
    Estimates one sample of quantile power for emperical and simulated
    
    :param gt_effects: array with ground truth dataset estimated effects
    :param experimental_effect: list of observed effect size array
    :param sample_size_list: list with sample sizes
    :param quantiles: list of quantiles to estimate power for
    '''
    # Create two level dictionary - store sub list and quantile
    results = {}

    # Get max subject sample size
    n_max = max(sample_size_list)

    # Draw a noise matrix with max sample size (n_effects, n_max_subs)
    noise = draw_noise(gt_effects.size, n_max)

    # For each n_sub in sample_sizes
    for n_subs, exp_effect in zip(sample_size_list, experimental_effect):

        # Take n_sus from noise matrix - mean, sun with gt_effects
        sim_effect = gt_effects + noise[:n_subs].mean(axis=0)

        # Estimate power vector from gt_effects + noise and sort
        sim_power = np.sort(power_vec_effect_size(sim_effect, n_subs))

        # Estimate power from experimental effects and sort
        exp_power = np.sort(power_vec_effect_size(exp_effect, n_subs))

        results[n_subs] = {}

        # For each quantile - estimate mean top quatile power
        for q in quantiles:

            # Estimate gt_quantile power
            k = int(np.ceil(q * sim_power.size))
            gt_q_power = sim_power[-k:].mean()

            # Estimated observed power 
            obs_q_power = exp_power[-k:].mean()

            # Store
            results[n_subs][q] = {'gt_power': gt_q_power, 'obs_power': obs_q_power}

    # Return dictionary
    return results


def estimate_power_table(
        task,
        sample_size_list,
        quatile_list
):
    
    # Get ground truth effect for the task - array

    # For all sample sizes get all experiment effect matrices
    pass


if __name__ == '__main__':
    pass