"""
多显示器色彩校正模块。

提供多显示器环境下的色彩匹配和校正功能，包括：
- DisplayMatchResult 数据类：显示器匹配结果
- MultiDisplayCorrection 类：
  - 分析所有显示器的色彩特性
  - 计算源显示器到目标显示器的色彩校正参数
  - 生成 ICC Profile 使源显示器匹配目标显示器
  - 批量匹配多个显示器到参考显示器
  - 验证两个显示器之间的色彩匹配程度

本模块依赖 calibdisplay.core 中的 color_math、color_space、gamma、icc_profile 子模块，
以及 calibdisplay.core.display_manager 中的 DisplayInfo。

使用示例::

    from calibdisplay.core.multi_display_correction import MultiDisplayCorrection
    from calibdisplay.core.display_manager import DisplayManager

    # 检测显示器
    manager = DisplayManager()
    displays = manager.detect_displays()

    # 创建多显示器校正器
    corrector = MultiDisplayCorrection()

    # 分析显示器色彩特性
    analysis = corrector.analyze_displays(displays)

    # 将所有显示器匹配到参考显示器
    results = corrector.batch_match(displays, reference_display=displays[0])

    # 验证匹配效果
    match_quality = corrector.verify_match(displays[0], displays[1])
    print(f"匹配质量: {match_quality:.1%}")
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


# ══════════════════════════════════════════════
# 数据类型定义
# ══════════════════════════════════════════════


@dataclass
class DisplayMatchResult:
    """显示器匹配结果数据类。

    描述将源显示器校正到目标显示器色彩特性的结果。

    Attributes:
        source_display: 源显示器名称。
        target_display: 目标显示器名称。
        correction_profile_path: 生成的校正 ICC Profile 文件路径。
        match_quality: 匹配质量评分 (0.0-1.0)，1.0 表示完美匹配。
        white_point_correction: 白点校正参数 (delta_x, delta_y)。
        gamma_correction: Gamma 校正参数 (delta_r, delta_g, delta_b)。
        primaries_correction: 三原色校正参数。
        average_delta_e: 校正后的平均 Delta E 估算值。
        timestamp: 校正时间戳。
    """

    source_display: str = ""
    target_display: str = ""
    correction_profile_path: Optional[str] = None
    match_quality: float = 0.0
    white_point_correction: Tuple[float, float] = (0.0, 0.0)
    gamma_correction: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    primaries_correction: Optional[
        Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]
    ] = None
    average_delta_e: float = 0.0
    timestamp: float = 0.0

    def __post_init__(self) -> None:
        """初始化后处理，确保时间戳已设置。"""
        if self.timestamp == 0.0:
            self.timestamp = time.time()

    def to_dict(self) -> Dict[str, Any]:
        """将匹配结果序列化为字典。

        Returns:
            包含所有匹配参数的字典。
        """
        return {
            "source_display": self.source_display,
            "target_display": self.target_display,
            "correction_profile_path": self.correction_profile_path,
            "match_quality": self.match_quality,
            "white_point_correction": list(self.white_point_correction),
            "gamma_correction": list(self.gamma_correction),
            "primaries_correction": (
                [list(p) for p in self.primaries_correction]
                if self.primaries_correction else None
            ),
            "average_delta_e": self.average_delta_e,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> DisplayMatchResult:
        """从字典反序列化匹配结果。

        Args:
            data: 包含匹配参数的字典。

        Returns:
            DisplayMatchResult 实例。
        """
        wp_corr = data.get("white_point_correction", (0.0, 0.0))
        if isinstance(wp_corr, list):
            wp_corr = tuple(wp_corr)

        gamma_corr = data.get("gamma_correction", (0.0, 0.0, 0.0))
        if isinstance(gamma_corr, list):
            gamma_corr = tuple(gamma_corr)

        prim_corr = data.get("primaries_correction")
        if prim_corr is not None and isinstance(prim_corr, list):
            prim_corr = tuple(tuple(p) for p in prim_corr)

        return cls(
            source_display=data.get("source_display", ""),
            target_display=data.get("target_display", ""),
            correction_profile_path=data.get("correction_profile_path"),
            match_quality=float(data.get("match_quality", 0.0)),
            white_point_correction=wp_corr,
            gamma_correction=gamma_corr,
            primaries_correction=prim_corr,
            average_delta_e=float(data.get("average_delta_e", 0.0)),
            timestamp=float(data.get("timestamp", 0.0)),
        )

    def __repr__(self) -> str:
        return (
            f"DisplayMatchResult("
            f"{self.source_display!r} -> {self.target_display!r}, "
            f"quality={self.match_quality:.1%}, "
            f"avg_dE={self.average_delta_e:.2f})"
        )


@dataclass
class DisplayAnalysis:
    """单个显示器的色彩特性分析结果。

    Attributes:
        display_name: 显示器名称。
        white_point_xy: 白点 CIE xy 色度坐标。
        color_temperature: 相关色温（Kelvin）。
        gamma: Gamma 值。
        primaries_xy: 三原色 CIE xy 色度坐标。
        gamut_volume: 色域体积估算值。
        color_space_match: 最匹配的标准色彩空间名称。
        color_space_match_score: 与最匹配标准色彩空间的匹配度。
    """

    display_name: str = ""
    white_point_xy: Optional[Tuple[float, float]] = None
    color_temperature: Optional[float] = None
    gamma: Optional[float] = None
    primaries_xy: Optional[
        Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]
    ] = None
    gamut_volume: float = 0.0
    color_space_match: str = ""
    color_space_match_score: float = 0.0

    def __repr__(self) -> str:
        return (
            f"DisplayAnalysis("
            f"name={self.display_name!r}, "
            f"cct={self.color_temperature}, "
            f"gamma={self.gamma})"
        )


# ══════════════════════════════════════════════
# 多显示器色彩校正器
# ══════════════════════════════════════════════


class MultiDisplayCorrection:
    """多显示器色彩校正器。

    提供多显示器环境下的色彩匹配功能。通过分析各显示器的
    色彩特性（白点、Gamma、三原色），计算校正参数并生成
    ICC Profile，使多个显示器之间的色彩表现尽可能一致。

    核心功能：
    - 分析显示器的色彩特性（白点、色温、Gamma、色域）
    - 计算源到目标的色彩校正矩阵
    - 生成校正 ICC Profile
    - 批量匹配多个显示器到参考显示器
    - 验证匹配效果（Delta E 估算）

    使用示例::

        corrector = MultiDisplayCorrection()

        # 分析显示器
        analyses = corrector.analyze_displays(displays)
        for a in analyses:
            print(f"{a.display_name}: {a.color_temperature}K, gamma={a.gamma}")

        # 计算校正
        correction = corrector.compute_correction(displays[0], displays[1])

        # 生成匹配 Profile
        profile_path = corrector.generate_match_profile(displays[0], displays[1])

        # 批量匹配
        results = corrector.batch_match(displays, reference_display=displays[0])
    """

    def __init__(self) -> None:
        """初始化多显示器色彩校正器。"""
        self._analysis_cache: Dict[str, DisplayAnalysis] = {}

    # ──────────────────────────────────────────
    # 显示器分析
    # ──────────────────────────────────────────

    def analyze_displays(
        self,
        display_infos: List[Any],
    ) -> List[DisplayAnalysis]:
        """分析所有显示器的色彩特性。

        从 DisplayInfo 中提取颜色特性信息，计算色温、
        色域体积等派生参数，并找到最匹配的标准色彩空间。

        Args:
            display_infos: DisplayInfo 对象列表。

        Returns:
            DisplayAnalysis 对象列表，与输入顺序对应。
        """
        analyses: List[DisplayAnalysis] = []

        for display in display_infos:
            analysis = self._analyze_single_display(display)
            analyses.append(analysis)
            self._analysis_cache[display.name] = analysis

        return analyses

    def _analyze_single_display(self, display: Any) -> DisplayAnalysis:
        """分析单个显示器的色彩特性。

        Args:
            display: DisplayInfo 对象。

        Returns:
            DisplayAnalysis 分析结果。
        """
        analysis = DisplayAnalysis(display_name=display.name)

        # 提取白点
        wp_xy = display.white_point_xy
        if wp_xy is not None:
            analysis.white_point_xy = wp_xy

            # 计算色温
            try:
                from calibdisplay.core.color_math import xy_to_cct
                analysis.color_temperature = xy_to_cct(wp_xy)
            except Exception:
                analysis.color_temperature = None

        # 提取 Gamma
        gamma = display.gamma_from_edid
        if gamma is not None:
            analysis.gamma = gamma

        # 提取三原色
        primaries = display.primaries_xy
        if primaries is not None:
            analysis.primaries_xy = primaries

            # 计算色域体积
            analysis.gamut_volume = self._estimate_gamut_volume(primaries)

        # 找到最匹配的标准色彩空间
        analysis.color_space_match, analysis.color_space_match_score = (
            self._find_best_matching_color_space(analysis)
        )

        return analysis

    def _estimate_gamut_volume(
        self,
        primaries_xy: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    ) -> float:
        """估算显示器的色域体积。

        使用三原色的色度坐标计算色域三角形面积作为
        色域大小的近似度量。

        Args:
            primaries_xy: 三原色的 CIE xy 色度坐标。

        Returns:
            色域面积估算值。
        """
        (rx, ry), (gx, gy), (bx, by) = primaries_xy

        # 使用鞋带公式计算色域三角形面积
        area = 0.5 * abs(
            rx * (gy - by) + gx * (by - ry) + bx * (ry - gy)
        )

        return area

    def _find_best_matching_color_space(
        self,
        analysis: DisplayAnalysis,
    ) -> Tuple[str, float]:
        """找到与显示器最匹配的标准色彩空间。

        通过比较白点、三原色和 Gamma 值，计算与各标准
        色彩空间的匹配度评分。

        Args:
            analysis: 显示器分析结果。

        Returns:
            (色彩空间名称, 匹配度评分) 元组。
        """
        from calibdisplay.core.color_space import COLOR_SPACES

        best_name = "Unknown"
        best_score = 0.0

        for name, cs in COLOR_SPACES.items():
            score = self._compute_color_space_match_score(analysis, cs)
            if score > best_score:
                best_score = score
                best_name = cs.name

        return best_name, best_score

    def _compute_color_space_match_score(
        self,
        analysis: DisplayAnalysis,
        color_space: Any,
    ) -> float:
        """计算显示器与标准色彩空间的匹配度评分。

        评分因素：
        - 白点匹配度：权重 30%
        - 三原色匹配度：权重 50%
        - Gamma 匹配度：权重 20%

        Args:
            analysis: 显示器分析结果。
            color_space: ColorSpace 对象。

        Returns:
            匹配度评分，范围 [0.0, 1.0]。
        """
        scores: List[float] = []
        weights: List[float] = []

        # 白点匹配度
        if analysis.white_point_xy is not None:
            dx = analysis.white_point_xy[0] - color_space.white_point.x
            dy = analysis.white_point_xy[1] - color_space.white_point.y
            distance = math.sqrt(dx * dx + dy * dy)
            wp_score = max(0.0, 1.0 - distance / 0.05)
            scores.append(wp_score)
            weights.append(0.3)

        # 三原色匹配度
        if analysis.primaries_xy is not None:
            src_primaries = analysis.primaries_xy
            tgt_primaries = (
                color_space.primaries.red,
                color_space.primaries.green,
                color_space.primaries.blue,
            )

            total_distance = 0.0
            n_points = 0
            for (sx, sy), (tx, ty) in zip(src_primaries, tgt_primaries):
                d = math.sqrt((sx - tx) ** 2 + (sy - ty) ** 2)
                total_distance += d
                n_points += 1

            avg_distance = total_distance / n_points if n_points > 0 else 0.0
            prim_score = max(0.0, 1.0 - avg_distance / 0.03)
            scores.append(prim_score)
            weights.append(0.5)

        # Gamma 匹配度
        if analysis.gamma is not None:
            ref_gamma = color_space.gamma.effective_gamma(0.5)
            gamma_diff = abs(analysis.gamma - ref_gamma)
            gamma_score = max(0.0, 1.0 - gamma_diff / 0.5)
            scores.append(gamma_score)
            weights.append(0.2)

        if not scores:
            return 0.0

        # 加权平均
        total_weight = sum(weights)
        if total_weight == 0:
            return 0.0

        return sum(s * w for s, w in zip(scores, weights)) / total_weight

    # ──────────────────────────────────────────
    # 色彩校正计算
    # ──────────────────────────────────────────

    def compute_correction(
        self,
        source_display: Any,
        target_display: Any,
    ) -> Dict[str, Any]:
        """计算源显示器到目标显示器的色彩校正参数。

        分析两个显示器的色彩特性差异，计算所需的校正参数，
        包括白点偏移、Gamma 调整和三原色校正矩阵。

        Args:
            source_display: 源显示器（需要校正的显示器）的 DisplayInfo。
            target_display: 目标显示器（参考显示器）的 DisplayInfo。

        Returns:
            包含校正参数的字典：
            - 'white_point_correction': 白点校正 (delta_x, delta_y)
            - 'gamma_correction': Gamma 校正 (delta_r, delta_g, delta_b)
            - 'primaries_correction': 三原色校正
            - 'correction_matrix': 3x3 色彩校正矩阵
            - 'quality_estimate': 校正后质量估算

        Raises:
            ValueError: 如果显示器缺少必要的颜色特性信息。
        """
        # 获取或计算分析结果
        src_analysis = self._get_or_analyze(source_display)
        tgt_analysis = self._get_or_analyze(target_display)

        correction: Dict[str, Any] = {}

        # 1. 白点校正
        if src_analysis.white_point_xy and tgt_analysis.white_point_xy:
            wp_correction = (
                tgt_analysis.white_point_xy[0] - src_analysis.white_point_xy[0],
                tgt_analysis.white_point_xy[1] - src_analysis.white_point_xy[1],
            )
            correction["white_point_correction"] = wp_correction

            # 计算色适应变换矩阵
            try:
                from calibdisplay.core.color_math import chromatic_adaptation_matrix
                from calibdisplay.core.color_space import WhitePoint

                src_wp = WhitePoint(
                    name="Source",
                    x=src_analysis.white_point_xy[0],
                    y=src_analysis.white_point_xy[1],
                )
                tgt_wp = WhitePoint(
                    name="Target",
                    x=tgt_analysis.white_point_xy[0],
                    y=tgt_analysis.white_point_xy[1],
                )

                adaptation_matrix = chromatic_adaptation_matrix(src_wp, tgt_wp)
                correction["adaptation_matrix"] = adaptation_matrix
            except Exception as e:
                correction["adaptation_matrix_error"] = str(e)

        # 2. Gamma 校正
        src_gamma = src_analysis.gamma or 2.2
        tgt_gamma = tgt_analysis.gamma or 2.2
        gamma_correction = (
            tgt_gamma - src_gamma,
            tgt_gamma - src_gamma,
            tgt_gamma - src_gamma,
        )
        correction["gamma_correction"] = gamma_correction
        correction["source_gamma"] = src_gamma
        correction["target_gamma"] = tgt_gamma

        # 3. 三原色校正
        if src_analysis.primaries_xy and tgt_analysis.primaries_xy:
            src_prim = src_analysis.primaries_xy
            tgt_prim = tgt_analysis.primaries_xy

            primaries_correction = (
                (tgt_prim[0][0] - src_prim[0][0], tgt_prim[0][1] - src_prim[0][1]),
                (tgt_prim[1][0] - src_prim[1][0], tgt_prim[1][1] - src_prim[1][1]),
                (tgt_prim[2][0] - src_prim[2][0], tgt_prim[2][1] - src_prim[2][1]),
            )
            correction["primaries_correction"] = primaries_correction

            # 计算完整的 3x3 色彩校正矩阵
            try:
                correction_matrix = self._compute_correction_matrix(
                    src_prim, tgt_prim,
                    src_analysis.white_point_xy,
                    tgt_analysis.white_point_xy,
                )
                correction["correction_matrix"] = correction_matrix
            except Exception as e:
                correction["correction_matrix_error"] = str(e)

        # 4. 质量估算
        correction["quality_estimate"] = self._estimate_correction_quality(
            src_analysis, tgt_analysis, correction
        )

        return correction

    def _compute_correction_matrix(
        self,
        src_primaries: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
        tgt_primaries: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
        src_wp: Optional[Tuple[float, float]] = None,
        tgt_wp: Optional[Tuple[float, float]] = None,
    ) -> np.ndarray:
        """计算从源色彩空间到目标色彩空间的 3x3 校正矩阵。

        通过求解线性方程组，找到将源三原色映射到目标三原色的矩阵。

        Args:
            src_primaries: 源三原色 xy 坐标。
            tgt_primaries: 目标三原色 xy 坐标。
            src_wp: 源白点 xy 坐标。
            tgt_wp: 目标白点 xy 坐标。

        Returns:
            3x3 的色彩校正矩阵。
        """
        from calibdisplay.core.color_space import WhitePoint, ColorSpace, Primaries
        from calibdisplay.core.gamma import GammaCurve

        # 创建源和目标色彩空间
        src_wp_obj = WhitePoint(
            name="Source",
            x=src_wp[0] if src_wp else 0.3127,
            y=src_wp[1] if src_wp else 0.3290,
        )
        tgt_wp_obj = WhitePoint(
            name="Target",
            x=tgt_wp[0] if tgt_wp else 0.3127,
            y=tgt_wp[1] if tgt_wp else 0.3290,
        )

        src_cs = ColorSpace(
            name="Source",
            primaries=Primaries(
                red=src_primaries[0],
                green=src_primaries[1],
                blue=src_primaries[2],
            ),
            white_point=src_wp_obj,
            gamma=GammaCurve.simple_gamma(2.2),
        )

        tgt_cs = ColorSpace(
            name="Target",
            primaries=Primaries(
                red=tgt_primaries[0],
                green=tgt_primaries[1],
                blue=tgt_primaries[2],
            ),
            white_point=tgt_wp_obj,
            gamma=GammaCurve.simple_gamma(2.2),
        )

        # 计算转换矩阵：RGB_src -> XYZ -> RGB_tgt
        # M = M_xyz_to_rgb_tgt @ M_rgb_to_xyz_src
        m_src_to_xyz = src_cs.rgb_to_xyz_matrix
        m_xyz_to_tgt = tgt_cs.xyz_to_rgb_matrix

        # 如果白点不同，需要色适应
        if src_wp is not None and tgt_wp is not None:
            try:
                from calibdisplay.core.color_math import chromatic_adaptation_matrix
                adaptation = chromatic_adaptation_matrix(src_wp_obj, tgt_wp_obj)
                correction_matrix = m_xyz_to_tgt @ adaptation @ m_src_to_xyz
            except Exception:
                correction_matrix = m_xyz_to_tgt @ m_src_to_xyz
        else:
            correction_matrix = m_xyz_to_tgt @ m_src_to_xyz

        return correction_matrix

    def _estimate_correction_quality(
        self,
        src_analysis: DisplayAnalysis,
        tgt_analysis: DisplayAnalysis,
        correction: Dict[str, Any],
    ) -> float:
        """估算校正后的匹配质量。

        基于校正参数的大小和方向估算校正后的 Delta E。

        Args:
            src_analysis: 源显示器分析结果。
            tgt_analysis: 目标显示器分析结果。
            correction: 校正参数字典。

        Returns:
            匹配质量评分，范围 [0.0, 1.0]。
        """
        score = 1.0

        # 白点校正幅度
        wp_corr = correction.get("white_point_correction", (0.0, 0.0))
        wp_magnitude = math.sqrt(wp_corr[0] ** 2 + wp_corr[1] ** 2)
        wp_penalty = min(1.0, wp_magnitude / 0.05)
        score *= (1.0 - wp_penalty * 0.3)

        # Gamma 校正幅度
        gamma_corr = correction.get("gamma_correction", (0.0, 0.0, 0.0))
        avg_gamma_correction = sum(abs(g) for g in gamma_corr) / 3.0
        gamma_penalty = min(1.0, avg_gamma_correction / 0.5)
        score *= (1.0 - gamma_penalty * 0.2)

        # 三原色校正幅度
        prim_corr = correction.get("primaries_correction")
        if prim_corr is not None:
            total_prim_distance = 0.0
            for (dx, dy) in prim_corr:
                total_prim_distance += math.sqrt(dx ** 2 + dy ** 2)
            avg_prim_distance = total_prim_distance / 3.0
            prim_penalty = min(1.0, avg_prim_distance / 0.03)
            score *= (1.0 - prim_penalty * 0.3)

        # 色域差异惩罚
        if src_analysis.primaries_xy and tgt_analysis.primaries_xy:
            src_volume = src_analysis.gamut_volume
            tgt_volume = tgt_analysis.gamut_volume
            if tgt_volume > 0:
                volume_ratio = src_volume / tgt_volume
                if volume_ratio > 1.0:
                    # 源色域大于目标色域，需要裁剪
                    gamut_penalty = min(0.2, (volume_ratio - 1.0) * 2.0)
                    score *= (1.0 - gamut_penalty)
                elif volume_ratio < 0.8:
                    # 源色域明显小于目标色域
                    gamut_penalty = min(0.2, (0.8 - volume_ratio) * 0.5)
                    score *= (1.0 - gamut_penalty)

        return max(0.0, min(1.0, score))

    # ──────────────────────────────────────────
    # ICC Profile 生成
    # ──────────────────────────────────────────

    def generate_match_profile(
        self,
        source_display: Any,
        target_display: Any,
        output_path: Optional[str] = None,
    ) -> str:
        """生成使源显示器匹配目标显示器的 ICC Profile。

        使用校正参数创建 ICC Profile，安装到源显示器后，
        其色彩输出将尽可能接近目标显示器。

        Args:
            source_display: 源显示器的 DisplayInfo。
            target_display: 目标显示器的 DisplayInfo。
            output_path: 输出文件路径。如果为 None，自动生成路径。

        Returns:
            生成的 ICC Profile 文件路径。

        Raises:
            ValueError: 如果缺少必要的颜色特性信息。
            RuntimeError: 如果 Profile 生成失败。
        """
        from calibdisplay.core.icc_profile import ICCProfile, ICCVersion

        # 计算校正参数
        correction = self.compute_correction(source_display, target_display)

        # 确定输出路径
        if output_path is None:
            timestamp_str = time.strftime("%Y%m%d_%H%M%S")
            safe_source = source_display.name.replace(" ", "_").replace("/", "_")
            safe_target = target_display.name.replace(" ", "_").replace("/", "_")
            output_path = f"correction_{safe_source}_to_{safe_target}_{timestamp_str}.icc"

        # 获取目标显示器的参数作为 Profile 参数
        tgt_analysis = self._get_or_analyze(target_display)

        # 白点
        if tgt_analysis.white_point_xy is None:
            raise ValueError("目标显示器缺少白点信息，无法生成校正 Profile")
        white_point = tgt_analysis.white_point_xy

        # 三原色
        if tgt_analysis.primaries_xy is None:
            # 回退到 sRGB 三原色
            primaries_red = (0.6400, 0.3300)
            primaries_green = (0.3000, 0.6000)
            primaries_blue = (0.1500, 0.0600)
        else:
            primaries_red = tgt_analysis.primaries_xy[0]
            primaries_green = tgt_analysis.primaries_xy[1]
            primaries_blue = tgt_analysis.primaries_xy[2]

        # Gamma
        target_gamma = tgt_analysis.gamma or 2.2

        # 构建 TRC 数据
        n_points = 256
        inputs = np.linspace(0.0, 1.0, n_points)
        trc = np.power(inputs, target_gamma)

        # 色温
        color_temp = tgt_analysis.color_temperature or 6504.0

        # 描述信息
        description = (
            f"CalibDisplay Correction: "
            f"{source_display.name} -> {target_display.name} "
            f"({color_temp:.0f}K, gamma {target_gamma:.2f})"
        )

        try:
            profile = ICCProfile.from_calibration(
                red_trc=trc,
                green_trc=trc,
                blue_trc=trc,
                color_temperature=color_temp,
                primaries_red=primaries_red,
                primaries_green=primaries_green,
                primaries_blue=primaries_blue,
                description=description,
                copyright="CalibDisplay",
                version=ICCVersion.V4,
            )

            profile.save(output_path)
            return output_path

        except Exception as e:
            raise RuntimeError(f"生成校正 ICC Profile 失败: {e}")

    # ──────────────────────────────────────────
    # 批量匹配
    # ──────────────────────────────────────────

    def batch_match(
        self,
        displays: List[Any],
        reference_display: Any,
        output_dir: Optional[str] = None,
    ) -> List[DisplayMatchResult]:
        """将所有显示器批量匹配到参考显示器。

        对每个非参考显示器计算校正参数并生成 ICC Profile，
        使其色彩表现尽可能接近参考显示器。

        Args:
            displays: 所有显示器的 DisplayInfo 列表。
            reference_display: 参考显示器的 DisplayInfo。
            output_dir: Profile 输出目录。如果为 None，使用当前目录。

        Returns:
            DisplayMatchResult 列表，包含每个显示器的匹配结果。
            参考显示器自身的匹配结果中 match_quality 为 1.0。
        """
        if output_dir is not None:
            Path(output_dir).mkdir(parents=True, exist_ok=True)

        results: List[DisplayMatchResult] = []

        for display in displays:
            if display.name == reference_display.name:
                # 参考显示器自身
                result = DisplayMatchResult(
                    source_display=display.name,
                    target_display=reference_display.name,
                    match_quality=1.0,
                    average_delta_e=0.0,
                )
            else:
                # 计算校正
                correction = self.compute_correction(display, reference_display)

                # 生成 Profile
                try:
                    if output_dir:
                        safe_name = display.name.replace(" ", "_").replace("/", "_")
                        profile_path = str(
                            Path(output_dir) / f"correction_{safe_name}.icc"
                        )
                    else:
                        profile_path = None

                    actual_path = self.generate_match_profile(
                        display, reference_display, output_path=profile_path
                    )

                    # 估算匹配后的 Delta E
                    avg_de = self._estimate_match_delta_e(
                        display, reference_display, correction
                    )

                    quality = correction.get("quality_estimate", 0.0)

                    result = DisplayMatchResult(
                        source_display=display.name,
                        target_display=reference_display.name,
                        correction_profile_path=actual_path,
                        match_quality=quality,
                        white_point_correction=tuple(
                            correction.get("white_point_correction", (0.0, 0.0))
                        ),
                        gamma_correction=tuple(
                            correction.get("gamma_correction", (0.0, 0.0, 0.0))
                        ),
                        primaries_correction=correction.get("primaries_correction"),
                        average_delta_e=avg_de,
                    )
                except Exception as e:
                    result = DisplayMatchResult(
                        source_display=display.name,
                        target_display=reference_display.name,
                        match_quality=0.0,
                    )

            results.append(result)

        return results

    # ──────────────────────────────────────────
    # 匹配验证
    # ──────────────────────────────────────────

    def verify_match(
        self,
        display1: Any,
        display2: Any,
    ) -> float:
        """验证两个显示器之间的色彩匹配程度。

        通过比较两个显示器的色彩特性，估算安装校正 Profile 后
        的色彩匹配质量。返回 0.0-1.0 之间的评分。

        评分标准：
        - 1.0: 完美匹配
        - 0.9+: 优秀（Delta E < 1）
        - 0.8+: 良好（Delta E < 2）
        - 0.6+: 一般（Delta E < 3）
        - < 0.6: 较差（Delta E > 3）

        Args:
            display1: 第一个显示器的 DisplayInfo。
            display2: 第二个显示器的 DisplayInfo。

        Returns:
            匹配度评分，范围 [0.0, 1.0]。
        """
        analysis1 = self._get_or_analyze(display1)
        analysis2 = self._get_or_analyze(display2)

        # 计算综合匹配度
        score = 1.0
        factors_used = 0

        # 1. 白点匹配度
        if analysis1.white_point_xy and analysis2.white_point_xy:
            dx = analysis1.white_point_xy[0] - analysis2.white_point_xy[0]
            dy = analysis1.white_point_xy[1] - analysis2.white_point_xy[1]
            wp_distance = math.sqrt(dx * dx + dy * dy)
            wp_score = max(0.0, 1.0 - wp_distance / 0.03)
            score *= wp_score
            factors_used += 1

        # 2. Gamma 匹配度
        g1 = analysis1.gamma or 2.2
        g2 = analysis2.gamma or 2.2
        gamma_diff = abs(g1 - g2)
        gamma_score = max(0.0, 1.0 - gamma_diff / 0.3)
        score *= gamma_score
        factors_used += 1

        # 3. 三原色匹配度
        if analysis1.primaries_xy and analysis2.primaries_xy:
            total_distance = 0.0
            for (x1, y1), (x2, y2) in zip(
                analysis1.primaries_xy, analysis2.primaries_xy
            ):
                total_distance += math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)
            avg_distance = total_distance / 3.0
            prim_score = max(0.0, 1.0 - avg_distance / 0.02)
            score *= prim_score
            factors_used += 1

        # 4. 色域大小匹配度
        if analysis1.gamut_volume > 0 and analysis2.gamut_volume > 0:
            volume_ratio = min(analysis1.gamut_volume, analysis2.gamut_volume) / max(
                analysis1.gamut_volume, analysis2.gamut_volume
            )
            score *= volume_ratio
            factors_used += 1

        # 如果没有足够的因素，返回中等评分
        if factors_used == 0:
            return 0.5

        return max(0.0, min(1.0, score))

    def _estimate_match_delta_e(
        self,
        source_display: Any,
        target_display: Any,
        correction: Dict[str, Any],
    ) -> float:
        """估算校正后的平均 Delta E 值。

        使用一组代表性颜色，模拟校正前后的色差。

        Args:
            source_display: 源显示器。
            target_display: 目标显示器。
            correction: 校正参数。

        Returns:
            估算的平均 Delta E 2000 值。
        """
        try:
            from calibdisplay.core.color_math import (
                delta_e_2000,
                xyz_to_lab,
                rgb_to_xyz,
            )
            from calibdisplay.core.color_space import COLOR_SPACE_SRGB

            # 使用一组代表性颜色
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
            ])

            wp_xyz = np.array(COLOR_SPACE_SRGB.white_point.xyz)

            # 目标 Lab 值
            target_xyz = rgb_to_xyz(test_colors, COLOR_SPACE_SRGB)
            target_lab = xyz_to_lab(target_xyz, wp_xyz)

            # 应用校正矩阵
            correction_matrix = correction.get("correction_matrix")
            if correction_matrix is not None:
                corrected_rgb = np.zeros_like(test_colors)
                for i, rgb in enumerate(test_colors):
                    corrected_rgb[i] = correction_matrix @ rgb
                corrected_rgb = np.clip(corrected_rgb, 0.0, 1.0)
            else:
                corrected_rgb = test_colors.copy()

            # 转换为 Lab
            corrected_xyz = rgb_to_xyz(corrected_rgb, COLOR_SPACE_SRGB)
            corrected_lab = xyz_to_lab(corrected_xyz, wp_xyz)

            # 计算 Delta E
            delta_es = delta_e_2000(target_lab, corrected_lab)
            if np.isscalar(delta_es):
                return float(delta_es)
            return float(np.mean(delta_es))

        except Exception:
            # 回退：基于校正参数估算
            quality = correction.get("quality_estimate", 0.5)
            return max(0.0, (1.0 - quality) * 10.0)

    # ──────────────────────────────────────────
    # 辅助方法
    # ──────────────────────────────────────────

    def _get_or_analyze(self, display: Any) -> DisplayAnalysis:
        """获取缓存的显示器分析结果，或执行新的分析。

        Args:
            display: DisplayInfo 对象。

        Returns:
            DisplayAnalysis 分析结果。
        """
        if display.name in self._analysis_cache:
            return self._analysis_cache[display.name]

        analysis = self._analyze_single_display(display)
        self._analysis_cache[display.name] = analysis
        return analysis

    def clear_cache(self) -> None:
        """清除分析结果缓存。"""
        self._analysis_cache.clear()

    def get_analysis_summary(
        self,
        analyses: List[DisplayAnalysis],
    ) -> str:
        """生成多显示器分析结果的摘要文本。

        Args:
            analyses: DisplayAnalysis 列表。

        Returns:
            格式化的摘要字符串。
        """
        lines = [
            "多显示器色彩特性分析报告",
            "=" * 50,
            "",
        ]

        for i, a in enumerate(analyses):
            lines.append(f"显示器 {i + 1}: {a.display_name}")
            lines.append("-" * 40)

            if a.white_point_xy:
                lines.append(
                    f"  白点 xy: ({a.white_point_xy[0]:.4f}, {a.white_point_xy[1]:.4f})"
                )
            if a.color_temperature:
                lines.append(f"  色温: {a.color_temperature:.0f}K")
            if a.gamma:
                lines.append(f"  Gamma: {a.gamma:.2f}")
            if a.primaries_xy:
                lines.append(
                    f"  三原色: "
                    f"R({a.primaries_xy[0][0]:.4f}, {a.primaries_xy[0][1]:.4f}) "
                    f"G({a.primaries_xy[1][0]:.4f}, {a.primaries_xy[1][1]:.4f}) "
                    f"B({a.primaries_xy[2][0]:.4f}, {a.primaries_xy[2][1]:.4f})"
                )
            if a.gamut_volume > 0:
                lines.append(f"  色域面积: {a.gamut_volume:.6f}")
            if a.color_space_match:
                lines.append(
                    f"  最匹配色彩空间: {a.color_space_match} "
                    f"({a.color_space_match_score:.1%})"
                )

            lines.append("")

        # 显示器之间的匹配度
        if len(analyses) >= 2:
            lines.append("显示器间匹配度矩阵:")
            lines.append("-" * 40)

            header = f"  {'':>20s}"
            for a in analyses:
                short_name = a.display_name[:15]
                header += f" {short_name:>15s}"
            lines.append(header)

            for i, a1 in enumerate(analyses):
                row = f"  {a1.display_name[:20]:>20s}"
                for j, a2 in enumerate(analyses):
                    if i == j:
                        row += f" {'1.000':>15s}"
                    else:
                        match = self._compute_analysis_match(a1, a2)
                        row += f" {match:.3f:>15s}"
                lines.append(row)

        return "\n".join(lines)

    def _compute_analysis_match(
        self,
        analysis1: DisplayAnalysis,
        analysis2: DisplayAnalysis,
    ) -> float:
        """计算两个分析结果之间的匹配度。

        Args:
            analysis1: 第一个分析结果。
            analysis2: 第二个分析结果。

        Returns:
            匹配度评分，范围 [0.0, 1.0]。
        """
        score = 1.0

        if analysis1.white_point_xy and analysis2.white_point_xy:
            dx = analysis1.white_point_xy[0] - analysis2.white_point_xy[0]
            dy = analysis1.white_point_xy[1] - analysis2.white_point_xy[1]
            wp_distance = math.sqrt(dx * dx + dy * dy)
            score *= max(0.0, 1.0 - wp_distance / 0.03)

        g1 = analysis1.gamma or 2.2
        g2 = analysis2.gamma or 2.2
        gamma_diff = abs(g1 - g2)
        score *= max(0.0, 1.0 - gamma_diff / 0.3)

        if analysis1.primaries_xy and analysis2.primaries_xy:
            total_distance = 0.0
            for (x1, y1), (x2, y2) in zip(
                analysis1.primaries_xy, analysis2.primaries_xy
            ):
                total_distance += math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)
            avg_distance = total_distance / 3.0
            score *= max(0.0, 1.0 - avg_distance / 0.02)

        return max(0.0, min(1.0, score))

    def __repr__(self) -> str:
        return (
            f"MultiDisplayCorrection("
            f"cached_displays={len(self._analysis_cache)})"
        )
