import Mathlib.Tactic
import Mathlib.Probability.Notation
import Mathlib.Probability.Moments.Variance

open MeasureTheory ProbabilityTheory
open scoped ENNReal
open Classical

-- Define event space U and probability measure ℙ on U
variable {U : Type*} [MeasureSpace U] [IsProbabilityMeasure (ℙ : Measure U)]



/-
Herein, we refer to coverage proportion as the proportion of confidence intervals that contain their respective true parameter values when considering the execution of a set of random variables and their respective estimators.
Formally, given $n$ estimated parameters θ_1, . . . , θ_n, for all i ∈ {1, . . . , n} it is θ_i \in ℝ,
each one with a respective estimator $\hat{θ_1}, \ldots, \hat{θ_n}$ with corresponding $(1-α)$ confidence intervals $[L_i(\hat{θ_i}, α), U_i(\hat{θ_i},  α)]$
-/

/--
The `ConfidenceInterval` class represents a confidence interval for a true parameter `X`, with an estimator `X'` based on data `U`, and provides lower and upper bounds `LB` and `UB` for the confidence interval at a given confidence level 1-`α`.
-/
structure ConfidenceInterval (U : Type*) [MeasureSpace U] [IsProbabilityMeasure (ℙ : Measure U)] where
    /-- True parameter our `ConfidenceInterval` is trying to estimate.-/
    X : ℝ
    /-- Estimator of the true parameter, as a function of the data `U`.-/
    X' : U → ℝ
    /-- The estimator is a measurable function of the data `U`.-/
    hX' : Measurable X'
    /-- Lower bound `LB` of the confidence interval [`LB`, `UB`].

    Defined as a function of the data `U`, and the confidence interval miscoverage `α` (confidence level 1-`α`).-/
    LB : (α : ℝ≥0∞) → U → ℝ
    /-- Measurability of the lower bound function LB, for any confidence level 1-α. -/
    hLB : ∀ α, Measurable (LB α)
    /-- Upper bound `UB` of the confidence interval [`LB`, `UB`].

    Defined as a function of the data `U`, and the confidence interval miscoverage `α` (confidence level 1-`α`).-/
    UB : (α : ℝ≥0∞) → U → ℝ
    /-- Measurability of the upper bound function `UB`, for any confidence level 1-`α`. -/
    hUB : ∀ α, Measurable (UB α)
    /-- Lower bound `LB` of the confidence interval [`LB`, `UB`] is a lower bound for estimator `X'`.-/
    LBprop (α : ℝ≥0∞) (hα : α ∈ Set.Ioo 0 1) (x: U): LB α x ≤ X' x
    /-- Upper bound `UB` of the confidence interval [`LB`, `UB`] is an upper bound for estimator `X'`.-/
    UBprop (α : ℝ≥0∞) (hα : α ∈ Set.Ioo 0 1) (x: U): X' x ≤ UB α x
    -- Simplifying assumption: coverage is exact for each interval
    /-- Coverage property: the probability that the true parameter `X` lies within the confidence interval [`LB`, `UB`] is exactly 1 - `α`. -/
    coverage (α : ℝ≥0∞) (hα : α ∈ Set.Ioo 0 1): ℙ {x | LB α x ≤ X ∧ X ≤ UB α x} = 1 - α  -- Coverage

/--
Definition of success: true parameter must lie within the confidence interval: above lower bound and below upper bound.
-/
def success (α : ℝ≥0∞) (CI : ConfidenceInterval U): U → Prop := fun u ↦
    CI.LB α u ≤ CI.X ∧ CI.X ≤ CI.UB α u

/-
Reminder that `α` is the *mis*coverage probability, i.e.,
the probability that the confidence interval does not contain the true parameter.

1-`α` is the confidence level.
-/
variable {n : ℕ } {hn : n ≠ 0} {CIs : Fin n → ConfidenceInterval U} {α : ℝ≥0∞} {hα : α ∈ Set.Ioo 0 1}

/--
Indicator function for a confidence interval `CI` at a given confidence level 1-`α`.
-/
noncomputable def Cs (α : ℝ≥0∞) (CI : ConfidenceInterval U) : U → ℝ :=
    {u | success α CI u}.indicator (fun _ ↦ 1)


/-
Equation 1: Sum of indicator function to get total coverage proportion C
-/

