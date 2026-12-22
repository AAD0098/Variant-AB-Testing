import pytest
from engine.pipeline import Pipeline
from engine.events import Event
from engine.metrics import VariantMetrics
from engine.statistics import analyze
from engine.decision import decide


def setup_pipeline():
    pipeline = Pipeline()
    exp = pipeline.create(experiment_id="EX1", name="Homepage", description="test", control="A", treatment="B")
    exp.transition("running")
    return pipeline, exp


def test_lifecycle_and_uniqueness():
    app, exp = setup_pipeline()
    with pytest.raises(ValueError):
        app.create(experiment_id="EX1", name="Duplicate", description="", control="A", treatment="B")
    exp.transition("paused")
    with pytest.raises(ValueError):
        app.assignments.assign("new-user", exp)
    exp.transition("running")
    exp.transition("completed")
    with pytest.raises(ValueError):
        exp.transition("running")


def test_stable_assignments_and_experiment_isolation():
    app, exp = setup_pipeline()
    first = app.assignments.assign("u1", exp)
    assert first == app.assignments.assign("u1", exp)
    other = app.create(experiment_id="EX2", name="Other", description="", control="A", treatment="B")
    other.transition("running")
    assert app.assignments.get("EX2", "u1") is None
    assert app.assignments.assign("u1", other) in ("A", "B")
    assert len(app.assignments.assigned_users("EX1")) == 1


def test_events_are_validated_and_deduplicated():
    app, exp = setup_pipeline()
    with pytest.raises(ValueError):
        app.events.record(Event("ev1", "EX1", "u1", "conversion"))
    app.assignments.assign("u1", exp)
    event = Event("ev1", "EX1", "u1", "conversion")
    app.events.record(event)
    app.events.record(event)
    # A retry constructs a new Event with a fresh timestamp; it is still
    # the same event, so it returns the stored one instead of raising.
    retry = app.events.record(Event("ev1", "EX1", "u1", "conversion"))
    assert retry.timestamp == event.timestamp
    assert len(app.events.list()) == 1
    with pytest.raises(ValueError):
        app.events.record(Event("ev1", "EX1", "u1", "click"))


def test_unique_converters_and_rates():
    app, exp = setup_pipeline()
    for user in ("u1", "u2", "u3"):
        app.assignments.assign(user, exp)
    app.events.record(Event("e1", "EX1", "u1", "conversion"))
    app.events.record(Event("e2", "EX1", "u1", "conversion"))
    result = app.report("EX1")
    assert sum(group["assigned_users"] for group in result["metrics"].values()) == 3
    assert sum(group["conversions"] for group in result["metrics"].values()) == 1


def test_stats_and_decision():
    control = VariantMetrics("A", 1000, 100, .1, 100)
    treatment = VariantMetrics("B", 1000, 200, .2, 200)
    data = analyze(control, treatment)
    assert data["p_value"] < .05
    assert data["absolute_lift"] == pytest.approx(.1)
    assert decide(control, treatment)["verdict"] == "treatment_wins"
    assert analyze(VariantMetrics("A", 0, 0, 0, 0), treatment)["status"] == "insufficient_data"
    assert decide(VariantMetrics("A", 1, 0, 0, 0), VariantMetrics("B", 1, 1, 1, 1))["verdict"] == "collect_more_data"
