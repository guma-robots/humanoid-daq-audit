"""Deterministic telemetry QA engine for humanoid and quadruped robot episodes."""

from __future__ import annotations

import math
import statistics
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .loaders import EpisodeData, discover_episode_files, load_episode
from .profiles import RobotProfile, get_profile, resolve_joint_specs


@dataclass(frozen=True)
class AuditThresholds:
    """Configurable QA thresholds for episode telemetry inspection."""

    max_dt_factor: float = 1.8
    fps_drift_warn_pct: float = 10.0
    vel_limit_scale: float = 1.0
    sync_tolerance_ms: float = 25.0
    frozen_window_frames: int = 15
    force_limit_scale: float = 1.0
    max_findings_per_category: int = 20


@dataclass
class AuditFinding:
    """Single QA anomaly detected in an episode."""

    category: str
    severity: str  # "FAIL" | "WARN"
    frame: int
    timestamp: Optional[float]
    channel: str
    observed: float
    threshold: float
    message: str


@dataclass
class EpisodeAuditResult:
    """Structured QA summary and telemetry series for one episode."""

    episode_id: str
    source_path: str
    profile: str
    status: str  # "PASS" | "WARN" | "FAIL"
    score: int
    frame_count: int
    dof: int
    duration_s: float
    target_fps: float
    measured_fps: float
    counts: Dict[str, int]
    findings: List[AuditFinding] = field(default_factory=list)
    telemetry_summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "episode_id": self.episode_id,
            "source_path": self.source_path,
            "profile": self.profile,
            "status": self.status,
            "score": self.score,
            "frame_count": self.frame_count,
            "dof": self.dof,
            "duration_s": round(self.duration_s, 4),
            "target_fps": round(self.target_fps, 2),
            "measured_fps": round(self.measured_fps, 2),
            "counts": self.counts,
            "telemetry_summary": self.telemetry_summary,
            "findings": [asdict(f) for f in self.findings],
        }


def _add_finding(
    findings: List[AuditFinding],
    cat_counts: Dict[str, int],
    max_per_cat: int,
    finding: AuditFinding,
) -> None:
    cat_counts[finding.category] = cat_counts.get(finding.category, 0) + 1
    if cat_counts[finding.category] <= max_per_cat:
        findings.append(finding)


