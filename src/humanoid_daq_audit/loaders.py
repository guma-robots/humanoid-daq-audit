"""Loaders for JSON, JSONL, CSV, LeRobot directory, Parquet, and HDF5 robot episodes."""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


@dataclass
class EpisodeData:
    """Normalized in-memory representation of a recorded robot demonstration episode."""

    episode_id: str
    source_path: str
    timestamps: List[float]
    qpos: List[List[float]]
    joint_names: List[str] = field(default_factory=list)
    target_fps: Optional[float] = None
    streams: Dict[str, List[float]] = field(default_factory=dict)
    forces: List[List[float]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


def _to_float_list(seq: Sequence[Any]) -> List[float]:
    return [float(x) for x in seq]


def _load_json_episode(path: Path) -> EpisodeData:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return _from_frame_rows(path.stem, str(path), raw)
    if not isinstance(raw, dict):
        raise ValueError(f"Expected JSON object or frame list in {path}")
    timestamps = _to_float_list(raw.get("timestamps") or raw.get("timestamp") or [])
    qpos_raw = raw.get("qpos") or raw.get("observation.state") or raw.get("joint_positions") or []
    qpos = [_to_float_list(row) for row in qpos_raw]
    streams_raw = raw.get("streams") or raw.get("camera_timestamps") or {}
    streams = {str(k): _to_float_list(v) for k, v in streams_raw.items() if isinstance(v, list)}
    forces_raw = raw.get("forces") or raw.get("tactile") or raw.get("wrench") or []
    forces = [_to_float_list(row if isinstance(row, list) else [row]) for row in forces_raw]
    joint_names = [str(x) for x in (raw.get("joint_names") or [])]
    target_fps = float(raw["fps"]) if raw.get("fps") is not None else None
    ep_id = str(raw.get("episode_id") or path.stem)
    meta = dict(raw.get("metadata") or {})
    return EpisodeData(
        episode_id=ep_id,
        source_path=str(path),
        timestamps=timestamps,
        qpos=qpos,
        joint_names=joint_names,
        target_fps=target_fps,
        streams=streams,
        forces=forces,
        metadata=meta,
    )


def _from_frame_rows(episode_id: str, source_path: str, rows: List[Dict[str, Any]]) -> EpisodeData:
    timestamps: List[float] = []
    qpos: List[List[float]] = []
    forces: List[List[float]] = []
    streams: Dict[str, List[float]] = {}
    joint_names: List[str] = []
    q_cols: List[str] = []
    f_cols: List[str] = []
    cam_cols: List[str] = []

    if rows and isinstance(rows[0], dict):
        keys = list(rows[0].keys())
        q_cols = [k for k in keys if k.startswith("q_") or k.startswith("qpos_")]
        f_cols = [k for k in keys if k.startswith("force_") or k.startswith("f_")]
        cam_cols = [k for k in keys if k.startswith("ts_") or k.startswith("cam_")]
        if q_cols:
            joint_names = [k.split("_", 1)[1] for k in q_cols]

    for row in rows:
        ts_val = row.get("timestamp", row.get("t", row.get("time")))
        if ts_val is None:
            raise ValueError(f"Frame missing timestamp in {source_path}")
        timestamps.append(float(ts_val))

        if "qpos" in row and isinstance(row["qpos"], list):
            qpos.append(_to_float_list(row["qpos"]))
        elif "observation.state" in row and isinstance(row["observation.state"], list):
            qpos.append(_to_float_list(row["observation.state"]))
        elif q_cols:
            qpos.append([float(row[c]) for c in q_cols])
        else:
            qpos.append([])

        if "forces" in row and isinstance(row["forces"], list):
            forces.append(_to_float_list(row["forces"]))
        elif f_cols:
            forces.append([float(row[c]) for c in f_cols])

        for cc in cam_cols:
            if row.get(cc) is not None and str(row.get(cc)).strip() != "":
                streams.setdefault(cc, []).append(float(row[cc]))

    return EpisodeData(
        episode_id=episode_id,
        source_path=source_path,
        timestamps=timestamps,
        qpos=qpos,
        joint_names=joint_names,
        streams=streams,
        forces=forces,
    )


def _load_jsonl_episode(path: Path) -> EpisodeData:
    rows: List[Dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s:
            rows.append(json.loads(s))
    return _from_frame_rows(path.stem, str(path), rows)


def _load_csv_episode(path: Path) -> EpisodeData:
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader]
    return _from_frame_rows(path.stem, str(path), rows)


def _load_parquet_episode(path: Path) -> EpisodeData:
    try:
        import pyarrow.parquet as pq  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Reading .parquet files requires optional dependency `pyarrow`. "
            "Install with: pip install 'humanoid-daq-audit[parquet]'"
        ) from exc

    table = pq.read_table(path)
    data = table.to_pydict()
    ts = _to_float_list(data.get("timestamp") or data.get("timestamps") or [])
    raw_state = data.get("observation.state") or data.get("qpos") or []
    qpos = [_to_float_list(row) for row in raw_state]
    raw_force = data.get("observation.effort") or data.get("forces") or []
    forces = [_to_float_list(row if isinstance(row, list) else [row]) for row in raw_force]
    streams: Dict[str, List[float]] = {}
    for k, vals in data.items():
        if (k.startswith("timestamp_") or k.startswith("ts_cam")) and isinstance(vals, list):
            streams[k] = _to_float_list(vals)
    return EpisodeData(
        episode_id=path.stem,
        source_path=str(path),
        timestamps=ts,
        qpos=qpos,
        streams=streams,
        forces=forces,
    )


