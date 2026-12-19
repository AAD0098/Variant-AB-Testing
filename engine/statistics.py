"""Two-sided pooled two-proportion z test and unpooled Wald interval."""
from math import erf, sqrt
from .metrics import VariantMetrics


def analyze(control: VariantMetrics, treatment: VariantMetrics, alpha: float = 0.05):
    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between 0 and 1")
    n0, n1 = control.assigned_users, treatment.assigned_users
    if n0 == 0 or n1 == 0:
        return {"status": "insufficient_data", "reason": "both groups need assigned users", "p_value": None, "significant": None}
    p0, p1 = control.conversion_rate, treatment.conversion_rate
    pooled = (control.conversions + treatment.conversions) / (n0 + n1)
    difference = p1 - p0
    standard_error = sqrt(pooled * (1 - pooled) * (1 / n0 + 1 / n1))
    if standard_error == 0:
        z = 0.0 if difference == 0 else float("inf")
        p_value = 1.0 if difference == 0 else 0.0
    else:
        z = difference / standard_error
        p_value = 1 - erf(abs(z) / sqrt(2))
    # Normal interval is approximate; small samples/extreme rates need exact methods.
    unpooled_se = sqrt(p0 * (1 - p0) / n0 + p1 * (1 - p1) / n1)
    from statistics import NormalDist
    critical = NormalDist().inv_cdf(1 - alpha / 2)
    expected_success = min(n0 * pooled, n1 * pooled)
    expected_failure = min(n0 * (1 - pooled), n1 * (1 - pooled))
    valid_normal = expected_success >= 5 and expected_failure >= 5
    return {
        "status": "ok" if valid_normal else "small_sample_warning",
        "method": "two-sided pooled two-proportion z-test",
        "alpha": alpha,
        "control_rate": p0,
        "treatment_rate": p1,
        "absolute_lift": difference,
        "relative_lift": (difference / p0) if p0 else None,
        "z_score": z,
        "p_value": max(0.0, min(1.0, p_value)),
        "significant": p_value < alpha if valid_normal else None,
        "confidence_interval": [difference - critical * unpooled_se, difference + critical * unpooled_se],
        "warning": None if valid_normal else "Normal approximation may be unreliable; collect more data or use an exact test.",
    }
