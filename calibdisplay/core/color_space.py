"""
色彩空间定义模块。

提供色彩空间的数据结构定义、预定义色彩空间常量，
以及色域体积和色域覆盖率的计算功能。

本模块是 CalibDisplay 色彩数学核心库的基础组件，
为色彩转换和色度计算提供色彩空间参考数据。
"""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Tuple

from calibdisplay.core.gamma import GammaCurve


@dataclass(frozen=True)
class WhitePoint:
    """白点定义，使用 CIE xy 色度坐标。

    白点定义了色彩空间中"白色"的色度坐标，通常对应于
    标准光源（如 D65、D50 等）的色度值。

    Attributes:
        name: 白点名称（如 "D65"、"D50"）。
        x: CIE x 色度坐标。
        y: CIE y 色度坐标。
    """

    name: str
    x: float
    y: float

    @property
    def z(self) -> float:
        """计算 CIE z 色度坐标。"""
        return 1.0 - self.x - self.y

    @property
    def xy(self) -> Tuple[float, float]:
        """返回 (x, y) 色度坐标元组。"""
        return (self.x, self.y)

    @property
    def xyz(self) -> Tuple[float, float, float]:
        """返回归一化的 (X, Y, Z) 三刺激值（Y=1）。"""
        return (self.x / self.y, 1.0, self.z / self.y)

    def __repr__(self) -> str:
        return f"WhitePoint(name={self.name!r}, x={self.x:.6f}, y={self.y:.6f})"


# ──────────────────────────────────────────────
# 预定义白点
# ──────────────────────────────────────────────

WHITE_POINT_D50 = WhitePoint("D50", 0.3457, 0.3585)
"""CIE 标准光源 D50，色温约 5003K。常用于印刷行业（ICC Profile 默认白点）。"""

WHITE_POINT_D55 = WhitePoint("D55", 0.3324, 0.3474)
"""CIE 标准光源 D55，色温约 5503K。常用于摄影行业。"""

WHITE_POINT_D65 = WhitePoint("D65", 0.3127, 0.3290)
"""CIE 标准光源 D65，色温约 6504K。sRGB、Adobe RGB、DCI-P3 等色彩空间的标准白点。"""

WHITE_POINT_D75 = WhitePoint("D75", 0.2990, 0.3149)
"""CIE 标准光源 D75，色温约 7504K。偏蓝的日光模拟光源。"""

WHITE_POINT_A = WhitePoint("A", 0.4476, 0.4074)
"""CIE 标准光源 A，色温约 2856K。钨丝灯白炽灯光源。"""

WHITE_POINT_E = WhitePoint("E", 1.0 / 3.0, 1.0 / 3.0)
"""等能白点 (Equal Energy)，x=y=1/3。所有波长等能量的理论白点。"""

WHITE_POINT_DCIP3 = WhitePoint("DCI-P3", 0.3140, 0.3510)
"""DCI-P3 色彩空间使用的白点（绿色调），色温约 6300K。"""


@dataclass
class Primaries:
    """RGB 色彩空间的三原色定义。

    使用 CIE 1931 xy 色度坐标定义红、绿、蓝三原色。

    Attributes:
        red: 红色原色的 (x, y) 色度坐标。
        green: 绿色原色的 (x, y) 色度坐标。
        blue: 蓝色原色的 (x, y) 色度坐标。
    """

    red: Tuple[float, float]
    green: Tuple[float, float]
    blue: Tuple[float, float]

    @property
    def matrix_xy(self) -> np.ndarray:
        """返回 3x3 的原色色度坐标矩阵。

        Returns:
            形状为 (3, 3) 的 numpy 数组，每行为一个原色的 (x, y, z) 坐标。
        """
        return np.array([
            [self.red[0], self.red[1], 1.0 - self.red[0] - self.red[1]],
            [self.green[0], self.green[1], 1.0 - self.green[0] - self.green[1]],
            [self.blue[0], self.blue[1], 1.0 - self.blue[0] - self.blue[1]],
        ])

    def __repr__(self) -> str:
        return (
            f"Primaries(red={self.red}, green={self.green}, blue={self.blue})"
        )


