"""
Gamma 校正模块。

提供 Gamma 曲线的定义、计算和应用功能，包括：
- GammaCurve 类：可配置的 Gamma 曲线
- 预定义 Gamma 曲线：sRGB、L*、Rec.709、Rec.2020
- 简单幂律和分段传递函数
- 从用户视觉测试中测量 Gamma 值
- Tone Response Curve (TRC) 生成

本模块中的所有函数均为纯 Python 实现，使用 numpy 进行数组运算。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional, Tuple, Union

import numpy as np


class GammaType(Enum):
    """Gamma 曲线类型枚举。

    Attributes:
        SIMPLE: 简单幂律 Gamma 曲线 (V = L^(1/gamma))。
        SRGB: sRGB 标准分段传递函数。
        REC709: ITU-R BT.709 传递函数。
        REC2020: ITU-R BT.2020 传递函数。
        L_STAR: CIE L* 传递函数。
        PIECEWISE: 自定义分段传递函数。
    """

    SIMPLE = "simple"
    SRGB = "srgb"
    REC709 = "rec709"
    REC2020 = "rec2020"
    L_STAR = "l_star"
    PIECEWISE = "piecewise"


@dataclass
class GammaCurve:
    """可配置的 Gamma 曲线。

    支持简单幂律和分段传递函数，用于描述显示器的
    电光转换特性（EOTF）或光电转换特性（OETF）。

    Attributes:
        gamma_type: Gamma 曲线类型。
        gamma: Gamma 值（仅对 SIMPLE 类型有效）。
        name: 曲线名称。
        description: 曲线描述。
        linear_threshold: 线性区间阈值（仅对分段函数有效）。
            输入值低于此阈值时使用线性映射。
        linear_slope: 线性区间斜率（仅对分段函数有效）。
        forward_func: 自定义正向传递函数（编码）。
        inverse_func: 自定义反向传递函数（解码）。
    """

    gamma_type: GammaType = GammaType.SIMPLE
    gamma: float = 2.2
    name: str = "Custom Gamma"
    description: str = ""
    linear_threshold: float = 0.0
    linear_slope: float = 0.0
    forward_func: Optional[Callable[[np.ndarray], np.ndarray]] = None
    inverse_func: Optional[Callable[[np.ndarray], np.ndarray]] = None

    @classmethod
    def simple_gamma(cls, gamma: float, name: Optional[str] = None) -> GammaCurve:
        """创建简单幂律 Gamma 曲线。

        传递函数：V = L^(1/gamma)
        反函数：L = V^gamma

        Args:
            gamma: Gamma 指数值。常见值：2.2（大多数显示器）、1.8（Mac）。
            name: 曲线名称。如果为 None，自动生成为 "Gamma {gamma}"。

        Returns:
            配置好的 GammaCurve 实例。
        """
        return cls(
            gamma_type=GammaType.SIMPLE,
            gamma=gamma,
            name=name or f"Gamma {gamma}",
            description=f"简单幂律 Gamma 曲线，gamma = {gamma}",
        )

    @classmethod
    def piecewise_gamma(
        cls,
        gamma: float,
        linear_threshold: float,
        linear_slope: Optional[float] = None,
        name: Optional[str] = None,
    ) -> GammaCurve:
        """创建分段 Gamma 曲线。

        在低亮度区域使用线性映射，在高亮度区域使用幂律映射。
        这是大多数现代显示器传递函数的结构。

        Args:
            gamma: 高亮度区域的 Gamma 指数值。
            linear_threshold: 线性区间的截止阈值。
            linear_slope: 线性区间的斜率。
                如果为 None，则根据阈值和 gamma 自动计算以确保连续性。
            name: 曲线名称。

        Returns:
            配置好的 GammaCurve 实例。
        """
        if linear_slope is None:
            # 确保在阈值处连续
            linear_slope = (linear_threshold ** ((1.0 / gamma) - 1.0)) * (
                1.0 / gamma
            )

        return cls(
            gamma_type=GammaType.PIECEWISE,
            gamma=gamma,
            name=name or f"Piecewise Gamma {gamma}",
            description=(
                f"分段 Gamma 曲线，gamma = {gamma}，"
                f"线性阈值 = {linear_threshold}，线性斜率 = {linear_slope:.6f}"
            ),
            linear_threshold=linear_threshold,
            linear_slope=linear_slope,
        )

    @classmethod
    def custom(
        cls,
        forward: Callable[[np.ndarray], np.ndarray],
        inverse: Callable[[np.ndarray], np.ndarray],
        name: str = "Custom Gamma",
        description: str = "",
    ) -> GammaCurve:
        """创建自定义 Gamma 曲线。

        使用用户提供的正向和反向传递函数。

        Args:
            forward: 正向传递函数（编码），输入线性值，输出编码值。
            inverse: 反向传递函数（解码），输入编码值，输出线性值。
            name: 曲线名称。
            description: 曲线描述。

        Returns:
            配置好的 GammaCurve 实例。
        """
        return cls(
            gamma_type=GammaType.PIECEWISE,
            gamma=0.0,
            name=name,
            description=description,
            forward_func=forward,
            inverse_func=inverse,
        )

    def encode(self, linear: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
        """正向传递函数：将线性值编码为非线性（Gamma 校正）值。

        这是 EOTF（电光转换函数）的逆操作，即 OETF。

        Args:
            linear: 线性光强值，范围 [0, 1]。
                可以是标量或 numpy 数组。

        Returns:
            Gamma 编码后的值，范围 [0, 1]。
        """
        if self.forward_func is not None:
            return self.forward_func(np.asarray(linear, dtype=np.float64))

        linear = np.asarray(linear, dtype=np.float64)

        if self.gamma_type == GammaType.SIMPLE:
            return self._encode_simple(linear)
        elif self.gamma_type == GammaType.SRGB:
            return self._encode_srgb(linear)
        elif self.gamma_type == GammaType.REC709:
            return self._encode_rec709(linear)
        elif self.gamma_type == GammaType.REC2020:
            return self._encode_rec2020(linear)
        elif self.gamma_type == GammaType.L_STAR:
            return self._encode_l_star(linear)
        elif self.gamma_type == GammaType.PIECEWISE:
            return self._encode_piecewise(linear)
        else:
            raise ValueError(f"不支持的 Gamma 类型: {self.gamma_type}")

    def decode(self, encoded: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
        """反向传递函数：将非线性（Gamma 校正）值解码为线性值。

        这是 EOTF（电光转换函数）操作。

        Args:
            encoded: Gamma 编码值，范围 [0, 1]。
                可以是标量或 numpy 数组。

        Returns:
            线性光强值，范围 [0, 1]。
        """
        if self.inverse_func is not None:
            return self.inverse_func(np.asarray(encoded, dtype=np.float64))

        encoded = np.asarray(encoded, dtype=np.float64)

        if self.gamma_type == GammaType.SIMPLE:
            return self._decode_simple(encoded)
        elif self.gamma_type == GammaType.SRGB:
            return self._decode_srgb(encoded)
        elif self.gamma_type == GammaType.REC709:
            return self._decode_rec709(encoded)
        elif self.gamma_type == GammaType.REC2020:
            return self._decode_rec2020(encoded)
        elif self.gamma_type == GammaType.L_STAR:
            return self._decode_l_star(encoded)
        elif self.gamma_type == GammaType.PIECEWISE:
            return self._decode_piecewise(encoded)
        else:
            raise ValueError(f"不支持的 Gamma 类型: {self.gamma_type}")

    def generate_trc(
        self,
        n_points: int = 256,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """生成 Tone Response Curve (TRC) 数据。

        TRC 描述了输入信号值与输出亮度之间的关系。

        Args:
            n_points: 采样点数量，默认为 256。

        Returns:
            元组 (input_values, output_values)：
            - input_values: 输入值数组，均匀分布在 [0, 1]。
            - output_values: 对应的输出线性亮度值。
        """
        inputs = np.linspace(0.0, 1.0, n_points)
        outputs = self.decode(inputs)
        return inputs, outputs

    def effective_gamma(
        self,
        reference_point: float = 0.5,
    ) -> float:
        """计算在指定参考点处的有效 Gamma 值。

        对于分段传递函数，有效 Gamma 会因参考点位置而异。

        Args:
            reference_point: 参考点位置，范围 (0, 1)，默认为 0.5。

        Returns:
            在参考点处的有效 Gamma 值。
        """
        # 在参考点附近取微小增量来计算局部斜率
        delta = 1e-6
        ref = np.clip(reference_point, delta, 1.0 - delta)

        y_plus = float(self.decode(ref + delta))
        y_minus = float(self.decode(ref - delta))

        # 局部斜率（对数-对数空间）
        if y_plus > 0 and y_minus > 0:
            slope = (math.log(y_plus) - math.log(y_minus)) / (
                math.log(ref + delta) - math.log(ref - delta)
            )
            return 1.0 / slope
        else:
            return self.gamma

    # ──────────────────────────────────────────
    # 内部编码/解码方法
    # ──────────────────────────────────────────

    def _encode_simple(self, linear: np.ndarray) -> np.ndarray:
        """简单幂律编码。"""
        return np.power(np.clip(linear, 0.0, 1.0), 1.0 / self.gamma)

    def _decode_simple(self, encoded: np.ndarray) -> np.ndarray:
        """简单幂律解码。"""
        return np.power(np.clip(encoded, 0.0, 1.0), self.gamma)

    @staticmethod
    def _encode_srgb(linear: np.ndarray) -> np.ndarray:
        """sRGB 编码（IEC 61966-2-1）。

        分段函数：
        - V < 0.0031308: V = 12.92 * L
        - V >= 0.0031308: V = 1.055 * L^(1/2.4) - 0.055
        """
        linear = np.clip(linear, 0.0, 1.0)
        threshold = 0.0031308
        result = np.where(
            linear <= threshold,
            12.92 * linear,
            1.055 * np.power(linear, 1.0 / 2.4) - 0.055,
        )
        return np.clip(result, 0.0, 1.0)

    @staticmethod
    def _decode_srgb(encoded: np.ndarray) -> np.ndarray:
        """sRGB 解码（IEC 61966-2-1）。

        分段函数：
        - L < 0.04045: L = V / 12.92
        - L >= 0.04045: L = ((V + 0.055) / 1.055)^2.4
        """
        encoded = np.clip(encoded, 0.0, 1.0)
        threshold = 0.04045
        result = np.where(
            encoded <= threshold,
            encoded / 12.92,
            np.power((encoded + 0.055) / 1.055, 2.4),
        )
        return np.clip(result, 0.0, 1.0)

    @staticmethod
    def _encode_rec709(linear: np.ndarray) -> np.ndarray:
        """Rec.709 编码（ITU-R BT.709）。

        分段函数：
        - V < 4.5 * 0.018: V = 4.500 * L
        - V >= 4.5 * 0.018: V = 1.099 * L^0.45 - 0.099
        """
        linear = np.clip(linear, 0.0, 1.0)
        threshold = 4.5 * 0.018  # 0.081
        result = np.where(
            linear < threshold,
            4.500 * linear,
            1.099 * np.power(linear, 0.45) - 0.099,
        )
        return np.clip(result, 0.0, 1.0)

    @staticmethod
    def _decode_rec709(encoded: np.ndarray) -> np.ndarray:
        """Rec.709 解码（ITU-R BT.709）。

        分段函数：
        - L < 0.081: L = V / 4.500
        - L >= 0.081: L = ((V + 0.099) / 1.099)^(1/0.45)
        """
        encoded = np.clip(encoded, 0.0, 1.0)
        threshold = 0.081
        result = np.where(
            encoded < threshold,
            encoded / 4.500,
            np.power((encoded + 0.099) / 1.099, 1.0 / 0.45),
        )
        return np.clip(result, 0.0, 1.0)

    @staticmethod
    def _encode_rec2020(linear: np.ndarray) -> np.ndarray:
        """Rec.2020 编码（ITU-R BT.2020）。

        使用与 BT.709 相同的分段结构，但参数不同：
        - alpha = 1.09929682680944
        - beta = 0.018053968510807
        """
        linear = np.clip(linear, 0.0, 1.0)
        alpha = 1.09929682680944
        beta = 0.018053968510807
        threshold = beta * 4.5  # 0.0812428582986315

        result = np.where(
            linear < threshold,
            4.500 * linear,
            alpha * np.power(linear, 0.45) - (alpha - 1.0),
        )
        return np.clip(result, 0.0, 1.0)

    @staticmethod
    def _decode_rec2020(encoded: np.ndarray) -> np.ndarray:
        """Rec.2020 解码（ITU-R BT.2020）。

        使用与 BT.709 相同的分段结构，但参数不同。
        """
        encoded = np.clip(encoded, 0.0, 1.0)
        alpha = 1.09929682680944
        beta = 0.018053968510807
        threshold = beta * 4.5

        result = np.where(
            encoded < threshold,
            encoded / 4.500,
            np.power((encoded + (alpha - 1.0)) / alpha, 1.0 / 0.45),
        )
        return np.clip(result, 0.0, 1.0)

    @staticmethod
    def _encode_l_star(linear: np.ndarray) -> np.ndarray:
        """CIE L* 编码。

        L* = 116 * f(Y/Yn) - 16
        其中 f(t) = t^(1/3) 当 t > (6/29)^3
              f(t) = t / (3 * (6/29)^2) + 4/29 当 t <= (6/29)^3

        这里将 L* 归一化到 [0, 1] 范围（除以 100）。
        """
        linear = np.clip(linear, 0.0, 1.0)
        delta = 6.0 / 29.0
        result = np.where(
            linear > delta ** 3,
            np.power(linear, 1.0 / 3.0),
            linear / (3.0 * delta * delta) + 4.0 / 29.0,
        )
        return np.clip(result, 0.0, 1.0)

    @staticmethod
    def _decode_l_star(encoded: np.ndarray) -> np.ndarray:
        """CIE L* 解码。

        将归一化的 L* 值转换回线性值。
        """
        encoded = np.clip(encoded, 0.0, 1.0)
        delta = 6.0 / 29.0
        result = np.where(
            encoded > delta,
            np.power(encoded, 3.0),
            3.0 * delta * delta * (encoded - 4.0 / 29.0),
        )
        return np.clip(result, 0.0, 1.0)

    def _encode_piecewise(self, linear: np.ndarray) -> np.ndarray:
        """自定义分段编码。"""
        linear = np.clip(linear, 0.0, 1.0)
        threshold = self.linear_threshold
        slope = self.linear_slope

        result = np.where(
            linear <= threshold,
            slope * linear,
            np.power(
                (linear - (1.0 + slope * threshold) / (1.0 + slope - slope * threshold))
                * (1.0 + slope - slope * threshold) / (1.0 - threshold)
                + threshold,
                1.0 / self.gamma,
            ),
        )

        # 简化版本：使用标准 sRGB 风格的分段函数
        # 线性区间 + 幂律区间
        a = slope
        b = threshold
        gamma = self.gamma

        # 确保连续性
        # 在 b 处：a * b = ((b + c) / (1 + c))^(1/gamma)
        # 其中 c 使得函数在 (1,1) 处通过
        c = (1.0 - a * b) / (a * b) if a * b > 0 else 0.0

        result = np.where(
            linear <= b,
            a * linear,
            np.power((linear + c) / (1.0 + c), 1.0 / gamma),
        )
        return np.clip(result, 0.0, 1.0)

    def _decode_piecewise(self, encoded: np.ndarray) -> np.ndarray:
        """自定义分段解码。"""
        encoded = np.clip(encoded, 0.0, 1.0)
        threshold = self.linear_threshold
        slope = self.linear_slope

        a = slope
        b = threshold
        gamma = self.gamma

        c = (1.0 - a * b) / (a * b) if a * b > 0 else 0.0

        result = np.where(
            encoded <= a * b,
            encoded / a,
            np.power(encoded, gamma) * (1.0 + c) - c,
        )
        return np.clip(result, 0.0, 1.0)

    def __repr__(self) -> str:
        return (
            f"GammaCurve(name={self.name!r}, "
            f"type={self.gamma_type.value}, "
            f"gamma={self.gamma})"
        )


# ──────────────────────────────────────────────
# 预定义 Gamma 曲线
# ──────────────────────────────────────────────

SRGB_GAMMA: GammaCurve = GammaCurve(
    gamma_type=GammaType.SRGB,
    gamma=2.4,
    name="sRGB",
    description="IEC 61966-2-1 sRGB 标准传递函数",
)
"""sRGB 标准传递函数。

