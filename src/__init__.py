"""
Open AI Grid Node - Distributed AI Computing Platform
"""

from pathlib import Path


def _load_version() -> str:
    version_file = Path(__file__).resolve().parents[1] / "VERSION"
    try:
        return version_file.read_text(encoding="utf-8").strip()
    except Exception:
        return "0.1.0"

__version__ = _load_version()
__author__ = "Open AI Grid Contributors"

from .node import AIGridNode
from .tasks import Task, TaskType, TaskStatus, TaskResult

__all__ = [
    "AIGridNode",
    "Task",
    "TaskType",
    "TaskStatus",
    "TaskResult",
]