@dataclass
class ColorSpace:
    """RGB 色彩空间定义。

    完整描述一个 RGB 色彩空间所需的所有参数，包括三原色、白点
    和传递函数（gamma 曲线）。

    Attributes:
        name: 色彩空间名称。
        primaries: RGB 三原色的色度坐标。
        white_point: 白点定义。
        gamma: 传递函数（gamma 曲线）。
        description: 色彩空间的描述信息。
    """

    name: str
    primaries: Primaries
    white_point: WhitePoint
    gamma: GammaCurve
    description: str = ""

    @property
    def rgb_to_xyz_matrix(self) -> np.ndarray:
        """计算从线性 RGB 到 CIE XYZ 的转换矩阵。

        使用原色和白点信息，通过求解线性方程组推导出转换矩阵。
        矩阵计算过程：
        1. 构建原色色度矩阵 P（3x3）
        2. 构建白点向量 S
        3. 求解 P^T * S = W，得到缩放向量 S
        4. 转换矩阵 M = [S_r * R, S_g * G, S_b * B]

        Returns:
            形状为 (3, 3) 的 numpy 数组，用于将线性 RGB 值转换为 XYZ 值。
        """
        P = self.primaries.matrix_xy  # 3x3
        wp = self.white_point

        # 白点的 XYZ 归一化值（Y = 1）
        W = np.array([wp.x / wp.y, 1.0, wp.z / wp.y])

        # 求解 P^T * S = W
        S = np.linalg.solve(P.T, W)

        # 构建转换矩阵：每列为一个原色乘以其缩放系数
        M = np.array([
            S[0] * P[0, 0], S[1] * P[1, 0], S[2] * P[2, 0],
            S[0] * P[0, 1], S[1] * P[1, 1], S[2] * P[2, 1],
            S[0] * P[0, 2], S[1] * P[1, 2], S[2] * P[2, 2],
        ]).reshape(3, 3)

        return M

    @property
    def xyz_to_rgb_matrix(self) -> np.ndarray:
        """计算从 CIE XYZ 到线性 RGB 的转换矩阵。

        Returns:
            形状为 (3, 3) 的 numpy 数组，为 rgb_to_xyz_matrix 的逆矩阵。
        """
        return np.linalg.inv(self.rgb_to_xyz_matrix)

    def gamut_volume_xyz(self, n_samples: int = 100) -> float:
        """计算色彩空间在 CIE XYZ 中的色域体积。

        使用数值积分方法计算 RGB 立方体映射到 XYZ 空间后
        所包围的凸包体积。

        Args:
            n_samples: 每个维度的采样点数，默认为 100。
                总采样点数为 n_samples^3。

        Returns:
            色域体积值（XYZ 空间单位）。
        """
        from scipy.spatial import ConvexHull

        # 生成 RGB 立方体的顶点和采样点
        # 使用顶点 + 边中点 + 面中心 + 体中心来构建凸包
        points = []

        # 8 个顶点
        for r in (0.0, 1.0):
            for g in (0.0, 1.0):
                for b in (0.0, 1.0):
                    rgb = np.array([r, g, b])
                    xyz = self.rgb_to_xyz_matrix @ rgb
                    points.append(xyz)

        # 12 条边的中点
        for r in (0.0, 1.0):
            for g in (0.0, 1.0):
                for b in (0.0, 1.0):
                    rgb = np.array([r, g, b])
                    for axis in range(3):
                        neighbor = rgb.copy()
                        neighbor[axis] = 1.0 - neighbor[axis]
                        mid = (rgb + neighbor) / 2.0
                        xyz = self.rgb_to_xyz_matrix @ mid
                        points.append(xyz)

        # 6 个面的中心
        for axis in range(3):
            for val in (0.0, 1.0):
                rgb = np.array([0.5, 0.5, 0.5])
                rgb[axis] = val
                xyz = self.rgb_to_xyz_matrix @ rgb
                points.append(xyz)

        # 体中心
        xyz_center = self.rgb_to_xyz_matrix @ np.array([0.5, 0.5, 0.5])
        points.append(xyz_center)

        points = np.array(points)

        try:
            hull = ConvexHull(points)
            return float(hull.volume)
        except Exception:
            # 如果凸包计算失败（退化情况），返回 0
            return 0.0

    def gamut_volume_lab(
        self,
        reference_white: Optional[WhitePoint] = None,
    ) -> float:
        """计算色彩空间在 CIE L*a*b* 空间中的色域体积。

        将 RGB 立方体的采样点转换到 Lab 空间，然后计算凸包体积。
        Lab 空间中的体积更接近人眼感知的色域大小。

        Args:
            reference_white: 用于 Lab 转换的参考白点。
                如果为 None，则使用色彩空间自身的白点。

        Returns:
            色域体积值（Lab 空间单位）。
        """
        from scipy.spatial import ConvexHull
        from calibdisplay.core.color_math import xyz_to_lab

        wp = reference_white or self.white_point
        wp_xyz = np.array(wp.xyz)

        points = []

        # 8 个顶点
        for r in (0.0, 1.0):
            for g in (0.0, 1.0):
                for b in (0.0, 1.0):
                    rgb_linear = np.array([r, g, b])
                    xyz = self.rgb_to_xyz_matrix @ rgb_linear
                    lab = xyz_to_lab(xyz, wp_xyz)
                    points.append(lab)

        # 12 条边的中点
        for r in (0.0, 1.0):
            for g in (0.0, 1.0):
                for b in (0.0, 1.0):
                    rgb = np.array([r, g, b])
                    for axis in range(3):
                        neighbor = rgb.copy()
                        neighbor[axis] = 1.0 - neighbor[axis]
                        mid = (rgb + neighbor) / 2.0
                        xyz = self.rgb_to_xyz_matrix @ mid
                        lab = xyz_to_lab(xyz, wp_xyz)
                        points.append(lab)

        # 6 个面的中心
        for axis in range(3):
            for val in (0.0, 1.0):
                rgb = np.array([0.5, 0.5, 0.5])
                rgb[axis] = val
                xyz = self.rgb_to_xyz_matrix @ rgb
                lab = xyz_to_lab(xyz, wp_xyz)
                points.append(lab)

        # 体中心
        xyz_center = self.rgb_to_xyz_matrix @ np.array([0.5, 0.5, 0.5])
        lab_center = xyz_to_lab(xyz_center, wp_xyz)
        points.append(lab_center)

        points = np.array(points)

        try:
            hull = ConvexHull(points)
            return float(hull.volume)
        except Exception:
            return 0.0

    def gamut_coverage(
        self,
        other: ColorSpace,
        n_samples: int = 50,
    ) -> float:
        """计算本色彩空间相对于另一色彩空间的色域覆盖率。

        通过在目标色彩空间中均匀采样，统计有多少比例的采样点
        落在本色彩空间的色域内。

        Args:
            other: 参考色彩空间，计算本空间占其色域的百分比。
            n_samples: 每个维度的采样点数，默认为 50。

        Returns:
            色域覆盖率，范围 [0.0, 1.0]，表示百分比。
        """
        total = 0
        inside = 0

        # 在 other 色彩空间中均匀采样
        for r_i in range(n_samples):
            r = (r_i + 0.5) / n_samples
            for g_i in range(n_samples):
                g = (g_i + 0.5) / n_samples
                for b_i in range(n_samples):
                    b = (b_i + 0.5) / n_samples

                    # 转换为 XYZ
                    rgb_other = np.array([r, g, b])
                    xyz = other.rgb_to_xyz_matrix @ rgb_other

                    # 转换到本色彩空间的 RGB
                    rgb_self = self.xyz_to_rgb_matrix @ xyz

                    total += 1

                    # 检查是否在本色彩空间色域内（所有分量在 [0, 1] 范围内）
                    if np.all(rgb_self >= -1e-6) and np.all(rgb_self <= 1.0 + 1e-6):
                        inside += 1

        return inside / total if total > 0 else 0.0

    def is_inside_gamut(self, rgb: np.ndarray) -> bool:
        """检查 RGB 值是否在色域范围内。

        Args:
            rgb: 形状为 (3,) 的 numpy 数组，表示线性 RGB 值。

        Returns:
            如果所有分量在 [0, 1] 范围内，返回 True。
        """
        return bool(np.all(rgb >= -1e-6) and np.all(rgb <= 1.0 + 1e-6))

    def __repr__(self) -> str:
        return (
            f"ColorSpace(name={self.name!r}, "
            f"white_point={self.white_point.name!r})"
        )