def audit_episode(
    ep: EpisodeData,
    profile_name: str = "unitree_g1_29dof",
    thresholds: Optional[AuditThresholds] = None,
) -> EpisodeAuditResult:
    """Run full frame-drop, kinematic, sync-drift, and force-anomaly QA on one episode."""
    cfg = thresholds or AuditThresholds()
    profile: RobotProfile = get_profile(profile_name)

    findings: List[AuditFinding] = []
    cat_counts: Dict[str, int] = {
        "frame_drop": 0,
        "non_monotonic_ts": 0,
        "joint_limit": 0,
        "joint_spike": 0,
        "sensor_freeze": 0,
        "sync_drift": 0,
        "force_anomaly": 0,
        "invalid_value": 0,
    }

    ts = ep.timestamps
    qpos = ep.qpos
    n_frames = min(len(ts), len(qpos)) if (ts and qpos) else len(ts)
    target_fps = ep.target_fps or profile.default_fps

    if len(ts) != len(qpos):
        _add_finding(
            findings,
            cat_counts,
            cfg.max_findings_per_category,
            AuditFinding(
                category="frame_drop",
                severity="FAIL",
                frame=0,
                timestamp=ts[0] if ts else None,
                channel="timestamps_vs_qpos",
                observed=float(len(qpos)),
                threshold=float(len(ts)),
                message=f"Length mismatch between timestamps ({len(ts)}) and qpos ({len(qpos)})",
            ),
        )

    if n_frames < 2:
        _add_finding(
            findings,
            cat_counts,
            cfg.max_findings_per_category,
            AuditFinding(
                category="frame_drop",
                severity="FAIL",
                frame=0,
                timestamp=ts[0] if ts else None,
                channel="episode",
                observed=float(n_frames),
                threshold=2.0,
                message=f"Episode has fewer than 2 frames ({n_frames})",
            ),
        )
        return EpisodeAuditResult(
            episode_id=ep.episode_id,
            source_path=ep.source_path,
            profile=profile.name,
            status="FAIL",
            score=0,
            frame_count=n_frames,
            dof=len(qpos[0]) if qpos and qpos[0] else 0,
            duration_s=0.0,
            target_fps=target_fps,
            measured_fps=0.0,
            counts=cat_counts,
            findings=findings,
            telemetry_summary={},
        )

    for idx, t in enumerate(ts):
        if not math.isfinite(t):
            _add_finding(
                findings,
                cat_counts,
                cfg.max_findings_per_category,
                AuditFinding(
                    category="invalid_value",
                    severity="FAIL",
                    frame=idx,
                    timestamp=None,
                    channel="timestamp",
                    observed=0.0,
                    threshold=0.0,
                    message=f"Non-finite timestamp at frame {idx}",
                ),
            )

    dts: List[float] = []
    for i in range(1, len(ts)):
        if math.isfinite(ts[i]) and math.isfinite(ts[i - 1]):
            dt = ts[i] - ts[i - 1]
            dts.append(dt)
            if dt <= 0.0:
                _add_finding(
                    findings,
                    cat_counts,
                    cfg.max_findings_per_category,
                    AuditFinding(
                        category="non_monotonic_ts",
                        severity="FAIL",
                        frame=i,
                        timestamp=ts[i],
                        channel="timestamp",
                        observed=round(dt, 6),
                        threshold=0.0,
                        message=f"Non-monotonic or duplicate timestamp dt={dt:.6f}s at frame {i}",
                    ),
                )

    positive_dts = [d for d in dts if d > 0.0]
    median_dt = statistics.median(positive_dts) if positive_dts else (1.0 / target_fps)
    expected_dt = 1.0 / target_fps if target_fps > 0 else median_dt
    dt_limit = max(expected_dt, median_dt) * cfg.max_dt_factor
    measured_fps = (1.0 / median_dt) if median_dt > 0 else 0.0
    duration_s = (ts[-1] - ts[0]) if (math.isfinite(ts[0]) and math.isfinite(ts[-1])) else 0.0

    for i, dt in enumerate(dts, start=1):
        if dt > dt_limit:
            _add_finding(
                findings,
                cat_counts,
                cfg.max_findings_per_category,
                AuditFinding(
                    category="frame_drop",
                    severity="FAIL",
                    frame=i,
                    timestamp=ts[i],
                    channel="dt",
                    observed=round(dt * 1000.0, 2),
                    threshold=round(dt_limit * 1000.0, 2),
                    message=f"Frame drop / timing gap dt={dt*1000:.1f} ms > {dt_limit*1000:.1f} ms at frame {i}",
                ),
            )

    if target_fps > 0 and abs(measured_fps - target_fps) / target_fps * 100.0 > cfg.fps_drift_warn_pct:
        _add_finding(
            findings,
            cat_counts,
            cfg.max_findings_per_category,
            AuditFinding(
                category="frame_drop",
                severity="WARN",
                frame=0,
                timestamp=ts[0],
                channel="effective_fps",
                observed=round(measured_fps, 2),
                threshold=round(target_fps, 2),
                message=f"Measured median FPS {measured_fps:.2f} Hz deviates from target {target_fps:.2f} Hz",
            ),
        )

    dof = max((len(row) for row in qpos[:n_frames]), default=0)
    joint_names, pos_limits, vel_limits = resolve_joint_specs(profile, dof)
    if len(ep.joint_names) == dof:
        joint_names = list(ep.joint_names)

    max_joint_vel = [0.0] * dof
    frozen_run = 0
    for i in range(n_frames):
        row = qpos[i]
        if len(row) != dof:
            _add_finding(
                findings,
                cat_counts,
                cfg.max_findings_per_category,
                AuditFinding(
                    category="invalid_value",
                    severity="FAIL",
                    frame=i,
                    timestamp=ts[i],
                    channel="qpos_dim",
                    observed=float(len(row)),
                    threshold=float(dof),
                    message=f"Inconsistent DoF {len(row)} != {dof} at frame {i}",
                ),
            )
            continue

        for j, q in enumerate(row):
            if not math.isfinite(q):
                _add_finding(
                    findings,
                    cat_counts,
                    cfg.max_findings_per_category,
                    AuditFinding(
                        category="invalid_value",
                        severity="FAIL",
                        frame=i,
                        timestamp=ts[i],
                        channel=joint_names[j],
                        observed=0.0,
                        threshold=0.0,
                        message=f"Non-finite joint value for {joint_names[j]} at frame {i}",
                    ),
                )
                continue
            q_min, q_max = pos_limits[j]
            if q < q_min or q > q_max:
                _add_finding(
                    findings,
                    cat_counts,
                    cfg.max_findings_per_category,
                    AuditFinding(
                        category="joint_limit",
                        severity="FAIL",
                        frame=i,
                        timestamp=ts[i],
                        channel=joint_names[j],
                        observed=round(q, 4),
                        threshold=q_max if q > q_max else q_min,
                        message=f"{joint_names[j]}={q:.3f} rad outside [{q_min:.2f}, {q_max:.2f}] at frame {i}",
                    ),
                )

        if i > 0 and len(qpos[i - 1]) == dof:
            dt = ts[i] - ts[i - 1]
            if dt > 0.0 and math.isfinite(dt):
                all_equal = True
                for j in range(dof):
                    q_cur = row[j]
                    q_prev = qpos[i - 1][j]
                    if not (math.isfinite(q_cur) and math.isfinite(q_prev)):
                        all_equal = False
                        continue
                    dq = abs(q_cur - q_prev)
                    if dq > 1e-7:
                        all_equal = False
                    vel = dq / dt
                    if vel > max_joint_vel[j]:
                        max_joint_vel[j] = vel
                    v_lim = vel_limits[j] * cfg.vel_limit_scale
                    if vel > v_lim:
                        _add_finding(
                            findings,
                            cat_counts,
                            cfg.max_findings_per_category,
                            AuditFinding(
                                category="joint_spike",
                                severity="FAIL",
                                frame=i,
                                timestamp=ts[i],
                                channel=joint_names[j],
                                observed=round(vel, 3),
                                threshold=round(v_lim, 3),
                                message=f"{joint_names[j]} velocity spike {vel:.2f} rad/s > {v_lim:.2f} rad/s at frame {i}",
                            ),
                        )
                if all_equal:
                    frozen_run += 1
                    if frozen_run == cfg.frozen_window_frames:
                        _add_finding(
                            findings,
                            cat_counts,
                            cfg.max_findings_per_category,
                            AuditFinding(
                                category="sensor_freeze",
                                severity="FAIL",
                                frame=i,
                                timestamp=ts[i],
                                channel="all_joints",
                                observed=float(frozen_run),
                                threshold=float(cfg.frozen_window_frames),
                                message=f"All {dof} joint channels frozen identically for >= {cfg.frozen_window_frames} frames ending at {i}",
                            ),
                        )
                else:
                    frozen_run = 0

    # Multi-stream timestamp synchronization audit
    stream_max_skew_ms: Dict[str, float] = {}
    for s_name, s_ts in ep.streams.items():
        if len(s_ts) != len(ts):
            _add_finding(
                findings,
                cat_counts,
                cfg.max_findings_per_category,
                AuditFinding(
                    category="sync_drift",
                    severity="FAIL",
                    frame=0,
                    timestamp=ts[0],
                    channel=s_name,
                    observed=float(len(s_ts)),
                    threshold=float(len(ts)),
                    message=f"Stream {s_name} has {len(s_ts)} timestamps vs {len(ts)} reference frames",
                ),
            )
        max_skew = 0.0
        for i in range(min(len(s_ts), len(ts))):
            st = s_ts[i]
            rt = ts[i]
            if not (math.isfinite(st) and math.isfinite(rt)):
                _add_finding(
                    findings,
                    cat_counts,
                    cfg.max_findings_per_category,
                    AuditFinding(
                        category="invalid_value",
                        severity="FAIL",
                        frame=i,
                        timestamp=rt if math.isfinite(rt) else None,
                        channel=s_name,
                        observed=0.0,
                        threshold=0.0,
                        message=f"Non-finite timestamp in stream {s_name} at frame {i}",
                    ),
                )
                continue
            skew_ms = abs(st - rt) * 1000.0
            if skew_ms > max_skew:
                max_skew = skew_ms
            if skew_ms > cfg.sync_tolerance_ms:
                _add_finding(
                    findings,
                    cat_counts,
                    cfg.max_findings_per_category,
                    AuditFinding(
                        category="sync_drift",
                        severity="FAIL",
                        frame=i,
                        timestamp=rt,
                        channel=s_name,
                        observed=round(skew_ms, 2),
                        threshold=round(cfg.sync_tolerance_ms, 2),
                        message=f"Stream {s_name} timestamp drift {skew_ms:.1f} ms > {cfg.sync_tolerance_ms:.1f} ms at frame {i}",
                    ),
                )
        stream_max_skew_ms[s_name] = round(max_skew, 2)

    # Tactile / contact force anomaly audit
    max_force_seen = 0.0
    f_lim = profile.max_force_n * cfg.force_limit_scale
    df_lim = profile.max_force_rate_nps * cfg.force_limit_scale
    for i in range(min(len(ep.forces), n_frames)):
        frow = ep.forces[i]
        for ch, val in enumerate(frow):
            if not math.isfinite(val):
                _add_finding(
                    findings,
                    cat_counts,
                    cfg.max_findings_per_category,
                    AuditFinding(
                        category="invalid_value",
                        severity="FAIL",
                        frame=i,
                        timestamp=ts[i],
                        channel=f"force_{ch}",
                        observed=0.0,
                        threshold=0.0,
                        message=f"Non-finite force value on channel force_{ch} at frame {i}",
                    ),
                )
                continue
            abs_v = abs(val)
            if abs_v > max_force_seen:
                max_force_seen = abs_v
            if abs_v > f_lim:
                _add_finding(
                    findings,
                    cat_counts,
                    cfg.max_findings_per_category,
                    AuditFinding(
                        category="force_anomaly",
                        severity="FAIL",
                        frame=i,
                        timestamp=ts[i],
                        channel=f"force_{ch}",
                        observed=round(abs_v, 2),
                        threshold=round(f_lim, 2),
                        message=f"Force overload |force_{ch}|={abs_v:.1f} N > {f_lim:.1f} N at frame {i}",
                    ),
                )
            if i > 0 and ch < len(ep.forces[i - 1]):
                prev_v = ep.forces[i - 1][ch]
                dt = ts[i] - ts[i - 1]
                if math.isfinite(prev_v) and dt > 0.0:
                    df_dt = abs(val - prev_v) / dt
                    if df_dt > df_lim:
                        _add_finding(
                            findings,
                            cat_counts,
                            cfg.max_findings_per_category,
                            AuditFinding(
                                category="force_anomaly",
                                severity="FAIL",
                                frame=i,
                                timestamp=ts[i],
                                channel=f"force_{ch}",
                                observed=round(df_dt, 1),
                                threshold=round(df_lim, 1),
                                message=f"Force impulse spike dF/dt={df_dt:.1f} N/s > {df_lim:.1f} N/s on force_{ch} at frame {i}",
                            ),
                        )

    fail_count = sum(1 for f in findings if f.severity == "FAIL")
    warn_count = sum(1 for f in findings if f.severity == "WARN")
    total_fail_events = sum(
        v for k, v in cat_counts.items()
    ) - warn_count

    if fail_count > 0 or total_fail_events > 0:
        status = "FAIL"
    elif warn_count > 0:
        status = "WARN"
    else:
        status = "PASS"

    penalty = min(100, cat_counts["frame_drop"] * 12 + cat_counts["non_monotonic_ts"] * 25
                  + cat_counts["joint_limit"] * 15 + cat_counts["joint_spike"] * 12
                  + cat_counts["sensor_freeze"] * 25 + cat_counts["sync_drift"] * 10
                  + cat_counts["force_anomaly"] * 12 + cat_counts["invalid_value"] * 30)
    score = max(0, 100 - penalty)
    if status == "WARN":
        score = min(score, 92)

    dt_ms_series = [round(d * 1000.0, 2) for d in dts[:400]]
    top_joints = sorted(
        (
            {"joint": joint_names[j], "max_vel_rad_s": round(max_joint_vel[j], 3), "limit": vel_limits[j]}
            for j in range(dof)
        ),
        key=lambda x: -x["max_vel_rad_s"],
    )[:10]

    return EpisodeAuditResult(
        episode_id=ep.episode_id,
        source_path=ep.source_path,
        profile=profile.name,
        status=status,
        score=score,
        frame_count=n_frames,
        dof=dof,
        duration_s=duration_s,
        target_fps=target_fps,
        measured_fps=measured_fps,
        counts=cat_counts,
        findings=findings,
        telemetry_summary={
            "dt_ms_min": round(min(positive_dts) * 1000.0, 2) if positive_dts else 0.0,
            "dt_ms_median": round(median_dt * 1000.0, 2),
            "dt_ms_max": round(max(positive_dts) * 1000.0, 2) if positive_dts else 0.0,
            "dt_ms_series_sample": dt_ms_series,
            "stream_max_skew_ms": stream_max_skew_ms,
            "max_force_n": round(max_force_seen, 2),
            "top_joint_velocities": top_joints,
        },
    )


def audit_dataset(
    target: Path,
    profile_name: str = "unitree_g1_29dof",
    thresholds: Optional[AuditThresholds] = None,
) -> Dict[str, Any]:
    """Audit a single episode file or an entire dataset directory."""
    files = discover_episode_files(target)
    if not files:
        raise FileNotFoundError(f"No supported episode files found under {target}")

    results: List[EpisodeAuditResult] = []
    for fpath in files:
        ep = load_episode(fpath)
        results.append(audit_episode(ep, profile_name=profile_name, thresholds=thresholds))

    passed = sum(1 for r in results if r.status == "PASS")
    warned = sum(1 for r in results if r.status == "WARN")
    failed = sum(1 for r in results if r.status == "FAIL")
    avg_score = round(sum(r.score for r in results) / len(results), 2)

    return {
        "schema": "humanoid_daq_audit/v1",
        "target": str(target),
        "profile": profile_name,
        "summary": {
            "total_episodes": len(results),
            "passed": passed,
            "warned": warned,
            "failed": failed,
            "pass_rate_pct": round(100.0 * passed / len(results), 1),
            "average_score": avg_score,
        },
        "episodes": [r.to_dict() for r in results],
    }
