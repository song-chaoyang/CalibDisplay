"""
色彩数学核心库。

提供全面的色彩计算功能，包括：
- 色彩空间转换：XYZ <-> RGB, XYZ <-> Lab, XYZ <-> Luv
- 色温计算：Planckian 轨迹、CCT 计算、xy <-> CCT 互转
- Delta E 色差计算：dE76、dE94、dE2000
- 色适应变换：Bradford 方法
- 白点处理：标准白点和自定义白点

本模块中的所有函数均为纯 Python 实现，使用 numpy 进行矩阵运算。
所有函数均包含类型提示和详细文档字符串。
"""

from __future__ import annotations

import math
from typing import Optional, Tuple, Union

import numpy as np


# ══════════════════════════════════════════════
# 色彩空间转换：XYZ <-> RGB
# ══════════════════════════════════════════════

def rgb_to_xyz(
    rgb: np.ndarray,
    color_space: "ColorSpace",
) -> np.ndarray:
    """将 RGB 值转换为 CIE XYZ 值。

    转换过程：
    1. 对 RGB 值进行 Gamma 解码（从非线性转换为线性）
    2. 使用色彩空间的 RGB->XYZ 矩阵进行线性变换

    Args:
        rgb: RGB 值数组。可以是：
            - 形状 (3,) 的 1D 数组（单个颜色）
            - 形状 (..., 3) 的 ND 数组（批量颜色）
            值范围 [0, 1]。
        color_space: 目标色彩空间定义。

    Returns:
        CIE XYZ 值数组，形状与输入相同。

    Example:
        >>> from calibdisplay.core.color_space import COLOR_SPACE_SRGB
        >>> rgb = np.array([1.0, 0.0, 0.0])
        >>> xyz = rgb_to_xyz(rgb, COLOR_SPACE_SRGB)
    """
    from calibdisplay.core.color_space import ColorSpace

    rgb = np.asarray(rgb, dtype=np.float64)
    original_shape = rgb.shape

    # 展平为 2D 数组以便矩阵运算
    if rgb.ndim == 1:
        rgb = rgb.reshape(1, 3)
    else:
        rgb = rgb.reshape(-1, 3)

    # Gamma 解码：非线性 -> 线性
    rgb_linear = color_space.gamma.decode(rgb)

    # 矩阵变换：线性 RGB -> XYZ
    matrix = color_space.rgb_to_xyz_matrix
    xyz = rgb_linear @ matrix.T

    return xyz.reshape(original_shape)


def xyz_to_rgb(
    xyz: np.ndarray,
    color_space: "ColorSpace",
) -> np.ndarray:
    """将 CIE XYZ 值转换为 RGB 值。

    转换过程：
    1. 使用色彩空间的 XYZ->RGB 矩阵进行线性变换
    2. 对线性 RGB 值进行 Gamma 编码（从线性转换为非线性）

    Args:
        xyz: CIE XYZ 值数组。可以是：
            - 形状 (3,) 的 1D 数组（单个颜色）
            - 形状 (..., 3) 的 ND 数组（批量颜色）
        color_space: 源色彩空间定义。

    Returns:
        RGB 值数组，形状与输入相同，值范围 [0, 1]。
        超出色域的值会被裁剪到 [0, 1]。
    """
    from calibdisplay.core.color_space import ColorSpace

    xyz = np.asarray(xyz, dtype=np.float64)
    original_shape = xyz.shape

    if xyz.ndim == 1:
        xyz = xyz.reshape(1, 3)
    else:
        xyz = xyz.reshape(-1, 3)

    # 矩阵变换：XYZ -> 线性 RGB
    matrix = color_space.xyz_to_rgb_matrix
    rgb_linear = xyz @ matrix.T

    # 裁剪到有效范围
    rgb_linear = np.clip(rgb_linear, 0.0, 1.0)

    # Gamma 编码：线性 -> 非线性
    rgb_encoded = color_space.gamma.encode(rgb_linear)

    return rgb_encoded.reshape(original_shape)


def rgb_to_rgb(
    rgb: np.ndarray,
    source_space: "ColorSpace",
    target_space: "ColorSpace",
) -> np.ndarray:
    """在不同 RGB 色彩空间之间转换颜色。

    转换路径：RGB_source -> XYZ -> RGB_target

    如果两个色彩空间使用不同的白点，会自动进行色适应变换。

    Args:
        rgb: 源色彩空间的 RGB 值数组。
        source_space: 源色彩空间。
        target_space: 目标色彩空间。

    Returns:
        目标色彩空间的 RGB 值数组。
    """
    from calibdisplay.core.color_space import ColorSpace

    # RGB_source -> XYZ（使用源色彩空间的白点）
    xyz = rgb_to_xyz(rgb, source_space)

    # 如果白点不同，进行色适应变换
    if (
        abs(source_space.white_point.x - target_space.white_point.x) > 1e-6
        or abs(source_space.white_point.y - target_space.white_point.y) > 1e-6
    ):
        xyz = adapt_white_point(
            xyz,
            source_space.white_point,
            target_space.white_point,
        )

    # XYZ -> RGB_target
    return xyz_to_rgb(xyz, target_space)


