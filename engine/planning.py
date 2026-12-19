"""Fixed-horizon experiment planning and sample-ratio diagnostics."""
from math import ceil, erfc, sqrt
from statistics import NormalDist


def sample_size(baseline, mde, alpha=0.05, power=0.8, allocation=0.5):
    """Approximate two-sided z-test sample size for a positive absolute effect.

    allocation is the planned treatment fraction; mde is a rate difference.
    """
    if not (0 < baseline < 1 and 0 < mde < 1-baseline and
            0.001 <= alpha <= 0.2 and 0.5 < power < 0.999 and
            0.05 <= allocation <= 0.95):
        raise ValueError("Use valid rates, a positive MDE, and a 5–95% allocation.")
    p1 = baseline + mde
    pooled = (1-allocation)*baseline + allocation*p1
    null_se = sqrt(pooled*(1-pooled)/(allocation*(1-allocation)))
    alt_se = sqrt(baseline*(1-baseline)/(1-allocation) + p1*(1-p1)/allocation)
    z_alpha = NormalDist().inv_cdf(1-alpha/2)
    z_beta = NormalDist().inv_cdf(power)
    total = ((z_alpha*null_se + z_beta*alt_se)/mde)**2
    if total > 1_000_000_000:
        raise ValueError("Requested effect requires an impractically large sample.")
    c, t = ceil(total*(1-allocation)), ceil(total*allocation)
    return {"control": c, "treatment": t, "total": c+t, "baseline": baseline,
            "target": p1, "mde": mde, "alpha": alpha, "power": power,
            "allocation": allocation, "method": "Approximate fixed-horizon two-proportion z-test"}


def ratio_check(control, treatment, allocation):
    total = control+treatment
    expected_t = total*allocation
    expected_c = total-expected_t
    if min(expected_c, expected_t) < 5:
        return {"status": "insufficient_data", "p_value": None, "expected_treatment": allocation}
    chi_square = (control-expected_c)**2/expected_c + (treatment-expected_t)**2/expected_t
    p = erfc(sqrt(chi_square/2))
    return {"status": "mismatch" if p < 0.01 else "pass", "p_value": p,
            "expected_treatment": allocation, "actual_treatment": treatment/total,
            "threshold": 0.01}


def enrich_report(report, control, treatment, allocation):
    """Guard recommendations when allocation appears inconsistent."""
    quality = ratio_check(report["metrics"][control]["assigned_users"],
                          report["metrics"][treatment]["assigned_users"], allocation)
    report["quality"] = quality
    if quality["status"] == "mismatch":
        report["decision"]["verdict"] = "investigate_allocation"
    return report
