"""Run a local demonstration with `python main.py`."""
from engine.pipeline import Pipeline
from engine.events import Event


def main():
    app = Pipeline()
    experiment = app.create(experiment_id="EXP001", name="Homepage CTA", description="Improved signup conversion", control="original", treatment="new_cta")
    experiment.transition("running")
    for index in range(1000):
        user_id = f"user-{index:04d}"
        variant = app.assignments.assign(user_id, experiment)
        if (index * 37) % 100 < (14 if variant == "new_cta" else 10):
            app.events.record(Event(event_id=f"conversion-{index}", experiment_id=experiment.experiment_id, user_id=user_id, event_type="conversion"))
    from pprint import pprint
    pprint(app.report("EXP001"))


if __name__ == "__main__":
    main()