# ──────────────────────────────────────────────
# 预定义色彩空间
# ──────────────────────────────────────────────

def _create_srgb() -> ColorSpace:
    """创建 sRGB 色彩空间定义。

    sRGB 是目前最广泛使用的标准 RGB 色彩空间，被用于
    显示器、网络图像、消费级数码设备等。

    Returns:
        sRGB ColorSpace 实例。
    """
    from calibdisplay.core.gamma import SRGB_GAMMA

    return ColorSpace(
        name="sRGB",
        primaries=Primaries(
            red=(0.6400, 0.3300),
            green=(0.3000, 0.6000),
            blue=(0.1500, 0.0600),
        ),
        white_point=WHITE_POINT_D65,
        gamma=SRGB_GAMMA,
        description=(
            "IEC 61966-2-1 sRGB。标准 RGB 色彩空间，"
            "使用 D65 白点和 sRGB 传递函数。"
        ),
    )


def _create_adobe_rgb() -> ColorSpace:
    """创建 Adobe RGB (1998) 色彩空间定义。

    Adobe RGB (1998) 的色域比 sRGB 更大，尤其在绿色区域，
    常用于专业摄影和印刷工作流程。

    Returns:
        Adobe RGB (1998) ColorSpace 实例。
    """
    from calibdisplay.core.gamma import GammaCurve

    return ColorSpace(
        name="Adobe RGB (1998)",
        primaries=Primaries(
            red=(0.6400, 0.3300),
            green=(0.2100, 0.7100),
            blue=(0.1500, 0.0600),
        ),
        white_point=WHITE_POINT_D65,
        gamma=GammaCurve.simple_gamma(2.2),
        description=(
            "Adobe RGB (1998)。宽色域色彩空间，"
            "使用 D65 白点和 2.2 gamma。"
        ),
    )


