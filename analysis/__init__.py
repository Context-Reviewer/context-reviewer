"""
Public API for the analysis package.

Keep imports here stable so main.py can do:
  from analysis import fuse_data, save_fusion, AnalysisEngine, generate_report
"""

from .fusion import fuse_data, save_fusion
from .engine import AnalysisEngine
from .reporter import generate_report

__all__ = [
    "fuse_data",
    "save_fusion",
    "AnalysisEngine",
    "generate_report",
]
