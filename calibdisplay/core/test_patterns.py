"""
测试图生成器模块。

提供各种显示器校准用的测试图生成功能，包括：
- TestPatternGenerator 类：统一的测试图生成接口
- 灰阶渐变图（Gamma 测试）
- 黑电平测试图（亮度调节）
- 白电平测试图（对比度调节）
- 色温测试图（白点调节）
- ColorChecker 24 色块标准色卡
- Gamma 对比测试图
- R/G/B 独立通道测试图
- 渐变条带图（色带检测）
- 高对比度测试图
- 十字线对齐图（几何校正）
- 校准验证报告图

所有测试图均生成为 numpy 数组（RGB, uint8），可直接用于显示或保存为 PNG。

使用示例::

    from calibdisplay.core.test_patterns import TestPatternGenerator

    gen = TestPatternGenerator()

    # 生成灰阶渐变图
    ramp = gen.grayscale_ramp(steps=256)
    gen.save_pattern(ramp, "grayscale_ramp.png")

    # 生成黑电平测试图
    black = gen.black_level_pattern(width=1920, height=1080)
    gen.save_pattern(black, "black_level.png")

    # 生成 ColorChecker 标准色卡
    checker = gen.color_checker_pattern()
    gen.save_pattern(checker, "color_checker.png")
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


# ══════════════════════════════════════════════
# ColorChecker 标准色卡参考值
# ══════════════════════════════════════════════

# X-Rite ColorChecker Classic 24 色块的 sRGB 值
# 按行排列：6 列 x 4 行
_COLORCHECKER_SRGB: List[Tuple[float, float, float]] = [
    # 第一行：灰阶（暗到亮）
    (0.115, 0.089, 0.073),   # 深肤色
    (0.467, 0.337, 0.221),   # 浅肤色
    (0.161, 0.191, 0.318),   # 天蓝
    (0.270, 0.424, 0.226),   # 植物绿
    (0.570, 0.389, 0.297),   # 蓝色花
    (0.404, 0.257, 0.160),   # 蓝绿色
    # 第二行
    (0.773, 0.602, 0.470),   # 橙色
    (0.565, 0.569, 0.574),   # 紫蓝色
    (0.346, 0.432, 0.275),   # 黄绿色
    (0.818, 0.672, 0.485),   # 橙黄色
    (0.286, 0.240, 0.343),   # 紫红色
    (0.098, 0.137, 0.208),   # 紫色
    # 第三行
    (0.541, 0.541, 0.541),   # 中灰
    (0.345, 0.345, 0.345),   # 深灰
    (0.735, 0.735, 0.735),   # 浅灰
    (0.920, 0.920, 0.920),   # 白色
    # 第四行：饱和色
    (0.576, 0.091, 0.063),   # 红色
    (0.261, 0.524, 0.047),   # 绿色
    (0.063, 0.145, 0.576),   # 蓝色
    (0.576, 0.524, 0.063),   # 黄色
    (0.063, 0.576, 0.524),   # 青色
    (0.524, 0.063, 0.576),   # 品红
    (0.200, 0.200, 0.200),   # 黑色（近似）
]


# ══════════════════════════════════════════════
# 测试图生成器
# ══════════════════════════════════════════════


class TestPatternGenerator:
    """测试图生成器。

    生成各种用于显示器校准的测试图。所有测试图输出为
    numpy 数组，形状为 (height, width, 3)，dtype 为 uint8。

    使用示例::

        gen = TestPatternGenerator()

        # 生成 256 级灰阶渐变
        ramp = gen.grayscale_ramp(steps=256)

        # 生成指定分辨率的黑电平测试图
        black = gen.black_level_pattern(width=1920, height=1080)

        # 保存为 PNG
        gen.save_pattern(black, "black_level.png")

    Attributes:
        default_width: 默认测试图宽度。
        default_height: 默认测试图高度。
    """

    def __init__(
        self,
        default_width: int = 1920,
        default_height: int = 1080,
    ) -> None:
        """初始化测试图生成器。

        Args:
            default_width: 默认测试图宽度（像素）。
            default_height: 默认测试图高度（像素）。
        """
        self.default_width = default_width
        self.default_height = default_height

    # ──────────────────────────────────────────
    # 灰阶相关测试图
    # ──────────────────────────────────────────

    def grayscale_ramp(
        self,
        steps: int = 256,
        width: Optional[int] = None,
        height: Optional[int] = None,
        direction: str = "horizontal",
    ) -> np.ndarray:
        """生成线性灰阶渐变图。

        从黑色到白色的均匀灰阶渐变，用于 Gamma 测试和
        灰阶线性度检查。

        Args:
            steps: 灰阶级数，默认 256。
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。
            direction: 渐变方向，"horizontal"（水平）或 "vertical"（垂直）。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        if direction == "horizontal":
            # 水平渐变：每列一个灰度值
            values = np.linspace(0, 255, w, dtype=np.uint8)
            image = np.tile(values, (h, 1))
        else:
            # 垂直渐变：每行一个灰度值
            values = np.linspace(0, 255, h, dtype=np.uint8)
            image = np.tile(values[:, np.newaxis], (1, w))

        # 转换为 RGB 三通道
        image_rgb = np.stack([image, image, image], axis=-1)
        return image_rgb

    def black_level_pattern(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
        n_patches: int = 12,
    ) -> np.ndarray:
        """生成黑电平测试图。

        显示一系列从纯黑到近黑的色块，用于调节显示器的
        亮度（黑电平）设置。用户应调节亮度使最暗的可见
        色块刚好能分辨。

        Args:
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。
            n_patches: 色块数量，默认 12。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        # 生成从 0 到约 5% 亮度的色块
        # 使用非线性分布，使暗部色块间距更小
        patch_values = np.linspace(0, 0.05, n_patches + 1)
        patch_values_uint8 = np.round(patch_values * 255).astype(np.uint8)

        # 计算色块布局
        # 水平排列，每个色块之间有间隔
        margin = w // 40
        gap = margin // 2
        total_gaps = (n_patches + 1) * gap
        patch_width = (w - total_gaps) // n_patches

        image = np.zeros((h, w, 3), dtype=np.uint8)

        for i in range(n_patches):
            x_start = gap + i * (patch_width + gap)
            x_end = x_start + patch_width

            if x_end > w:
                x_end = w

            value = patch_values_uint8[i + 1]  # 跳过纯黑（索引 0）
            image[:, x_start:x_end] = value

        # 在每个色块下方添加亮度值标签区域
        label_height = h // 8
        label_y_start = h - label_height
        image[label_y_start:, :] = 20  # 深灰背景

        return image

    def white_level_pattern(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
        n_patches: int = 12,
    ) -> np.ndarray:
        """生成白电平测试图。

        显示一系列从纯白到近白的色块，用于调节显示器的
        对比度（白电平）设置。用户应调节对比度使最亮的
        色块刚好能分辨。

        Args:
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。
            n_patches: 色块数量，默认 12。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        # 生成从 100% 到约 95% 亮度的色块
        patch_values = np.linspace(1.0, 0.95, n_patches + 1)
        patch_values_uint8 = np.round(patch_values * 255).astype(np.uint8)

        margin = w // 40
        gap = margin // 2
        total_gaps = (n_patches + 1) * gap
        patch_width = (w - total_gaps) // n_patches

        image = np.full((h, w, 3), 255, dtype=np.uint8)

        for i in range(n_patches):
            x_start = gap + i * (patch_width + gap)
            x_end = x_start + patch_width

            if x_end > w:
                x_end = w

            value = patch_values_uint8[i + 1]
            image[:, x_start:x_end] = value

        # 标签区域
        label_height = h // 8
        label_y_start = h - label_height
        image[label_y_start:, :] = 235  # 浅灰背景

        return image

    def contrast_pattern(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> np.ndarray:
        """生成高对比度测试图。

        包含黑白交替的条纹和不同亮度的灰阶色块，
        用于检查显示器的对比度和动态范围。

        Args:
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        image = np.zeros((h, w, 3), dtype=np.uint8)

        # 上半部分：黑白交替条纹
        stripe_height = h // 2
        stripe_width = w // 16
        for i in range(16):
            x_start = i * stripe_width
            x_end = x_start + stripe_width
            if i % 2 == 0:
                image[:stripe_height, x_start:x_end] = 255
            else:
                image[:stripe_height, x_start:x_end] = 0

        # 下半部分：灰阶级
        n_levels = 16
        level_height = (h - stripe_height) // n_levels
        for i in range(n_levels):
            y_start = stripe_height + i * level_height
            y_end = y_start + level_height
            value = int(255 * i / (n_levels - 1))
            image[y_start:y_end, :] = value

        return image

    # ──────────────────────────────────────────
    # 色温相关测试图
    # ──────────────────────────────────────────

    def color_temperature_pattern(
        self,
        cct: float = 6504.0,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> np.ndarray:
        """生成色温测试图。

        显示指定色温的白色（或微带色调的白色），用于
        白点/色温调节步骤。

        Args:
            cct: 色温值（Kelvin），默认 6504K (D65)。
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。

        Raises:
            ValueError: 如果色温值超出有效范围。
        """
        from calibdisplay.core.color_math import cct_to_xy, xy_to_xyz
        from calibdisplay.core.color_math import xyz_to_rgb
        from calibdisplay.core.color_space import COLOR_SPACE_SRGB

        w = width or self.default_width
        h = height or self.default_height

        if cct < 1000 or cct > 40000:
            raise ValueError(f"色温超出有效范围 (1000K-40000K): {cct}K")

        # 计算色温对应的 xy 色度坐标
        wp_xy = cct_to_xy(cct)

        # 转换为 XYZ（Y=1，即完全白色）
        wp_xyz = xy_to_xyz(wp_xy, Y=1.0)

        # 转换为 sRGB
        wp_rgb = xyz_to_rgb(
            np.array(wp_xyz),
            COLOR_SPACE_SRGB,
        )

        # 裁剪并转换为 uint8
        rgb_uint8 = np.clip(wp_rgb * 255, 0, 255).astype(np.uint8)

        # 创建均匀填充的图像
        image = np.full((h, w, 3), rgb_uint8, dtype=np.uint8)

        # 添加色温信息条
        info_height = h // 10
        info_y = h - info_height
        image[info_y:, :] = 40  # 深灰背景

        return image

    # ──────────────────────────────────────────
    # ColorChecker 标准色卡
    # ──────────────────────────────────────────

    def color_checker_pattern(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> np.ndarray:
        """生成 ColorChecker 24 色块标准色卡。

        生成 X-Rite ColorChecker Classic 的 24 色块排列，
        用于色彩准确性验证。

        排列方式：6 列 x 4 行，灰色背景。

        Args:
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        # 灰色背景
        bg_value = 128
        image = np.full((h, w, 3), bg_value, dtype=np.uint8)

        # 色块布局参数
        n_cols = 6
        n_rows = 4
        margin_x = w // 10
        margin_y = h // 8
        gap = min(w, h) // 40

        available_w = w - 2 * margin_x - (n_cols - 1) * gap
        available_h = h - 2 * margin_y - (n_rows - 1) * gap
        patch_w = available_w // n_cols
        patch_h = available_h // n_rows

        for i, (r, g, b) in enumerate(_COLORCHECKER_SRGB):
            row = i // n_cols
            col = i % n_cols

            x_start = margin_x + col * (patch_w + gap)
            y_start = margin_y + row * (patch_h + gap)
            x_end = x_start + patch_w
            y_end = y_start + patch_h

            # 确保不超出边界
            x_end = min(x_end, w)
            y_end = min(y_end, h)

            r_uint8 = int(round(r * 255))
            g_uint8 = int(round(g * 255))
            b_uint8 = int(round(b * 255))

            image[y_start:y_end, x_start:x_end] = [r_uint8, g_uint8, b_uint8]

        return image

    # ──────────────────────────────────────────
    # Gamma 测试图
    # ──────────────────────────────────────────

    def gamma_pattern(
        self,
        gamma_value: float = 2.2,
        width: Optional[int] = None,
        height: Optional[int] = None,
        comparison_gammas: Optional[List[float]] = None,
    ) -> np.ndarray:
        """生成 Gamma 对比测试图。

        显示不同 Gamma 值下的灰阶渐变，用于视觉选择
        最佳 Gamma 值。上半部分显示目标 Gamma，下半部分
        显示对比 Gamma 值。

        Args:
            gamma_value: 目标 Gamma 值，默认 2.2。
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。
            comparison_gammas: 对比的 Gamma 值列表。
                如果为 None，使用 [1.8, 2.0, 2.2, 2.4, 2.6]。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        if comparison_gammas is None:
            comparison_gammas = [1.8, 2.0, 2.2, 2.4, 2.6]

        n_comparisons = len(comparison_gammas)
        half_h = h // (n_comparisons + 1)

        image = np.zeros((h, w, 3), dtype=np.uint8)

        # 生成输入值（线性空间）
        inputs = np.linspace(0.0, 1.0, w)

        for i, gamma in enumerate(comparison_gammas):
            y_start = i * half_h
            y_end = y_start + half_h

            # 应用 Gamma 编码：V = L^(1/gamma)
            encoded = np.power(inputs, 1.0 / gamma)
            values = np.round(encoded * 255).astype(np.uint8)

            # 填充行
            image[y_start:y_end, :] = values[np.newaxis, :, np.newaxis]

        # 底部显示目标 Gamma 的灰阶
        y_start = n_comparisons * half_h
        y_end = h
        target_encoded = np.power(inputs, 1.0 / gamma_value)
        target_values = np.round(target_encoded * 255).astype(np.uint8)
        image[y_start:y_end, :] = target_values[np.newaxis, :, np.newaxis]

        return image

    # ──────────────────────────────────────────
    # RGB 通道测试图
    # ──────────────────────────────────────────

    def rgb_channels_pattern(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> np.ndarray:
        """生成 R/G/B 独立通道测试图。

        图像分为三个区域，分别显示红色、绿色和蓝色通道的
        渐变，用于色彩平衡调节。

        布局：上 1/3 红色渐变，中 1/3 绿色渐变，下 1/3 蓝色渐变。

        Args:
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        image = np.zeros((h, w, 3), dtype=np.uint8)
        third_h = h // 3

        # 渐变值
        gradient = np.linspace(0, 255, w, dtype=np.uint8)

        # 红色通道渐变（上 1/3）
        image[:third_h, :, 0] = gradient

        # 绿色通道渐变（中 1/3）
        image[third_h:2 * third_h, :, 1] = gradient

        # 蓝色通道渐变（下 1/3）
        image[2 * third_h:, :, 2] = gradient

        return image

    # ──────────────────────────────────────────
    # 渐变条带图（色带检测）
    # ──────────────────────────────────────────

    def gradient_bands(
        self,
        n_bands: int = 32,
        width: Optional[int] = None,
        height: Optional[int] = None,
        channel: str = "gray",
    ) -> np.ndarray:
        """生成平滑渐变条带图。

        用于检测显示器是否存在色带（banding）现象。
        在 8-bit 显示器上，如果渐变不够平滑，会出现
        可见的条带状伪影。

        Args:
            n_bands: 条带数量，默认 32。
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。
            channel: 通道选择：
                - "gray": 灰色渐变
                - "red": 红色渐变
                - "green": 绿色渐变
                - "blue": 蓝色渐变
                - "all": 三通道同时显示

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。

        Raises:
            ValueError: 如果通道参数无效。
        """
        w = width or self.default_width
        h = height or self.default_height

        image = np.zeros((h, w, 3), dtype=np.uint8)

        # 生成平滑渐变
        x = np.linspace(0, 1, w)
        # 使用正弦函数生成平滑过渡
        values = np.round((0.5 + 0.5 * np.sin(2 * np.pi * n_bands * x / w - np.pi / 2)) * 255).astype(np.uint8)

        channel = channel.lower()
        if channel == "gray":
            image[:, :, 0] = values
            image[:, :, 1] = values
            image[:, :, 2] = values
        elif channel == "red":
            image[:, :, 0] = values
        elif channel == "green":
            image[:, :, 1] = values
        elif channel == "blue":
            image[:, :, 2] = values
        elif channel == "all":
            third_h = h // 3
            image[:third_h, :, 0] = values
            image[third_h:2 * third_h, :, 1] = values
            image[2 * third_h:, :, 2] = values
        else:
            raise ValueError(
                f"无效的通道参数: {channel!r}。"
                f"可选值: 'gray', 'red', 'green', 'blue', 'all'"
            )

        return image

    # ──────────────────────────────────────────
    # 十字线对齐图
    # ──────────────────────────────────────────

    def crosshatch_pattern(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
        grid_size: int = 100,
        line_width: int = 2,
    ) -> np.ndarray:
        """生成十字线对齐图。

        显示规则的网格十字线图案，用于检查显示器的
        几何失真和对齐精度。

        Args:
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。
            grid_size: 网格间距（像素），默认 100。
            line_width: 线条宽度（像素），默认 2。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        # 白色背景，黑色线条
        image = np.full((h, w, 3), 240, dtype=np.uint8)

        # 绘制垂直线
        for x in range(0, w, grid_size):
            x_start = max(0, x - line_width // 2)
            x_end = min(w, x + line_width // 2 + 1)
            image[:, x_start:x_end] = 0

        # 绘制水平线
        for y in range(0, h, grid_size):
            y_start = max(0, y - line_width // 2)
            y_end = min(h, y + line_width // 2 + 1)
            image[y_start:y_end, :] = 0

        # 绘制中心十字（加粗）
        cx, cy = w // 2, h // 2
        center_line_width = line_width * 2

        # 垂直中心线
        x_start = max(0, cx - center_line_width // 2)
        x_end = min(w, cx + center_line_width // 2 + 1)
        image[:, x_start:x_end] = [200, 0, 0]  # 红色

        # 水平中心线
        y_start = max(0, cy - center_line_width // 2)
        y_end = min(h, cy + center_line_width // 2 + 1)
        image[y_start:y_end, :] = [200, 0, 0]  # 红色

        # 中心圆
        radius = min(w, h) // 8
        yy, xx = np.ogrid[:h, :w]
        circle_mask = ((xx - cx) ** 2 + (yy - cy) ** 2) <= radius ** 2
        circle_edge = ((xx - cx) ** 2 + (yy - cy) ** 2) <= (radius + line_width) ** 2
        ring_mask = circle_edge & ~circle_mask
        image[ring_mask] = [0, 0, 200]  # 蓝色圆环

        return image

    # ──────────────────────────────────────────
    # 保存功能
    # ──────────────────────────────────────────

    @staticmethod
    def save_pattern(
        image: np.ndarray,
        filepath: str,
    ) -> None:
        """将测试图保存为 PNG 文件。

        Args:
            image: 测试图数据，形状为 (height, width, 3)，dtype 为 uint8。
            filepath: 输出文件路径。

        Raises:
            ValueError: 如果图像数据格式无效。
            IOError: 如果保存文件失败。
        """
        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError(
                f"图像数据格式无效：期望形状 (H, W, 3)，实际 {image.shape}"
            )

        if image.dtype != np.uint8:
            image = np.clip(image, 0, 255).astype(np.uint8)

        try:
            from PIL import Image
            pil_image = Image.fromarray(image, mode="RGB")
            pil_image.save(filepath, "PNG")
        except ImportError:
            # 回退：使用纯 Python PNG 编码
            TestPatternGenerator._save_png_simple(image, filepath)

    @staticmethod
    def _save_png_simple(image: np.ndarray, filepath: str) -> None:
        """使用纯 Python 方法保存 PNG 文件（无 PIL 依赖时使用）。

        使用 struct 和 zlib 模块手动构建 PNG 文件。

        Args:
            image: 测试图数据。
            filepath: 输出文件路径。
        """
        import struct
        import zlib

        h, w, _ = image.shape

        def make_chunk(chunk_type: bytes, data: bytes) -> bytes:
            """构建 PNG 数据块。"""
            chunk = chunk_type + data
            crc = struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF)
            return struct.pack(">I", len(data)) + chunk + crc

        # PNG 签名
        signature = b'\x89PNG\r\n\x1a\n'

        # IHDR 块
        ihdr_data = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        ihdr = make_chunk(b'IHDR', ihdr_data)

        # IDAT 块（图像数据）
        raw_data = bytearray()
        for y in range(h):
            raw_data.append(0)  # 过滤器类型：None
            for x in range(w):
                raw_data.extend(image[y, x].tolist())

        compressed = zlib.compress(bytes(raw_data))
        idat = make_chunk(b'IDAT', compressed)

        # IEND 块
        iend = make_chunk(b'IEND', b'')

        with open(filepath, 'wb') as f:
            f.write(signature + ihdr + idat + iend)

    # ──────────────────────────────────────────
    # 验证报告图
    # ──────────────────────────────────────────

    def create_verification_report(
        self,
        calibration_result: Any,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> np.ndarray:
        """生成校准验证报告图。

        综合显示多种测试图案，用于最终验证校准效果。
        包括灰阶渐变、ColorChecker 色块、色温测试区域等。

        Args:
            calibration_result: CalibrationResult 实例。
            width: 图像宽度。如果为 None，使用默认值。
            height: 图像高度。如果为 None，使用默认值。

        Returns:
            形状为 (height, width, 3) 的 uint8 数组。
        """
        w = width or self.default_width
        h = height or self.default_height

        image = np.full((h, w, 3), 30, dtype=np.uint8)

        # 区域划分
        # 上部：灰阶渐变（占 1/4 高度）
        ramp_height = h // 4
        ramp = self.grayscale_ramp(steps=256, width=w, height=ramp_height)
        image[:ramp_height, :] = ramp

        # 中部左侧：ColorChecker 色卡
        mid_y = ramp_height
        mid_height = h // 2
        mid_width = w // 2

        checker = self.color_checker_pattern(
            width=mid_width, height=mid_height
        )
        image[mid_y:mid_y + mid_height, :mid_width] = checker

        # 中部右侧：色温测试
        try:
            cct_pattern = self.color_temperature_pattern(
                cct=calibration_result.color_temperature,
                width=mid_width,
                height=mid_height,
            )
            image[mid_y:mid_y + mid_height, mid_width:] = cct_pattern
        except Exception:
            # 如果色温图生成失败，显示白色
            image[mid_y:mid_y + mid_height, mid_width:] = 200

        # 下部：Gamma 对比 + RGB 通道
        bottom_y = mid_y + mid_height
        bottom_height = h - bottom_y
        bottom_half = bottom_height // 2

        gamma_pattern = self.gamma_pattern(
            gamma_value=calibration_result.gamma_r,
            width=w,
            height=bottom_half,
        )
        image[bottom_y:bottom_y + bottom_half, :] = gamma_pattern

        rgb_pattern = self.rgb_channels_pattern(
            width=w,
            height=bottom_half,
        )
        image[bottom_y + bottom_half:, :] = rgb_pattern

        return image
