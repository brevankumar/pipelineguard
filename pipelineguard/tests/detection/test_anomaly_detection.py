from types import SimpleNamespace

import pytest

from pipelineguard.detection import incident_manager
from pipelineguard.detection.cost_spikes import detect_cost_spikes
from pipelineguard.detection.slow_runs import detect_slow_runs


def test_slow_run_detection_uses_only_prior_job_history(spark):
    frame = spark.createDataFrame(
        [
            ("job-a", "run-1", "2026-01-01T00:00:00", 100.0),
            ("job-a", "run-2", "2026-01-02T00:00:00", 110.0),
            ("job-a", "run-3", "2026-01-03T00:00:00", 100.0),
            ("job-a", "run-4", "2026-01-04T00:00:00", 500.0),
            ("job-b", "run-5", "2026-01-01T00:00:00", 200.0),
            ("job-b", "run-6", "2026-01-02T00:00:00", 210.0),
            ("job-b", "run-7", "2026-01-03T00:00:00", 220.0),
            ("job-b", "run-8", "2026-01-04T00:00:00", 300.0),
        ],
        ["job_id", "run_id", "start_time", "duration_seconds"],
    )

    incidents = detect_slow_runs(frame).collect()

    assert [row["run_id"] for row in incidents] == ["run-4"]
    assert incidents[0]["baseline_duration_seconds"] == pytest.approx(100.0)
    assert incidents[0]["baseline_run_count"] == 3
    assert incidents[0]["incident_type"] == "SLOW_RUN"


def test_slow_run_detection_supports_absolute_threshold(spark):
    frame = spark.createDataFrame(
        [("job-a", "run-1", "2026-01-01T00:00:00", 700.0)],
        ["job_id", "run_id", "start_time", "duration_seconds"],
    )

    incidents = detect_slow_runs(
        frame,
        threshold_seconds=600,
        baseline_multiplier=None,
    ).collect()

    assert [row["run_id"] for row in incidents] == ["run-1"]


def test_cost_spike_detection_uses_only_prior_job_history(spark):
    frame = spark.createDataFrame(
        [
            ("ws-a", "job-a", "usage-1", "2026-01-01", 0.10),
            ("ws-a", "job-a", "usage-2", "2026-01-02", 0.12),
            ("ws-a", "job-a", "usage-3", "2026-01-03", 0.11),
            ("ws-a", "job-a", "usage-4", "2026-01-04", 0.60),
            ("ws-a", "job-b", "usage-5", "2026-01-01", 0.20),
            ("ws-a", "job-b", "usage-6", "2026-01-02", 0.21),
            ("ws-a", "job-b", "usage-7", "2026-01-03", 0.22),
            ("ws-a", "job-b", "usage-8", "2026-01-04", 0.30),
        ],
        [
            "workspace_id",
            "job_id",
            "usage_id",
            "usage_date",
            "estimated_cost",
        ],
    )

    incidents = detect_cost_spikes(frame).collect()

    assert [row["usage_id"] for row in incidents] == ["usage-4"]
    assert incidents[0]["baseline_estimated_cost"] == pytest.approx(0.11)
    assert incidents[0]["baseline_cost_observation_count"] == 3
    assert incidents[0]["incident_type"] == "COST_SPIKE"


def test_cost_spike_detection_keeps_currency_baselines_separate(spark):
    frame = spark.createDataFrame(
        [
            ("ws-a", "job-a", "u1", "2026-01-01", 1.0, "USD"),
            ("ws-a", "job-a", "u2", "2026-01-02", 1.0, "USD"),
            ("ws-a", "job-a", "u3", "2026-01-03", 1.0, "USD"),
            ("ws-a", "job-a", "e1", "2026-01-04", 100.0, "EUR"),
            ("ws-a", "job-a", "e2", "2026-01-05", 100.0, "EUR"),
            ("ws-a", "job-a", "e3", "2026-01-06", 100.0, "EUR"),
            ("ws-a", "job-a", "e4", "2026-01-07", 110.0, "EUR"),
            ("ws-a", "job-a", "u4", "2026-01-08", 8.0, "USD"),
        ],
        [
            "workspace_id",
            "job_id",
            "usage_id",
            "usage_date",
            "estimated_cost",
            "currency",
        ],
    )

    incidents = detect_cost_spikes(frame).collect()

    assert [row["usage_id"] for row in incidents] == ["u4"]


def test_anomaly_detection_rejects_bad_threshold_and_missing_columns():
    class Frame:
        def __init__(self):
            self.columns = ["job_id", "start_time", "duration_seconds"]

    with pytest.raises(ValueError, match="greater than 1"):
        detect_slow_runs(Frame(), baseline_multiplier=1)

    with pytest.raises(ValueError, match="Required columns are missing"):
        detect_cost_spikes(Frame())


@pytest.mark.parametrize(
    ("creator_name", "detector_name", "options"),
    [
        (
            "create_slow_run_incidents_from_path",
            "detect_slow_runs",
            {
                "threshold_seconds": 900,
                "baseline_multiplier": 2.5,
                "minimum_baseline_runs": 4,
            },
        ),
        (
            "create_cost_spike_incidents_from_path",
            "detect_cost_spikes",
            {
                "threshold_amount": 0.8,
                "baseline_multiplier": 3.0,
                "minimum_baseline_observations": 4,
            },
        ),
    ],
)
def test_anomaly_incident_writers_apply_detector_options(
    monkeypatch,
    tmp_path,
    creator_name,
    detector_name,
    options,
):
    source_frame = object()
    detected_frame = SimpleNamespace(write=None)
    calls = []

    class Writer:
        def format(self, value):
            assert value == "delta"
            return self

        def mode(self, value):
            assert value == "overwrite"
            return self

        def option(self, name, value):
            assert (name, value) == ("overwriteSchema", "true")
            return self

        def save(self, path):
            assert path == str(tmp_path / "output")

    detected_frame.write = Writer()

    class Reader:
        def format(self, value):
            assert value == "delta"
            return self

        def load(self, path):
            assert path == str(tmp_path / "source")
            return source_frame

    class Spark:
        read = Reader()

    def fake_detector(frame, **detector_options):
        calls.append((frame, detector_options))
        return detected_frame

    monkeypatch.setattr(incident_manager, detector_name, fake_detector)
    creator = getattr(incident_manager, creator_name)
    creator(
        spark=Spark(),
        source_path=str(tmp_path / "source"),
        target_path=str(tmp_path / "output"),
        **options,
    )

    assert calls == [(source_frame, options)]
