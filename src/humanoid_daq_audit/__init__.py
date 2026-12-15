"""Zero-dependency episode QA auditor for Unitree, LeRobot, and Isaac Lab datasets."""

from .auditor import AuditThresholds, EpisodeAuditResult, audit_dataset, audit_episode
from .profiles import ROBOT_PROFILES, RobotProfile, get_profile

__all__ = [
    "AuditThresholds",
    "EpisodeAuditResult",
    "ROBOT_PROFILES",
    "RobotProfile",
    "audit_dataset",
    "audit_episode",
    "get_profile",
]

__version__ = "1.0.0"