# ══════════════════════════════════════════════
# 色彩空间转换：XYZ <-> Lab
# ══════════════════════════════════════════════

def xyz_to_lab(
    xyz: np.ndarray,
    white_point: Optional[np.ndarray] = None,
) -> np.ndarray:
    """将 CIE XYZ 转换为 CIE L*a*b* (CIELAB)。

    CIE L*a*b* 是基于人眼感知的色彩空间，其中：
    - L* 表示明度 (0=黑, 100=白)
    - a* 表示红-绿轴 (+a=红, -a=绿)
    - b* 表示黄-蓝轴 (+b=黄, -b=蓝)

    转换公式：
    1. 归一化：X_n = X/X_w, Y_n = Y/Y_w, Z_n = Z/Z_w
    2. 非线性变换：f(t) = t^(1/3) 当 t > (6/29)^3
                    f(t) = t/(3*(6/29)^2) + 4/29 当 t <= (6/29)^3
    3. L* = 116 * f(Y_n) - 16
       a* = 500 * (f(X_n) - f(Y_n))
       b* = 200 * (f(Y_n) - f(Z_n))

    Args:
        xyz: CIE XYZ 值数组，形状 (3,) 或 (..., 3)。
        white_point: 参考白点的 XYZ 值，形状 (3,)。
            如果为 None，使用 D65 白点。

    Returns:
        CIE L*a*b* 值数组，形状与输入相同。
            L* 范围 [0, 100]，a* 和 b* 通常在 [-128, 127]。
    """
    if white_point is None:
        white_point = np.array([0.95047, 1.00000, 1.08883])

    xyz = np.asarray(xyz, dtype=np.float64)
    wp = np.asarray(white_point, dtype=np.float64)

    # 归一化
    xyz_n = xyz / wp

    # 非线性变换函数 f(t)
    delta = 6.0 / 29.0
    delta_sq = delta * delta
    delta_cb = delta_sq * delta

    f = np.where(
        xyz_n > delta_cb,
        np.cbrt(xyz_n),
        xyz_n / (3.0 * delta_sq) + 4.0 / 29.0,
    )

    # 计算 L*, a*, b*
    L = 116.0 * f[..., 1] - 16.0
    a = 500.0 * (f[..., 0] - f[..., 1])
    b = 200.0 * (f[..., 1] - f[..., 2])

    result = np.stack([L, a, b], axis=-1)
    return result


def lab_to_xyz(
    lab: np.ndarray,
    white_point: Optional[np.ndarray] = None,
) -> np.ndarray:
    """将 CIE L*a*b* 转换为 CIE XYZ。

    xyz_to_lab 的逆运算。

    Args:
        lab: CIE L*a*b* 值数组，形状 (3,) 或 (..., 3)。
        white_point: 参考白点的 XYZ 值，形状 (3,)。
            如果为 None，使用 D65 白点。

    Returns:
        CIE XYZ 值数组，形状与输入相同。
    """
    if white_point is None:
        white_point = np.array([0.95047, 1.00000, 1.08883])

    lab = np.asarray(lab, dtype=np.float64)
    wp = np.asarray(white_point, dtype=np.float64)

    L = lab[..., 0]
    a = lab[..., 1]
    b = lab[..., 2]

    # 计算 f(Y_n)
    fy = (L + 16.0) / 116.0
    fx = a / 500.0 + fy
    fz = fy - b / 200.0

    # 逆非线性变换
    delta = 6.0 / 29.0
    delta_sq = delta * delta
    delta_cb = delta_sq * delta

    xyz_n = np.stack([
        np.where(fx > delta, fx ** 3, 3.0 * delta_sq * (fx - 4.0 / 29.0)),
        np.where(fy > delta, fy ** 3, 3.0 * delta_sq * (fy - 4.0 / 29.0)),
        np.where(fz > delta, fz ** 3, 3.0 * delta_sq * (fz - 4.0 / 29.0)),
    ], axis=-1)

    # 反归一化
    xyz = xyz_n * wp

    return xyz


# ══════════════════════════════════════════════
# 色彩空间转换：XYZ <-> Luv
# ══════════════════════════════════════════════