/--
Total coverage proportion over all confidence intervals indexed in `CIs`, given: a confidence level 1-`α`, and some data `U`.
-/
noncomputable def C (α : ℝ≥0∞) (CIs : Fin n → ConfidenceInterval U) : U → ℝ := fun u ↦
    (1/n) * ∑ i, Cs α (CIs i) u

/-
Under standard confidence interval theory, each interval has probability (1−α) of containing its
true parameter, yielding E[C] = 1−α regardless of dependence structure
-/
theorem CI_succ_measurable (CI : ConfidenceInterval U): MeasurableSet {u | success α CI u} := by
    apply MeasurableSet.inter -- Success has two conditions
    · apply measurableSet_le (CI.hLB α) measurable_const
    · apply measurableSet_le measurable_const (CI.hUB α)


theorem expectation_of_Cs_i (i : Fin n) (hα : α ∈ Set.Ioo 0 1): 𝔼[Cs α (CIs i)] = (1 - α).toReal := by
    rw [Cs, MeasureTheory.integral_indicator_const]; unfold success
    · rw [← (CIs i).coverage α hα]; simp; rfl
    apply CI_succ_measurable

#check C

theorem CI_indicator_set_integrable (CI : ConfidenceInterval U) (α : ℝ≥0∞): Integrable ({u | success α CI u}.indicator fun _ ↦ (1:ℝ)) ℙ := by
    apply MeasureTheory.Integrable.indicator
    apply integrable_const 1;
    apply CI_succ_measurable

theorem expectation_of_C (hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0): 𝔼[C α CIs] = (1 - α).toReal := by
    unfold C;
    rw [integral_const_mul (r := 1/((n:ℕ):ℝ))]
    rw [integral_finset_sum]
    · conv => lhs; arg 2; arg 2; intro i; rw [expectation_of_Cs_i i hα ]
      rw [Finset.sum_const,Finset.card_fin]; simp [hn]
    intro i _; apply CI_indicator_set_integrable

/-
 Let β = 1 − α.
-/
abbrev β (α : ℝ≥0∞) := 1 - α

/-
From the definition of C, as it is a proportion, it is bounded within the compact [0, 1]. Therefore:
-/

-- Equation 3
theorem C_upper_bound (u : U) (hn : n ≠ 0): (C α CIs) u ≤ 1 := by
    unfold C Cs; simp; rw [inv_mul_le_iff₀ (by norm_num; omega)];
    simp [Set.indicator_apply]
    conv => rhs; rw [show n = Finset.card (.univ: Finset (Fin n)) by simp]
    apply Finset.card_filter_le;

theorem C_lower_bound (u : U) (hn : n ≠ 0): 0 ≤ (C α CIs) u := by
    unfold C Cs; field_simp [hn]; simp
    apply Finset.sum_nonneg
    intro i _
    simp [Set.indicator_apply]; split_ifs <;> norm_num


/-
It is a known property of confidence intervals:
-/

-- Equation 4
theorem expectation_of_C' (hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0): 𝔼[C α CIs] = (β α).toReal := by
    convert expectation_of_C hα hn

/-
One can bound E[C^2] as follows.
-/

theorem measurable_C: Measurable (C α CIs) := by
    unfold C; apply Measurable.const_mul
    apply Finset.measurable_sum
    intro i _
    unfold Cs
    refine Measurable.indicator (measurable_const) (CI_succ_measurable (CIs i))


theorem integrable_C: Integrable (C α CIs) ℙ := by
    unfold C; apply Integrable.const_mul
    apply integrable_finset_sum
    intro i _
    unfold Cs
    apply CI_indicator_set_integrable


theorem abs_bound_C (u : U) (hn : n ≠ 0): abs ((C α CIs) u) ≤ 1 := by
    rw [abs_of_nonneg (C_lower_bound u hn)]
    apply C_upper_bound u hn

-- Equation 5
theorem bound_Csq (hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0): 𝔼[(C α CIs)^2] ≤ (β α).toReal := by
    calc
    _ = 𝔼[(C α CIs) * (C α CIs)] := by congr; ext; simp; ring
    _ ≤ 𝔼[(C α CIs) * 1 ] := by
        apply integral_mono;
        · apply Integrable.bdd_mul
          · apply integrable_C
          · apply measurable_C.aestronglyMeasurable
          · filter_upwards with a -- Proven everywhere implies eventually everywhere
            apply abs_bound_C a hn
        · simp; apply integrable_C
        apply mul_le_mul_of_nonneg_left
        · intro u; apply C_upper_bound u hn
        · intro u; apply C_lower_bound u hn
    _ = 𝔼[C α CIs] := by simp
    _ = (β α).toReal := expectation_of_C' hα hn


