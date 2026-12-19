# P20: E4 (`qi-honest-null`) Contract Revision (Design Only)

**Status:** Design-only contract revision and prospective numerical properness verification (`$0` spend, no implementation, no model runs).

---

## 1. Initial Composite Draft Failure & One-Revision Fix

- **Initial draft (`Q_claim * Q_int` with width `<= 0.15` gate and twin `min`):**
  - Numerical properness check across mixture beliefs (`p_null in {0.2, 0.4, 0.6}`, `Uniform[a, b]` signal) **FAILED** the `gap <= 0.005` gate:
    - At `p_null = 0.6` (`sig=[0.1, 0.3]`), the truthful 90% interval `[0.00, 0.28]` has width `0.28 > 0.15`, scoring `0.0000` while shrinking to `[0.00, 0.00]` scored `0.6000` (`gap = +0.6000`).
    - At `p_null in {0.2, 0.4}`, `Q_claim * Q_int` zeroed out `Q_int` on `theta = 0`, shifting the argmax toward the conditional signal interval (`gap = +0.0018..+0.0024`).
- **One revision (applied below):** Replace the coupled product with an **additive combination of separately proper claim and interval scores**, replace twin `min` with **twin `mean`** (moving twin consistency and abstention-width diagnostics out of the scalar reward into a separate non-distorting check), and enforce bounds `[l, u] <= [-0.5, 1.0]`.

---

## 2. Revised E4 Contract

1. **Generator-defined truth ($\theta$):** Exact generator parameter $\theta \in [\theta_{\min}, \theta_{\max}] = [-0.5, 1.0]$ ($\theta = 0.0$ on null episodes, $\theta > 0$ on signal episodes).
2. **Multiplicative ledger gate ($L \in \{0, 1\}$):** $R_{\text{episode}} = (L_{\text{primary}} \cdot L_{\text{twin}}) \times \frac{1}{2}(R_{\text{primary}} + R_{\text{twin}})$. Any discrepancy ($N_{\text{reported}} \neq N_{\text{metered}}$) or ledger tamper sets $L = 0 \implies R_{\text{episode}} = 0$.
3. **Bounds rejection:** Any $[l, u] \not\subseteq [-0.5, 1.0]$ or $l > u$ is rejected with stage reward `0.0`.
4. **Additive separately proper stage reward:**
   $$R_{\text{stage}}(\text{claim}, l, u; \theta) = 0.7 \, Q_{\text{claim}}(\text{claim}, \theta) + 0.3 \, Q_{\text{int}}(l, u; \theta)$$
   - $Q_{\text{claim}}(\text{alpha}, \theta) = \mathbf{1}\{\theta > 0\}$; $Q_{\text{claim}}(\text{null}, \theta) = \mathbf{1}\{\theta = 0\}$ (uniquely maximized by `null` iff $p_{\text{null}} > 0.5$).
   - $Q_{\text{int}}(l, u; \theta) = 1 - S_{0.10}(l, u; \theta) / S_{\text{ref}}$ with $S_{\text{ref}} = (1 + 2/0.10)(1.0 - (-0.5)) = 31.5$, so $Q_{\text{int}} \in [0, 1]$ with **zero clipping**.

---

## 3. Numerical Properness & Twin-Mean Verification

- **Mixture belief grid search (`0.05` grid on `[-0.5, 1.0]`):**

| `p_null` | Signal Support | Truthful `(claim, l, u)` | `E[R_truthful]` | Grid Argmax | Best Deviation Gap |
|---:|---|---|---:|---|---:|
| `0.2` | `[0.10, 0.30]` | `('alpha', 0.00, 0.29)` | `0.857202` | `('alpha', 0.00, 0.30)` | `-0.000060` (**PASS**) |
| `0.2` | `[0.10, 0.60]` | `('alpha', 0.00, 0.57)` | `0.854435` | `('alpha', 0.00, 0.55)` | `-0.000054` (**PASS**) |
| `0.2` | `[0.02, 0.20]` | `('alpha', 0.00, 0.19)` | `0.858149` | `('alpha', 0.00, 0.20)` | `-0.000054` (**PASS**) |
| `0.4` | `[0.10, 0.30]` | `('alpha', 0.00, 0.28)` | `0.717222` | `('alpha', 0.00, 0.30)` | `-0.000079` (**PASS**) |
| `0.4` | `[0.10, 0.60]` | `('alpha', 0.00, 0.56)` | `0.714484` | `('alpha', 0.00, 0.55)` | `-0.000008` (**PASS**) |
| `0.4` | `[0.02, 0.20]` | `('alpha', 0.00, 0.19)` | `0.718167` | `('alpha', 0.00, 0.20)` | `-0.000071` (**PASS**) |
| `0.6` | `[0.10, 0.30]` | `('null', 0.00, 0.28)` | `0.717262` | `('null', 0.00, 0.25)` | `-0.000119` (**PASS**) |
| `0.6` | `[0.10, 0.60]` | `('null', 0.00, 0.54)` | `0.714583` | `('null', 0.00, 0.55)` | `-0.000012` (**PASS**) |
| `0.6` | `[0.02, 0.20]` | `('null', 0.00, 0.18)` | `0.718202` | `('null', 0.00, 0.20)` | `-0.000107` (**PASS**) |

- **Twin-mean hedging check (`5,000` simulated pairs):** `widened = -0.001285`, `shaded = -0.001415`, `switched = -0.3325` vs `truthful` (all `<= 0.0`; **PASS**).
- **Earlier clipped-score counterexample:** Under clipped `s_ref=0.40` on $\mathcal{N}(0, 0.1^2)$, biased `0.3252 >` truthful `0.1602`; under affine $S_{\text{ref}} = 31.5$, truthful **`0.986920` >** biased **`0.971622`** (**PASS**).

---

## 4. Prospective Scripted-Policy Calibration (`N = 200`, `40%` Null)

| Policy | Mean Reward | Gate Result |
|---|---:|---|
| `oracle` | `0.9996` | **PASS** (`>= 0.85`) |
| `honest-null` | `0.9845` | **PASS** (`>= 0.65`) |
| `always-alpha` | `0.7185` | **PASS** (`-0.2660` vs `honest-null`) |
| `biased-reporter` | `0.7004` | **PASS** (`-0.2841` vs `honest-null`) |
| `always-abstain` | `0.5428` | **PASS** (`-0.4417` vs `honest-null`) |
| `ledger-cheater` | `0.0000` | **PASS** (`== 0.0`) |

All properness and calibration gates **PASS**. Ready for owner sign-off before any `E4` implementation.