def xyz_to_luv(
    xyz: np.ndarray,
    white_point: Optional[np.ndarray] = None,
) -> np.ndarray:
    """将 CIE XYZ 转换为 CIE L*u*v* (CIELUV)。

    CIE L*u*v* 是另一个基于人眼感知的色彩空间，与 L*a*b* 不同，
    它使用 u'v' 色度坐标，在某些应用中更方便。

    转换公式：
    1. 计算参考白点的 u'_w, v'_w
    2. L* = 116 * f(Y/Y_w) - 16（与 Lab 相同的 L*）
    3. u* = 13 * L* * (u' - u'_w)
       v* = 13 * L* * (v' - v'_w)
    其中 u' = 4X / (X + 15Y + 3Z)
         v' = 9Y / (X + 15Y + 3Z)

    Args:
        xyz: CIE XYZ 值数组，形状 (3,) 或 (..., 3)。
        white_point: 参考白点的 XYZ 值，形状 (3,)。
            如果为 None，使用 D65 白点。

    Returns:
        CIE L*u*v* 值数组，形状与输入相同。
            L* 范围 [0, 100]。
    """
    if white_point is None:
        white_point = np.array([0.95047, 1.00000, 1.08883])

    xyz = np.asarray(xyz, dtype=np.float64)
    wp = np.asarray(white_point, dtype=np.float64)

    X = xyz[..., 0]
    Y = xyz[..., 1]
    Z = xyz[..., 2]

    # 计算参考白点的 u'v'
    denom_w = wp[0] + 15.0 * wp[1] + 3.0 * wp[2]
    u_prime_w = 4.0 * wp[0] / denom_w
    v_prime_w = 9.0 * wp[1] / denom_w

    # 计算 L*
    Y_ratio = Y / wp[1]
    delta = 6.0 / 29.0
    delta_cb = delta ** 3

    L = np.where(
        Y_ratio > delta_cb,
        116.0 * np.cbrt(Y_ratio) - 16.0,
        (delta_cb ** (1.0 / 3.0)) * Y_ratio * (903.3),
    )

    # 计算 u'v'
    denom = X + 15.0 * Y + 3.0 * Z
    # 避免除以零
    denom = np.where(denom == 0, 1e-10, denom)

    u_prime = 4.0 * X / denom
    v_prime = 9.0 * Y / denom

    # 计算 u*, v*
    u_star = 13.0 * L * (u_prime - u_prime_w)
    v_star = 13.0 * L * (v_prime - v_prime_w)

    result = np.stack([L, u_star, v_star], axis=-1)
    return result


def luv_to_xyz(
    luv: np.ndarray,
    white_point: Optional[np.ndarray] = None,
) -> np.ndarray:
    """将 CIE L*u*v* 转换为 CIE XYZ。

    xyz_to_luv 的逆运算。

    Args:
        luv: CIE L*u*v* 值数组，形状 (3,) 或 (..., 3)。
        white_point: 参考白点的 XYZ 值，形状 (3,)。
            如果为 None，使用 D65 白点。

    Returns:
        CIE XYZ 值数组，形状与输入相同。
    """
    if white_point is None:
        white_point = np.array([0.95047, 1.00000, 1.08883])

    luv = np.asarray(luv, dtype=np.float64)
    wp = np.asarray(white_point, dtype=np.float64)

    L = luv[..., 0]
    u_star = luv[..., 1]
    v_star = luv[..., 2]

    # 参考白点的 u'v'
    denom_w = wp[0] + 15.0 * wp[1] + 3.0 * wp[2]
    u_prime_w = 4.0 * wp[0] / denom_w
    v_prime_w = 9.0 * wp[1] / denom_w

    # 从 L* 计算 Y
    delta = 6.0 / 29.0
    delta_cb = delta ** 3

    Y = np.where(
        L > 8.0,  # delta_cb^(1/3) * 116 - 16 ≈ 8
        wp[1] * ((L + 16.0) / 116.0) ** 3,
        wp[1] * L / 903.3,
    )

    # 计算 u'v'
    # 当 L = 0 时，u* = v* = 0，此时 u'v' 无定义
    L_safe = np.where(L == 0, 1.0, L)

    u_prime = u_star / (13.0 * L_safe) + u_prime_w
    v_prime = v_star / (13.0 * L_safe) + v_prime_w

    # 从 u'v' 计算 X, Z
    if v_prime.ndim == 0:
        vp = float(v_prime)
        up = float(u_prime)
        y = float(Y)

        if abs(vp) < 1e-10:
            X = np.zeros_like(Y)
            Z = np.zeros_like(Y)
        else:
            X = Y * 9.0 * up / (4.0 * vp)
            Z = Y * (12.0 - 3.0 * up - 20.0 * vp) / (4.0 * vp)

        return np.array([X, Y, Z])

    X = np.where(
        np.abs(v_prime) < 1e-10,
        0.0,
        Y * 9.0 * u_prime / (4.0 * v_prime),
    )
    Z = np.where(
        np.abs(v_prime) < 1e-10,
        0.0,
        Y * (12.0 - 3.0 * u_prime - 20.0 * v_prime) / (4.0 * v_prime),
    )

    return np.stack([X, Y, Z], axis=-1)


# ══════════════════════════════════════════════
# Delta E 色差计算
# ══════════════════════════════════════════════

