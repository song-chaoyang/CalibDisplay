"""
ICC Profile 创建和管理模块。

提供 ICC Profile 的创建、读取、修改和保存功能，包括：
- ICCProfile 类：完整的 ICC Profile 数据结构
- 支持 ICC v2 和 v4 格式
- 创建 sRGB-like 自定义 Profile
- 从校准结果创建 Profile（gamma 曲线 + 色温 + 三原色）
- 解析现有 ICC Profile 提取参数
- 保存 Profile 到 .icc 文件
- 使用 struct 模块处理二进制 ICC 格式（无外部 ICC 库依赖）

本模块中的所有函数均为纯 Python 实现，使用 struct 处理二进制数据。
"""

from __future__ import annotations

import math
import struct
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np


# ══════════════════════════════════════════════
# ICC 签名常量
# ══════════════════════════════════════════════

class ICCSignature:
    """ICC 规范中定义的签名常量。

    这些常量用于 ICC Profile 的头部、标签表和标签数据中，
    用于标识 Profile 类型、色彩空间、标签类型等。
    """

    # Profile 版本
    VERSION_2_1 = b'\x02\x10\x00\x00'  # ICC v2.1
    VERSION_2_4 = b'\x02\x40\x00\x00'  # ICC v2.4
    VERSION_4_0 = b'\x04\x00\x00\x00'  # ICC v4.0
    VERSION_4_2 = b'\x04\x20\x00\x00'  # ICC v4.2
    VERSION_4_3 = b'\x04\x30\x00\x00'  # ICC v4.3

    # Profile/ColorSpace 类型签名
    CLASS_INPUT = b'scnr'      # 输入设备
    CLASS_DISPLAY = b'mntr'    # 显示设备
    CLASS_OUTPUT = b'prtr'     # 输出设备
    CLASS_LINK = b'link'       # 设备链接
    CLASS_ABSTRACT = b'abst'   # 抽象
    CLASS_COLORSPACE = b'spac' # 色彩空间转换

    # 色彩空间签名
    CS_XYZ = b'XYZ '
    CS_LAB = b'Lab '
    CS_LUV = b'Luv '
    CS_YCBCR = b'YCbCr'
    CS_YXY = b'Yxy '
    CS_RGB = b'RGB '
    CS_GRAY = b'GRAY'
    CS_CMYK = b'CMYK'
    CS_CMY = b'CMY '

    # PCS (Profile Connection Space) 签名
    PCS_XYZ = b'XYZ '
    PCS_LAB = b'Lab '

    # 主要渲染意图
    RI_PERCEPTUAL = 0
    RI_RELATIVE = 1
    RI_SATURATION = 2
    RI_ABSOLUTE = 3

    # 标签类型签名
    TYPE_DESC = b'desc'        # 描述
    TYPE_TEXT = b'text'        # 文本
    TYPE_SIG = b'sig '         # 签名
    TYPE_MEAS = b'meas'        # 测量数据
    TYPE_XYZ = b'XYZ '         # XYZ 数据
    TYPE_CURV = b'curv'        # 曲线
    TYPE_PARC = b'para'        # 参数曲线
    TYPE_SF32 = b'sf32'        # s15Fixed16Number 数组
    TYPE_MFT1 = b'mft1'        # 8-bit LUT
    TYPE_MFT2 = b'mft2'        # 16-bit LUT
    TYPE_MAB = b'mAB '         # 多维转换 (A2B)
    TYPE_MBA = b'mBA '         # 多维转换 (B2A)
    TYPE_CHAD = b'chad'        # 色适应矩阵

    # 标签签名
    TAG_DESC = b'desc'         # Profile 描述
    TAG_COPYRIGHT = b'cprt'    # 版权信息
    TAG_MEDIA_WHITE = b'wtpt'  # 媒体白点
    TAG_CHROMATIC_ADAPT = b'chad'  # 色适应矩阵
    TAG_RED_XYZ = b'rXYZ'     # 红色 XYZ 三刺激值
    TAG_GREEN_XYZ = b'gXYZ'   # 绿色 XYZ 三刺激值
    TAG_BLUE_XYZ = b'bXYZ'    # 蓝色 XYZ 三刺激值
    TAG_RED_TRC = b'rTRC'     # 红色 TRC
    TAG_GREEN_TRC = b'gTRC'   # 绿色 TRC
    TAG_BLUE_TRC = b'bTRC'    # 蓝色 TRC
    TAG_A2B0 = b'A2B0'        # Device to PCS (A2B)
    TAG_B2A0 = b'B2A0'        # PCS to Device (B2A)
    TAG_MEASUREMENT = b'meas'  # 测量数据
    TAG_LUMINANCE = b'lumi'   # 显示亮度
    TAG_VIEWING_COND = b'vued' # 观看条件

    # 平台签名
    PLATFORM_APPLE = b'APPL'
    PLATFORM_MICROSOFT = b'MSFT'
    PLATFORM_SGI = b'SGI '
    PLATFORM_SUN = b'SUNW'

    # 文件头大小
    HEADER_SIZE = 128
    TAG_TABLE_ENTRY_SIZE = 12


class ICCVersion(Enum):
    """ICC Profile 版本枚举。"""
    V2 = 2
    V4 = 4


# ══════════════════════════════════════════════
# ICC 数据类型
# ══════════════════════════════════════════════