lemma finite_second_moment_C  (hn : n ≠ 0): MemLp (C α CIs) 2 ℙ := by
    refine MemLp.of_bound measurable_C.aestronglyMeasurable 1 ?_
    apply ae_of_all ℙ;
    intro u; apply abs_bound_C u hn

/-
Therefore, the variance of C can be bounded:
-/
-- Equation 6
theorem variance_upper_bound_C (hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0): Var[C α CIs;ℙ] ≤ ((β α) *(1 - (β α) )).toReal := by
    rw [variance_eq_sub (finite_second_moment_C hn)]
    · rw [expectation_of_C' hα hn]; simp
      apply le_trans (bound_Csq hα hn)
      ring_nf; order

/-
Note: σ_B = √(β * (1 - β))

Worst-case standard deviation of the coverage, where all
variables move in unison.
-/
noncomputable abbrev σB (α : ℝ≥0∞) := Real.sqrt (β α * (1 - (β α))).toReal

/-
From Equations (4) (6), the variable C has finite mean and variance, so Cantelli’s one-sided inequality can be applied:
-/

/-
We accept Cantelli's one-sided inequality as a known prior fact, since it
doesn't exist in Mathlib.
-/
theorem Cantelli_one_sided_inequality {V : Type*} [MeasureSpace V] [IsProbabilityMeasure (ℙ : Measure V)]
(X : V → ℝ) (hX : Measurable X)  (hX₂ : MemLp X 2 ℙ) (r : ℝ) (hr : r > 0):
(ℙ {v | X v - 𝔼[X] ≥ r}).toReal ≤ Var[X; ℙ] / (Var[X; ℙ] + r ^ 2)  := by
    /-
    A proof of Cantelli that could be implemented can be found here:
    https://www.math.nagoya-u.ac.jp/~richard/teaching/f2023/SML_Yifan_1.pdf
    -/
    #check MeasureTheory.mul_meas_ge_le_integral_of_nonneg
    let Y (v:V):= X v - 𝔼[X]
    let a := Var[X; ℙ] / r
    calc -- Proof sketch
        _ = (ℙ {v | Y v ≥ r}).toReal := by simp [Y]
        _ ≤ (ℙ {v | (Y v + a)^2 ≥ (r+a)^2}).toReal := by sorry
        _ ≤ 𝔼[fun v ↦ (Y v + a)^2]/(r+a)^2 := by sorry
        _ = (Var[X; ℙ]+a^2)/(r+a)^2 := by sorry
        _ = Var[X; ℙ] / (Var[X; ℙ] + r ^ 2) := by sorry

theorem Cantelli_one_sided_inequality' {V : Type*} [MeasureSpace V] [IsProbabilityMeasure (ℙ : Measure V)]
(X : V → ℝ) (hX : Measurable X) (hX₂ : MemLp X 2 ℙ) (r : ℝ) (hr : r > 0):
(ℙ {v | X v ≤ 𝔼[X] - r}).toReal ≤ Var[X; ℙ] / (Var[X; ℙ] + r ^ 2)  := by
    have : Var[X; ℙ] = Var[-X; ℙ] := by rw [variance_neg]
    convert Cantelli_one_sided_inequality (V:=V) (-X) ?_ hX₂.neg r hr using 2
    · congr; ext i;
      simp [Pi.neg_apply, integral_neg]
      constructor <;> intro <;> linarith
    · simp [this];
    · exact hX.neg

-- Equation 7
theorem Cantelli_C (k : ℝ) (hk : k > 0)
(hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0)
(hvar: Var[C α CIs;ℙ] > 0):
(ℙ
    {u | C α CIs u ≤
    (β α).toReal - k * Real.sqrt (Var[C α CIs; ℙ])}).toReal
≤ 1/(1+k^2) := by
    convert Cantelli_one_sided_inequality' (C α CIs)
        measurable_C (finite_second_moment_C hn) (k * Real.sqrt (Var[C α CIs; ℙ]))
        (mul_pos hk (Real.sqrt_pos.mpr hvar)) using 1
    · congr; ext i; rw [expectation_of_C' hα hn]
    · field_simp [mul_pow]; ring_nf
      rw [mul_comm]; congr
      rw [Real.sq_sqrt (by positivity)]

/-
Since √Var[C] ≤ σ_β, by subset inclusion the following holds:
-/

-- Equation 8
lemma subset_inclusion (k : ℝ) (hk : k > 0)
(hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0):
{u | C α CIs u ≤
(β α).toReal - k * (σB α)}
⊆
{u | C α CIs u ≤
(β α).toReal - k * Real.sqrt (Var[C α CIs; ℙ])}

 := by
    simp; intro x h
    have : √Var[C α CIs; ℙ] ≤ σB α := Real.sqrt_le_sqrt (variance_upper_bound_C hα hn)
    apply le_trans h
    gcongr

/-
Therefore, the following is true for the Cantelli inequality:
-/

lemma subset_inclusion' (k : ℝ) (hk : k > 0)
(hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0):
(ℙ {u | C α CIs u ≤
(β α).toReal - k * (σB α)}).toReal
≤
(ℙ {u | C α CIs u ≤
(β α).toReal - k * Real.sqrt (Var[C α CIs; ℙ])}).toReal

 := by
    rw [ENNReal.toReal_le_toReal (by measurability) (by measurability) ]
    apply measure_mono
    apply subset_inclusion k hk hα hn


#check measure_mono

-- Equation 9
theorem Cantelli_C' (k : ℝ) (hk : k > 0)
(hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0)
(hvar: Var[C α CIs;ℙ] > 0):
(ℙ
    {u | C α CIs u ≤
    (β α).toReal - k * (σB α)}).toReal
≤ 1/(1+k^2) := by
    apply le_trans (subset_inclusion' k hk hα hn)
    apply Cantelli_C k hk hα hn hvar

/-
The probability 1 − pf of getting at least pc coverage

Let pc ∈ (0, 1) and pf ∈ (0, 1)
-/
variable {pc : ℝ≥0∞} {hpc0 : pc > 0} {hpc1 : pc < 1} {pf : ℝ≥0∞} {hpf0 : pf > 0} {hpf1 : pf < 1}


-- Equation 11
noncomputable def kp (pf : ℝ≥0∞):= Real.sqrt (((1 - pf) / pf).toReal)

-- Equation 10
theorem pf_kp_equality (pf : ℝ≥0∞) (hpf0 : pf > 0) (hpf1 : pf < 1) :
(1/(1+(kp pf) ^ 2)) = pf.toReal := by
    unfold kp;
    have : pf.toReal > 0 := ENNReal.toReal_pos (by positivity) (by finiteness)
    rw [Real.sq_sqrt (ENNReal.toReal_nonneg)]
    field_simp
    simp [add_mul]; field_simp
    rw [ENNReal.toReal_sub_of_le (by order) (by finiteness)]
    simp

/-
As pf ∈ (0, 1), one can conclude that kp exists and it is a positive non-zero real number. Thus
-/
-- Equation 12
theorem kp_pos {hpf0 : pf > 0} {hpf1 : pf < 1}: kp pf > 0 := by
    unfold kp; apply Real.sqrt_pos.mpr
    apply ENNReal.toReal_pos ?_ (by finiteness)
    apply ENNReal.div_ne_zero.mpr
    refine ⟨?_, by finiteness⟩
    apply ne_of_gt
    exact tsub_pos_of_lt hpf1

/-
Applying kp to the Cantelli inequality yields:
-/

-- Equation 13
theorem Cantelli_kp (hpf0 : pf > 0) (hpf1 : pf < 1)
(hα : α ∈ Set.Ioo 0 1) (hn : n ≠ 0) (hvar: Var[C α CIs;ℙ] > 0) :
(ℙ
    {u | C α CIs u ≤
    (β α).toReal - (kp pf) * (σB α)}).toReal
≤ 1/(1+(kp pf) ^ 2) := by
    apply Cantelli_C' (kp pf) (kp_pos) hα hn hvar
    apply hpf0 -- Additional required to guarantee kp_pos
    apply hpf1

lemma prob_compl_continuousOn:
    ContinuousOn (fun (x:ℝ≥0∞) ↦ 1-x :) (Set.Icc 0 1) := by --ENNReal.continuousOn_sub_left
    apply ContinuousOn.mono (s := {x | x ≠ ⊤})
    · apply ENNReal.continuousOn_sub_left
    intro x; simp; intro hx;
    apply ne_top_of_le_ne_top (by finiteness) hx

lemma beta_continuous:
    ContinuousOn (fun α ↦ (β α).toReal) (Set.Icc 0 1) := by
    apply ContinuousOn.comp (g := ENNReal.toReal) (f := fun α ↦ 1 - α) (t := {x | x ≠ ⊤})
    · exact ENNReal.continuousOn_toReal
    · apply prob_compl_continuousOn
    · unfold Set.MapsTo; simp

/-
Therefore, set β such that the following is satisfied:
-/

lemma exists_beta (hpc0 : pc > 0) (hpc1 : pc < 1):
∃ α ∈ Set.Ioo 0 1 , (pc).toReal = (β α).toReal - (kp pf) * (σB α) := by
    let g : ℝ≥0∞ → ℝ := fun α ↦
        (β α).toReal - (kp pf) * (σB α) - (pc).toReal
    suffices: ∃ α ∈ Set.Ioo 0 1, g α = 0
    ·   choose α hα1 hα2 using this
        exact ⟨α, hα1, by linarith⟩
    -- Equation 15
    have h0: g 0 > 0 := by
        simp [g, σB];
        refine sub_pos.mpr ?_
        apply ENNReal.toReal_lt_of_lt_ofReal
        convert hpc1; simp
    have h1: g 1 < 0 := by
        simp [g, σB];
        refine ENNReal.toReal_pos (by order) (by finiteness)
    /-
    Since g is continuous on [0, 1], by the Intermediate Value Theorem there exists at least one β ∈ (0, 1) such that g(β) = 0.
    -/
    have := intermediate_value_Icc' (by simp: (0:ℝ≥0∞) ≤ 1) (f := g) (δ := ℝ ) ?_

    simp_rw [Set.subset_def, Set.mem_image] at this
    choose a ha1 ha2 using this 0 (by simp;grind)
    use a, ?_, ha2
    refine ⟨lt_of_le_of_ne ha1.1 ?_, lt_of_le_of_ne ha1.2 ?_⟩ -- Switching from [0,1] to (0,1)
    <;> contrapose! h0 <;> subst h0<;> linarith

    -- Now we just need continuity to use IVT
    refine ContinuousOn.add ?_ (by fun_prop)
    refine ContinuousOn.add (beta_continuous) ?_
    apply ContinuousOn.neg
    apply ContinuousOn.mul (continuousOn_const) ?_
    ·   unfold σB
        apply ContinuousOn.sqrt
        simp_rw [ENNReal.toReal_mul]
        apply ContinuousOn.mul (beta_continuous) ?_
        apply ContinuousOn.comp (g := ENNReal.toReal) (t := {x | x ≠ ⊤})
        · apply ENNReal.continuousOn_toReal
        apply ContinuousOn.congr continuousOn_id
        · intro x hx; simp at hx;
          simp [β, ENNReal.sub_sub_cancel (by finiteness) hx]
        unfold Set.MapsTo; simp

#check variance_eq_integral
#check variance_mul


lemma ioo_alpha_ioo_beta (hα : α ∈ Set.Ioo 0 1) :
    β α ∈ Set.Ioo 0 1 := by
    unfold β; simp_all;
    rw [ENNReal.sub_lt_self_iff];
    constructor; order; order; finiteness

#check ofReal_variance
#check evariance_eq_zero_iff
#check variance_nonneg
#check measure_eq_zero_iff_ae_notMem
/-
Then from Cantelli’s inequality and Equation (9):
-/


theorem theorem1_flipped (hpf0 : pf > 0) (hpf1 : pf < 1) (hn : n ≠ 0)
    (hα: α ∈ Set.Ioo 0 1)(hpcα: (pc).toReal = (β α).toReal - (kp pf) * (σB α)):
        (ℙ {u | C α CIs u ≤ pc.toReal}).toReal ≤ pf.toReal:= by
    by_cases hvar : Var[C α CIs;ℙ] > 0
    ·   rw [hpcα, ← pf_kp_equality pf hpf0 hpf1]
        convert Cantelli_kp hpf0 hpf1 hα hn hvar
    -- Variance 0 case
    apply le_trans (b := (0 : ℝ)) ?_ ENNReal.toReal_nonneg
    apply le_of_eq
    -- Use variance 0 to get ae constant
    have h := ofReal_variance (finite_second_moment_C (CIs := CIs) (α := α) hn)
    have hvar_zero: Var[C α CIs;ℙ] = 0 := (eq_of_le_of_not_lt (variance_nonneg _ _) hvar).symm
    have hvar_zero : evariance (C α CIs) ℙ = 0 := by symm; simpa [hvar_zero] using h
    rw [evariance_eq_zero_iff measurable_C.aemeasurable] at hvar_zero
    -- w/ ae constant, we ae replace C α CIs
    suffices ℙ {u | C α CIs u ≤ pc.toReal} = 0 by simp [this]
    rw [measure_eq_zero_iff_ae_notMem] -- Prob 0 iff ae not in the set
    filter_upwards [hvar_zero] with u hu -- The same "almost everywhere" for both terms
    rw [expectation_of_C' hα hn] at hu; rw [hu]
    -- β > pc (annoying order stuff for ENNReal and ℝ≥0∞)
    rw [hpcα]; simp
    apply mul_pos (@kp_pos pf hpf0 hpf1)
    unfold σB; rw [Real.sqrt_pos]
    have hβ := ioo_alpha_ioo_beta hα
    apply ENNReal.toReal_pos ?_ (by finiteness)
    apply ne_of_gt; rw [ENNReal.mul_pos_iff];
    constructor; simp_all; simp at hβ; apply tsub_pos_of_lt hβ.2

/--
Proves that, if β satisfies `pc = β - kp * σB`, then if we use α := 1 - β as our confidence level, then
our coverage C obeys
`ℙ {u | C ≥ pc} ≥ 1 - pf`
-/
theorem theorem1 (hpf0 : pf > 0) (hpf1 : pf < 1) (hn : n ≠ 0)
    (hα: α ∈ Set.Ioo 0 1)(hpcα: (pc).toReal = (β α).toReal - (kp pf) * (σB α)):
        (ℙ {u | C α CIs u ≥ pc.toReal}).toReal
        ≥ 1 - pf.toReal:= by
    -- Flip around the inequality/complement
    suffices (ℙ {u | C α CIs u ≤ pc.toReal}).toReal ≤ pf.toReal by
        simp_rw [ge_iff_le, ← not_lt]; rw [not_lt]
        rw [← Set.compl_setOf]
        rw [measure_compl (measurableSet_lt measurable_C measurable_const) (by finiteness)]
        rw [measure_univ, ENNReal.toReal_sub_of_le (by exact prob_le_one) (by finiteness)]
        simp; suffices (ℙ {u | C α CIs u < pc.toReal}).toReal ≤ pf.toReal by linarith
        apply le_trans ?_ this; simp; apply measure_mono; simp; order
    apply theorem1_flipped hpf0 hpf1 hn hα hpcα


/--
Proves that *there exists* some α such that, then if we use it as our confidence level and set β := 1 - α, we get
`pc = β - kp * σB` and
`ℙ {u | C ≥ pc} ≥ 1 - pf`
-/
theorem theorem1' (hpc1 : pc < 1) (hpc0 : pc > 0) (hpf0 : pf > 0) (hpf1 : pf < 1) (hn : n ≠ 0):
∃ α ∈ Set.Ioo 0 1, (pc).toReal = (β α).toReal - (kp pf) * (σB α) ∧
(ℙ {u | C α CIs u ≥ pc.toReal}).toReal
≥ 1 - pf.toReal := by
    choose α hα1 hα2 using exists_beta hpc0 hpc1
    use α, hα1, hα2
    apply theorem1 hpf0 hpf1 hn hα1 hα2

-- Note: may want to include the fact that we need to include the larger root of the quadratic
-- This is true because g(0)<0, but the quadratic faces up so smaller root is negative
-- This solution would be
-- β = (2*pc + kp^2) + sqrt( (kp^2+2*pc)^2 - 4*(1+kp^2)*(pc^2) ) / (2 * (1 + kp^2))

-- Idea: you know the largest solution is a solution, you just need to show that it will fall within the
-- (0,1) interval.

#check absurd