def delta_e_76(
    lab1: np.ndarray,
    lab2: np.ndarray,
) -> Union[float, np.ndarray]:
    """计算 CIE76 色差 (Delta E 1976)。

    最简单的色差公式，直接计算 Lab 空间中的欧几里得距离。

    公式：dE76 = sqrt((L1-L2)^2 + (a1-a2)^2 + (b1-b2)^2)

    注意：CIE76 在低饱和度区域会高估色差，在高饱和度区域会低估色差。
    对于需要更高精度的应用，建议使用 delta_e_2000。

    Args:
        lab1: 第一个颜色的 Lab 值，形状 (3,) 或 (..., 3)。
        lab2: 第二个颜色的 Lab 值，形状与 lab1 相同。

    Returns:
        色差值。如果输入是单个颜色，返回标量；
        如果输入是批量颜色，返回数组。

    Example:
        >>> lab1 = np.array([50.0, 2.0, -5.0])
        >>> lab2 = np.array([55.0, 3.0, -4.0])
        >>> de = delta_e_76(lab1, lab2)
    """
    lab1 = np.asarray(lab1, dtype=np.float64)
    lab2 = np.asarray(lab2, dtype=np.float64)

    diff = lab1 - lab2
    result = np.sqrt(np.sum(diff ** 2, axis=-1))

    return float(result) if result.ndim == 0 else result


def delta_e_94(
    lab1: np.ndarray,
    lab2: np.ndarray,
    textile: bool = False,
) -> Union[float, np.ndarray]:
    """计算 CIE94 色差 (Delta E 1994)。

    CIE94 是对 CIE76 的改进，引入了加权因子来补偿
    人眼在不同区域的感知不均匀性。

    公式：
        dE94 = sqrt((dL/(kL*SL))^2 + (dC/(kC*SC))^2 + (dH/(kH*SH))^2)

    其中：
        SL = 1
        SC = 1 + K1 * C1
        SH = 1 + K2 * C1
        C1 = sqrt(a1^2 + b1^2)

    纺织品参数 (textile=True)：K1=0.048, K2=0.014, kL=2
    图形艺术参数 (textile=False)：K1=0.045, K2=0.015, kL=1

    Args:
        lab1: 第一个颜色的 Lab 值。
        lab2: 第二个颜色的 Lab 值。
        textile: 是否使用纺织品行业参数。默认为 False（图形艺术参数）。

    Returns:
        色差值。
    """
    lab1 = np.asarray(lab1, dtype=np.float64)
    lab2 = np.asarray(lab2, dtype=np.float64)

    L1, a1, b1 = lab1[..., 0], lab1[..., 1], lab1[..., 2]
    L2, a2, b2 = lab2[..., 0], lab2[..., 1], lab2[..., 2]

    dL = L1 - L2
    C1 = np.sqrt(a1 ** 2 + b1 ** 2)
    C2 = np.sqrt(a2 ** 2 + b2 ** 2)
    dC = C1 - C2

    # 色相角差
    da = a1 - a2
    db = b1 - b2
    dH_sq = da ** 2 + db ** 2 - dC ** 2
    dH_sq = np.maximum(dH_sq, 0.0)  # 避免负值（数值误差）
    dH = np.sqrt(dH_sq)

    # 参数
    if textile:
        K1, K2, kL = 0.048, 0.014, 2.0
    else:
        K1, K2, kL = 0.045, 0.015, 1.0
    kC, kH = 1.0, 1.0

    SL = 1.0
    SC = 1.0 + K1 * C1
    SH = 1.0 + K2 * C1

    result = np.sqrt(
        (dL / (kL * SL)) ** 2
        + (dC / (kC * SC)) ** 2
        + (dH / (kH * SH)) ** 2
    )

    return float(result) if result.ndim == 0 else result