@dataclass
class ICCHeader:
    """ICC Profile 文件头。

    ICC Profile 文件头为 128 字节，包含 Profile 的元数据信息。

    Attributes:
        profile_size: Profile 文件总大小（字节）。
        preferred_cmm: 首选 CMM 类型签名。
        profile_version: Profile 版本。
        profile_class: Profile 设备类。
        data_color_space: 数据色彩空间。
        pcs: Profile Connection Space。
        creation_date: 创建日期 (year, month, day)。
        creation_time: 创建时间 (hour, minute, second)。
        platform: 平台签名。
        flags: Profile 标志位。
        device_manufacturer: 设备制造商。
        device_model: 设备型号。
        device_attributes: 设备属性。
        rendering_intent: 默认渲染意图。
        pcs_illuminant: PCS 照明体 XYZ 值 (D50)。
        profile_creator: Profile 创建者。
        profile_id: Profile ID (MD5 校验和)。
        reserved: 保留字段。
    """

    profile_size: int = 0
    preferred_cmm: bytes = b'\x00\x00\x00\x00'
    profile_version: bytes = ICCSignature.VERSION_4_3
    profile_class: bytes = ICCSignature.CLASS_DISPLAY
    data_color_space: bytes = ICCSignature.CS_RGB
    pcs: bytes = ICCSignature.PCS_XYZ
    creation_date: Tuple[int, int, int] = (2024, 1, 1)
    creation_time: Tuple[int, int, int] = (0, 0, 0)
    platform: bytes = ICCSignature.PLATFORM_APPLE
    flags: int = 0
    device_manufacturer: bytes = b'\x00\x00\x00\x00'
    device_model: bytes = b'\x00\x00\x00\x00'
    device_attributes: Tuple[int, int] = (0, 0)
    rendering_intent: int = ICCSignature.RI_RELATIVE
    pcs_illuminant: Tuple[float, float, float] = (0.9642, 1.0000, 0.8249)
    profile_creator: bytes = b'\x00\x00\x00\x00'
    profile_id: bytes = b'\x00' * 16
    reserved: bytes = b'\x00' * 28

    def to_bytes(self) -> bytes:
        """将文件头序列化为 128 字节的二进制数据。"""
        data = bytearray()

        # 偏移 0: Profile 大小 (4 bytes, big-endian)
        data += struct.pack('>I', self.profile_size)

        # 偏移 4: 首选 CMM (4 bytes)
        data += self.preferred_cmm

        # 偏移 8: Profile 版本 (4 bytes)
        data += self.profile_version

        # 偏移 12: Profile 设备类 (4 bytes)
        data += self.profile_class

        # 偏移 16: 数据色彩空间 (4 bytes)
        data += self.data_color_space

        # 偏移 20: PCS (4 bytes)
        data += self.pcs

        # 偏移 24-35: 创建日期时间 (12 bytes, uint16 each)
        data += struct.pack('>6H',
                            self.creation_date[0], self.creation_date[1], self.creation_date[2],
                            self.creation_time[0], self.creation_time[1], self.creation_time[2])

        # 偏移 36: 文件签名 'acsp' (4 bytes)
        data += b'acsp'

        # 偏移 40: 平台签名 (4 bytes)
        data += self.platform

        # 偏移 44: 标志位 (4 bytes)
        data += struct.pack('>I', self.flags)

        # 偏移 48: 设备制造商 (4 bytes)
        data += self.device_manufacturer

        # 偏移 52: 设备型号 (4 bytes)
        data += self.device_model

        # 偏移 56-63: 设备属性 (8 bytes)
        data += struct.pack('>II', self.device_attributes[0], self.device_attributes[1])

        # 偏移 64: 渲染意图 (4 bytes)
        data += struct.pack('>I', self.rendering_intent)

        # 偏移 68-79: PCS 照明体 XYZ (12 bytes, s15Fixed16Number)
        data += self._encode_s15fixed16(self.pcs_illuminant[0])
        data += self._encode_s15fixed16(self.pcs_illuminant[1])
        data += self._encode_s15fixed16(self.pcs_illuminant[2])

        # 偏移 80: Profile 创建者 (4 bytes)
        data += self.profile_creator

        # 偏移 84-99: Profile ID (16 bytes)
        data += self.profile_id

        # 偏移 100-127: 保留 (28 bytes)
        data += self.reserved

        return bytes(data)

    @classmethod
    def from_bytes(cls, data: bytes) -> ICCHeader:
        """从 128 字节的二进制数据解析文件头。"""
        if len(data) < ICCSignature.HEADER_SIZE:
            raise ValueError(
                f"ICC 文件头数据不足：需要 {ICCSignature.HEADER_SIZE} 字节，"
                f"实际 {len(data)} 字节"
            )

        header = cls()

        # 验证文件签名
        file_signature = data[36:40]
        if file_signature != b'acsp':
            raise ValueError(
                f"无效的 ICC Profile 文件签名: {file_signature!r}，"
                f"应为 b'acsp'"
            )

        header.profile_size = struct.unpack('>I', data[0:4])[0]
        header.preferred_cmm = data[4:8]
        header.profile_version = data[8:12]
        header.profile_class = data[12:16]
        header.data_color_space = data[16:20]
        header.pcs = data[20:24]

        date_time = struct.unpack('>6H', data[24:36])
        header.creation_date = (date_time[0], date_time[1], date_time[2])
        header.creation_time = (date_time[3], date_time[4], date_time[5])

        header.platform = data[40:44]
        header.flags = struct.unpack('>I', data[44:48])[0]
        header.device_manufacturer = data[48:52]
        header.device_model = data[52:56]
        attrs = struct.unpack('>II', data[56:64])
        header.device_attributes = (attrs[0], attrs[1])
        header.rendering_intent = struct.unpack('>I', data[64:68])[0]

        header.pcs_illuminant = (
            cls._decode_s15fixed16(data[68:72]),
            cls._decode_s15fixed16(data[72:76]),
            cls._decode_s15fixed16(data[76:80]),
        )

        header.profile_creator = data[80:84]
        header.profile_id = data[84:100]
        header.reserved = data[100:128]

        return header

    @staticmethod
    def _encode_s15fixed16(value: float) -> bytes:
        """将浮点数编码为 s15Fixed16Number 格式。

        s15Fixed16Number 使用 4 字节表示一个有符号定点数，
        其中 16 位整数部分和 16 位小数部分。
        """
        fixed = int(round(value * 65536.0))
        return struct.pack('>i', fixed)

    @staticmethod
    def _decode_s15fixed16(data: bytes) -> float:
        """将 s15Fixed16Number 格式解码为浮点数。"""
        fixed = struct.unpack('>i', data)[0]
        return fixed / 65536.0

    @property
    def version_number(self) -> Tuple[int, int]:
        """返回 Profile 版本号 (major, minor)。"""
        major = self.profile_version[0]
        minor = (self.profile_version[1] & 0xF0) >> 4
        return (major, minor)

    @property
    def is_v4(self) -> bool:
        """判断是否为 ICC v4 Profile。"""
        return self.profile_version[0] >= 4

    def __repr__(self) -> str:
        cs = self.data_color_space.decode('ascii', errors='replace').strip()
        cls_name = self.profile_class.decode('ascii', errors='replace').strip()
        ver = f"{self.version_number[0]}.{self.version_number[1]}"
        return (
            f"ICCHeader(version={ver}, class={cls_name}, "
            f"color_space={cs}, size={self.profile_size})"
        )