编码：分段函数，线性区间阈值 0.0031308，斜率 12.92，
幂律区间指数 1/2.4，偏移 -0.055。"""

GAMMA_22: GammaCurve = GammaCurve.simple_gamma(2.2, name="Gamma 2.2")
"""简单 2.2 Gamma 曲线。大多数显示器的标准 Gamma 值。"""

GAMMA_18: GammaCurve = GammaCurve.simple_gamma(1.8, name="Gamma 1.8")
"""简单 1.8 Gamma 曲线。传统 Mac 系统使用的 Gamma 值。"""

REC709_GAMMA: GammaCurve = GammaCurve(
    gamma_type=GammaType.REC709,
    gamma=1.0 / 0.45,
    name="Rec.709",
    description="ITU-R BT.709 传递函数，用于高清电视",
)
"""ITU-R BT.709 传递函数。

编码：分段函数，线性区间阈值 0.081，斜率 4.5，
幂律区间指数 0.45。"""

REC2020_GAMMA: GammaCurve = GammaCurve(
    gamma_type=GammaType.REC2020,
    gamma=1.0 / 0.45,
    name="Rec.2020",
    description="ITU-R BT.2020 传递函数，用于超高清电视",
)
"""ITU-R BT.2020 传递函数。

编码：分段函数，参数与 BT.709 类似但数值略有不同，
alpha = 1.09929682680944，beta = 0.018053968510807。"""

L_STAR_GAMMA: GammaCurve = GammaCurve(
    gamma_type=GammaType.L_STAR,
    gamma=3.0,
    name="L*",
    description="CIE L* 感知均匀传递函数",
)
"""CIE L* 传递函数。