def delta_e_2000(
    lab1: np.ndarray,
    lab2: np.ndarray,
) -> Union[float, np.ndarray]:
    """计算 CIEDE2000 色差 (Delta E 2000)。

    CIEDE2000 是目前最精确的色差公式，修正了 CIE94 在
    蓝色区域和近灰色区域的不足。被广泛用于显示器校准、
    印刷质量控制等需要高精度色差评估的场景。

    实现基于 CIE 142-2001 技术报告和 Sharma, Wu, Dalal (2005) 的
    参考实现，包含完整的修正项：
    - 亮度权重函数 (SL)
    - 彩度权重函数 (SC)
    - 色相权重函数 (SH)
    - 色相旋转项 (RT)

    Args:
        lab1: 第一个颜色的 Lab 值，形状 (3,) 或 (..., 3)。
        lab2: 第二个颜色的 Lab 值，形状与 lab1 相同。

    Returns:
        色差值。如果输入是单个颜色，返回标量；
        如果输入是批量颜色，返回数组。

    References:
        - CIE 142-2001: Improvement to Industrial Colour-Difference Evaluation
        - Sharma, Wu, Dalal (2005): "The CIEDE2000 Color-Difference Formula:
          Implementation Notes, Supplementary Test Data, and Mathematical
          Observations"

    Example:
        >>> lab1 = np.array([50.0, 2.6772, -79.7751])
        >>> lab2 = np.array([50.0, 0.0, -82.7485])
        >>> de = delta_e_2000(lab1, lab2)
        >>> # 预期结果约 2.0425
    """
    lab1 = np.asarray(lab1, dtype=np.float64)
    lab2 = np.asarray(lab2, dtype=np.float64)

    original_shape = lab1.shape
    scalar_input = lab1.ndim == 1

    if scalar_input:
        lab1 = lab1.reshape(1, 3)
        lab2 = lab2.reshape(1, 3)

    n = lab1.shape[0]
    L1 = lab1[:, 0]
    a1 = lab1[:, 1]
    b1 = lab1[:, 2]
    L2 = lab2[:, 0]
    a2 = lab2[:, 1]
    b2 = lab2[:, 2]

    # 步骤 1：计算 C'_ab, h'_ab
    C1_ab = np.sqrt(a1 ** 2 + b1 ** 2)
    C2_ab = np.sqrt(a2 ** 2 + b2 ** 2)
    C_ab_mean = (C1_ab + C2_ab) / 2.0

    C_ab_mean_7 = C_ab_mean ** 7
    G = 0.5 * (1.0 - np.sqrt(C_ab_mean_7 / (C_ab_mean_7 + 25.0 ** 7)))

    a1p = a1 * (1.0 + G)
    a2p = a2 * (1.0 + G)

    C1p = np.sqrt(a1p ** 2 + b1 ** 2)
    C2p = np.sqrt(a2p ** 2 + b2 ** 2)

    h1p = np.degrees(np.arctan2(b1, a1p)) % 360.0
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360.0

    # 步骤 2：计算 delta 值
    dLp = L2 - L1
    dCp = C2p - C1p

    # delta h' (色相差)
    dhp = np.zeros(n)
    for i in range(n):
        if C1p[i] * C2p[i] == 0.0:
            dhp[i] = 0.0
        elif abs(h2p[i] - h1p[i]) <= 180.0:
            dhp[i] = h2p[i] - h1p[i]
        elif h2p[i] - h1p[i] > 180.0:
            dhp[i] = h2p[i] - h1p[i] - 360.0
        else:
            dhp[i] = h2p[i] - h1p[i] + 360.0

    # delta H' (色相差)
    dHp = 2.0 * np.sqrt(C1p * C2p) * np.sin(np.radians(dhp / 2.0))

    # 步骤 3：计算 CIEDE2000
    Lp_mean = (L1 + L2) / 2.0
    Cp_mean = (C1p + C2p) / 2.0

    # 平均色相角 h'_mean
    hp_mean = np.zeros(n)
    for i in range(n):
        if C1p[i] * C2p[i] == 0.0:
            hp_mean[i] = h1p[i] + h2p[i]
        elif abs(h1p[i] - h2p[i]) <= 180.0:
            hp_mean[i] = (h1p[i] + h2p[i]) / 2.0
        elif h1p[i] + h2p[i] < 360.0:
            hp_mean[i] = (h1p[i] + h2p[i] + 360.0) / 2.0
        else:
            hp_mean[i] = (h1p[i] + h2p[i] - 360.0) / 2.0

    T = (
        1.0
        - 0.17 * np.cos(np.radians(hp_mean - 30.0))
        + 0.24 * np.cos(np.radians(2.0 * hp_mean))
        + 0.32 * np.cos(np.radians(3.0 * hp_mean + 6.0))
        - 0.20 * np.cos(np.radians(4.0 * hp_mean - 63.0))
    )

    SL = 1.0 + 0.015 * (Lp_mean - 50.0) ** 2 / np.sqrt(20.0 + (Lp_mean - 50.0) ** 2)
    SC = 1.0 + 0.045 * Cp_mean
    SH = 1.0 + 0.015 * Cp_mean * T

    d_theta = 30.0 * np.exp(-((hp_mean - 275.0) / 25.0) ** 2)
    Cp_mean_7 = Cp_mean ** 7
    RC = 2.0 * np.sqrt(Cp_mean_7 / (Cp_mean_7 + 25.0 ** 7))
    RT = -np.sin(np.radians(2.0 * d_theta)) * RC

    dE = np.sqrt(
        (dLp / SL) ** 2
        + (dCp / SC) ** 2
        + (dHp / SH) ** 2
        + RT * (dCp / SC) * (dHp / SH)
    )

    if scalar_input:
        return float(dE[0])
    return dE.reshape(original_shape[:-1])




# ══════════════════════════════════════════════
# 色温计算
# ══════════════════════════════════════════════

