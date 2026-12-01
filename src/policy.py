"""Ngưỡng hành động minh bạch, tách khỏi ngưỡng benchmark 0,5."""

from typing import Literal

WARNING_THRESHOLD = 0.35
CRITICAL_THRESHOLD = 0.85
ThreatLevel = Literal["SAFE", "WARNING", "CRITICAL_BLOCK"]


def threat_level(score: float, analysis_complete: bool) -> ThreatLevel:
    if score >= CRITICAL_THRESHOLD:
        return "CRITICAL_BLOCK"
    if score >= WARNING_THRESHOLD or not analysis_complete:
        return "WARNING"
    return "SAFE"
