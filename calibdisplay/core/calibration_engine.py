"""
视觉校准引擎模块。

提供基于视觉测试的显示器校准功能，包括：
- CalibrationResult 数据类：校准结果（gamma、白点、色温、色彩空间、ICC Profile 等）
- CalibrationStep 枚举：校准步骤定义（亮度/对比度、白点、Gamma、色彩平衡、验证）
- CalibrationEngine 类：多步骤校准向导引擎
  - 步骤 1：亮度/对比度调节（黑电平和白电平测试图）
  - 步骤 2：白点/色温调节（暖-冷滑块，D50/D55/D65/D75 预设）
  - 步骤 3：Gamma 调节（灰阶渐变测试，用户选择最佳匹配 Gamma）
  - 步骤 4：色彩平衡（R/G/B 独立通道调节）
  - 步骤 5：验证（显示测试图，估算 Delta E）
  - 生成测试图、处理用户输入、生成 ICC Profile、评估校准质量、导入/导出结果

本模块依赖 calibdisplay.core 中的 color_math、color_space、gamma、icc_profile 子模块。
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass, field, asdict
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np


# ══════════════════════════════════════════════
# 数据类型定义
# ══════════════════════════════════════════════


@dataclass
class CalibrationResult:
    """校准结果数据类。

    包含一次完整校准流程产生的全部参数和元数据。

    Attributes:
        gamma_r: 红色通道 Gamma 值。
        gamma_g: 绿色通道 Gamma 值。
        gamma_b: 蓝色通道 Gamma 值。
        white_point_xy: 白点的 CIE xy 色度坐标 (x, y)。
        color_temperature: 目标色温（Kelvin）。
        target_color_space: 目标色彩空间名称（如 "sRGB"、"Adobe RGB (1998)" 等）。
        profile_path: 生成的 ICC Profile 文件路径。
        timestamp: 校准时间戳（Unix 时间戳）。
        display_info: 显示器信息字典（名称、制造商、型号等）。
        quality_score: 校准质量评分（0-100）。
    """

    gamma_r: float = 2.2
    gamma_g: float = 2.2
    gamma_b: float = 2.2
    white_point_xy: Tuple[float, float] = (0.3127, 0.3290)
    color_temperature: float = 6504.0
    target_color_space: str = "sRGB"
    profile_path: Optional[str] = None
    timestamp: float = 0.0
    display_info: Dict[str, Any] = field(default_factory=dict)
    quality_score: float = 0.0

    def __post_init__(self) -> None:
        """初始化后处理，确保时间戳已设置。"""
        if self.timestamp == 0.0:
            self.timestamp = time.time()

    @property
    def gamma_average(self) -> float:
        """计算三通道 Gamma 的平均值。"""
        return (self.gamma_r + self.gamma_g + self.gamma_b) / 3.0

    @property
    def gamma_max_delta(self) -> float:
        """计算三通道 Gamma 之间的最大差值。"""
        return max(
            abs(self.gamma_r - self.gamma_g),
            abs(self.gamma_g - self.gamma_b),
            abs(self.gamma_r - self.gamma_b),
        )

    def to_dict(self) -> Dict[str, Any]:
        """将校准结果序列化为字典。

        Returns:
            包含所有校准参数的字典。
        """
        return {
            "gamma_r": self.gamma_r,
            "gamma_g": self.gamma_g,
            "gamma_b": self.gamma_b,
            "white_point_xy": list(self.white_point_xy),
            "color_temperature": self.color_temperature,
            "target_color_space": self.target_color_space,
            "profile_path": self.profile_path,
            "timestamp": self.timestamp,
            "display_info": self.display_info,
            "quality_score": self.quality_score,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> CalibrationResult:
        """从字典反序列化校准结果。

        Args:
            data: 包含校准参数的字典。

        Returns:
            CalibrationResult 实例。

        Raises:
            ValueError: 如果数据格式无效。
        """
        try:
            wp = data.get("white_point_xy", (0.3127, 0.3290))
            if isinstance(wp, list):
                wp = tuple(wp)

            return cls(
                gamma_r=float(data.get("gamma_r", 2.2)),
                gamma_g=float(data.get("gamma_g", 2.2)),
                gamma_b=float(data.get("gamma_b", 2.2)),
                white_point_xy=wp,
                color_temperature=float(data.get("color_temperature", 6504.0)),
                target_color_space=str(data.get("target_color_space", "sRGB")),
                profile_path=data.get("profile_path"),
                timestamp=float(data.get("timestamp", 0.0)),
                display_info=data.get("display_info", {}),
                quality_score=float(data.get("quality_score", 0.0)),
            )
        except (TypeError, KeyError) as e:
            raise ValueError(f"无效的校准结果数据: {e}")

    def __repr__(self) -> str:
        return (
            f"CalibrationResult("
            f"gamma=({self.gamma_r:.2f}, {self.gamma_g:.2f}, {self.gamma_b:.2f}), "
            f"white_point={self.white_point_xy}, "
            f"cct={self.color_temperature:.0f}K, "
            f"quality={self.quality_score:.1f})"
        )


class CalibrationStep(Enum):
    """校准步骤枚举。

    定义视觉校准向导中的五个步骤，按执行顺序排列。

    Attributes:
        BRIGHTNESS_CONTRAST: 亮度/对比度调节步骤。
        WHITE_POINT: 白点/色温调节步骤。
        GAMMA: Gamma 调节步骤。
        COLOR_BALANCE: 色彩平衡调节步骤。
        VERIFICATION: 校准验证步骤。
    """

    BRIGHTNESS_CONTRAST = auto()
    WHITE_POINT = auto()
    GAMMA = auto()
    COLOR_BALANCE = auto()
    VERIFICATION = auto()

    @property
    def index(self) -> int:
        """获取步骤的序号（从 1 开始）。"""
        steps = list(CalibrationStep)
        return steps.index(self) + 1

    @property
    def description(self) -> str:
        """获取步骤的中文描述。"""
        _descriptions = {
            CalibrationStep.BRIGHTNESS_CONTRAST: "亮度/对比度调节",
            CalibrationStep.WHITE_POINT: "白点/色温调节",
            CalibrationStep.GAMMA: "Gamma 调节",
            CalibrationStep.COLOR_BALANCE: "色彩平衡调节",
            CalibrationStep.VERIFICATION: "校准验证",
        }
        return _descriptions[self]

    @property
    def instructions(self) -> str:
        """获取步骤的详细操作说明。"""
        _instructions = {
            CalibrationStep.BRIGHTNESS_CONTRAST: (
                "调节显示器的亮度和对比度设置：\n"
                "1. 将亮度调低，直到黑色测试图中的第一个可见方块刚好消失\n"
                "2. 将对比度调高，直到白色测试图中的最亮方块刚好可见\n"
                "3. 确保暗部细节和亮部细节都能分辨"
            ),
            CalibrationStep.WHITE_POINT: (
                "调节显示器的白点色温：\n"
                "1. 使用暖-冷滑块调整白点\n"
                "2. 或选择预设色温（D50/D55/D65/D75）\n"
                "3. 白色区域应呈现中性灰，无明显的偏色"
            ),
            CalibrationStep.GAMMA: (
                "选择最佳的 Gamma 值：\n"
                "1. 观察灰阶渐变测试图\n"
                "2. 调整 Gamma 值，使中间灰阶过渡均匀\n"
                "3. 暗部和亮部不应出现明显的亮度跳跃"
            ),
            CalibrationStep.COLOR_BALANCE: (
                "调节 R/G/B 通道的色彩平衡：\n"
                "1. 分别调整红、绿、蓝三个通道的增益\n"
                "2. 灰色测试图应呈现中性灰，无偏色\n"
                "3. 确保三通道 Gamma 值一致"
            ),
            CalibrationStep.VERIFICATION: (
                "验证校准结果：\n"
                "1. 查看综合测试图，检查颜色准确性\n"
                "2. 查看 Delta E 估算值\n"
                "3. 如果结果不理想，返回相应步骤重新调整"
            ),
        }
        return _instructions[self]


# ══════════════════════════════════════════════
# 色温预设
# ══════════════════════════════════════════════

# 标准色温预设：名称 -> 色温(K)
_COLOR_TEMPERATURE_PRESETS: Dict[str, float] = {
    "D50": 5003.0,
    "D55": 5503.0,
    "D65": 6504.0,
    "D75": 7504.0,
    "暖白": 4000.0,
    "日光": 5500.0,
    "冷白": 7500.0,
}


# ══════════════════════════════════════════════
# 校准引擎
# ══════════════════════════════════════════════


class CalibrationEngine:
    """视觉校准引擎。

    实现基于视觉测试的多步骤显示器校准向导。引导用户依次完成
    亮度/对比度、白点、Gamma、色彩平衡和验证五个步骤，
    最终生成 ICC Profile 并评估校准质量。

    使用示例::

        engine = CalibrationEngine()

        # 获取当前步骤
        step = engine.current_step
        print(f"步骤 {step.index}: {step.description}")

        # 生成当前步骤的测试图
        pattern = engine.generate_test_pattern(step)
        # ... 显示 pattern 给用户 ...

        # 处理用户输入
        engine.process_user_input(step, {"gamma": 2.2})

        # 进入下一步
        engine.next_step()

        # 完成校准后生成 ICC Profile
        result = engine.get_result()
        profile_path = engine.generate_profile(result)

        # 评估质量
        score = engine.estimate_quality(result)

        # 导出结果
        engine.export_result(result, "calibration.json")

    Attributes:
        target_color_space: 目标色彩空间名称。
        display_info: 显示器信息字典。
    """

    def __init__(
        self,
        target_color_space: str = "sRGB",
        display_info: Optional[Dict[str, Any]] = None,
    ) -> None:
        """初始化校准引擎。

        Args:
            target_color_space: 目标色彩空间名称，默认为 "sRGB"。
            display_info: 显示器信息字典，包含名称、制造商等。
        """
        self.target_color_space = target_color_space
        self.display_info = display_info or {}

        # 校准状态
        self._current_step_index: int = 0
        self._steps = list(CalibrationStep)

        # 各步骤的中间结果
        self._brightness: float = 0.5
        self._contrast: float = 0.5
        self._color_temperature: float = 6504.0
        self._white_point_xy: Tuple[float, float] = (0.3127, 0.3290)
        self._gamma_r: float = 2.2
        self._gamma_g: float = 2.2
        self._gamma_b: float = 2.2
        self._color_balance_r: float = 1.0
        self._color_balance_g: float = 1.0
        self._color_balance_b: float = 1.0

        # 验证结果
        self._verification_delta_e: float = 0.0
        self._verification_passed: bool = False

        # 测试图生成器（延迟导入）
        self._pattern_generator: Any = None

    # ──────────────────────────────────────────
    # 步骤导航
    # ──────────────────────────────────────────

    @property
    def current_step(self) -> CalibrationStep:
        """获取当前校准步骤。

        Returns:
            当前的 CalibrationStep 枚举值。
        """
        return self._steps[self._current_step_index]

    @property
    def step_count(self) -> int:
        """获取总步骤数。"""
        return len(self._steps)

    @property
    def is_first_step(self) -> bool:
        """是否为第一个步骤。"""
        return self._current_step_index == 0

    @property
    def is_last_step(self) -> bool:
        """是否为最后一个步骤。"""
        return self._current_step_index == len(self._steps) - 1

    @property
    def is_completed(self) -> bool:
        """校准是否已完成。"""
        return self._current_step_index >= len(self._steps)

    @property
    def progress(self) -> float:
        """获取校准进度（0.0 到 1.0）。"""
        if self.is_completed:
            return 1.0
        return self._current_step_index / len(self._steps)

    def next_step(self) -> CalibrationStep:
        """前进到下一个校准步骤。

        Returns:
            下一个 CalibrationStep 枚举值。

        Raises:
            RuntimeError: 如果校准已完成，无法继续前进。
        """
        if self.is_last_step:
            self._current_step_index = len(self._steps)
            return self._steps[-1]
        if self.is_completed:
            raise RuntimeError("校准已完成，无法继续前进")
        self._current_step_index += 1
        return self.current_step

    def previous_step(self) -> CalibrationStep:
        """返回到上一个校准步骤。

        Returns:
            上一个 CalibrationStep 枚举值。

        Raises:
            RuntimeError: 如果已在第一个步骤，无法后退。
        """
        if self.is_first_step:
            raise RuntimeError("已在第一个步骤，无法后退")
        if self.is_completed:
            self._current_step_index = len(self._steps) - 1
            return self.current_step
        self._current_step_index -= 1
        return self.current_step

    def goto_step(self, step: CalibrationStep) -> None:
        """跳转到指定步骤。

        Args:
            step: 目标 CalibrationStep 枚举值。

        Raises:
            ValueError: 如果步骤无效。
        """
        if step not in self._steps:
            raise ValueError(f"无效的校准步骤: {step}")
        self._current_step_index = self._steps.index(step)

    def reset(self) -> None:
        """重置校准引擎，回到初始状态。"""
        self._current_step_index = 0
        self._brightness = 0.5
        self._contrast = 0.5
        self._color_temperature = 6504.0
        self._white_point_xy = (0.3127, 0.3290)
        self._gamma_r = 2.2
        self._gamma_g = 2.2
        self._gamma_b = 2.2
        self._color_balance_r = 1.0
        self._color_balance_g = 1.0
        self._color_balance_b = 1.0
        self._verification_delta_e = 0.0
        self._verification_passed = False

    # ──────────────────────────────────────────
    # 测试图生成
    # ──────────────────────────────────────────

    def _get_pattern_generator(self) -> Any:
        """延迟获取测试图生成器实例。"""
        if self._pattern_generator is None:
            from calibdisplay.core.test_patterns import TestPatternGenerator
            self._pattern_generator = TestPatternGenerator()
        return self._pattern_generator

    def generate_test_pattern(
        self,
        step: Optional[CalibrationStep] = None,
        width: int = 1920,
        height: int = 1080,
        **kwargs: Any,
    ) -> np.ndarray:
        """为指定校准步骤生成测试图。

        根据当前校准步骤生成对应的测试图图像数据（RGB, uint8）。
        如果未指定步骤，则使用当前步骤。

        Args:
            step: 目标校准步骤。如果为 None，使用当前步骤。
            width: 测试图宽度（像素），默认 1920。
            height: 测试图高度（像素），默认 1080。
            **kwargs: 传递给测试图生成器的额外参数。

        Returns:
            形状为 (height, width, 3) 的 numpy 数组，dtype 为 uint8。

        Raises:
            ValueError: 如果步骤无效。
        """
        if step is None:
            step = self.current_step

        gen = self._get_pattern_generator()

        if step == CalibrationStep.BRIGHTNESS_CONTRAST:
            # 生成黑电平和白电平测试图的组合
            black_pattern = gen.black_level_pattern(width=width, height=height)
            white_pattern = gen.white_level_pattern(width=width, height=height)
            contrast_pattern = gen.contrast_pattern(width=width, height=height)
            # 上下拼接：黑电平 | 白电平 | 对比度
            return np.vstack([black_pattern, white_pattern, contrast_pattern])

        elif step == CalibrationStep.WHITE_POINT:
            cct = kwargs.get("cct", self._color_temperature)
            pattern = gen.color_temperature_pattern(cct, width=width, height=height)
            return pattern

        elif step == CalibrationStep.GAMMA:
            gamma_value = kwargs.get("gamma", self._gamma_r)
            pattern = gen.gamma_pattern(gamma_value, width=width, height=height)
            return pattern

        elif step == CalibrationStep.COLOR_BALANCE:
            pattern = gen.rgb_channels_pattern(width=width, height=height)
            return pattern

        elif step == CalibrationStep.VERIFICATION:
            result = self.get_result()
            pattern = gen.create_verification_report(result, width=width, height=height)
            return pattern

        else:
            raise ValueError(f"不支持的校准步骤: {step}")

    # ──────────────────────────────────────────
    # 用户输入处理
    # ──────────────────────────────────────────

    def process_user_input(
        self,
        step: Optional[CalibrationStep] = None,
        value: Union[Dict[str, Any], float, int, str] = None,
    ) -> Dict[str, Any]:
        """处理用户在校准步骤中的输入。

        根据当前步骤解析用户的调节值，更新内部状态。

        Args:
            step: 目标校准步骤。如果为 None，使用当前步骤。
            value: 用户输入值，可以是：
                - dict: 包含多个参数的字典
                - float/int: 单个数值
                - str: 预设名称（如 "D65"）

        Returns:
            包含处理结果和反馈信息的字典。

        Raises:
            ValueError: 如果输入值无效。
        """
        if step is None:
            step = self.current_step

        # 将非字典输入统一为字典
        if not isinstance(value, dict):
            value = {"value": value}

        if step == CalibrationStep.BRIGHTNESS_CONTRAST:
            return self._process_brightness_contrast(value)
        elif step == CalibrationStep.WHITE_POINT:
            return self._process_white_point(value)
        elif step == CalibrationStep.GAMMA:
            return self._process_gamma(value)
        elif step == CalibrationStep.COLOR_BALANCE:
            return self._process_color_balance(value)
        elif step == CalibrationStep.VERIFICATION:
            return self._process_verification(value)
        else:
            raise ValueError(f"不支持的校准步骤: {step}")

    def _process_brightness_contrast(
        self, value: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理亮度/对比度调节的用户输入。

        Args:
            value: 包含 'brightness' 和/或 'contrast' 键的字典。

        Returns:
            处理结果字典。
        """
        feedback: Dict[str, Any] = {"step": "BRIGHTNESS_CONTRAST"}

        if "brightness" in value:
            b = float(value["brightness"])
            b = max(0.0, min(1.0, b))
            self._brightness = b
            feedback["brightness"] = b
            feedback["brightness_hint"] = (
                "亮度已设置。如果黑色区域仍然发亮，请继续降低亮度。"
                if b > 0.3
                else "亮度较低，请确认暗部细节是否仍然可见。"
            )

        if "contrast" in value:
            c = float(value["contrast"])
            c = max(0.0, min(1.0, c))
            self._contrast = c
            feedback["contrast"] = c
            feedback["contrast_hint"] = (
                "对比度已设置。如果白色区域仍然发灰，请继续提高对比度。"
                if c < 0.7
                else "对比度较高，请确认亮部细节是否仍然可见。"
            )

        feedback["status"] = "ok"
        return feedback

    def _process_white_point(self, value: Dict[str, Any]) -> Dict[str, Any]:
        """处理白点/色温调节的用户输入。

        Args:
            value: 包含以下键之一的字典：
                - 'cct': 色温值（Kelvin）
                - 'preset': 预设名称（如 "D65"）
                - 'xy': 白点色度坐标 (x, y)

        Returns:
            处理结果字典。
        """
        from calibdisplay.core.color_math import cct_to_xy, xy_to_cct

        feedback: Dict[str, Any] = {"step": "WHITE_POINT"}

        if "preset" in value:
            preset_name = str(value["preset"])
            if preset_name not in _COLOR_TEMPERATURE_PRESETS:
                available = ", ".join(sorted(_COLOR_TEMPERATURE_PRESETS.keys()))
                raise ValueError(
                    f"未知的色温预设: {preset_name!r}。可用预设: {available}"
                )
            self._color_temperature = _COLOR_TEMPERATURE_PRESETS[preset_name]
            feedback["preset"] = preset_name

        if "cct" in value:
            cct = float(value["cct"])
            if cct < 1000 or cct > 40000:
                raise ValueError(f"色温超出有效范围 (1000K-40000K): {cct}K")
            self._color_temperature = cct
            feedback["cct"] = cct

        if "xy" in value:
            xy = value["xy"]
            if isinstance(xy, (list, tuple)) and len(xy) == 2:
                self._white_point_xy = (float(xy[0]), float(xy[1]))
                feedback["xy"] = self._white_point_xy
                # 从 xy 反算色温
                try:
                    self._color_temperature = xy_to_cct(self._white_point_xy)
                    feedback["cct_computed"] = self._color_temperature
                except Exception:
                    pass

        # 从色温计算白点 xy
        try:
            self._white_point_xy = cct_to_xy(self._color_temperature)
            feedback["white_point_xy"] = self._white_point_xy
        except Exception as e:
            feedback["warning"] = f"无法从色温计算白点: {e}"

        feedback["color_temperature"] = self._color_temperature
        feedback["status"] = "ok"
        return feedback

    def _process_gamma(self, value: Dict[str, Any]) -> Dict[str, Any]:
        """处理 Gamma 调节的用户输入。

        Args:
            value: 包含以下键的字典：
                - 'gamma': 单一 Gamma 值（同时应用于三通道）
                - 'gamma_r': 红色通道 Gamma
                - 'gamma_g': 绿色通道 Gamma
                - 'gamma_b': 蓝色通道 Gamma
                - 'observed_values': 视觉测试观察值数组
                - 'target_values': 视觉测试目标值数组

        Returns:
            处理结果字典。
        """
        from calibdisplay.core.gamma import measure_gamma_from_visual_test

        feedback: Dict[str, Any] = {"step": "GAMMA"}

        # 如果提供了视觉测试数据，通过拟合计算 Gamma
        if "observed_values" in value and "target_values" in value:
            observed = np.asarray(value["observed_values"], dtype=np.float64)
            target = np.asarray(value["target_values"], dtype=np.float64)
            try:
                fitted_gamma = measure_gamma_from_visual_test(observed, target)
                self._gamma_r = round(fitted_gamma, 3)
                self._gamma_g = round(fitted_gamma, 3)
                self._gamma_b = round(fitted_gamma, 3)
                feedback["fitted_gamma"] = fitted_gamma
            except ValueError as e:
                feedback["warning"] = f"Gamma 拟合失败: {e}"

        # 单一 Gamma 值
        if "gamma" in value:
            g = float(value["gamma"])
            if g < 0.5 or g > 5.0:
                raise ValueError(f"Gamma 值超出有效范围 (0.5-5.0): {g}")
            self._gamma_r = round(g, 3)
            self._gamma_g = round(g, 3)
            self._gamma_b = round(g, 3)
            feedback["gamma"] = g

        # 独立通道 Gamma
        for channel, attr in [("gamma_r", "_gamma_r"), ("gamma_g", "_gamma_g"), ("gamma_b", "_gamma_b")]:
            if channel in value:
                g = float(value[channel])
                if g < 0.5 or g > 5.0:
                    raise ValueError(f"{channel} 值超出有效范围 (0.5-5.0): {g}")
                setattr(self, attr, round(g, 3))
                feedback[channel] = g

        feedback["gamma_r"] = self._gamma_r
        feedback["gamma_g"] = self._gamma_g
        feedback["gamma_b"] = self._gamma_b
        feedback["gamma_average"] = (self._gamma_r + self._gamma_g + self._gamma_b) / 3.0
        feedback["status"] = "ok"
        return feedback

    def _process_color_balance(self, value: Dict[str, Any]) -> Dict[str, Any]:
        """处理色彩平衡调节的用户输入。

        Args:
            value: 包含以下键的字典：
                - 'balance_r': 红色通道增益 (0.0-2.0)
                - 'balance_g': 绿色通道增益 (0.0-2.0)
                - 'balance_b': 蓝色通道增益 (0.0-2.0)

        Returns:
            处理结果字典。
        """
        feedback: Dict[str, Any] = {"step": "COLOR_BALANCE"}

        for channel, attr in [
            ("balance_r", "_color_balance_r"),
            ("balance_g", "_color_balance_g"),
            ("balance_b", "_color_balance_b"),
        ]:
            if channel in value:
                v = float(value[channel])
                v = max(0.0, min(2.0, v))
                setattr(self, attr, v)
                feedback[channel] = v

        # 根据色彩平衡调整 Gamma
        # 色彩平衡影响各通道的有效 Gamma
        feedback["effective_gamma_r"] = self._gamma_r * self._color_balance_r
        feedback["effective_gamma_g"] = self._gamma_g * self._color_balance_g
        feedback["effective_gamma_b"] = self._gamma_b * self._color_balance_b

        # 检查色彩平衡是否均匀
        balances = [self._color_balance_r, self._color_balance_g, self._color_balance_b]
        max_imbalance = max(balances) - min(balances)
        if max_imbalance > 0.1:
            feedback["imbalance_warning"] = (
                f"色彩平衡偏差较大 ({max_imbalance:.3f})，"
                f"灰色区域可能出现偏色。建议调整使三通道增益更接近。"
            )

        feedback["status"] = "ok"
        return feedback

    def _process_verification(self, value: Dict[str, Any]) -> Dict[str, Any]:
        """处理验证步骤的用户输入。

        Args:
            value: 包含以下键的字典：
                - 'passed': 用户确认校准是否通过（布尔值）
                - 'delta_e_estimate': 用户估算的平均 Delta E 值

        Returns:
            处理结果字典。
        """
        feedback: Dict[str, Any] = {"step": "VERIFICATION"}

        if "passed" in value:
            self._verification_passed = bool(value["passed"])
            feedback["passed"] = self._verification_passed

        if "delta_e_estimate" in value:
            self._verification_delta_e = float(value["delta_e_estimate"])
            feedback["delta_e_estimate"] = self._verification_delta_e

        # 自动估算 Delta E
        result = self.get_result()
        estimated_de = self._estimate_delta_e(result)
        feedback["estimated_delta_e"] = estimated_de

        # 评估是否通过
        if estimated_de < 3.0:
            feedback["quality"] = "优秀"
            feedback["recommendation"] = "校准质量优秀，可以投入使用。"
        elif estimated_de < 5.0:
            feedback["quality"] = "良好"
            feedback["recommendation"] = "校准质量良好，适合一般用途。"
        elif estimated_de < 8.0:
            feedback["quality"] = "一般"
            feedback["recommendation"] = "校准质量一般，建议微调后重新验证。"
        else:
            feedback["quality"] = "较差"
            feedback["recommendation"] = "校准质量较差，建议重新校准。"

        feedback["status"] = "ok"
        return feedback

    # ──────────────────────────────────────────
    # 结果获取
    # ──────────────────────────────────────────

    def get_result(self) -> CalibrationResult:
        """获取当前校准结果。

        将各步骤的中间结果汇总为 CalibrationResult 对象。

        Returns:
            包含所有校准参数的 CalibrationResult 实例。
        """
        return CalibrationResult(
            gamma_r=self._gamma_r,
            gamma_g=self._gamma_g,
            gamma_b=self._gamma_b,
            white_point_xy=self._white_point_xy,
            color_temperature=self._color_temperature,
            target_color_space=self.target_color_space,
            profile_path=None,
            timestamp=time.time(),
            display_info=self.display_info,
            quality_score=0.0,  # 需要单独调用 estimate_quality
        )

    # ──────────────────────────────────────────
    # ICC Profile 生成
    # ──────────────────────────────────────────

    def generate_profile(
        self,
        result: Optional[CalibrationResult] = None,
        output_path: Optional[str] = None,
    ) -> str:
        """从校准结果生成 ICC Profile。

        使用校准得到的 Gamma 值、白点和色温参数创建 ICC Profile 文件。

        Args:
            result: 校准结果。如果为 None，使用当前引擎状态。
            output_path: 输出文件路径。如果为 None，自动生成路径。

        Returns:
            生成的 ICC Profile 文件路径。

        Raises:
            RuntimeError: 如果 Profile 生成失败。
        """
        from calibdisplay.core.icc_profile import ICCProfile, ICCVersion
        from calibdisplay.core.gamma import GammaCurve

        if result is None:
            result = self.get_result()

        # 确定输出路径
        if output_path is None:
            timestamp_str = time.strftime("%Y%m%d_%H%M%S")
            output_path = f"calibdisplay_{timestamp_str}.icc"

        # 构建各通道的 TRC 数据
        n_points = 256
        inputs = np.linspace(0.0, 1.0, n_points)

        # 应用色彩平衡到 Gamma
        effective_gamma_r = result.gamma_r * self._color_balance_r
        effective_gamma_g = result.gamma_g * self._color_balance_g
        effective_gamma_b = result.gamma_b * self._color_balance_b

        red_trc = np.power(inputs, effective_gamma_r)
        green_trc = np.power(inputs, effective_gamma_g)
        blue_trc = np.power(inputs, effective_gamma_b)

        # 获取目标色彩空间的三原色
        try:
            from calibdisplay.core.color_space import get_color_space
            cs = get_color_space(result.target_color_space)
            primaries_red = cs.primaries.red
            primaries_green = cs.primaries.green
            primaries_blue = cs.primaries.blue
        except (KeyError, ImportError):
            # 回退到 sRGB 三原色
            primaries_red = (0.6400, 0.3300)
            primaries_green = (0.3000, 0.6000)
            primaries_blue = (0.1500, 0.0600)

        # 创建描述信息
        display_name = self.display_info.get("name", "Unknown Display")
        description = (
            f"CalibDisplay Calibration - {display_name} - "
            f"{result.target_color_space} - "
            f"{result.color_temperature:.0f}K"
        )

        try:
            profile = ICCProfile.from_calibration(
                red_trc=red_trc,
                green_trc=green_trc,
                blue_trc=blue_trc,
                color_temperature=result.color_temperature,
                primaries_red=primaries_red,
                primaries_green=primaries_green,
                primaries_blue=primaries_blue,
                description=description,
                copyright="CalibDisplay",
                version=ICCVersion.V4,
            )

            profile.save(output_path)
            result.profile_path = output_path

            return output_path

        except Exception as e:
            raise RuntimeError(f"生成 ICC Profile 失败: {e}")

    # ──────────────────────────────────────────
    # 质量评估
    # ──────────────────────────────────────────

    def estimate_quality(self, result: Optional[CalibrationResult] = None) -> float:
        """估算校准质量评分。

        基于多个因素综合评估校准质量，返回 0-100 的评分。

        评分因素：
        - Gamma 一致性（三通道 Gamma 差异）：权重 25%
        - 白点精度（与目标色温的偏差）：权重 25%
        - Gamma 值合理性（与标准值的偏差）：权重 20%
        - 色彩平衡均匀性：权重 15%
        - 用户验证反馈：权重 15%

        Args:
            result: 校准结果。如果为 None，使用当前引擎状态。

        Returns:
            质量评分，范围 [0, 100]。
        """
        if result is None:
            result = self.get_result()

        scores: List[float] = []

        # 1. Gamma 一致性评分（三通道差异越小越好）
        gamma_delta = result.gamma_max_delta
        if gamma_delta < 0.05:
            scores.append(100.0)
        elif gamma_delta < 0.1:
            scores.append(90.0)
        elif gamma_delta < 0.2:
            scores.append(75.0)
        elif gamma_delta < 0.5:
            scores.append(50.0)
        else:
            scores.append(max(0.0, 100.0 - gamma_delta * 100.0))

        # 2. 白点精度评分
        try:
            from calibdisplay.core.color_math import cct_to_xy, xy_to_cct

            # 计算目标色温对应的 xy
            target_xy = cct_to_xy(result.color_temperature)
            actual_xy = result.white_point_xy

            # 计算 xy 空间中的距离
            dx = actual_xy[0] - target_xy[0]
            dy = actual_xy[1] - target_xy[1]
            distance = math.sqrt(dx * dx + dy * dy)

            if distance < 0.002:
                scores.append(100.0)
            elif distance < 0.005:
                scores.append(90.0)
            elif distance < 0.01:
                scores.append(75.0)
            elif distance < 0.02:
                scores.append(50.0)
            else:
                scores.append(max(0.0, 100.0 - distance * 2000.0))
        except Exception:
            scores.append(70.0)  # 无法评估时给中等分

        # 3. Gamma 值合理性评分（与目标色彩空间的标准 Gamma 比较）
        try:
            from calibdisplay.core.color_space import get_color_space
            cs = get_color_space(result.target_color_space)
            reference_gamma = cs.gamma.effective_gamma(0.5)
        except Exception:
            reference_gamma = 2.2

        gamma_diff = abs(result.gamma_average - reference_gamma)
        if gamma_diff < 0.05:
            scores.append(100.0)
        elif gamma_diff < 0.1:
            scores.append(90.0)
        elif gamma_diff < 0.2:
            scores.append(75.0)
        elif gamma_diff < 0.5:
            scores.append(50.0)
        else:
            scores.append(max(0.0, 100.0 - gamma_diff * 100.0))

        # 4. 色彩平衡均匀性评分
        balances = [self._color_balance_r, self._color_balance_g, self._color_balance_b]
        max_imbalance = max(balances) - min(balances)
        if max_imbalance < 0.02:
            scores.append(100.0)
        elif max_imbalance < 0.05:
            scores.append(90.0)
        elif max_imbalance < 0.1:
            scores.append(75.0)
        elif max_imbalance < 0.2:
            scores.append(50.0)
        else:
            scores.append(max(0.0, 100.0 - max_imbalance * 300.0))

        # 5. 用户验证反馈评分
        if self._verification_passed:
            if self._verification_delta_e > 0:
                if self._verification_delta_e < 3.0:
                    scores.append(100.0)
                elif self._verification_delta_e < 5.0:
                    scores.append(85.0)
                elif self._verification_delta_e < 8.0:
                    scores.append(60.0)
                else:
                    scores.append(30.0)
            else:
                scores.append(80.0)  # 用户确认通过但未提供具体数据
        else:
            scores.append(50.0)  # 未验证

        # 加权平均
        weights = [0.25, 0.25, 0.20, 0.15, 0.15]
        total_score = sum(s * w for s, w in zip(scores, weights))

        return round(min(100.0, max(0.0, total_score)), 1)

    def _estimate_delta_e(self, result: CalibrationResult) -> float:
        """估算校准后的平均 Delta E 值。

        通过比较校准参数与目标色彩空间的标准参数来估算色差。

        Args:
            result: 校准结果。

        Returns:
            估算的平均 Delta E 2000 值。
        """
        try:
            from calibdisplay.core.color_math import (
                delta_e_2000,
                xyz_to_lab,
                rgb_to_xyz,
            )
            from calibdisplay.core.color_space import get_color_space

            cs = get_color_space(result.target_color_space)
            wp_xyz = np.array(cs.white_point.xyz)

            # 测试一组代表性颜色
            test_colors = np.array([
                [1.0, 1.0, 1.0],   # 白色
                [0.5, 0.5, 0.5],   # 中灰
                [0.0, 0.0, 0.0],   # 黑色
                [1.0, 0.0, 0.0],   # 红色
                [0.0, 1.0, 0.0],   # 绿色
                [0.0, 0.0, 1.0],   # 蓝色
                [1.0, 1.0, 0.0],   # 黄色
                [0.0, 1.0, 1.0],   # 青色
                [1.0, 0.0, 1.0],   # 品红
                [0.8, 0.6, 0.4],   # 肤色
                [0.2, 0.4, 0.6],   # 蓝灰
                [0.7, 0.3, 0.5],   # 紫红
            ])

            # 目标 Lab 值
            target_xyz = rgb_to_xyz(test_colors, cs)
            target_lab = xyz_to_lab(target_xyz, wp_xyz)

            # 模拟校准后的 Lab 值
            # 应用 Gamma 偏差和白点偏差
            from calibdisplay.core.gamma import GammaCurve

            # 使用校准后的 Gamma 解码
            calibrated_gamma = GammaCurve.simple_gamma(result.gamma_average)
            calibrated_linear = calibrated_gamma.decode(test_colors)

            # 应用白点偏移
            from calibdisplay.core.color_math import adapt_white_point
            from calibdisplay.core.color_space import WhitePoint

            calibrated_wp = WhitePoint(
                name="Calibrated",
                x=result.white_point_xy[0],
                y=result.white_point_xy[1],
            )

            # 将校准后的 RGB 转换到目标色彩空间的 XYZ
            calibrated_xyz = np.zeros_like(target_xyz)
            for i, rgb_val in enumerate(calibrated_linear):
                rgb_clipped = np.clip(rgb_val, 0.0, 1.0)
                xyz_val = cs.rgb_to_xyz_matrix @ rgb_clipped
                calibrated_xyz[i] = xyz_val

            # 色适应变换
            try:
                calibrated_xyz = adapt_white_point(
                    calibrated_xyz, calibrated_wp, cs.white_point
                )
            except Exception:
                pass

            calibrated_lab = xyz_to_lab(calibrated_xyz, wp_xyz)

            # 计算 Delta E
            delta_es = delta_e_2000(target_lab, calibrated_lab)
            if np.isscalar(delta_es):
                return float(delta_es)
            return float(np.mean(delta_es))

        except Exception:
            # 如果计算失败，返回基于参数偏差的粗略估算
            gamma_diff = abs(result.gamma_average - 2.2)
            return 1.0 + gamma_diff * 3.0

    # ──────────────────────────────────────────
    # 导入/导出
    # ──────────────────────────────────────────

    def export_result(
        self,
        result: Optional[CalibrationResult] = None,
        filepath: str = "calibration_result.json",
    ) -> str:
        """将校准结果导出为 JSON 文件。

        Args:
            result: 校准结果。如果为 None，使用当前引擎状态。
            filepath: 输出文件路径。

        Returns:
            导出文件的绝对路径。

        Raises:
            IOError: 如果写入文件失败。
        """
        if result is None:
            result = self.get_result()

        # 计算质量评分
        result.quality_score = self.estimate_quality(result)

        # 构建导出数据
        export_data = {
            "version": "1.0",
            "generator": "CalibDisplay CalibrationEngine",
            "result": result.to_dict(),
            "engine_state": {
                "brightness": self._brightness,
                "contrast": self._contrast,
                "color_temperature": self._color_temperature,
                "white_point_xy": list(self._white_point_xy),
                "gamma_r": self._gamma_r,
                "gamma_g": self._gamma_g,
                "gamma_b": self._gamma_b,
                "color_balance_r": self._color_balance_r,
                "color_balance_g": self._color_balance_g,
                "color_balance_b": self._color_balance_b,
                "verification_passed": self._verification_passed,
                "verification_delta_e": self._verification_delta_e,
                "target_color_space": self.target_color_space,
            },
        }

        filepath = Path(filepath).resolve()
        filepath.parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)

        return str(filepath)

    def import_result(self, filepath: str) -> CalibrationResult:
        """从 JSON 文件导入校准结果。

        导入后会更新引擎内部状态以匹配导入的结果。

        Args:
            filepath: JSON 文件路径。

        Returns:
            导入的 CalibrationResult 实例。

        Raises:
            FileNotFoundError: 如果文件不存在。
            ValueError: 如果文件格式无效。
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"校准结果文件不存在: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        # 解析校准结果
        result_data = data.get("result", data)
        result = CalibrationResult.from_dict(result_data)

        # 恢复引擎状态
        engine_state = data.get("engine_state", {})
        if engine_state:
            self._brightness = engine_state.get("brightness", 0.5)
            self._contrast = engine_state.get("contrast", 0.5)
            self._color_temperature = engine_state.get("color_temperature", 6504.0)
            wp = engine_state.get("white_point_xy", [0.3127, 0.3290])
            self._white_point_xy = tuple(wp)
            self._gamma_r = engine_state.get("gamma_r", 2.2)
            self._gamma_g = engine_state.get("gamma_g", 2.2)
            self._gamma_b = engine_state.get("gamma_b", 2.2)
            self._color_balance_r = engine_state.get("color_balance_r", 1.0)
            self._color_balance_g = engine_state.get("color_balance_g", 1.0)
            self._color_balance_b = engine_state.get("color_balance_b", 1.0)
            self._verification_passed = engine_state.get("verification_passed", False)
            self._verification_delta_e = engine_state.get("verification_delta_e", 0.0)
            self.target_color_space = engine_state.get(
                "target_color_space", result.target_color_space
            )

        return result

    # ──────────────────────────────────────────
    # 辅助方法
    # ──────────────────────────────────────────

    def get_color_temperature_presets(self) -> Dict[str, float]:
        """获取可用的色温预设列表。

        Returns:
            预设名称到色温值的映射字典。
        """
        return dict(_COLOR_TEMPERATURE_PRESETS)

    def get_step_summary(self) -> str:
        """获取当前校准进度的摘要文本。

        Returns:
            包含各步骤状态信息的字符串。
        """
        lines = [
            "CalibDisplay 校准进度",
            "=" * 40,
            f"目标色彩空间: {self.target_color_space}",
            f"进度: {self.progress:.0%}",
            "",
        ]

        for i, step in enumerate(self._steps):
            marker = " > " if i == self._current_step_index else "   "
            if i < self._current_step_index:
                status = "[已完成]"
            elif i == self._current_step_index:
                status = "[当前]"
            else:
                status = "[待处理]"

            lines.append(f"{marker} 步骤 {step.index}: {step.description} {status}")

        # 当前步骤的详细参数
        lines.append("")
        lines.append("当前参数:")
        lines.append(f"  色温: {self._color_temperature:.0f}K")
        lines.append(f"  白点 xy: ({self._white_point_xy[0]:.4f}, {self._white_point_xy[1]:.4f})")
        lines.append(f"  Gamma R/G/B: ({self._gamma_r:.2f}, {self._gamma_g:.2f}, {self._gamma_b:.2f})")
        lines.append(f"  色彩平衡 R/G/B: ({self._color_balance_r:.2f}, {self._color_balance_g:.2f}, {self._color_balance_b:.2f})")

        return "\n".join(lines)

    def __repr__(self) -> str:
        return (
            f"CalibrationEngine("
            f"step={self.current_step.description}, "
            f"progress={self.progress:.0%}, "
            f"target={self.target_color_space!r})"
        )