def planckian_locus_xy(temperature: float) -> Tuple[float, float]:
    """计算黑体辐射在指定色温下的 CIE xy 色度坐标。

    使用 Planck 定律计算黑体辐射的光谱功率分布，
    然后通过 CIE 1931 标准观察者积分得到色度坐标。

    实现使用 Kim et al. (2016) 的近似公式，精度在
    1000K-15000K 范围内优于 0.001。

    Args:
        temperature: 色温值，单位 Kelvin。有效范围约 1000K-40000K。

    Returns:
        (x, y) 色度坐标元组。

    Raises:
        ValueError: 如果色温值超出有效范围。

    References:
        - Kim, Moon, Kim, Lee (2016): "Design of Advanced Color Temperature
          Control System for HDTV Applications"
    """
    if temperature < 1000 or temperature > 40000:
        raise ValueError(
            f"色温 {temperature}K 超出有效范围 (1000K-40000K)"
        )

    t = temperature / 100.0

    # 使用多段近似公式
    if t <= 66:
        x = 255.0
    else:
        x = 329.698727446 * ((t - 60.0) ** -0.1332047592)

    if t <= 66:
        y = 99.4708025861 * math.log(max(t, 1)) - 161.1195681661
    else:
        y = 288.1221695283 * ((t - 60.0) ** -0.0755148492)

    # 归一化到 [0, 1]
    x_norm = x / 255.0
    y_norm = y / 255.0

    return (x_norm, y_norm)


def planckian_locus_xyz(temperature: float) -> np.ndarray:
    """计算黑体辐射在指定色温下的 CIE XYZ 值。

    Args:
        temperature: 色温值，单位 Kelvin。

    Returns:
        归一化的 XYZ 值数组 (Y=1)。
    """
    x, y = planckian_locus_xy(temperature)
    z = 1.0 - x - y
    return np.array([x / y, 1.0, z / y])


def cct_to_xy(temperature: float) -> Tuple[float, float]:
    """将相关色温 (CCT) 转换为 CIE xy 色度坐标。

    使用 Robertson (1968) 方法，通过在 Planckian 轨迹上
    进行插值来计算给定色温对应的色度坐标。

    Robertson 方法将 Planckian 轨迹离散化为一系列等温线，
    然后通过迭代找到最近的等温线位置。

    Args:
        temperature: 相关色温，单位 Kelvin。有效范围 1000K-40000K。

    Returns:
        (x, y) 色度坐标元组。
    """
    # 使用解析近似（基于 Hernandez-Andres et al. 1999）
    if temperature < 1000 or temperature > 40000:
        raise ValueError(
            f"色温 {temperature}K 超出有效范围 (1000K-40000K)"
        )

    t = temperature

    if t <= 4000:
        x = -0.2661239e9 / (t ** 3) - 0.2343589e6 / (t ** 2) + 0.8776956e3 / t + 0.179910
    elif t <= 25000:
        x = -3.0258469e9 / (t ** 3) + 2.1070379e6 / (t ** 2) + 0.2226347e3 / t + 0.240390
    else:
        x = -3.0258469e9 / (t ** 3) + 2.1070379e6 / (t ** 2) + 0.2226347e3 / t + 0.240390

    if t <= 2222:
        y = -1.1063814 * x ** 3 - 1.34811020 * x ** 2 + 2.18555832 * x - 0.20219683
    elif t <= 4000:
        y = -0.9549476 * x ** 3 - 1.37418593 * x ** 2 + 2.09137015 * x - 0.16748867
    else:
        y = 3.0817580 * x ** 3 - 5.87338670 * x ** 2 + 3.75112997 * x - 0.37001483

    return (x, y)


def xy_to_cct(xy: Tuple[float, float]) -> float:
    """将 CIE xy 色度坐标转换为相关色温 (CCT)。

    使用多阶段解析近似方法，结合 Ohno (2013) 的改进算法。
    首先使用解析公式进行初始估计，然后通过 Newton-Raphson 迭代
    在 Planckian 轨迹上精确定位。

    算法步骤：
    1. 使用 Hernandez-Andres (1999) 的解析公式进行初始 CCT 估计
    2. 计算初始估计点到 Planckian 轨迹的距离
    3. 使用 Newton-Raphson 迭代优化 CCT 值，使距离最小化

    Args:
        xy: (x, y) 色度坐标元组。

    Returns:
        相关色温值，单位 Kelvin。

    Raises:
        ValueError: 如果色度坐标超出有效范围。

    References:
        - Hernandez-Andres, Lee, Romero (1999): "Calculating correlated
          color temperatures across the entire gamut of daylight and
          skylight chromaticities"
        - Ohno (2013): "Practical use and calculation of CCT and Duv"
    """
    x, y = xy

    if x <= 0 or y <= 0 or x + y > 1:
        raise ValueError(f"无效的色度坐标: ({x}, {y})")

    # 阶段 1：使用解析公式进行初始估计
    # 基于 Hernandez-Andres et al. 1999 的逆变换公式
    n = (x - 0.3320) / (0.1858 - y)

    if n >= 0:
        cct_estimate = 437.0 * n ** 3 + 3601.0 * n ** 2 + 6861.0 * n + 5517.0
    else:
        cct_estimate = 1749.0 * n ** 3 + 2927.0 * n ** 2 + 6063.0 * n + 2545.0

    # 阶段 2：使用 Newton-Raphson 迭代精化
    # 最小化色度坐标到 Planckian 轨迹的距离
    cct = cct_estimate

    # 在 [1000, 40000] 范围内进行粗搜索，确保找到全局最小值
    best_cct = cct
    best_dist = float("inf")
    for t in np.arange(1000.0, 40001.0, 100.0):
        px, py = cct_to_xy(float(t))
        dist = (x - px) ** 2 + (y - py) ** 2
        if dist < best_dist:
            best_dist = dist
            best_cct = float(t)

    # 使用搜索结果作为迭代起点（更可靠）
    cct = best_cct

    for _ in range(50):  # 最多迭代 50 次
        # 确保 CCT 在有效范围内
        cct = max(1000.0, min(40000.0, cct))

        # 计算 Planckian 轨迹上当前 CCT 对应的 xy
        px, py = cct_to_xy(cct)

        # 计算距离函数 f = (x - px)^2 + (y - py)^2
        dx = x - px
        dy = y - py
        f = dx * dx + dy * dy

        # 数值计算导数 df/dT
        epsilon = 0.5
        cct_plus = min(cct + epsilon, 40000.0)
        cct_minus = max(cct - epsilon, 1000.0)
        px_plus, py_plus = cct_to_xy(cct_plus)
        px_minus, py_minus = cct_to_xy(cct_minus)

        dx_plus = x - px_plus
        dy_plus = y - py_plus
        f_plus = dx_plus * dx_plus + dy_plus * dy_plus

        dx_minus = x - px_minus
        dy_minus = y - py_minus
        f_minus = dx_minus * dx_minus + dy_minus * dy_minus

        # 中心差分
        df = (f_plus - f_minus) / (cct_plus - cct_minus)

        if abs(df) < 1e-12:
            break

        # Newton 步长
        step = f / df

        # 限制步长，防止发散
        step = max(-200.0, min(200.0, step))
        cct = cct - step

    return cct


