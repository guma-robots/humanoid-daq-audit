# Humanoid DAQ Audit

[![License: MIT](https://img.shields.io/badge/License-MIT-2563EB?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-0D9488?style=flat-square)](#安装)
[![Tests](https://img.shields.io/badge/Tests-10_Passing_(pytest)-10B981?style=flat-square)](tests/test_auditor.py)
[![Platforms](https://img.shields.io/badge/Platforms-Unitree_G1_%7C_H1--2_%7C_Go2_%7C_LeRobot-0F172A?style=flat-square)](#内置机型配置)
[![Online Workbench](https://img.shields.io/badge/DAQ_Center-免登录在线工作台-F59E0B?style=flat-square)](https://www.lllrobots.com/daq-demo/)

> [English](README.md) | **简体中文**

**面向 Unitree G1 / H1-2 / Go2、LeRobot 与 Isaac Lab 具身数采回合的零依赖质检 CLI 工具。**

> **⚡ 1 行命令 30 秒跑通**：`pip install git+https://github.com/guma-robots/humanoid-daq-audit.git && humanoid-daq-audit generate-demo --out-dir ./daq_demo && humanoid-daq-audit audit ./daq_demo`  
> **⭐ 点击右上角 Star 收藏**追踪 2026 数采质检更新 · **💬 [数采与 LeRobot 问答](https://github.com/guma-robots/humanoid-daq-audit/discussions)** · **📦 [整机与报价咨询](https://www.lllrobots.com/contact.html?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit)** · **🔍 [48 项二手验机指南](https://robotandpet.com/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit)**

![Humanoid DAQ Audit Terminal Output](docs/terminal_preview.svg)

```mermaid
flowchart LR
    A[JSON / CSV / Parquet / HDF5 回合] --> B[humanoid-daq-audit]
    B --> C[掉帧与时钟单调性]
    B --> D[29-DoF 限位与尖峰]
    B --> E[RGB-D 同步与触觉力]
    C & D & E --> F[JSON + 零 CDN HTML5 SVG 报告]
```

在把数据送入 ACT、Diffusion Policy 或 VLA 训练前，`humanoid-daq-audit` 可离线自动拦截具身数采中最隐蔽的四大质量问题：

1. **掉帧与时钟异常（Frame Drop & Clock）**：`dt > 1.8x` 目标周期、时间戳回退/重复、实际采集帧率漂移
2. **关节限位越界、角速度尖峰与编码器卡死**：覆盖 Unitree G1 29-DoF / H1-2 / Go2 限位、`|dq/dt|` 尖峰、NaN/Inf、全通道卡死
3. **多视角 RGB-D 与本体同步漂移（Sync Drift）**：检测头/腕部相机时间戳与关节状态 `qpos` 的时钟偏移 `|t_cam - t_qpos|`
4. **触觉与接触力异常（Force Anomaly）**：检测力控过载 `|F|` 与瞬态冲激尖峰 `|dF/dt|`

![Humanoid DAQ Audit Pipeline](docs/pipeline_overview.svg)

---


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
## 在线工作台与配套工具

- **免登录在线工作台**：[DAQ Center](https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit) · [Robots Studio](https://www.lllrobots.com/studio-demo/) · [Motion Studio](https://www.lllrobots.com/motion-demo/) · [HF Space 在线 TCO 与 48 项验机计算器](https://huggingface.co/spaces/zbr/unitree-used-tco-48pt-calculator)
- **2026 选型指南与开源工具**：[`lllrobots.com/guides/`](https://www.lllrobots.com/guides/?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit)（[English Hub](https://www.lllrobots.com/en/guides/)） · [`unitree-cyclonedds-doctor`](https://github.com/guma-robots/unitree-cyclonedds-doctor)（10 秒 DDS 排障） · [`unitree-used-inspection-cli`](https://github.com/guma-robots/unitree-used-inspection-cli)（48 项验机） · [`awesome-unitree-robotics`](https://github.com/guma-robots/awesome-unitree-robotics)
- **Hugging Face 基准数据集**：[`zbr/unitree-sim2real-preflight-bench`](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) · [`zbr/unitree-2026-tco-roi-benchmark`](https://huggingface.co/datasets/zbr/unitree-2026-tco-roi-benchmark) · [`zbr/humanoid-stage-choreography-bench`](https://huggingface.co/datasets/zbr/humanoid-stage-choreography-bench) · [`zbr/used-embodied-robot-valuation-48pt-bench`](https://huggingface.co/datasets/zbr/used-embodied-robot-valuation-48pt-bench)
- **整机采购与二手验机**：[鼓马机器人商务报价 (`EXW/FOB/DDP`)](https://www.lllrobots.com/contact.html?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit) · [GoomRobot](https://goomrobot.com/?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit) · [机复宝 JiFuBao (`48 项验机`)](https://robotandpet.com/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme&utm_campaign=humanoid-daq-audit)

---

## 安装

核心包仅依赖 **Python 3.10+ 标准库（零第三方依赖）**：

```bash
git clone https://github.com/guma-robots/humanoid-daq-audit.git
cd humanoid-daq-audit
pip install -e .
```

如需直接读取二进制 HDF5 或 LeRobot Parquet 文件，可按需安装可选依赖：

```bash
pip install -e ".[all]"     # 同时支持 h5py 与 pyarrow
# 或单独安装：
pip install -e ".[hdf5]"    # 支持 .hdf5 / .h5
pip install -e ".[parquet]" # 支持 LeRobot v2 .parquet
```

---

## 快速开始

### 1. 生成健康与异常示例回合

```bash
humanoid-daq-audit generate-demo --out-dir ./daq_demo_data
```

### 2. 质检单个回合或整个数据集目录并输出 HTML5 + JSON 报告

```bash
humanoid-daq-audit audit ./examples \
  --profile unitree_g1_29dof \
  --json ./qa_report.json \
  --html ./qa_report.html
```

### 3. 在数采流水线 / CI 中启用严格门控

```bash
humanoid-daq-audit audit /path/to/lerobot_episodes --strict --html ./qa_report.html
# 任一回合不合格时返回退出码 2
```

---

## 内置机型配置

通过 `humanoid-daq-audit profiles` 查看内置配置：

- `unitree_g1_29dof`（29 DoF / 50 Hz）
- `unitree_h1_2_27dof`（27 DoF / 50 Hz）
- `unitree_go2_12dof`（12 DoF / 50 Hz）
- `generic`（自适应 1–64 DoF / 30 Hz）

## 安全边界

本工具仅执行离线只读遥测质检，不会向任何真机下发控制指令。使用质检后数据训练的策略上真机前，请务必先在 `unitree_mujoco` 或 Isaac Lab 中完成仿真预检，人形机器人真机测试需配承重龙门架及随手可达的有线急停开关。

## 开源协议

基于 [MIT License](LICENSE) 开源，由 [GUMA Robots Engineering](https://github.com/guma-robots) 维护。