@dataclass
class ICCTag:
    """ICC Profile 标签。

    每个标签包含签名、偏移量、大小和实际数据。

    Attributes:
        signature: 标签签名（4 字节）。
        offset: 标签数据在文件中的偏移量。
        size: 标签数据大小（字节）。
        data: 标签的原始二进制数据。
    """

    signature: bytes
    offset: int = 0
    size: int = 0
    data: bytes = b''

    def __repr__(self) -> str:
        sig = self.signature.decode('ascii', errors='replace').strip()
        return f"ICCTag(signature={sig!r}, offset={self.offset}, size={self.size})"


# ══════════════════════════════════════════════
# ICC Profile 主类
# ══════════════════════════════════════════════

class ICCProfile:
    """ICC Profile 创建和管理类。

    提供完整的 ICC Profile 创建、读取、修改和保存功能。
    支持 ICC v2 和 v4 格式，使用 struct 模块处理所有二进制数据。

    使用示例::

        # 创建 sRGB-like 自定义 Profile
        profile = ICCProfile.create_srgb_like(
            gamma=2.2,
            white_point=(0.3127, 0.3290),
            description="My Custom sRGB Profile"
        )
        profile.save("custom_srgb.icc")

        # 从校准结果创建 Profile
        profile = ICCProfile.from_calibration(
            gamma_curves=red_trc, green_trc, blue_trc,
            color_temperature=6500,
            primaries_red=(0.64, 0.33),
            primaries_green=(0.30, 0.60),
            primaries_blue=(0.15, 0.06),
        )

        # 读取现有 Profile
        profile = ICCProfile.from_file("existing.icc")
        print(profile.description)
        print(profile.white_point_xyz)

    Attributes:
        header: ICC Profile 文件头。
        tags: 标签字典，键为标签签名，值为 ICCTag 对象。
        version: ICC 版本。
    """

    def __init__(
        self,
        version: ICCVersion = ICCVersion.V4,
        profile_class: bytes = ICCSignature.CLASS_DISPLAY,
        color_space: bytes = ICCSignature.CS_RGB,
        pcs: bytes = ICCSignature.PCS_XYZ,
    ) -> None:
        """初始化 ICC Profile。

        Args:
            version: ICC 版本，默认为 v4。
            profile_class: Profile 设备类签名。
            color_space: 数据色彩空间签名。
            pcs: Profile Connection Space 签名。
        """
        self.version = version
        self.tags: Dict[bytes, ICCTag] = {}

        # 设置版本字节
        if version == ICCVersion.V2:
            version_bytes = ICCSignature.VERSION_2_4
        else:
            version_bytes = ICCSignature.VERSION_4_3

        # 初始化文件头
        now = time.localtime()
        self.header = ICCHeader(
            profile_version=version_bytes,
            profile_class=profile_class,
            data_color_space=color_space,
            pcs=pcs,
            creation_date=(now.tm_year, now.tm_mon, now.tm_mday),
            creation_time=(now.tm_hour, now.tm_min, now.tm_sec),
            platform=ICCSignature.PLATFORM_APPLE,
            rendering_intent=ICCSignature.RI_RELATIVE,
        )

    # ──────────────────────────────────────────
    # 工厂方法
    # ──────────────────────────────────────────

    @classmethod
    def create_srgb_like(
        cls,
        gamma: float = 2.2,
        white_point: Tuple[float, float] = (0.3127, 0.3290),
        primaries_red: Tuple[float, float] = (0.6400, 0.3300),
        primaries_green: Tuple[float, float] = (0.3000, 0.6000),
        primaries_blue: Tuple[float, float] = (0.1500, 0.0600),
        description: str = "CalibDisplay Custom sRGB",
        copyright: str = "CalibDisplay",
        version: ICCVersion = ICCVersion.V4,
    ) -> ICCProfile:
        """创建 sRGB-like 自定义 ICC Profile。

        使用指定的 gamma 值、白点和三原色创建一个显示设备 Profile。
        三通道使用相同的 gamma 曲线。

        Args:
            gamma: Gamma 值，默认为 2.2。
            white_point: 白点的 CIE xy 色度坐标 (x, y)。
            primaries_red: 红色原色的 CIE xy 色度坐标。
            primaries_green: 绿色原色的 CIE xy 色度坐标。
            primaries_blue: 蓝色原色的 CIE xy 色度坐标。
            description: Profile 描述信息。
            copyright: 版权信息。
            version: ICC 版本。

        Returns:
            配置好的 ICCProfile 实例。
        """
        profile = cls(version=version)

        # 设置描述标签
        profile._set_desc_tag(description)
        profile._set_copyright_tag(copyright)

        # 设置白点
        wp_x, wp_y = white_point
        wp_z = 1.0 - wp_x - wp_y
        wp_xyz = (wp_x / wp_y, 1.0, wp_z / wp_y)
        profile._set_white_point_tag(wp_xyz)

        # 计算三原色的 XYZ 三刺激值
        # 使用标准方法：求解 P^T * S = W
        P = np.array([
            [primaries_red[0], primaries_red[1], 1.0 - primaries_red[0] - primaries_red[1]],
            [primaries_green[0], primaries_green[1], 1.0 - primaries_green[0] - primaries_green[1]],
            [primaries_blue[0], primaries_blue[1], 1.0 - primaries_blue[0] - primaries_blue[1]],
        ])
        W = np.array(wp_xyz)
        S = np.linalg.solve(P.T, W)

        r_xyz = (S[0] * P[0, 0], S[0] * P[0, 1], S[0] * P[0, 2])
        g_xyz = (S[1] * P[1, 0], S[1] * P[1, 1], S[1] * P[1, 2])
        b_xyz = (S[2] * P[2, 0], S[2] * P[2, 1], S[2] * P[2, 2])

        profile._set_xyz_tag(ICCSignature.TAG_RED_XYZ, r_xyz)
        profile._set_xyz_tag(ICCSignature.TAG_GREEN_XYZ, g_xyz)
        profile._set_xyz_tag(ICCSignature.TAG_BLUE_XYZ, b_xyz)

        # 设置 TRC（三通道相同）
        trc_data = cls._build_gamma_trc(gamma)
        for tag_sig in (ICCSignature.TAG_RED_TRC,
                        ICCSignature.TAG_GREEN_TRC,
                        ICCSignature.TAG_BLUE_TRC):
            profile._set_curv_tag(tag_sig, trc_data)

        # 设置色适应矩阵（从实际白点到 D50 PCS）
        chad = cls._compute_chromatic_adaptation(wp_xyz)
        if chad is not None:
            profile._set_chad_tag(chad)

        return profile

    @classmethod
    def from_calibration(
        cls,
        red_trc: np.ndarray,
        green_trc: np.ndarray,
        blue_trc: np.ndarray,
        color_temperature: float = 6500,
        primaries_red: Tuple[float, float] = (0.6400, 0.3300),
        primaries_green: Tuple[float, float] = (0.3000, 0.6000),
        primaries_blue: Tuple[float, float] = (0.1500, 0.0600),
        description: str = "CalibDisplay Calibration Profile",
        copyright: str = "CalibDisplay",
        version: ICCVersion = ICCVersion.V4,
    ) -> ICCProfile:
        """从校准结果创建 ICC Profile。

        使用实际测量的 gamma 曲线和色温数据创建精确的显示设备 Profile。
        每个通道可以有不同的 TRC 曲线。

        Args:
            red_trc: 红色通道的 TRC 数据数组，值为 [0, 1] 范围的线性亮度。
                数组长度决定 TRC 精度（建议 256 或更多点）。
            green_trc: 绿色通道的 TRC 数据数组。
            blue_trc: 蓝色通道的 TRC 数据数组。
            color_temperature: 目标色温（Kelvin）。
            primaries_red: 红色原色的 CIE xy 色度坐标。
            primaries_green: 绿色原色的 CIE xy 色度坐标。
            primaries_blue: 蓝色原色的 CIE xy 色度坐标。
            description: Profile 描述信息。
            copyright: 版权信息。
            version: ICC 版本。

        Returns:
            基于校准数据的 ICCProfile 实例。

        Raises:
            ValueError: 如果 TRC 数据无效。
        """
        # 验证 TRC 数据
        for name, trc in [("红色", red_trc), ("绿色", green_trc), ("蓝色", blue_trc)]:
            trc_arr = np.asarray(trc, dtype=np.float64)
            if trc_arr.ndim != 1 or len(trc_arr) < 2:
                raise ValueError(f"{name}通道 TRC 数据无效：需要一维数组，至少 2 个数据点")
            if np.any(trc_arr < 0) or np.any(trc_arr > 1.0):
                raise ValueError(f"{name}通道 TRC 数据超出 [0, 1] 范围")

        profile = cls(version=version)

        # 设置描述和版权
        profile._set_desc_tag(description)
        profile._set_copyright_tag(copyright)

        # 从色温计算白点
        from calibdisplay.core.color_math import cct_to_xy
        wp_xy = cct_to_xy(color_temperature)
        wp_x, wp_y = wp_xy
        wp_z = 1.0 - wp_x - wp_y
        wp_xyz = (wp_x / wp_y, 1.0, wp_z / wp_y)

        profile._set_white_point_tag(wp_xyz)

        # 计算三原色 XYZ
        P = np.array([
            [primaries_red[0], primaries_red[1], 1.0 - primaries_red[0] - primaries_red[1]],
            [primaries_green[0], primaries_green[1], 1.0 - primaries_green[0] - primaries_green[1]],
            [primaries_blue[0], primaries_blue[1], 1.0 - primaries_blue[0] - primaries_blue[1]],
        ])
        W = np.array(wp_xyz)
        S = np.linalg.solve(P.T, W)

        r_xyz = (S[0] * P[0, 0], S[0] * P[0, 1], S[0] * P[0, 2])
        g_xyz = (S[1] * P[1, 0], S[1] * P[1, 1], S[1] * P[1, 2])
        b_xyz = (S[2] * P[2, 0], S[2] * P[2, 1], S[2] * P[2, 2])

        profile._set_xyz_tag(ICCSignature.TAG_RED_XYZ, r_xyz)
        profile._set_xyz_tag(ICCSignature.TAG_GREEN_XYZ, g_xyz)
        profile._set_xyz_tag(ICCSignature.TAG_BLUE_XYZ, b_xyz)

        # 设置各通道 TRC（使用实际测量数据）
        profile._set_curv_tag(ICCSignature.TAG_RED_TRC, red_trc)
        profile._set_curv_tag(ICCSignature.TAG_GREEN_TRC, green_trc)
        profile._set_curv_tag(ICCSignature.TAG_BLUE_TRC, blue_trc)

        # 设置色适应矩阵
        chad = cls._compute_chromatic_adaptation(wp_xyz)
        if chad is not None:
            profile._set_chad_tag(chad)

        # 设置测量数据标签
        profile._set_measurement_tag(color_temperature)

        return profile

    @classmethod
    def from_file(cls, filepath: str) -> ICCProfile:
        """从 .icc 文件加载 ICC Profile。

        Args:
            filepath: ICC 文件路径。

        Returns:
            解析后的 ICCProfile 实例。

        Raises:
            FileNotFoundError: 如果文件不存在。
            ValueError: 如果文件不是有效的 ICC Profile。
        """
        with open(filepath, 'rb') as f:
            data = f.read()

        if len(data) < ICCSignature.HEADER_SIZE:
            raise ValueError(
                f"文件过小，不是有效的 ICC Profile：{len(data)} 字节"
            )

        # 解析文件头
        header = ICCHeader.from_bytes(data[:ICCSignature.HEADER_SIZE])

        # 确定版本
        version = ICCVersion.V4 if header.is_v4 else ICCVersion.V2

        profile = cls(
            version=version,
            profile_class=header.profile_class,
            color_space=header.data_color_space,
            pcs=header.pcs,
        )
        profile.header = header

        # 解析标签表
        tag_count = struct.unpack('>I', data[128:132])[0]
        tag_table_offset = 132

        for i in range(tag_count):
            entry_offset = tag_table_offset + i * ICCSignature.TAG_TABLE_ENTRY_SIZE
            if entry_offset + ICCSignature.TAG_TABLE_ENTRY_SIZE > len(data):
                break

            sig = data[entry_offset:entry_offset + 4]
            offset = struct.unpack('>I', data[entry_offset + 4:entry_offset + 8])[0]
            size = struct.unpack('>I', data[entry_offset + 8:entry_offset + 12])[0]

            if offset + size <= len(data):
                tag_data = data[offset:offset + size]
            else:
                tag_data = data[offset:]

            profile.tags[sig] = ICCTag(
                signature=sig,
                offset=offset,
                size=size,
                data=tag_data,
            )

        return profile

    # ──────────────────────────────────────────
    # 属性访问
    # ──────────────────────────────────────────

    @property
    def description(self) -> str:
        """获取 Profile 描述信息。"""
        tag = self.tags.get(ICCSignature.TAG_DESC)
        if tag is None:
            return "Unknown Profile"
        return self._parse_desc_tag(tag.data)

    @property
    def copyright_text(self) -> str:
        """获取版权信息。"""
        tag = self.tags.get(ICCSignature.TAG_COPYRIGHT)
        if tag is None:
            return ""
        return self._parse_text_tag(tag.data)

    @property
    def white_point_xyz(self) -> Optional[Tuple[float, float, float]]:
        """获取媒体白点的 XYZ 值。"""
        tag = self.tags.get(ICCSignature.TAG_MEDIA_WHITE)
        if tag is None:
            return None
        return self._parse_xyz_tag(tag.data)

    @property
    def white_point_xy(self) -> Optional[Tuple[float, float]]:
        """获取媒体白点的 CIE xy 色度坐标。"""
        wp = self.white_point_xyz
        if wp is None:
            return None
        X, Y, Z = wp
        total = X + Y + Z
        if total == 0:
            return None
        return (X / total, Y / total)

    @property
    def red_xyz(self) -> Optional[Tuple[float, float, float]]:
        """获取红色原色的 XYZ 三刺激值。"""
        tag = self.tags.get(ICCSignature.TAG_RED_XYZ)
        if tag is None:
            return None
        return self._parse_xyz_tag(tag.data)

    @property
    def green_xyz(self) -> Optional[Tuple[float, float, float]]:
        """获取绿色原色的 XYZ 三刺激值。"""
        tag = self.tags.get(ICCSignature.TAG_GREEN_XYZ)
        if tag is None:
            return None
        return self._parse_xyz_tag(tag.data)

    @property
    def blue_xyz(self) -> Optional[Tuple[float, float, float]]:
        """获取蓝色原色的 XYZ 三刺激值。"""
        tag = self.tags.get(ICCSignature.TAG_BLUE_XYZ)
        if tag is None:
            return None
        return self._parse_xyz_tag(tag.data)

    @property
    def red_trc(self) -> Optional[np.ndarray]:
        """获取红色通道的 TRC 数据。"""
        tag = self.tags.get(ICCSignature.TAG_RED_TRC)
        if tag is None:
            return None
        return self._parse_curv_tag(tag.data)

    @property
    def green_trc(self) -> Optional[np.ndarray]:
        """获取绿色通道的 TRC 数据。"""
        tag = self.tags.get(ICCSignature.TAG_GREEN_TRC)
        if tag is None:
            return None
        return self._parse_curv_tag(tag.data)

    @property
    def blue_trc(self) -> Optional[np.ndarray]:
        """获取蓝色通道的 TRC 数据。"""
        tag = self.tags.get(ICCSignature.TAG_BLUE_TRC)
        if tag is None:
            return None
        return self._parse_curv_tag(tag.data)

    @property
    def chromatic_adaptation(self) -> Optional[np.ndarray]:
        """获取色适应变换矩阵 (3x3)。"""
        tag = self.tags.get(ICCSignature.TAG_CHROMATIC_ADAPT)
        if tag is None:
            return None
        return self._parse_chad_tag(tag.data)

    @property
    def primaries_xy(self) -> Optional[Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]]:
        """获取三原色的 CIE xy 色度坐标。

        Returns:
            ((rx, ry), (gx, gy), (bx, by)) 或 None。
        """
        r = self.red_xyz
        g = self.green_xyz
        b = self.blue_xyz
        if r is None or g is None or b is None:
            return None

        def xyz_to_xy(xyz):
            X, Y, Z = xyz
            total = X + Y + Z
            if total == 0:
                return (0.0, 0.0)
            return (X / total, Y / total)

        return (xyz_to_xy(r), xyz_to_xy(g), xyz_to_xy(b))

    @property
    def tag_signatures(self) -> List[str]:
        """获取所有标签签名的列表。"""
        return [
            sig.decode('ascii', errors='replace').strip()
            for sig in self.tags.keys()
        ]

    # ──────────────────────────────────────────
    # 序列化和保存
    # ──────────────────────────────────────────

    def to_bytes(self) -> bytes:
        """将 ICC Profile 序列化为二进制数据。

        Returns:
            完整的 ICC Profile 二进制数据。
        """
        # 计算标签数据区域
        tag_data_list: List[Tuple[bytes, bytes]] = []  # (signature, data)

        for sig, tag in sorted(self.tags.items()):
            tag_data_list.append((sig, tag.data))

        # 计算偏移量
        header_size = ICCSignature.HEADER_SIZE
        tag_count_size = 4
        tag_table_size = len(tag_data_list) * ICCSignature.TAG_TABLE_ENTRY_SIZE
        data_start = header_size + tag_count_size + tag_table_size

        # 对齐到 4 字节边界
        current_offset = data_start
        tag_entries: List[Tuple[bytes, int, int, bytes]] = []

        for sig, tag_data in tag_data_list:
            # 对齐偏移量
            padding = (4 - (current_offset % 4)) % 4
            current_offset += padding

            tag_entries.append((sig, current_offset, len(tag_data), tag_data))
            current_offset += len(tag_data)

        # 更新文件头中的 Profile 大小
        total_size = current_offset
        self.header.profile_size = total_size

        # 构建二进制数据
        result = bytearray()

        # 写入文件头
        result += self.header.to_bytes()

        # 写入标签数量
        result += struct.pack('>I', len(tag_entries))

        # 写入标签表
        for sig, offset, size, _ in tag_entries:
            result += sig
            result += struct.pack('>I', offset)
            result += struct.pack('>I', size)

        # 写入标签数据
        prev_end = header_size + tag_count_size + tag_table_size
        for sig, offset, size, tag_data in tag_entries:
            # 填充对齐
            padding = offset - prev_end
            if padding > 0:
                result += b'\x00' * padding
            result += tag_data
            prev_end = offset + size

        return bytes(result)

    def save(self, filepath: str) -> None:
        """将 ICC Profile 保存到文件。

        Args:
            filepath: 输出文件路径。通常使用 .icc 或 .icm 扩展名。

        Raises:
            IOError: 如果写入文件失败。
        """
        data = self.to_bytes()
        with open(filepath, 'wb') as f:
            f.write(data)

    # ──────────────────────────────────────────
    # 内部标签构建方法
    # ──────────────────────────────────────────

    def _set_desc_tag(self, description: str) -> None:
        """设置 Profile 描述标签。"""
        # desc 标签格式：
        # 偏移 0-3: 类型签名 'desc'
        # 偏移 4-7: 保留 (0)
        # 偏移 8-11: ASCII 描述长度 (包括 null)
        # 偏移 12-...: ASCII 描述字符串 (null-terminated)
        # 之后: Unicode 描述 (可选，v4)
        # 最后: ScriptCode 描述 (可选)

        desc_bytes = description.encode('ascii', errors='replace') + b'\x00'
        desc_length = len(desc_bytes)

        data = bytearray()
        data += ICCSignature.TYPE_DESC
        data += struct.pack('>I', 0)  # 保留
        data += struct.pack('>I', desc_length)
        data += desc_bytes

        # Unicode 描述 (v4)
        if self.version == ICCVersion.V4:
            unicode_str = description + '\x00'
            unicode_bytes = unicode_str.encode('utf-16-be')
            data += struct.pack('>I', len(unicode_bytes))
            data += unicode_bytes
        else:
            data += struct.pack('>I', 0)  # 无 Unicode

        # ScriptCode 描述
        data += struct.pack('>H', 0)  # ScriptCode code
        data += b'\x00'  # ScriptCode count
        data += b'\x00' * 67  # ScriptCode string

        self.tags[ICCSignature.TAG_DESC] = ICCTag(
            signature=ICCSignature.TAG_DESC,
            data=bytes(data),
        )

    def _set_copyright_tag(self, copyright_text: str) -> None:
        """设置版权信息标签。"""
        # text 标签格式
        text_bytes = copyright_text.encode('ascii', errors='replace') + b'\x00'

        data = bytearray()
        data += ICCSignature.TYPE_TEXT
        data += text_bytes

        self.tags[ICCSignature.TAG_COPYRIGHT] = ICCTag(
            signature=ICCSignature.TAG_COPYRIGHT,
            data=bytes(data),
        )

    def _set_white_point_tag(self, xyz: Tuple[float, float, float]) -> None:
        """设置媒体白点标签。"""
        self._set_xyz_tag(ICCSignature.TAG_MEDIA_WHITE, xyz)

    def _set_xyz_tag(
        self,
        signature: bytes,
        xyz: Tuple[float, float, float],
    ) -> None:
        """设置 XYZ 类型标签。

        XYZ 标签格式：
        - 偏移 0-3: 类型签名 'XYZ '
        - 偏移 4-7: 保留 (0)
        - 偏移 8-19: XYZ 值 (3 x s15Fixed16Number)
        """
        data = bytearray()
        data += ICCSignature.TYPE_XYZ
        data += struct.pack('>I', 0)  # 保留
        data += ICCHeader._encode_s15fixed16(xyz[0])
        data += ICCHeader._encode_s15fixed16(xyz[1])
        data += ICCHeader._encode_s15fixed16(xyz[2])

        self.tags[signature] = ICCTag(
            signature=signature,
            data=bytes(data),
        )

    def _set_curv_tag(
        self,
        signature: bytes,
        trc_data: Union[np.ndarray, float],
    ) -> None:
        """设置 curv 类型标签（TRC 曲线）。

        curv 标签格式：
        - 偏移 0-3: 类型签名 'curv'
        - 偏移 4-7: 保留 (0)
        - 偏移 8-11: 曲线点数量 (0 表示恒等，1 表示 gamma)
        - 偏移 12-...: 曲线数据 (uInt16Number 数组)

        Args:
            signature: 标签签名。
            trc_data: TRC 数据。可以是：
                - float: 单一 gamma 值（存储为参数曲线）
                - np.ndarray: TRC 查找表，值为 [0, 1] 范围
        """
        data = bytearray()
        data += ICCSignature.TYPE_CURV
        data += struct.pack('>I', 0)  # 保留

        if isinstance(trc_data, (int, float)):
            # 单一 gamma 值
            data += struct.pack('>I', 1)
            gamma_fixed = int(round(float(trc_data) * 256.0))
            data += struct.pack('>H', gamma_fixed)
        else:
            # TRC 查找表
            trc_arr = np.asarray(trc_data, dtype=np.float64)
            n_points = len(trc_arr)
            data += struct.pack('>I', n_points)

            # 将 [0, 1] 浮点值转换为 [0, 65535] 整数值
            for val in trc_arr:
                int_val = int(round(np.clip(val, 0.0, 1.0) * 65535.0))
                data += struct.pack('>H', int_val)

        self.tags[signature] = ICCTag(
            signature=signature,
            data=bytes(data),
        )

    def _set_chad_tag(self, matrix: np.ndarray) -> None:
        """设置色适应矩阵标签。

        chad 标签格式：
        - 偏移 0-3: 类型签名 'sf32'
        - 偏移 4-7: 保留 (0)
        - 偏移 8-51: 3x3 矩阵 (9 x s15Fixed16Number)

        Args:
            matrix: 3x3 色适应矩阵。
        """
        data = bytearray()
        data += ICCSignature.TYPE_SF32
        data += struct.pack('>I', 0)  # 保留

        for i in range(3):
            for j in range(3):
                data += ICCHeader._encode_s15fixed16(matrix[i, j])

        self.tags[ICCSignature.TAG_CHROMATIC_ADAPT] = ICCTag(
            signature=ICCSignature.TAG_CHROMATIC_ADAPT,
            data=bytes(data),
        )

    def _set_measurement_tag(self, color_temperature: float) -> None:
        """设置测量数据标签。

        meas 标签包含测量条件和观察者信息。
        """
        data = bytearray()
        data += ICCSignature.TYPE_MEAS
        data += struct.pack('>I', 0)  # 保留

        # 观察者：1 = CIE 1931
        data += struct.pack('>I', 1)

        # 背景色 XYZ (D50)
        data += ICCHeader._encode_s15fixed16(0.9642)
        data += ICCHeader._encode_s15fixed16(1.0000)
        data += ICCHeader._encode_s15fixed16(0.8249)

        # 测量闪光 XYZ
        data += ICCHeader._encode_s15fixed16(0.9642)
        data += ICCHeader._encode_s15fixed16(1.0000)
        data += ICCHeader._encode_s15fixed16(0.8249)

        # 闪光色度 (归一化)
        data += ICCHeader._encode_s15fixed16(0.3457)
        data += ICCHeader._encode_s15fixed16(0.3585)

        # 闪光类型：0 = 未知
        data += struct.pack('>I', 0)

        self.tags[ICCSignature.TAG_MEASUREMENT] = ICCTag(
            signature=ICCSignature.TAG_MEASUREMENT,
            data=bytes(data),
        )

    # ──────────────────────────────────────────
    # 内部标签解析方法
    # ──────────────────────────────────────────

    def _parse_desc_tag(self, data: bytes) -> str:
        """解析 desc 类型标签。"""
        if len(data) < 12:
            return "Unknown"

        type_sig = data[0:4]
        if type_sig != ICCSignature.TYPE_DESC:
            return "Unknown"

        desc_length = struct.unpack('>I', data[8:12])[0]
        if desc_length == 0 or desc_length > len(data) - 12:
            return "Unknown"

        desc_bytes = data[12:12 + desc_length]
        # 去掉 null 终止符
        return desc_bytes.rstrip(b'\x00').decode('ascii', errors='replace')

    def _parse_text_tag(self, data: bytes) -> str:
        """解析 text 类型标签。"""
        if len(data) < 4:
            return ""

        type_sig = data[0:4]
        if type_sig != ICCSignature.TYPE_TEXT:
            return ""

        text_bytes = data[4:]
        return text_bytes.rstrip(b'\x00').decode('ascii', errors='replace')

    def _parse_xyz_tag(self, data: bytes) -> Tuple[float, float, float]:
        """解析 XYZ 类型标签。"""
        if len(data) < 20:
            raise ValueError("XYZ 标签数据不足")

        type_sig = data[0:4]
        if type_sig != ICCSignature.TYPE_XYZ:
            raise ValueError(f"无效的 XYZ 标签类型: {type_sig!r}")

        x = ICCHeader._decode_s15fixed16(data[8:12])
        y = ICCHeader._decode_s15fixed16(data[12:16])
        z = ICCHeader._decode_s15fixed16(data[16:20])

        return (x, y, z)

    def _parse_curv_tag(self, data: bytes) -> np.ndarray:
        """解析 curv 类型标签。"""
        if len(data) < 12:
            raise ValueError("curv 标签数据不足")

        type_sig = data[0:4]
        if type_sig != ICCSignature.TYPE_CURV:
            raise ValueError(f"无效的 curv 标签类型: {type_sig!r}")

        count = struct.unpack('>I', data[8:12])[0]

        if count == 0:
            # 恒等曲线
            return np.linspace(0.0, 1.0, 256)
        elif count == 1:
            # 单一 gamma 值
            gamma_fixed = struct.unpack('>H', data[12:14])[0]
            gamma = gamma_fixed / 256.0
            inputs = np.linspace(0.0, 1.0, 256)
            return np.power(inputs, gamma)
        else:
            # 查找表
            values = []
            for i in range(count):
                offset = 12 + i * 2
                if offset + 2 > len(data):
                    break
                int_val = struct.unpack('>H', data[offset:offset + 2])[0]
                values.append(int_val / 65535.0)
            return np.array(values, dtype=np.float64)

    def _parse_chad_tag(self, data: bytes) -> np.ndarray:
        """解析 chad (sf32) 类型标签。"""
        if len(data) < 44:
            raise ValueError("chad 标签数据不足")

        type_sig = data[0:4]
        if type_sig != ICCSignature.TYPE_SF32:
            raise ValueError(f"无效的 chad 标签类型: {type_sig!r}")

        matrix = np.zeros((3, 3), dtype=np.float64)
        for i in range(3):
            for j in range(3):
                offset = 8 + (i * 3 + j) * 4
                matrix[i, j] = ICCHeader._decode_s15fixed16(data[offset:offset + 4])

        return matrix

    # ──────────────────────────────────────────
    # 内部辅助方法
    # ──────────────────────────────────────────

    @staticmethod
    def _build_gamma_trc(gamma: float, n_points: int = 256) -> np.ndarray:
        """构建 gamma TRC 数据。

        Args:
            gamma: Gamma 值。
            n_points: 采样点数量。

        Returns:
            TRC 数据数组，值为 [0, 1] 范围的线性亮度。
        """
        inputs = np.linspace(0.0, 1.0, n_points)
        return np.power(inputs, gamma)

    @staticmethod
    def _compute_chromatic_adaptation(
        source_wp_xyz: Tuple[float, float, float],
        target_wp_xyz: Tuple[float, float, float] = (0.9642, 1.0000, 0.8249),
    ) -> Optional[np.ndarray]:
        """计算从源白点到目标白点（D50）的色适应矩阵。

        使用 Bradford 方法计算色适应变换矩阵。

        Args:
            source_wp_xyz: 源白点的 XYZ 值。
            target_wp_xyz: 目标白点的 XYZ 值（默认 D50）。

        Returns:
            3x3 色适应矩阵，或 None（如果计算失败）。
        """
        try:
            from calibdisplay.core.color_math import chromatic_adaptation_matrix
            from calibdisplay.core.color_space import WhitePoint

            # 从 XYZ 反推 xy
            src = np.array(source_wp_xyz)
            tgt = np.array(target_wp_xyz)

            src_xy = (float(src[0] / src[1]), float(src[1] / src[1]))
            tgt_xy = (float(tgt[0] / tgt[1]), float(tgt[1] / tgt[1]))

            src_wp = WhitePoint(name="Source", x=src_xy[0], y=src_xy[1])
            tgt_wp = WhitePoint(name="Target", x=tgt_xy[0], y=tgt_xy[1])

            return chromatic_adaptation_matrix(src_wp, tgt_wp)
        except Exception:
            return None

    def __repr__(self) -> str:
        ver = f"v{self.version.value}"
        desc = self.description
        return f"ICCProfile(version={ver}, description={desc!r}, tags={len(self.tags)})"

    def summary(self) -> str:
        """生成 Profile 的摘要信息。"""
        lines = [
            f"ICC Profile 摘要",
            f"{'=' * 40}",
            f"版本: v{self.version.value}",
            f"描述: {self.description}",
            f"版权: {self.copyright_text}",
            f"设备类: {self.header.profile_class.decode('ascii', errors='replace').strip()}",
            f"色彩空间: {self.header.data_color_space.decode('ascii', errors='replace').strip()}",
            f"PCS: {self.header.pcs.decode('ascii', errors='replace').strip()}",
            f"",
        ]

        wp = self.white_point_xyz
        if wp:
            lines.append(f"白点 XYZ: ({wp[0]:.4f}, {wp[1]:.4f}, {wp[2]:.4f})")
            wp_xy = self.white_point_xy
            if wp_xy:
                lines.append(f"白点 xy: ({wp_xy[0]:.4f}, {wp_xy[1]:.4f})")

        primaries = self.primaries_xy
        if primaries:
            lines.append(
                f"三原色 xy: R({primaries[0][0]:.4f}, {primaries[0][1]:.4f}) "
                f"G({primaries[1][0]:.4f}, {primaries[1][1]:.4f}) "
                f"B({primaries[2][0]:.4f}, {primaries[2][1]:.4f})"
            )

        r_trc = self.red_trc
        if r_trc is not None:
            lines.append(f"TRC 点数: {len(r_trc)}")

        lines.append(f"标签数量: {len(self.tags)}")
        lines.append(f"标签列表: {', '.join(self.tag_signatures)}")

        return "\n".join(lines)
