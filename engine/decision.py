"""Conservative decision recommendation based on statistical checks."""
from .metrics import VariantMetrics
from .statistics import analyze


def decide(control: VariantMetrics, treatment: VariantMetrics, alpha=0.05):
    analysis = analyze(control, treatment, alpha)
    if analysis["status"] != "ok":
        verdict = "collect_more_data"
    elif not analysis["significant"]:
        verdict = "inconclusive"
    elif analysis["absolute_lift"] > 0:
        verdict = "treatment_wins"
    else:
        verdict = "control_wins"
    return {"verdict": verdict, "analysis": analysis, "note": "Exploratory fixed-horizon inference; avoid continuous peeking or unplanned repeated testing."}
