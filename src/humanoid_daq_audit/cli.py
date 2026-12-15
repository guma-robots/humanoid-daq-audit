"""Command-line interface for humanoid-daq-audit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from .auditor import AuditThresholds, audit_dataset
from .loaders import generate_demo_episodes
from .profiles import ROBOT_PROFILES
from .report import write_html_report, write_json_report


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="humanoid-daq-audit",
        description="Audit Unitree G1 / LeRobot / Isaac Lab robot episodes for frame drops, joint spikes, camera drift, and force anomalies.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Audit an episode file or dataset directory.")
    p_audit.add_argument("target", type=Path, help="Episode file (.json/.jsonl/.csv/.parquet/.hdf5) or dataset directory.")
    p_audit.add_argument("--profile", default="unitree_g1_29dof", choices=sorted(ROBOT_PROFILES), help="Robot kinematic profile.")
    p_audit.add_argument("--max-dt-factor", type=float, default=1.8, help="Max allowed dt / expected_dt before flagging frame drop.")
    p_audit.add_argument("--sync-tolerance-ms", type=float, default=25.0, help="Max allowed camera-to-joint timestamp skew (ms).")
    p_audit.add_argument("--vel-scale", type=float, default=1.0, help="Multiplier applied to profile joint velocity limits.")
    p_audit.add_argument("--force-scale", type=float, default=1.0, help="Multiplier applied to profile tactile force limits.")
    p_audit.add_argument("--json", dest="json_out", type=Path, default=None, help="Write JSON report to this path.")
    p_audit.add_argument("--html", dest="html_out", type=Path, default=None, help="Write self-contained HTML5 QA report to this path.")
    p_audit.add_argument("--strict", action="store_true", help="Exit with code 2 if any episode fails QA.")

    p_demo = sub.add_parser("generate-demo", help="Generate healthy and corrupted Unitree G1 sample episodes.")
    p_demo.add_argument("--out-dir", type=Path, default=Path("./daq_demo_data"), help="Output directory for sample JSON files.")
    p_demo.add_argument("--fps", type=float, default=50.0, help="Sample episode frequency in Hz.")

    sub.add_parser("profiles", help="List built-in robot kinematic profiles.")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "profiles":
        for name, prof in sorted(ROBOT_PROFILES.items()):
            print(f"{name:22s} | dof={len(prof.joint_names):2d} | fps={prof.default_fps:4.0f} Hz | {prof.description}")
        return 0

    if args.command == "generate-demo":
        paths = generate_demo_episodes(args.out_dir, fps=args.fps)
        for p in paths:
            print(f"Wrote sample episode: {p}")
        return 0

    if args.command == "audit":
        cfg = AuditThresholds(
            max_dt_factor=args.max_dt_factor,
            sync_tolerance_ms=args.sync_tolerance_ms,
            vel_limit_scale=args.vel_scale,
            force_limit_scale=args.force_scale,
        )
        report = audit_dataset(args.target, profile_name=args.profile, thresholds=cfg)
        s = report["summary"]
        print(
            f"DAQ Audit [{report['profile']}] episodes={s['total_episodes']} "
            f"PASS={s['passed']} WARN={s['warned']} FAIL={s['failed']} "
            f"avg_score={s['average_score']}/100"
        )
        for ep in report["episodes"]:
            c = ep["counts"]
            print(
                f"  - {ep['episode_id']}: {ep['status']} ({ep['score']}/100) | "
                f"frames={ep['frame_count']} fps={ep['measured_fps']}/{ep['target_fps']}Hz | "
                f"drops={c['frame_drop']} spikes={c['joint_spike']} limits={c['joint_limit']} "
                f"sync={c['sync_drift']} force={c['force_anomaly']}"
            )
        if args.json_out:
            write_json_report(report, args.json_out)
            print(f"JSON report written: {args.json_out}")
        if args.html_out:
            write_html_report(report, args.html_out)
            print(f"HTML report written: {args.html_out}")

        if args.strict and s["failed"] > 0:
            return 2
        return 0

    return 1
