"""
Goals:
2. compute confidence interval from data
2. compute β for given pc and pf (will it always be the larger in the quadratic?)
3. demonstrating the probability bound we get with our theorem
    - try out with different pc, pf, covariance structure, distributions, numbers of tests
4. compare results with other common β values (0.95, 0.99, etc.)
5. maybe try some other bounds? (chernoff, markov, etc.)

Quantity to estimate:
- Mean of a normal distribution
- Variance of normal
- Probability of a coin (binomial distribution, confidence interval is over the beta distribution)
"""

"""
    normal
        - mean
        - variance
"""


import math
import numpy as np


def cantelli_bound_test (mean=0, var=1, L=.05, iter = 10000, show=False):
    """
        Test cantelli on a normal distribution
        Cantelli's inequality:
        P(X - E[X] ≥ L) ≤ var / (var + L^2)
    """
    if show:
        print("Upper bound on P(X - E[X] ≥ L):", var / (var + L**2))
    
    # Generate `iter` samples from the normal
    samples = np.random.normal(mean, math.sqrt(var), iter)

    # Get empirical probability of X - E[X] ≥ L
    if show:
        print("Empirical probability of X - E[X] ≥ L:", np.mean(samples - mean >= L))
    assert np.mean(samples - mean >= L) <= var / (var + L**2), "Empirical probability exceeds Cantelli bound"

from scipy.stats import ttest_1samp

# Intermediate practice step
def gen_confidence_intervals(means, var=1, iters = 100, beta = 0.95):
    """
        `means`: list of means for the different normal distributions.

        Take `len(means)` independent normal distributions, sample each `iters` times,
        and compute confidence intervals for the mean of each distribution.
        
        We'll compute as if we don't know the true variance: we use a t-distribution based confidence interval.
    """
    #print(means)
    means = np.reshape(means, (1,-1))
    #print(means)
    #print(iters)
    #print((iters, means.shape[1]))
    samples = np.random.normal(means, math.sqrt(var), (iters, means.shape[1]) )

    result = ttest_1samp(samples, popmean=0, axis=0)
    ci = result.confidence_interval(confidence_level=beta)
    confidence_intervals = [(ci.low[i], ci.high[i]) for i in range(len(ci.low))]
    #print(confidence_intervals)
    return confidence_intervals

def compute_beta (pc, pf):
    if not (0 < pc < 1 and 0 < pf < 1):
        raise ValueError("pc and pf must both be strictly between 0 and 1.")

    kp = math.sqrt((1 - pf) / pf)
    # Solve pc = beta - kp\*sqrt(beta(1-beta))
    # beta = (kp^2+2*pc) + sqrt( (kp^2+2*pc)^2 - 4*(1+kp^2)*(pc^2) ) / (2 * (1 + kp^2))
    beta = (kp**2+2*pc) + math.sqrt((kp**2+2*pc)**2 - 4*(1+kp**2)*(pc**2))
    beta = beta / (2 * (1 + kp**2))
    assert 0 < beta < 1, "Computed beta is not in the interval (0, 1)"
    return beta

def paper_bound_test_independent(means, pc=.95, pf = .05, var=1,
                                 iters_of_cov = 1000, samples_per_var = 100, show=False):
    """
        Test to show that the coverage C across `len(means)` confidences intervals on `len(means)` means of 
        independent normal distributions obeys the probability bound

        P(C ≤ p_c) ≤ p_f

        We empirically estimate this probability by computing the coverage `iters_of_cov` times. Each coverage
        calculation requires sampling `samples_per_var` times from each normal distribution.
    """
    # 2 for the lower and upper bounds of the confidence interval
    means = np.reshape(means, (1, -1, 1))
    samples = np.random.normal(means, math.sqrt(var), (samples_per_var, means.shape[1], iters_of_cov))

    beta = compute_beta(pc, pf) # We have our method for computing beta to fit the thm constraints
    if show:
        print("Computed beta:", beta)
    ci = ttest_1samp(samples, popmean=0, axis=0).confidence_interval(confidence_level=beta) # samples_per_var used in the CI calc and removed
    #print(ci)

    bounds = np.stack((ci.low, ci.high), axis=-1) # Dims for confidence intervals: (len(means), iters_of_cov, 2 )
    #print(bounds.shape)

    truth = means[0].reshape(-1, 1)  # first axis removed after samples_per_var used for CI calc
    covered = (bounds[..., 0] <= truth) & (truth <= bounds[..., 1]) # check each confidence interval
    print(covered.shape)
    coverage = covered.mean(axis=0) # Average proportion of intervals covering their variables, for each repetition
    print(coverage)
    failure_rate = (coverage <= pc).mean() # Proportion of repetitions where coverage is below the threshold
    print("P(C ≤ pc) =", failure_rate)
    assert failure_rate <= pf, f"Failure rate {failure_rate} exceeds threshold {pf}"
    print(f"Test passed: {failure_rate} ≤ {pf}")

# Possible to-do: 
# - Implement paper_bound_test for dependent variables
# - Test different distributions
# - Create a semi-comprehensive result for different numbers of variables, covariances, pc, and pf
# - Decide how to graph these results 

if __name__ == "__main__":
    for mean in [0, 1, 2]:
        for var in [0.5, 1, 2]:
            for L in [0.1, 0.5, 1, 2]:
                cantelli_bound_test(mean=mean, var=var, L=L)
    print("Cantelli bound test passes")

    paper_bound_test_independent([0, 1, 2, 3, 4, 5, 6, 7, 8, 9]*2, pc=.9, pf=.1, var=1,
                                 iters_of_cov=100000, samples_per_var=10, show=True)