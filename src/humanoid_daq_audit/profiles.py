"""Built-in kinematic and sensor profiles for Unitree and generic humanoid/quadruped robots."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class RobotProfile:
    """Kinematic joint limits and telemetry defaults for a robot platform."""

    name: str
    description: str
    default_fps: float
    joint_names: Tuple[str, ...]
    pos_limits: Tuple[Tuple[float, float], ...]
    vel_limits: Tuple[float, ...]
    max_force_n: float = 250.0
    max_force_rate_nps: float = 2500.0


_G1_29_JOINTS: Tuple[Tuple[str, float, float, float], ...] = (
    ("left_hip_pitch", -2.53, 2.88, 12.0),
    ("left_hip_roll", -0.52, 2.97, 12.0),
    ("left_hip_yaw", -2.76, 2.76, 12.0),
    ("left_knee", -0.09, 2.88, 14.0),
    ("left_ankle_pitch", -0.87, 0.52, 12.0),
    ("left_ankle_roll", -0.26, 0.26, 10.0),
    ("right_hip_pitch", -2.53, 2.88, 12.0),
    ("right_hip_roll", -2.97, 0.52, 12.0),
    ("right_hip_yaw", -2.76, 2.76, 12.0),
    ("right_knee", -0.09, 2.88, 14.0),
    ("right_ankle_pitch", -0.87, 0.52, 12.0),
    ("right_ankle_roll", -0.26, 0.26, 10.0),
    ("waist_yaw", -2.62, 2.62, 10.0),
    ("waist_roll", -0.52, 0.52, 8.0),
    ("waist_pitch", -0.52, 0.52, 8.0),
    ("left_shoulder_pitch", -3.09, 2.67, 10.0),
    ("left_shoulder_roll", -1.59, 2.25, 10.0),
    ("left_shoulder_yaw", -2.62, 2.62, 10.0),
    ("left_elbow", -1.05, 2.09, 12.0),
    ("left_wrist_roll", -1.97, 1.97, 14.0),
    ("left_wrist_pitch", -1.61, 1.61, 14.0),
    ("left_wrist_yaw", -1.61, 1.61, 14.0),
    ("right_shoulder_pitch", -3.09, 2.67, 10.0),
    ("right_shoulder_roll", -2.25, 1.59, 10.0),
    ("right_shoulder_yaw", -2.62, 2.62, 10.0),
    ("right_elbow", -1.05, 2.09, 12.0),
    ("right_wrist_roll", -1.97, 1.97, 14.0),
    ("right_wrist_pitch", -1.61, 1.61, 14.0),
    ("right_wrist_yaw", -1.61, 1.61, 14.0),
)

_H1_2_27_JOINTS: Tuple[Tuple[str, float, float, float], ...] = tuple(
    (f"joint_{i:02d}", -3.14, 3.14, 12.0) for i in range(27)
)

_GO2_12_JOINTS: Tuple[Tuple[str, float, float, float], ...] = (
    ("FL_hip", -1.05, 1.05, 18.0),
    ("FL_thigh", -1.57, 3.49, 18.0),
    ("FL_calf", -2.72, -0.84, 22.0),
    ("FR_hip", -1.05, 1.05, 18.0),
    ("FR_thigh", -1.57, 3.49, 18.0),
    ("FR_calf", -2.72, -0.84, 22.0),
    ("RL_hip", -1.05, 1.05, 18.0),
    ("RL_thigh", -0.52, 4.54, 18.0),
    ("RL_calf", -2.72, -0.84, 22.0),
    ("RR_hip", -1.05, 1.05, 18.0),
    ("RR_thigh", -0.52, 4.54, 18.0),
    ("RR_calf", -2.72, -0.84, 22.0),
)


def _build_profile(
    name: str,
    description: str,
    default_fps: float,
    specs: Tuple[Tuple[str, float, float, float], ...],
    max_force_n: float = 250.0,
    max_force_rate_nps: float = 2500.0,
) -> RobotProfile:
    return RobotProfile(
        name=name,
        description=description,
        default_fps=default_fps,
        joint_names=tuple(s[0] for s in specs),
        pos_limits=tuple((s[1], s[2]) for s in specs),
        vel_limits=tuple(s[3] for s in specs),
        max_force_n=max_force_n,
        max_force_rate_nps=max_force_rate_nps,
    )


ROBOT_PROFILES: Dict[str, RobotProfile] = {
    "unitree_g1_29dof": _build_profile(
        name="unitree_g1_29dof",
        description="Unitree G1 29-DoF humanoid (legs, 3-DoF waist, dual 7-DoF arms)",
        default_fps=50.0,
        specs=_G1_29_JOINTS,
        max_force_n=250.0,
        max_force_rate_nps=2500.0,
    ),
    "unitree_h1_2_27dof": _build_profile(
        name="unitree_h1_2_27dof",
        description="Unitree H1-2 27-DoF full-size humanoid baseline",
        default_fps=50.0,
        specs=_H1_2_27_JOINTS,
        max_force_n=400.0,
        max_force_rate_nps=3500.0,
    ),
    "unitree_go2_12dof": _build_profile(
        name="unitree_go2_12dof",
        description="Unitree Go2 12-DoF quadruped",
        default_fps=50.0,
        specs=_GO2_12_JOINTS,
        max_force_n=180.0,
        max_force_rate_nps=2000.0,
    ),
    "generic": _build_profile(
        name="generic",
        description="Generic symmetric +-3.14 rad / 15 rad/s profile (adapts to episode DoF)",
        default_fps=30.0,
        specs=tuple((f"joint_{i:02d}", -3.1416, 3.1416, 15.0) for i in range(64)),
        max_force_n=300.0,
        max_force_rate_nps=3000.0,
    ),
}


def get_profile(name: str) -> RobotProfile:
    """Return a registered RobotProfile by name or raise KeyError with choices."""
    if name not in ROBOT_PROFILES:
        valid = ", ".join(sorted(ROBOT_PROFILES))
        raise KeyError(f"Unknown robot profile {name!r}. Valid profiles: {valid}")
    return ROBOT_PROFILES[name]


def resolve_joint_specs(profile: RobotProfile, dof: int) -> Tuple[List[str], List[Tuple[float, float]], List[float]]:
    """Adapt profile joint names and limits to an episode's actual DoF count."""
    names: List[str] = []
    pos: List[Tuple[float, float]] = []
    vel: List[float] = []
    for i in range(dof):
        if i < len(profile.joint_names):
            names.append(profile.joint_names[i])
            pos.append(profile.pos_limits[i])
            vel.append(profile.vel_limits[i])
        else:
            names.append(f"joint_{i:02d}")
            pos.append((-3.1416, 3.1416))
            vel.append(15.0)
    return names, pos, vel
