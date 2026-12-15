"""Comprehensive pytest suite for humanoid-daq-audit."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import pytest

from humanoid_daq_audit import AuditThresholds, audit_dataset, audit_episode
from humanoid_daq_audit.cli import main as cli_main
from humanoid_daq_audit.loaders import EpisodeData, generate_demo_episodes, load_episode
from humanoid_daq_audit.report import render_html_report


def _make_clean_episode(n: int = 50, fps: float = 50.0, dof: int = 29) -> EpisodeData:
    dt = 1.0 / fps
    ts = [round(i * dt, 6) for i in range(n)]
    qpos = []
    forces = []
    for i in range(n):
        t = ts[i]
        row = [0.0] * dof
        row[15] = 0.35 * math.sin(2.0 * math.pi * 0.5 * t)
        row[18] = 0.25 + 0.20 * math.sin(2.0 * math.pi * 0.5 * t)
        qpos.append(row)
        forces.append([12.0 + 2.0 * math.sin(t), 10.0])
    return EpisodeData(
        episode_id="clean_ep",
        source_path="mem://clean",
        timestamps=ts,
        qpos=qpos,
        target_fps=fps,
        streams={"cam_head": [round(t + 0.004, 6) for t in ts]},
        forces=forces,
    )


def test_healthy_episode_passes():
    ep = _make_clean_episode()
    res = audit_episode(ep, profile_name="unitree_g1_29dof")
    assert res.status == "PASS"
    assert res.score == 100
    assert res.findings == []
    assert res.measured_fps == pytest.approx(50.0, abs=0.1)


def test_detects_frame_drop():
    ep = _make_clean_episode()
    ep.timestamps[25:] = [round(t + 0.08, 6) for t in ep.timestamps[25:]]
    res = audit_episode(ep)
    assert res.status == "FAIL"
    assert res.counts["frame_drop"] >= 1
    assert any(f.category == "frame_drop" and f.frame == 25 for f in res.findings)


def test_detects_non_monotonic_timestamp():
    ep = _make_clean_episode()
    ep.timestamps[10] = ep.timestamps[9]
    res = audit_episode(ep)
    assert res.status == "FAIL"
    assert res.counts["non_monotonic_ts"] >= 1


def test_detects_joint_limit_and_velocity_spike():
    ep = _make_clean_episode()
    ep.qpos[20][18] = 2.6  # exceeds left_elbow max (2.09 rad) + high dq/dt
    res = audit_episode(ep)
    assert res.status == "FAIL"
    assert res.counts["joint_limit"] >= 1
    assert res.counts["joint_spike"] >= 1


def test_detects_all_channel_sensor_freeze():
    ep = _make_clean_episode(n=40)
    for i in range(10, 30):
        ep.qpos[i] = list(ep.qpos[10])
    res = audit_episode(ep, thresholds=AuditThresholds(frozen_window_frames=12))
    assert res.status == "FAIL"
    assert res.counts["sensor_freeze"] == 1


def test_detects_camera_sync_drift():
    ep = _make_clean_episode()
    ep.streams["cam_wrist_right"] = [round(t + 0.06, 6) for t in ep.timestamps]
    res = audit_episode(ep, thresholds=AuditThresholds(sync_tolerance_ms=25.0))
    assert res.status == "FAIL"
    assert res.counts["sync_drift"] == len(ep.timestamps)


def test_detects_tactile_force_spike():
    ep = _make_clean_episode()
    ep.forces[15] = [410.0, 11.0]
    res = audit_episode(ep)
    assert res.status == "FAIL"
    assert res.counts["force_anomaly"] >= 1


def test_detects_nan_values():
    ep = _make_clean_episode()
    ep.qpos[5][0] = float("nan")
    res = audit_episode(ep)
    assert res.status == "FAIL"
    assert res.counts["invalid_value"] >= 1


def test_loads_jsonl_and_csv_episodes(tmp_path: Path):
    jsonl_path = tmp_path / "ep1.jsonl"
    pose0 = [0.0, 0.7, -1.4] * 4
    pose1 = [0.02, 0.72, -1.42] * 4
    pose2 = [0.04, 0.74, -1.44] * 4
    rows = [
        {"timestamp": 0.0, "qpos": pose0, "forces": [5.0], "ts_cam": 0.002},
        {"timestamp": 0.02, "qpos": pose1, "forces": [5.2], "ts_cam": 0.022},
        {"timestamp": 0.04, "qpos": pose2, "forces": [5.4], "ts_cam": 0.042},
    ]
    jsonl_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    ep = load_episode(jsonl_path)
    res = audit_episode(ep, profile_name="unitree_go2_12dof")
    assert res.status == "PASS"

    csv_path = tmp_path / "ep2.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "q_0", "q_1", "force_0", "ts_head"])
        w.writerow([0.0, 0.0, 0.0, 10.0, 0.001])
        w.writerow([0.02, 0.02, 0.01, 10.5, 0.021])
    ep_csv = load_episode(csv_path)
    res_csv = audit_episode(ep_csv, profile_name="generic")
    assert res_csv.frame_count == 2
    assert res_csv.dof == 2


def test_demo_generation_batch_audit_and_cli(tmp_path: Path):
    demo_dir = tmp_path / "demo"
    paths = generate_demo_episodes(demo_dir, fps=50.0, duration_s=2.5)
    assert len(paths) == 2

    report = audit_dataset(demo_dir, profile_name="unitree_g1_29dof")
    assert report["summary"]["total_episodes"] == 2
    assert report["summary"]["passed"] == 1
    assert report["summary"]["failed"] == 1

    html_doc = render_html_report(report)
    assert "<svg" in html_doc
    assert "g1_bimanual_pick_healthy_001" in html_doc
    assert "g1_bimanual_pick_corrupted_002" in html_doc

    json_out = tmp_path / "out" / "qa.json"
    html_out = tmp_path / "out" / "qa.html"
    rc = cli_main(["audit", str(demo_dir), "--strict", "--json", str(json_out), "--html", str(html_out)])
    assert rc == 2
    assert json_out.is_file()
    assert html_out.is_file()