def _create_dci_p3() -> ColorSpace:
    """创建 DCI-P3 (Display P3) 色彩空间定义。

    DCI-P3 是数字电影领域广泛使用的色彩空间，
    Apple 在其设备（iPhone、MacBook Pro 等）上采用 Display P3 变体。

    Returns:
        DCI-P3 ColorSpace 实例。
    """
    from calibdisplay.core.gamma import SRGB_GAMMA

    return ColorSpace(
        name="DCI-P3",
        primaries=Primaries(
            red=(0.6800, 0.3200),
            green=(0.2650, 0.6900),
            blue=(0.1500, 0.0600),
        ),
        white_point=WHITE_POINT_D65,
        gamma=SRGB_GAMMA,
        description=(
            "DCI-P3 (Display P3)。数字电影和高端显示器使用的宽色域空间，"
            "使用 D65 白点和 sRGB 传递函数。"
        ),
    )


def _create_dci_p3_d65() -> ColorSpace:
    """创建 DCI-P3 D65 变体。

    与标准 DCI-P3 使用不同白点，这里使用 D65 白点，
    这是 Apple Display P3 的实际定义。

    Returns:
        DCI-P3 D65 ColorSpace 实例。
    """
    from calibdisplay.core.gamma import SRGB_GAMMA

    return ColorSpace(
        name="DCI-P3 D65",
        primaries=Primaries(
            red=(0.6800, 0.3200),
            green=(0.2650, 0.6900),
            blue=(0.1500, 0.0600),
        ),
        white_point=WHITE_POINT_D65,
        gamma=SRGB_GAMMA,
        description=(
            "DCI-P3 D65 (Display P3)。Apple 使用的 Display P3 变体，"
            "使用 D65 白点。"
        ),
    )


def _create_rec2020() -> ColorSpace:
    """创建 Rec.2020 (BT.2020) 色彩空间定义。

    Rec.2020 是 ITU-R BT.2020 定义的超宽色域色彩空间，
    用于超高清电视（UHDTV）和 HDR 内容制作。

    Returns:
        Rec.2020 ColorSpace 实例。
    """
    from calibdisplay.core.gamma import REC2020_GAMMA

    return ColorSpace(
        name="Rec.2020",
        primaries=Primaries(
            red=(0.7080, 0.2920),
            green=(0.1700, 0.7970),
            blue=(0.1310, 0.0460),
        ),
        white_point=WHITE_POINT_D65,
        gamma=REC2020_GAMMA,
        description=(
            "ITU-R BT.2020。超高清电视标准色彩空间，"
            "使用 D65 白点和 BT.2020 传递函数。"
        ),
    )


