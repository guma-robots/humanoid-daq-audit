# Humanoid DAQ Audit

<!-- JIFUBAO_TOP_DESK:START -->
> **Direct Hardware & Engineering Desk**: WhatsApp [**`+86 199 0379 9558`**](https://wa.me/8619903799558) | [**Direct Quote & Email Desk**](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_top_r61&utm_campaign=humanoid-daq-audit) | CN `400-160-6010` / Used `400-110-1606`
> **New Unitree Export & Event Rental (EXW-DDP, custom quote)**: [**goomrobot.com Wholesale Quote**](https://goomrobot.com/en/wholesale-quote.html?utm_source=github&utm_medium=readme_top_r61&utm_campaign=humanoid-daq-audit) | [**Event Rental**](https://goomrobot.com/en/services/robot-rental.html?utm_source=github&utm_medium=readme_top_r61&utm_campaign=humanoid-daq-audit) *(H1-2/H2/H2-X research & static display only; stage choreography uses G1/R1)*
> **48-Pt Inspected Used Unitree Export**: [**JiFuBao (`robotandpet.com`) 48-Pt Video Inspection**](https://robotandpet.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme_top_r61&utm_campaign=humanoid-daq-audit) | [**Unitree Stock Guide**](https://robotandpet.com/guides/brand-unitree.html?utm_source=github&utm_medium=readme_top_r61&utm_campaign=humanoid-daq-audit)
> **Custom Dev & Shanghai Showroom**: [**University Lab & DAQ Center Custom Dev**](https://www.lllrobots.com/daq.html?utm_source=github&utm_medium=readme_top_r61&utm_campaign=humanoid-daq-audit) | [**Book Shanghai Showroom Visit**](https://www.lllrobots.com/en/shanghai-showroom.html?utm_source=github&utm_medium=readme_top_r61&utm_campaign=humanoid-daq-audit)
<!-- JIFUBAO_TOP_DESK:END -->

[![License: MIT](https://img.shields.io/badge/License-MIT-2563EB?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-0D9488?style=flat-square)](#installation)
[![Tests](https://img.shields.io/badge/Tests-10_Passing_(pytest)-10B981?style=flat-square)](tests/test_auditor.py)
[![Platforms](https://img.shields.io/badge/Platforms-Unitree_G1_%7C_H1--2_%7C_Go2_%7C_LeRobot-0F172A?style=flat-square)](#built-in-robot-profiles)
[![Online Workbench](https://img.shields.io/badge/DAQ_Center-Live_Browser_Workbench-F59E0B?style=flat-square)](https://www.lllrobots.com/daq-demo/)

> **English** | [简体中文](README_zh.md)

**Zero-dependency episode QA auditor for Unitree G1 / H1-2 / Go2, LeRobot, and Isaac Lab robot demonstration datasets.**

> **⚡ 1-Line 30-Second Quickstart**: `pip install git+https://github.com/guma-robots/humanoid-daq-audit.git && humanoid-daq-audit generate-demo --out-dir ./daq_demo && humanoid-daq-audit audit ./daq_demo`  
> **⭐ Star this repo** if it caught broken episodes before VLA training · **💬 [DAQ & LeRobot Q&A](https://github.com/guma-robots/humanoid-daq-audit/discussions)** · **📦 [Hardware Quote (`EXW/FOB/DDP`)](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit)** · **🔍 [48-Pt Used Inspection](https://robotandpet.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit)**

![Humanoid DAQ Audit Terminal Output](docs/terminal_preview.svg)

```mermaid
flowchart LR
    A[JSON / CSV / Parquet / HDF5 Episodes] --> B[humanoid-daq-audit]
    B --> C[Clock & Drop Check]
    B --> D[29-DoF Limits & Spikes]
    B --> E[RGB-D Sync & Force]
    C & D & E --> F[JSON + Zero-CDN HTML5 SVG Report]
```

Before burning GPU hours on ACT, Diffusion Policy, or VLA fine-tuning, `humanoid-daq-audit` scans recorded episodes offline to catch the four silent dataset killers:

1. **Frame Drops & Non-Monotonic Clocks** (`dt > 1.8x` target period, duplicate/backwards timestamps, effective FPS drift)
2. **Joint Limit Breaches, Velocity Spikes & Frozen Encoders** (29-DoF Unitree G1 / H1-2 / Go2 kinematic limits, `|dq/dt|` spikes, NaN/Inf, mid-episode channel freeze)
3. **Multi-Camera & Sensor Timestamp Drift** (cross-stream skew `|t_cam - t_qpos|` across head/wrist RGB-D cameras vs proprioception)
4. **Tactile & Contact Force Anomalies** (wrench/tactile overload `|F|` and sharp impulse spikes `|dF/dt|`)

![Humanoid DAQ Audit Pipeline](docs/pipeline_overview.svg)

---


<!-- R48_2026_VISUAL_HERO:START -->
<div align="center">
  <table>
    <tr>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/real_20261218_g1_box_carry.webp" alt="Unitree G1 episode data collection workflow 2026"><br><sub><strong>2026 Real Hardware Field Clip</strong> · <a href="https://www.lllrobots.com/studio-demo/?utm_source=github&utm_medium=readme_r48&utm_campaign=humanoid-daq-audit">Robots Studio Sandbox</a></sub></td>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/daq_studio_20261217_en.webp" alt="DAQ Center episode quality workbench"><br><sub><strong>Export, Duty &amp; 48-Pt Used Guides</strong> · <a href="https://robotandpet.com/en/guides/eu-ce-vat-ddp-robot-import.html?utm_source=github&utm_medium=readme_r48&utm_campaign=humanoid-daq-audit">EU CE/DDP Guide</a> · <a href="https://robotandpet.com/guides/faq.html?utm_source=github&utm_medium=readme_r48&utm_campaign=humanoid-daq-audit">中文 FAQ</a></sub></td>
    </tr>
  </table>
  <p><strong>30-Second Quickstart:</strong> <code>git clone https://github.com/guma-robots/humanoid-daq-audit.git && cd humanoid-daq-audit && python3 -m unittest discover -s tests</code></p>
  <p><a href="https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=readme_r48&utm_campaign=humanoid-daq-audit"><strong>DAQ Center (No Login)</strong></a> · <a href="https://www.lllrobots.com/motion-demo/?utm_source=github&utm_medium=readme_r48&utm_campaign=humanoid-daq-audit"><strong>Motion Studio Demo</strong></a> · <a href="https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_r48&utm_campaign=humanoid-daq-audit"><strong>GUMA Fleet Quote</strong></a> · <a href="https://robotandpet.com/en/guides/brand-unitree.html?utm_source=github&utm_medium=readme_r48&utm_campaign=humanoid-daq-audit"><strong>JiFuBao Unitree 48-Pt Guide</strong></a></p>
</div>
<!-- R48_2026_VISUAL_HERO:END -->

<!-- R51_ENTERPRISE_DEV_DELIVERY:START -->
> ### Enterprise & Lab Delivery: University Experiments & Episode DAQ Pipeline
> Dedicated `LeRobot` / `HDF5` / `Parquet` telemetry collection cells, `50 Hz` dual-arm & RGB-D sync validation, `G1 EDU / R1 / Go2 EDU` lab kits, and JiFuBao 48-point pre-owned lab hardware (`custom_quote_only`).
> - **Engineering & Showroom Links**: [DAQ Center Overview (EN)](https://www.lllrobots.com/en/daq.html?utm_source=github&utm_medium=dev_card_r51&utm_campaign=humanoid-daq-audit) · [DAQ Center Workbench (No Login)](https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=dev_card_r51&utm_campaign=humanoid-daq-audit) · [Book Shanghai Lab & Showroom Visit](https://www.lllrobots.com/en/shanghai-showroom.html?utm_source=github&utm_medium=dev_card_r51&utm_campaign=humanoid-daq-audit) · [48-Pt Pre-Owned Lab Hardware (JiFuBao)](https://robotandpet.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=dev_card_r51&utm_campaign=humanoid-daq-audit)
> - **Direct Engineering Contact**: Hotline `400-160-6010` · Email `hi@lllrobots.com` · WhatsApp `+86 199 0379 9558` · Pre-Owned 48-Pt Desk `hello@info.robotandpet.com` (`400-110-1606`)
>
> ### 高校与实验室交付：具身智能实验场景搭建与数采中心 (DAQ Center) 开发
> 面向高校与具身大模型团队提供真机数采工位部署、`50 Hz` 多模态同步质检、二次开发培训及机复宝 48 项验机二手科研整机交付（按配置与教学目标书面报价）。
> - **开发对接与上海展厅入口**: [数采中心与实验室开发方案 (ZH)](https://www.lllrobots.com/daq.html?utm_source=github&utm_medium=dev_card_r51_zh&utm_campaign=humanoid-daq-audit) · [DAQ Center 在线质检工作台](https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=dev_card_r51_zh&utm_campaign=humanoid-daq-audit) · [预约上海展厅数采真机实地体验](https://www.lllrobots.com/shanghai-showroom.html?utm_source=github&utm_medium=dev_card_r51_zh&utm_campaign=humanoid-daq-audit) · [机复宝 48 项二手科研整机 FAQ](https://robotandpet.com/guides/faq.html?utm_source=github&utm_medium=dev_card_r51_zh&utm_campaign=humanoid-daq-audit)
> - **官方商务与技术支持**：上海鼓马机器人 `400-160-6010` / `hi@lllrobots.com` · WhatsApp `+86 199 0379 9558` · 机复宝二手验机 `400-110-1606`
<!-- R51_ENTERPRISE_DEV_DELIVERY:END -->
## Try It Online & Companion Tools

- **Zero-Login Online Workbenches**: [DAQ Center](https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit) · [Robots Studio](https://www.lllrobots.com/studio-demo/) · [Motion Studio](https://www.lllrobots.com/motion-demo/) · [HF Space TCO & 48-Pt Calculator](https://huggingface.co/spaces/zbr/unitree-used-tco-48pt-calculator)
- **2026 Guides & Open Tools**: [`lllrobots.com/en/guides/`](https://www.lllrobots.com/en/guides/?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit) ([中文指南](https://www.lllrobots.com/guides/)) · [`unitree-cyclonedds-doctor`](https://github.com/guma-robots/unitree-cyclonedds-doctor) (`v1.0.0` ROS 2/DDS doctor) · [`unitree-used-inspection-cli`](https://github.com/guma-robots/unitree-used-inspection-cli) (`v1.0.0` 48-Pt Used Inspection) · [`awesome-unitree-robotics`](https://github.com/guma-robots/awesome-unitree-robotics) (`v1.1.0`)
- **Hugging Face Benchmark Datasets**: [`zbr/unitree-sim2real-preflight-bench`](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) · [`zbr/unitree-2026-tco-roi-benchmark`](https://huggingface.co/datasets/zbr/unitree-2026-tco-roi-benchmark) · [`zbr/humanoid-stage-choreography-bench`](https://huggingface.co/datasets/zbr/humanoid-stage-choreography-bench) · [`zbr/used-embodied-robot-valuation-48pt-bench`](https://huggingface.co/datasets/zbr/used-embodied-robot-valuation-48pt-bench)
- **Hardware & Pre-Owned Checks**: [GUMA Robots Quote (`EXW/FOB/DDP`)](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit) · [GoomRobot](https://goomrobot.com/?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit) · [JiFuBao (`48-Pt Inspection`)](https://robotandpet.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit)

---

## Installation

Core installation requires **Python 3.10+ only (zero third-party dependencies)**:

```bash
git clone https://github.com/guma-robots/humanoid-daq-audit.git
cd humanoid-daq-audit
pip install -e .
```

Optional format extras for binary HDF5 and LeRobot Parquet datasets:

```bash
pip install -e ".[all]"     # installs h5py + pyarrow
# or individually:
pip install -e ".[hdf5]"    # .hdf5 / .h5 episodes
pip install -e ".[parquet]" # LeRobot v2 .parquet episodes
```

---

## Quickstart

### 1. Generate sample healthy & corrupted Unitree G1 episodes

```bash
humanoid-daq-audit generate-demo --out-dir ./daq_demo_data
```

### 2. Audit an episode or dataset directory and export HTML5 + JSON reports

```bash
humanoid-daq-audit audit ./examples \
  --profile unitree_g1_29dof \
  --json ./qa_report.json \
  --html ./qa_report.html
```

Example terminal output on the bundled `examples/` pair:

```text
DAQ Audit [unitree_g1_29dof] episodes=2 PASS=1 WARN=0 FAIL=1 avg_score=50.0/100
  - g1_bimanual_pick_corrupted_002: FAIL (0/100) | frames=150 fps=50.0/50.0Hz | drops=1 spikes=2 limits=1 sync=235 force=3
  - g1_bimanual_pick_healthy_001: PASS (100/100) | frames=150 fps=50.0/50.0Hz | drops=0 spikes=0 limits=0 sync=0 force=0
```

### 3. Gate CI / Data Pipelines with `--strict`

```bash
humanoid-daq-audit audit /path/to/lerobot_episodes --strict --html ./qa_report.html
# Returns exit code 2 if any episode fails QA
```

---

## Supported Input Formats

| Format | Schema / Expected Keys | Dependencies |
| :--- | :--- | :--- |
| **JSON** (`.json`) | `timestamps`, `qpos` (or `observation.state`), optional `streams`, `forces`, `fps` | Zero (stdlib) |
| **JSONL** (`.jsonl`) | Per-frame JSON lines with `timestamp`, `qpos` / `q_*`, optional `ts_*`, `force_*` | Zero (stdlib) |
| **CSV** (`.csv`) | Header columns `timestamp`, `q_*` / `qpos_*`, optional `ts_*` / `cam_*`, `force_*` | Zero (stdlib) |
| **Parquet** (`.parquet`) | LeRobot columns `timestamp`, `observation.state`, optional `observation.effort`, `timestamp_*` | Optional `pyarrow` |
| **HDF5** (`.hdf5` / `.h5`) | `timestamps`, `observations/qpos` (or `qpos`), optional `camera_timestamps/*`, `observations/forces` | Optional `h5py` |

---

## Built-in Robot Profiles

List all profiles anytime with `humanoid-daq-audit profiles`:

| Profile | DoF | Default FPS | Force Ceiling | Target Hardware |
| :--- | :---: | :---: | :---: | :--- |
| `unitree_g1_29dof` | 29 | 50 Hz | 250 N | Unitree G1 EDU (legs, 3-DoF waist, dual 7-DoF arms) |
| `unitree_h1_2_27dof` | 27 | 50 Hz | 400 N | Unitree H1-2 full-size humanoid |
| `unitree_go2_12dof` | 12 | 50 Hz | 180 N | Unitree Go2 quadruped |
| `generic` | 1–64 | 30 Hz | 300 N | Custom arms, bimanual rigs, or mobile manipulators |

---

## HTML5 QA Report Contents

The generated `--html` artifact is **100% self-contained** (inline SVG charts, zero CDN scripts) and includes:

- Dataset-level pass/warn/fail KPI strip and average QA score (`0–100`)
- Per-episode **Frame Interval & Drop Timeline** SVG with `1.8x` gap threshold line
- Per-episode **Peak Joint Angular Velocity vs Limit** SVG bar chart
- Detailed anomaly table with exact frame index, channel name, observed value, and threshold

---

## Safety & Disclaimer

`humanoid-daq-audit` is a strictly offline read-only diagnostic tool. Before deploying policies trained on audited datasets to physical Unitree hardware, validate control loops in `unitree_mujoco` or NVIDIA Isaac Lab, suspend humanoids from a load-rated overhead gantry, and keep a wired hardware E-stop within physical reach.

## License

Released under the [MIT License](LICENSE). Maintained by [GUMA Robots Engineering](https://github.com/guma-robots).

<!-- GUMA-DOCS-CROSSLINK:BEGIN -->
## Field Troubleshooting & Open-Source Companion Docs

- **G1 EDU SDK2 DDS Timeout & Silent `rt/lowstate` Fixes**: https://guma-robots.github.io/docs/g1-edu-sdk2-dds-timeout/
- **Go2 Wi-Fi/AP vs Wired Ethernet SDK2 Routing Conflicts**: https://guma-robots.github.io/docs/go2-wifi-ap-vs-ethernet-sdk2/
- **ROS 2 & CycloneDDS 6-Trap Error Reference**: https://guma-robots.github.io/docs/cyclonedds-errors/
- **48-Point Pre-Owned Unitree Inspection (`NJ-01..NJ-48`)**: https://guma-robots.github.io/docs/48-point-used-inspection/
- **Interactive Developer Hub**: https://guma-robots.github.io/
- **Hugging Face Sim2Real Preflight Bench**: https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench
- **Hardware Quote / Lab Support**: https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_crosslink&utm_campaign=humanoid-daq-audit
<!-- GUMA-DOCS-CROSSLINK:END -->