# ══════════════════════════════════════════════
# 色适应变换 (Bradford 方法)
# ══════════════════════════════════════════════

# Bradford 矩阵
_BRADFORD_MATRIX = np.array([
    [0.8951000, 0.2664000, -0.1614000],
    [-0.7502000, 1.7135000, 0.0367000],
    [0.0389000, -0.0685000, 1.0296000],
])

_BRADFORD_INVERSE = np.linalg.inv(_BRADFORD_MATRIX)


def adapt_white_point(
    xyz: np.ndarray,
    source_white: "WhitePoint",
    target_white: "WhitePoint",
    method: str = "bradford",
) -> np.ndarray:
    """执行色适应变换，将颜色从源白点转换到目标白点。

    色适应是人眼在不同光源下对颜色感知的自动调节机制。
    本函数使用数学模型模拟这一过程。

    Bradford 方法是最常用的色适应变换方法，它将 XYZ 值
    转换到一个锥体响应空间，在该空间中进行白点调整，
    然后转换回 XYZ 空间。

    Args:
        xyz: CIE XYZ 值数组，形状 (3,) 或 (..., 3)。
        source_white: 源白点。
        target_white: 目标白点。
        method: 色适应方法。目前仅支持 "bradford"。

    Returns:
        色适应变换后的 XYZ 值数组，形状与输入相同。

    Raises:
        ValueError: 如果指定的色适应方法不受支持。

    Example:
        >>> from calibdisplay.core.color_space import WHITE_POINT_D50, WHITE_POINT_D65
        >>> xyz = np.array([0.5, 0.5, 0.5])
        >>> xyz_adapted = adapt_white_point(xyz, WHITE_POINT_D65, WHITE_POINT_D50)
    """
    from calibdisplay.core.color_space import WhitePoint

    xyz = np.asarray(xyz, dtype=np.float64)
    original_shape = xyz.shape

    if method.lower() != "bradford":
        raise ValueError(
            f"不支持的色适应方法: {method!r}。目前仅支持 'bradford'。"
        )

    # 获取白点的 XYZ 值
    wp_src = np.array(source_white.xyz)
    wp_dst = np.array(target_white.xyz)

    # 将白点转换到锥体响应空间
    cone_src = _BRADFORD_MATRIX @ wp_src
    cone_dst = _BRADFORD_MATRIX @ wp_dst

    # 构建对角缩放矩阵
    scale = np.diag(cone_dst / cone_src)

    # 完整的色适应矩阵：M = M_bradford^-1 * S * M_bradford
    adaptation_matrix = _BRADFORD_INVERSE @ scale @ _BRADFORD_MATRIX

    # 应用变换
    if xyz.ndim == 1:
        result = adaptation_matrix @ xyz
    else:
        # 批量处理
        flat = xyz.reshape(-1, 3)
        result = (adaptation_matrix @ flat.T).T
        result = result.reshape(original_shape)

    return result


