"""
CalibDisplay - 显示器校准工具
预设 ICC 配置文件包
"""

from .registry import (
    PresetProfile,
    PRESET_PROFILES,
    get_presets_for_manufacturer,
    search_presets,
    get_preset_by_name,
)
from .generator import PresetProfileGenerator

__all__ = [
    "PresetProfile",
    "PRESET_PROFILES",
    "get_presets_for_manufacturer",
    "search_presets",
    "get_preset_by_name",
    "PresetProfileGenerator",
]
