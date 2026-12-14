import numpy as np
from scipy import stats


def edges_to_pvalues(exp, N):
    assert exp.shape[0] == N, (
        f"Expected {N} subjects, got {exp.shape[0]}"
    )

    mean = exp.mean(axis=0)
    sd = exp.std(axis=0, ddof=1)
    # Although normalized sd still needs to be estimated
    t_stat = np.sqrt(N) * mean / sd

    # Sf - survival function P(T > t_stat)
    # Probability that null generates higher stat
    p_mat = 2 * stats.t.sf(np.abs(t_stat), df=N-1)
    return p_mat


def pvalues_from_t(t_stat, sample_size):
    df = sample_size - 1
    p = 2 * stats.t.sf(np.abs(t_stat), df)
    return p


def edges_to_pvalues_from_experiment(E, N):
    z_stat = np.sqrt(N) * E  # Assume known subject variance
    p_mat = 2 * stats.norm.sf(np.abs(z_stat))
    return p_mat


def p_values_true_effects(TE, N):

    # Convert true effects to true t-stat
    t_mat = np.sqrt(N)*TE

    p_mat = 2 * stats.t.sf(np.abs(t_mat), df=N-1)
    return p_mat


def significance_map(p_mat, n_variables, alpha=0.05):

    if n_variables != p_mat.size:
        raise ValueError('Number of variables does not match p-vector')

    # fwer_alpha
    fwer_alpha = alpha/n_variables

    r_mat = p_mat < fwer_alpha
    return r_mat


def calculate_power_fwer(
        e_mat,
        n_variables,
        N,
        alpha=0.05
):
  
    # Designed for positive effects only
    e_mat_abs = np.abs(e_mat)

    # Two-sided critical value: alpha/n_variables split across both tails
    t_crit = stats.t.ppf(1 - alpha/(2*n_variables), N-1)
    nc = np.sqrt(N) * e_mat_abs

    # Primary tail (Survival function)
    pow_upper = stats.nct.sf(t_crit, N - 1, nc)
    pow_upper = np.where(np.isnan(pow_upper), 1.0, pow_upper)

    # Opposite tail (CDF) - fill numerical precision NaNs with 0.0
    pow_lower = stats.nct.cdf(-t_crit, N - 1, nc)
    pow_lower = np.where(np.isnan(pow_lower), 0.0, pow_lower)

    return pow_upper + pow_lower


def calculate_t_power_fwer(
        t_mat,
        n_variables,
        N,
        alpha=0.05
):
    
    # Design for positive effects only
    t_mat_abs = np.abs(t_mat)

    # Two-sided critical value: alpha/n_variables split across both tails
    t_crit = stats.t.ppf(1 - alpha/(2*n_variables), N-1)

    # Primary tail (Survival function)
    pow_upper = stats.nct.sf(t_crit, N - 1, t_mat_abs)
    pow_upper = np.where(np.isnan(pow_upper), 1.0, pow_upper)

    # Opposite tail (CDF) - fill numerical precision NaNs with 0.0
    pow_lower = stats.nct.cdf(-t_crit, N - 1, t_mat_abs)
    pow_lower = np.where(np.isnan(pow_lower), 0.0, pow_lower)

    return pow_upper + pow_lower


def calculate_power_fwer_z_effects(e_mat, n_variables, N, alpha=0.05):
    # Designed for positive effects only (absolute value taken)
    e_mat_abs = np.abs(e_mat)

    # Two-sided critical value: alpha/n_variables split across both tails
    z_crit = stats.norm.ppf(1 - alpha / (2 * n_variables))

    # Noncentrality of the z-statistic under the true effect
    nc = np.sqrt(N) * e_mat_abs

    # Power = P(|Z + nc| > z_crit), Z ~ N(0, 1)
    pow_upper = stats.norm.sf(z_crit - nc)   # P(Z > z_crit - nc)
    pow_lower = stats.norm.cdf(-z_crit - nc)  # P(Z < -z_crit - nc)

    return pow_upper + pow_lower


def calculate_power_fwer_z_stats(z_mat, n_variables, alpha=0.05):
    # Same as above, but takes z-statistics directly (noncentrality = |z|)
    z_abs = np.abs(z_mat)

    z_crit = stats.norm.ppf(1 - alpha / (2 * n_variables))

    pow_upper = stats.norm.sf(z_crit - z_abs)
    pow_lower = stats.norm.cdf(-z_crit - z_abs)

    return pow_upper + pow_lower


def pvalues_from_z(z_stat):
    # Two-sided p-value under the standard normal null
    # Sf - survival function P(Z > |z|)
    p = 2 * stats.norm.sf(np.abs(z_stat))
    return p


def solve_average_power(
        e_mat,
        power_percentage,
        n_variables,
        epsilon=1e-4,
        alpha=0.05,
        max_iter=100
):
    ln = 1
    un = 10**6
    n = un

    pp_c = 0
    iteration = 0

    # Target not reached even at the upper bound
    if np.mean(calculate_power_fwer(
        e_mat,
        n_variables,
        un,
        alpha)
    ) < power_percentage:
        return 10**6

    # While the calculated power is above a tolerance
    # with a maximum number of iteractions 
    while (np.abs(power_percentage - pp_c) > epsilon
           and un - ln > 1
           and iteration < max_iter):
        # average sample sizes
        n = (ln + un) // 2

        # calculate power from the average 
        pp_c = np.mean(calculate_power_fwer(
            e_mat, n_variables, n, alpha
        ))

        # update ln and un according
        if pp_c < power_percentage:
            ln = n
        else:
            un = n
        iteration += 1

    return n


