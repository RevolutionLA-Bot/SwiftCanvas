"""SwiftCanvas 核心模块。

将 ComfyUI 交互逻辑与界面解耦，便于 Web UI 与命令行共用。
"""

from .config import Config, missing_models
from .workflow import build_workflow
from .backend import (
    ComfyUIManager,
    ComfyUIError,
    generate,
    get_manager,
    safe_filename,
)

__all__ = [
    "Config",
    "missing_models",
    "build_workflow",
    "ComfyUIManager",
    "ComfyUIError",
    "generate",
    "get_manager",
    "safe_filename",
]