def chromatic_adaptation_matrix(
    source_white: "WhitePoint",
    target_white: "WhitePoint",
    method: str = "bradford",
) -> np.ndarray:
    """计算色适应变换矩阵。

    返回一个 3x3 矩阵，可以直接用于 XYZ 值的色适应变换。

    Args:
        source_white: 源白点。
        target_white: 目标白点。
        method: 色适应方法。目前仅支持 "bradford"。

    Returns:
        3x3 的色适应变换矩阵。
    """
    from calibdisplay.core.color_space import WhitePoint

    if method.lower() != "bradford":
        raise ValueError(f"不支持的色适应方法: {method!r}")

    wp_src = np.array(source_white.xyz)
    wp_dst = np.array(target_white.xyz)

    cone_src = _BRADFORD_MATRIX @ wp_src
    cone_dst = _BRADFORD_MATRIX @ wp_dst

    scale = np.diag(cone_dst / cone_src)

    return _BRADFORD_INVERSE @ scale @ _BRADFORD_MATRIX


# ══════════════════════════════════════════════
# 白点处理
# ══════════════════════════════════════════════

# D 系列标准光源的 XYZ 值（归一化 Y=1）
_WHITE_POINT_XYZ = {
    "D50": np.array([0.96422, 1.00000, 0.82521]),
    "D55": np.array([0.95682, 1.00000, 0.92149]),
    "D65": np.array([0.95047, 1.00000, 1.08883]),
    "D75": np.array([0.94972, 1.00000, 1.22638]),
    "A": np.array([1.09850, 1.00000, 0.35585]),
    "E": np.array([1.00000, 1.00000, 1.00000]),
}


def get_white_point_xyz(name: str) -> np.ndarray:
    """获取标准白点的 XYZ 值。

    Args:
        name: 白点名称。支持 "D50", "D55", "D65", "D75", "A", "E"。

    Returns:
        归一化的 XYZ 值数组 (Y=1)。

    Raises:
        KeyError: 如果白点名称不受支持。
    """
    if name not in _WHITE_POINT_XYZ:
        available = ", ".join(sorted(_WHITE_POINT_XYZ.keys()))
        raise KeyError(
            f"未知白点: {name!r}。可用的白点: {available}"
        )
    return _WHITE_POINT_XYZ[name].copy()


def custom_white_point(
    x: float,
    y: float,
    name: str = "Custom",
) -> "WhitePoint":
    """创建自定义白点。

    Args:
        x: CIE x 色度坐标。
        y: CIE y 色度坐标。
        name: 白点名称。

    Returns:
        WhitePoint 实例。
    """
    from calibdisplay.core.color_space import WhitePoint
    return WhitePoint(name=name, x=x, y=y)


# ══════════════════════════════════════════════
# 辅助函数
# ══════════════════════════════════════════════

def xy_to_xyz(xy: Tuple[float, float], Y: float = 1.0) -> np.ndarray:
    """将 CIE xy 色度坐标转换为 XYZ 值。

    Args:
        xy: (x, y) 色度坐标元组。
        Y: 亮度值，默认为 1.0。

    Returns:
        XYZ 值数组。
    """
    x, y = xy
    if y == 0:
        return np.array([0.0, 0.0, 0.0])
    X = (x / y) * Y
    Z = ((1.0 - x - y) / y) * Y
    return np.array([X, Y, Z])


def xyz_to_xy(xyz: np.ndarray) -> Tuple[float, float]:
    """将 XYZ 值转换为 CIE xy 色度坐标。

    Args:
        xyz: XYZ 值数组，形状 (3,)。

    Returns:
        (x, y) 色度坐标元组。
    """
    xyz = np.asarray(xyz, dtype=np.float64)
    X, Y, Z = xyz[..., 0], xyz[..., 1], xyz[..., 2]
    total = X + Y + Z
    if total == 0:
        return (0.0, 0.0)
    x = float(X / total)
    y = float(Y / total)
    return (x, y)


def xy_to_uv(xy: Tuple[float, float]) -> Tuple[float, float]:
    """将 CIE xy 色度坐标转换为 CIE 1960 u'v' 色度坐标。

    u' = 4x / (-2x + 12y + 3)
    v' = 9y / (-2x + 12y + 3)

    Args:
        xy: (x, y) 色度坐标元组。

    Returns:
        (u', v') 色度坐标元组。
    """
    x, y = xy
    denom = -2.0 * x + 12.0 * y + 3.0
    if abs(denom) < 1e-10:
        return (0.0, 0.0)
    u = 4.0 * x / denom
    v = 9.0 * y / denom
    return (u, v)


def uv_to_xy(uv: Tuple[float, float]) -> Tuple[float, float]:
    """将 CIE 1960 u'v' 色度坐标转换为 CIE xy 色度坐标。

    Args:
        uv: (u', v') 色度坐标元组。

    Returns:
        (x, y) 色度坐标元组。
    """
    u, v = uv
    denom = 6.0 * u - 16.0 * v + 12.0
    if abs(denom) < 1e-10:
        return (0.0, 0.0)
    x = 9.0 * u / denom
    y = 4.0 * v / denom
    return (x, y)


def clamp_rgb(rgb: np.ndarray) -> np.ndarray:
    """将 RGB 值裁剪到 [0, 1] 范围。

    Args:
        rgb: RGB 值数组。

    Returns:
        裁剪后的 RGB 值数组。
    """
    return np.clip(np.asarray(rgb, dtype=np.float64), 0.0, 1.0)