def _create_ntsc() -> ColorSpace:
    """创建 NTSC (1953) 色彩空间定义。

    NTSC 1953 是历史上最早的彩色电视标准色彩空间之一，
    其色域非常宽，常被用作色域比较的参考。

    Returns:
        NTSC (1953) ColorSpace 实例。
    """
    from calibdisplay.core.gamma import GammaCurve

    return ColorSpace(
        name="NTSC (1953)",
        primaries=Primaries(
            red=(0.6700, 0.3300),
            green=(0.2100, 0.7100),
            blue=(0.1400, 0.0800),
        ),
        white_point=WHITE_POINT_D65,
        gamma=GammaCurve.simple_gamma(2.2),
        description=(
            "NTSC (1953)。早期彩色电视标准色彩空间，"
            "色域非常宽。使用 D65 白点和 2.2 gamma。"
        ),
    )


def _create_rec709() -> ColorSpace:
    """创建 Rec.709 (BT.709) 色彩空间定义。

    Rec.709 是 ITU-R BT.709 定义的高清电视标准色彩空间，
    其三原色和白点与 sRGB 相同，但传递函数不同。

    Returns:
        Rec.709 ColorSpace 实例。
    """
    from calibdisplay.core.gamma import REC709_GAMMA

    return ColorSpace(
        name="Rec.709",
        primaries=Primaries(
            red=(0.6400, 0.3300),
            green=(0.3000, 0.6000),
            blue=(0.1500, 0.0600),
        ),
        white_point=WHITE_POINT_D65,
        gamma=REC709_GAMMA,
        description=(
            "ITU-R BT.709。高清电视标准色彩空间，"
            "使用 D65 白点和 BT.709 传递函数。"
        ),
    )


# 预定义色彩空间实例（延迟初始化）
COLOR_SPACE_SRGB: ColorSpace = _create_srgb()
"""sRGB 色彩空间实例。"""

COLOR_SPACE_ADOBE_RGB: ColorSpace = _create_adobe_rgb()
"""Adobe RGB (1998) 色彩空间实例。"""

COLOR_SPACE_DCI_P3: ColorSpace = _create_dci_p3()
"""DCI-P3 色彩空间实例。"""

COLOR_SPACE_DCI_P3_D65: ColorSpace = _create_dci_p3_d65()
"""DCI-P3 D65 (Display P3) 色彩空间实例。"""

COLOR_SPACE_REC2020: ColorSpace = _create_rec2020()
"""Rec.2020 (BT.2020) 色彩空间实例。"""

COLOR_SPACE_NTSC: ColorSpace = _create_ntsc()
"""NTSC (1953) 色彩空间实例。"""

COLOR_SPACE_REC709: ColorSpace = _create_rec709()
"""Rec.709 (BT.709) 色彩空间实例。"""

# 色彩空间注册表
COLOR_SPACES: dict[str, ColorSpace] = {
    "sRGB": COLOR_SPACE_SRGB,
    "srgb": COLOR_SPACE_SRGB,
    "Adobe RGB (1998)": COLOR_SPACE_ADOBE_RGB,
    "AdobeRGB": COLOR_SPACE_ADOBE_RGB,
    "adobe_rgb": COLOR_SPACE_ADOBE_RGB,
    "DCI-P3": COLOR_SPACE_DCI_P3,
    "Display P3": COLOR_SPACE_DCI_P3_D65,
    "DCI-P3 D65": COLOR_SPACE_DCI_P3_D65,
    "Rec.2020": COLOR_SPACE_REC2020,
    "BT.2020": COLOR_SPACE_REC2020,
    "NTSC": COLOR_SPACE_NTSC,
    "NTSC (1953)": COLOR_SPACE_NTSC,
    "Rec.709": COLOR_SPACE_REC709,
    "BT.709": COLOR_SPACE_REC709,
}
"""色彩空间注册表，支持通过名称查找预定义色彩空间。

支持的名称别名：
    - sRGB
    - Adobe RGB (1998), AdobeRGB
    - DCI-P3, Display P3, DCI-P3 D65
    - Rec.2020, BT.2020
    - NTSC, NTSC (1953)
    - Rec.709, BT.709
"""


def get_color_space(name: str) -> ColorSpace:
    """通过名称获取预定义色彩空间。

    Args:
        name: 色彩空间名称或别名。参见 COLOR_SPACES 了解支持的名称。

    Returns:
        对应的 ColorSpace 实例。

    Raises:
        KeyError: 如果名称未在注册表中找到。
    """
    if name not in COLOR_SPACES:
        available = ", ".join(sorted(COLOR_SPACES.keys()))
        raise KeyError(
            f"未知色彩空间: {name!r}。"
            f"可用的色彩空间: {available}"
        )
    return COLOR_SPACES[name]
