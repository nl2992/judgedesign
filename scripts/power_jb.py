"""Fixed-pair normal-approximation power for the JB-v3 rules (CPU, no LLM calls). The full-procedure check is scripts/sim_jb.py.
est ~ Normal(delta_true, SE^2), SE = sd / sqrt(N units). With the smallest effect of interest DELTA = 3 pp:
 superior: est >= DELTA and est - z*SE > 0 (z = 2.24, the one-sided 1.25% bound used for the smaller Holm p-value)
 futile:   est + 1.96*SE < DELTA (upper bound of the one-sided 97.5% interval below DELTA), checked only if not superior.
Superior and futile cannot both hold because the upper bound is at least the estimate. Power at a true effect of exactly
DELTA is at most 50% by construction. Paired SDs measured on DIAL-v1 data at b = 4: 0.27 (P6-P3) to 0.49 (P5-P2).
"""
import numpy as np
from scipy.stats import norm

DELTA, ZS, ZF = 0.03, 2.24, 1.96


def rates(delta, se):
    sup = norm.sf((max(DELTA, ZS * se) - delta) / se)
    fut = norm.cdf((DELTA - ZF * se - delta) / se)
    return sup, fut


if __name__ == "__main__":
    print("N sd SE_pp | true effect for 80% power | P(superior) at true 0/3/4/5/6 pp | P(futile) at true 0/1/2 pp")
    for N in (400, 527):
        for sd in (0.27, 0.36, 0.49):
            se = sd / np.sqrt(N)
            mde = next((d for d in np.arange(0, .2, .0005) if rates(d, se)[0] >= .8), float("nan"))
            print(f"{N} {sd:.2f} {100*se:5.2f} | {100*mde:5.1f} | " + " ".join(f"{rates(d, se)[0]:.2f}" for d in (0, .03, .04, .05, .06))
                  + " | " + " ".join(f"{rates(d, se)[1]:.2f}" for d in (0, .01, .02)))