基于人眼感知均匀性的传递函数，近似 gamma 3.0，
但在暗部使用线性区间以避免无限斜率。"""


# ──────────────────────────────────────────────
# Gamma 测量工具函数
# ──────────────────────────────────────────────

def measure_gamma_from_visual_test(
    observed_values: np.ndarray,
    target_values: np.ndarray,
) -> float:
    """从视觉测试数据中测量有效 Gamma 值。

    通过比较用户观察到的亮度值与目标亮度值，
    使用最小二乘法拟合 Gamma 参数。

    测量原理：
    如果显示器的实际 Gamma 为 gamma_actual，用户在测试中
    观察到的亮度值与目标值之间的关系为：
        observed = target^(1/gamma_actual)

    因此：
        log(observed) = (1/gamma_actual) * log(target)

    Args:
        observed_values: 用户观察到的亮度值数组，范围 [0, 1]。
        target_values: 对应的目标亮度值数组，范围 [0, 1]。

    Returns:
        测量得到的 Gamma 值。

    Raises:
        ValueError: 如果输入数据无效（包含零值或长度不匹配）。
    """
    observed = np.asarray(observed_values, dtype=np.float64)
    target = np.asarray(target_values, dtype=np.float64)

    if observed.shape != target.shape:
        raise ValueError(
            f"观察值和目标值形状不匹配: {observed.shape} vs {target.shape}"
        )

    if len(observed) < 2:
        raise ValueError("至少需要 2 个数据点来测量 Gamma")

    # 过滤掉零值和无效值
    valid_mask = (observed > 1e-10) & (target > 1e-10)
    if np.sum(valid_mask) < 2:
        raise ValueError("有效数据点不足（太多零值或无效值）")

    obs_valid = observed[valid_mask]
    tgt_valid = target[valid_mask]

    # 对数-对数线性回归
    log_obs = np.log(obs_valid)
    log_tgt = np.log(tgt_valid)

    # 最小二乘拟合：log_obs = slope * log_tgt + intercept
    # slope = 1/gamma_actual
    n = len(log_tgt)
    sum_x = np.sum(log_tgt)
    sum_y = np.sum(log_obs)
    sum_xx = np.sum(log_tgt * log_tgt)
    sum_xy = np.sum(log_tgt * log_obs)

    denominator = n * sum_xx - sum_x * sum_x
    if abs(denominator) < 1e-15:
        return 2.2  # 回退到默认值

    slope = (n * sum_xy - sum_x * sum_y) / denominator

    if abs(slope) < 1e-10:
        return 2.2  # 回退到默认值

    return 1.0 / slope


def fit_gamma_curve(
    input_values: np.ndarray,
    output_values: np.ndarray,
    curve_type: GammaType = GammaType.SIMPLE,
) -> GammaCurve:
    """从输入-输出数据拟合 Gamma 曲线。

    使用最小二乘法从测量的 TRC 数据中拟合 Gamma 参数。

    Args:
        input_values: 输入信号值数组，范围 [0, 1]。
        output_values: 对应的输出亮度值数组，范围 [0, 1]。
        curve_type: 要拟合的曲线类型，默认为 SIMPLE。

    Returns:
        拟合得到的 GammaCurve 实例。
    """
    inputs = np.asarray(input_values, dtype=np.float64)
    outputs = np.asarray(output_values, dtype=np.float64)

    if curve_type == GammaType.SIMPLE:
        gamma = measure_gamma_from_visual_test(outputs, inputs)
        return GammaCurve.simple_gamma(round(gamma, 3))
    elif curve_type == GammaType.SRGB:
        # 对于 sRGB 类型，返回标准 sRGB 曲线
        return SRGB_GAMMA
    elif curve_type == GammaType.REC709:
        return REC709_GAMMA
    else:
        # 对于其他类型，使用简单拟合作为回退
        gamma = measure_gamma_from_visual_test(outputs, inputs)
        return GammaCurve.simple_gamma(round(gamma, 3))


def generate_gamma_table(
    curve: GammaCurve,
    bit_depth: int = 8,
) -> np.ndarray:
    """生成 Gamma 查找表 (LUT)。

    创建从编码值到线性值的查找表，用于快速 Gamma 转换。

    Args:
        curve: Gamma 曲线。
        bit_depth: 位深度，决定 LUT 的大小 (2^bit_depth)。
            常用值：8（256 级）、10（1024 级）、12（4096 级）。

    Returns:
        形状为 (2^bit_depth,) 的 numpy 数组，包含每个编码值
        对应的线性值。
    """
    n_levels = 2 ** bit_depth
    encoded = np.linspace(0.0, 1.0, n_levels)
    linear = curve.decode(encoded)
    return linear
