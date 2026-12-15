"""Self-contained JSON and interactive SVG HTML5 report generators."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Dict, List


def _render_dt_svg(dt_series: List[float], target_fps: float) -> str:
    if not dt_series:
        return "<p>No frame-interval telemetry available.</p>"
    width, height = 640, 150
    pad_l, pad_r, pad_t, pad_b = 42, 14, 16, 24
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    expected_ms = (1000.0 / target_fps) if target_fps > 0 else 20.0
    max_val = max(max(dt_series), expected_ms * 2.0, 1.0)
    n = len(dt_series)

    pts = []
    for i, v in enumerate(dt_series):
        x = pad_l + (i / max(1, n - 1)) * plot_w
        y = pad_t + plot_h - min(1.0, max(0.0, v / max_val)) * plot_h
        pts.append(f"{x:.1f},{y:.1f}")
    poly = " ".join(pts)
    thresh_y = pad_t + plot_h - min(1.0, (expected_ms * 1.8) / max_val) * plot_h

    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
        f'style="background:#0f172a;border-radius:8px;border:1px solid #1e293b">'
        f'<line x1="{pad_l}" y1="{thresh_y:.1f}" x2="{width - pad_r}" y2="{thresh_y:.1f}" '
        f'stroke="#f59e0b" stroke-dasharray="4 3" stroke-width="1.2"/>'
        f'<text x="{pad_l + 4}" y="{max(12.0, thresh_y - 4):.1f}" fill="#fbbf24" font-size="10">'
        f'1.8x gap threshold ({expected_ms * 1.8:.1f} ms)</text>'
        f'<polyline fill="none" stroke="#38bdf8" stroke-width="1.8" points="{poly}"/>'
        f'<text x="6" y="14" fill="#94a3b8" font-size="10">{max_val:.0f} ms</text>'
        f'<text x="6" y="{height - pad_b}" fill="#94a3b8" font-size="10">0 ms</text>'
        f'<text x="{pad_l}" y="{height - 6}" fill="#94a3b8" font-size="10">Frame 1</text>'
        f'<text x="{width - 70}" y="{height - 6}" fill="#94a3b8" font-size="10">Frame {n}</text>'
        f"</svg>"
    )


def _render_vel_svg(top_joints: List[Dict[str, Any]]) -> str:
    if not top_joints:
        return "<p>No joint velocity data available.</p>"
    width, height = 640, 210
    pad_l, pad_r, pad_t = 155, 50, 12
    row_h = 18
    max_ratio = max([j["max_vel_rad_s"] / max(0.1, j["limit"]) for j in top_joints] + [1.1])
    bar_max_w = width - pad_l - pad_r

    bars = []
    for idx, j in enumerate(top_joints[:10]):
        y = pad_t + idx * row_h
        ratio = j["max_vel_rad_s"] / max(0.1, j["limit"])
        bw = (ratio / max_ratio) * bar_max_w
        color = "#ef4444" if ratio > 1.0 else "#10b981"
        name = html.escape(str(j["joint"]))
        bars.append(
            f'<text x="{pad_l - 8}" y="{y + 12}" text-anchor="end" fill="#cbd5e1" font-size="11">{name}</text>'
            f'<rect x="{pad_l}" y="{y + 2}" width="{bw:.1f}" height="12" rx="3" fill="{color}"/>'
            f'<text x="{pad_l + bw + 6:.1f}" y="{y + 12}" fill="#94a3b8" font-size="10">'
            f'{j["max_vel_rad_s"]:.2f}/{j["limit"]:.1f}</text>'
        )
    lim_x = pad_l + (1.0 / max_ratio) * bar_max_w
    bars.append(
        f'<line x1="{lim_x:.1f}" y1="{pad_t}" x2="{lim_x:.1f}" y2="{pad_t + len(top_joints[:10]) * row_h}" '
        f'stroke="#f59e0b" stroke-dasharray="3 3" stroke-width="1.2"/>'
    )
    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
        f'style="background:#0f172a;border-radius:8px;border:1px solid #1e293b">'
        + "".join(bars)
        + "</svg>"
    )


def render_html_report(report: Dict[str, Any]) -> str:
    """Render a zero-dependency interactive HTML5 episode QA report."""
    summary = report["summary"]
    episodes = report["episodes"]

    ep_sections: List[str] = []
    for ep in episodes:
        badge_bg = {"PASS": "#065f46", "WARN": "#92400e", "FAIL": "#991b1b"}.get(ep["status"], "#334155")
        tsum = ep.get("telemetry_summary") or {}
        dt_svg = _render_dt_svg(tsum.get("dt_ms_series_sample") or [], ep.get("target_fps", 50.0))
        vel_svg = _render_vel_svg(tsum.get("top_joint_velocities") or [])
        skew_items = ", ".join(
            f"{html.escape(k)}: {v} ms" for k, v in (tsum.get("stream_max_skew_ms") or {}).items()
        ) or "none"

        rows_html = ""
        for f in ep.get("findings", []):
            sev_color = "#f87171" if f["severity"] == "FAIL" else "#fbbf24"
            rows_html += (
                f"<tr><td><span style='color:{sev_color};font-weight:700'>{html.escape(f['severity'])}</span></td>"
                f"<td>{html.escape(f['category'])}</td>"
                f"<td>{f['frame']}</td>"
                f"<td>{html.escape(str(f['channel']))}</td>"
                f"<td>{f['observed']}</td>"
                f"<td>{f['threshold']}</td>"
                f"<td>{html.escape(f['message'])}</td></tr>"
            )
        if not rows_html:
            rows_html = "<tr><td colspan='7' style='color:#34d399'>All telemetry checks passed with zero anomalies.</td></tr>"

        ep_sections.append(
            f"<section class='card'>"
            f"<div class='ep-head'><div><h3>{html.escape(ep['episode_id'])}</h3>"
            f"<p class='muted'>Frames: {ep['frame_count']} | DoF: {ep['dof']} | Duration: {ep['duration_s']} s | "
            f"FPS: {ep['measured_fps']} / {ep['target_fps']} Hz | Max Force: {tsum.get('max_force_n', 0.0)} N | "
            f"Stream Skew: {skew_items}</p></div>"
            f"<div class='badge' style='background:{badge_bg}'>{ep['status']} · {ep['score']}/100</div></div>"
            f"<div class='grid2'><div><h4>Frame Interval &amp; Drop Timeline (ms)</h4>{dt_svg}</div>"
            f"<div><h4>Peak Joint Angular Velocity vs Limit (rad/s)</h4>{vel_svg}</div></div>"
            f"<table><thead><tr><th>Severity</th><th>Category</th><th>Frame</th><th>Channel</th>"
            f"<th>Observed</th><th>Limit</th><th>Details</th></tr></thead><tbody>{rows_html}</tbody></table>"
            f"</section>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Humanoid DAQ Audit Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background:#020617; color:#e2e8f0; margin:0; padding:24px; }}
  .wrap {{ max-width:1200px; margin:0 auto; }}
  .hero {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:20px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-bottom:20px; }}
  .kpi {{ background:#0f172a; border:1px solid #1e293b; border-radius:10px; padding:14px; }}
  .kpi .lbl {{ color:#94a3b8; font-size:12px; }}
  .kpi .val {{ font-size:24px; font-weight:700; margin-top:4px; }}
  .card {{ background:#0b1120; border:1px solid #1e293b; border-radius:12px; padding:18px; margin-bottom:20px; }}
  .ep-head {{ display:flex; justify-content:space-between; align-items:flex-start; gap:12px; flex-wrap:wrap; }}
  .badge {{ padding:6px 12px; border-radius:999px; font-weight:700; font-size:13px; color:#fff; }}
  .muted {{ color:#94a3b8; font-size:13px; margin:4px 0 12px; }}
  .grid2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(360px,1fr)); gap:14px; margin-bottom:14px; }}
  h1, h3, h4 {{ margin:0 0 8px; }}
  table {{ width:100%; border-collapse:collapse; font-size:12px; margin-top:8px; }}
  th, td {{ text-align:left; padding:8px; border-bottom:1px solid #1e293b; }}
  th {{ color:#94a3b8; font-weight:600; }}
  a {{ color:#38bdf8; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>Humanoid DAQ Audit Report</h1>
      <p class="muted">Profile: <code>{html.escape(report['profile'])}</code> · Target: <code>{html.escape(report['target'])}</code></p>
    </div>
    <div>
      <a href="https://www.lllrobots.com/daq-demo/" target="_blank" rel="noopener">Open Online DAQ Center Workbench &rarr;</a>
    </div>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Episodes Audited</div><div class="val">{summary['total_episodes']}</div></div>
    <div class="kpi"><div class="lbl">Passed</div><div class="val" style="color:#34d399">{summary['passed']}</div></div>
    <div class="kpi"><div class="lbl">Warned</div><div class="val" style="color:#fbbf24">{summary['warned']}</div></div>
    <div class="kpi"><div class="lbl">Failed</div><div class="val" style="color:#f87171">{summary['failed']}</div></div>
    <div class="kpi"><div class="lbl">Average QA Score</div><div class="val">{summary['average_score']} / 100</div></div>
  </div>
  {''.join(ep_sections)}
</div>
</body>
</html>
"""


def write_json_report(report: Dict[str, Any], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_html_report(report: Dict[str, Any], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_html_report(report), encoding="utf-8")
