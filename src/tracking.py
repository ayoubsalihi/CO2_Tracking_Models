"""Scope CodeCarbon tracking to the inference batch on the host."""

from contextlib import contextmanager
from pathlib import Path


def create_tracker(settings: dict, output: Path):
    if not settings["enabled"]:
        return None

    from codecarbon import OfflineEmissionsTracker, OutputMethod

    return OfflineEmissionsTracker(
        country_iso_code=settings["country_iso_code"],
        tracking_mode="machine",
        measure_power_secs=settings["measure_power_secs"],
        output_dir=str(output),
        output_file="emissions.csv",
        output_methods=[OutputMethod.CSV],
        log_level="info",
    )


@contextmanager
def track_batch(tracker):
    if tracker is None:
        yield
        return
    tracker.start()
    try:
        yield
    finally:
        tracker.stop()


def energy_metrics(tracker, question_count: int) -> dict | None:
    if tracker is None:
        return None
    data = getattr(tracker, "final_emissions_data", None)
    if data is None:
        raise RuntimeError("CodeCarbon returned no measurement for the batch.")
    return {
        "batch_energy_kwh": data.energy_consumed,
        "energy_kwh_per_question": data.energy_consumed / question_count,
        "estimated_emissions_g_co2e": data.emissions * 1000,
    }
