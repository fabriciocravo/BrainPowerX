import numpy as np

"""
All functions in this model need to be defined with params
The signature needs to be flexible to addapt to the pipeline
Names must match what can be packed in the original function
"""
# n_variables, tau_A=1.0, tau_S=1.0, rng_np=None
# Other than normal true effects, models have hard coded parameters

def normal_true_effects(n_variables, tau_A, tau_S, rng_np=None):
    # Essential params
    if rng_np is None:
        rng_np = np.random.default_rng()

    # Draws overall effects
    TE = rng_np.normal(
        loc=0,
        scale=np.sqrt(tau_A),
        size=n_variables
    )/np.sqrt(tau_S)  # Scaling to units of noise

    return TE


############### Other true effects
# Parameters used in the simulation are hard coded in the code for storage purposes
# This code is not intended to be reused
# Only to simulate the conditions in necessary for the paper
# Therefore the hard coded as a form of safeguarding


RNG_NP = np.random.default_rng(42)


# Most parameters are hard coded - even the 42 seed
def heavy_tailled_true_effects(tau, nu=5):
    n_nodes = 268
    n_variables = n_nodes * (n_nodes - 1) // 2

    scale = np.sqrt(tau)
    return scale * RNG_NP.standard_t(nu, size=n_variables)


heavy_tail_models_dict = {
    'tau_0.001': lambda: heavy_tailled_true_effects(0.001),
    'tau_0.01': lambda: heavy_tailled_true_effects(0.01),
    'tau_0.025': lambda: heavy_tailled_true_effects(0.025),
}


# Again parameters are hard coded in the models
class CenterMistureModel():

    def __init__(self, tau, null_fraction):
        self.null_f = null_fraction
        self.tau_eff = tau      # point mass at exactly 0

        n_nodes = 268
        n_variables = n_nodes * (n_nodes - 1) // 2
        self.size = n_variables

    def draw(self):
        shape = np.atleast_1d(self.size)
        results = np.zeros(shape, dtype=float)
        dist_choice = self.rng.uniform(0.0, 1.0, size=shape)
        eff_mask = dist_choice >= self.null_f
        results += eff_mask * RNG_NP.normal(0, np.sqrt(self.tau_eff), shape)
        return results


center_misture_models_dict = {
    'tau_0.001': lambda: CenterMistureModel(0.001, 0.5).draw(),
    'tau_0.01': lambda: CenterMistureModel(0.01, 0.5).draw(),
    'tau_0.025': lambda: CenterMistureModel(0.025, 0.5).draw(),
}


# Network one - Simply ness variables 
def network_effects(tau):
    n_nodes = 30
    n_variables = n_nodes * (n_nodes - 1) // 2

    return RNG_NP.normal(0, np.sqrt(tau), size=n_variables)


network_model_dict = {
    'tau_0.001': lambda: CenterMistureModel(0.001, 0.5).draw(),
    'tau_0.01': lambda: CenterMistureModel(0.01, 0.5).draw(),
    'tau_0.025': lambda: CenterMistureModel(0.025, 0.5).draw(),
}

