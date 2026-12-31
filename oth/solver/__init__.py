"""求解层：三维装箱求解、约束自检与装货报告。"""
from .errors import ValidationError, NoSolutionError
from .engine import calculate

__all__ = ["calculate", "ValidationError", "NoSolutionError"]