def _load_hdf5_episode(path: Path) -> EpisodeData:
    try:
        import h5py  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Reading .hdf5/.h5 files requires optional dependency `h5py`. "
            "Install with: pip install 'humanoid-daq-audit[hdf5]'"
        ) from exc

    with h5py.File(path, "r") as f:
        ts_ds = f.get("timestamps") or f.get("timestamp") or f.get("observations/timestamps")
        q_ds = f.get("observations/qpos") or f.get("qpos") or f.get("action")
        if ts_ds is None or q_ds is None:
            raise ValueError(f"HDF5 file {path} missing timestamps or qpos/observations/qpos dataset")
        ts = [float(x) for x in ts_ds[...]]
        qpos = [[float(v) for v in row] for row in q_ds[...]]
        streams: Dict[str, List[float]] = {}
        cam_grp = f.get("camera_timestamps") or f.get("streams")
        if cam_grp is not None:
            for k in cam_grp.keys():
                streams[str(k)] = [float(x) for x in cam_grp[k][...]]
        f_ds = f.get("observations/forces") or f.get("forces") or f.get("tactile")
        forces = [[float(v) for v in row] for row in f_ds[...]] if f_ds is not None else []
        fps_attr = f.attrs.get("fps")
        return EpisodeData(
            episode_id=path.stem,
            source_path=str(path),
            timestamps=ts,
            qpos=qpos,
            target_fps=float(fps_attr) if fps_attr is not None else None,
            streams=streams,
            forces=forces,
        )


def load_episode(path: Path) -> EpisodeData:
    """Load a single episode from JSON, JSONL, CSV, Parquet, or HDF5."""
    suffix = path.suffix.lower()
    if suffix == ".json":
        return _load_json_episode(path)
    if suffix == ".jsonl":
        return _load_jsonl_episode(path)
    if suffix == ".csv":
        return _load_csv_episode(path)
    if suffix == ".parquet":
        return _load_parquet_episode(path)
    if suffix in (".hdf5", ".h5"):
        return _load_hdf5_episode(path)
    raise ValueError(f"Unsupported episode file extension {suffix!r} for {path}")


def discover_episode_files(target: Path) -> List[Path]:
    """Discover episode files under a file or directory (including LeRobot layouts)."""
    if target.is_file():
        return [target]
    if not target.is_dir():
        raise FileNotFoundError(f"Target path does not exist: {target}")

    exts = {".json", ".jsonl", ".csv", ".parquet", ".hdf5", ".h5"}
    ignore_names = {"info.json", "episodes.jsonl", "tasks.jsonl", "stats.json", "episodes_stats.jsonl"}
    files: List[Path] = []
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() not in exts:
            continue
        if p.name.lower() in ignore_names:
            continue
        files.append(p)
    return files


def generate_demo_episodes(out_dir: Path, fps: float = 50.0, duration_s: float = 3.0) -> List[Path]:
    """Generate one healthy and one corrupted Unitree G1 29-DoF demo episode JSON."""
    out_dir.mkdir(parents=True, exist_ok=True)
    n_frames = max(20, int(round(fps * duration_s)))
    dt = 1.0 / fps
    dof = 29

    def _make_clean() -> Dict[str, Any]:
        ts = [round(i * dt, 6) for i in range(n_frames)]
        qpos: List[List[float]] = []
        forces: List[List[float]] = []
        for i in range(n_frames):
            t = ts[i]
            row = [0.0] * dof
            row[15] = round(0.45 * math.sin(2.0 * math.pi * 0.5 * t), 5)  # left_shoulder_pitch
            row[18] = round(0.35 + 0.30 * math.sin(2.0 * math.pi * 0.5 * t), 5)  # left_elbow
            row[22] = round(0.40 * math.cos(2.0 * math.pi * 0.5 * t), 5)  # right_shoulder_pitch
            row[25] = round(0.35 + 0.25 * math.cos(2.0 * math.pi * 0.5 * t), 5)  # right_elbow
            row[3] = round(0.18 + 0.04 * math.sin(t), 5)  # left_knee
            row[9] = round(0.18 + 0.04 * math.sin(t), 5)  # right_knee
            qpos.append(row)
            forces.append([
                round(14.0 + 3.0 * math.sin(2.0 * math.pi * t), 3),
                round(12.5 + 2.5 * math.cos(2.0 * math.pi * t), 3),
            ])
        return {
            "episode_id": "g1_bimanual_pick_healthy_001",
            "fps": fps,
            "timestamps": ts,
            "qpos": qpos,
            "streams": {
                "cam_head": [round(t + 0.004, 6) for t in ts],
                "cam_wrist_left": [round(t - 0.003, 6) for t in ts],
                "cam_wrist_right": [round(t + 0.005, 6) for t in ts],
            },
            "forces": forces,
            "metadata": {"robot": "unitree_g1_29dof", "task": "bimanual_box_pick"},
        }

    healthy = _make_clean()
    corrupted = _make_clean()
    corrupted["episode_id"] = "g1_bimanual_pick_corrupted_002"

    # Inject 1) frame drop gap (~90 ms gap), 2) joint velocity spike + limit breach,
    # 3) wrist camera sync drift (+85 ms), 4) tactile force spike (420 N)
    corrupted["timestamps"][45:] = [round(t + 0.09, 6) for t in corrupted["timestamps"][45:]]
    corrupted["qpos"][60][18] = 2.65  # exceeds left_elbow max (2.09) + causes velocity spike
    corrupted["streams"]["cam_wrist_right"][70:] = [
        round(t + 0.085, 6) for t in corrupted["streams"]["cam_wrist_right"][70:]
    ]
    corrupted["forces"][90] = [420.0, 12.0]  # exceeds 250 N & sharp dF/dt spike

    p_ok = out_dir / "healthy_g1_episode.json"
    p_bad = out_dir / "corrupted_g1_episode.json"
    p_ok.write_text(json.dumps(healthy, indent=2) + "\n", encoding="utf-8")
    p_bad.write_text(json.dumps(corrupted, indent=2) + "\n", encoding="utf-8")
    return [p_ok, p_bad]
