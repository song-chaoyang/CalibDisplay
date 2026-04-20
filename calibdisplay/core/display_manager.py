"""
多显示器管理模块。

提供多显示器环境下的显示器检测、信息获取和 ICC Profile 管理功能，包括：
- DisplayInfo 数据类：显示器信息（名称、分辨率、刷新率、位置、缩放、ICC Profile、EDID）
- DisplayManager 类：
  - 检测所有连接的显示器
  - 获取显示器 EDID 数据（制造商、型号、序列号）
  - 解析 EDID 提取显示器信息（制造商 ID、产品代码、序列号、颜色特性）
  - 获取/设置每个显示器的 ICC Profile
  - 比较显示器之间的颜色特性
  - 生成校正 Profile 以匹配显示器
- Windows: 使用 ctypes + win32api
- macOS: 使用 subprocess 调用 system_profiler/ioreg
- Linux: 使用 xrandr + edid-decode

本模块自动检测当前操作系统并选择适当的实现。
"""

from __future__ import annotations

import math
import os
import platform
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


# ══════════════════════════════════════════════
# 数据类型
# ══════════════════════════════════════════════

@dataclass
class DisplayInfo:
    """显示器信息数据类。

    包含显示器的所有关键信息，包括硬件信息、显示参数和颜色特性。

    Attributes:
        name: 显示器名称（系统识别的名称）。
        manufacturer: 制造商名称。
        model: 显示器型号。
        serial_number: 序列号。
        resolution: 分辨率 (width, height)，单位像素。
        refresh_rate: 刷新率，单位 Hz。
        position: 显示器位置 (x, y)，单位像素。
        scale: 缩放比例（1.0 = 100%）。
        physical_size: 物理尺寸 (width_mm, height_mm)，单位毫米。
        current_icc_profile: 当前分配的 ICC Profile 路径。
        edid_data: 原始 EDID 数据（字节数组）。
        edid_parsed: 解析后的 EDID 信息字典。
        is_primary: 是否为主显示器。
        connection_type: 连接类型（如 "HDMI", "DisplayPort", "VGA" 等）。
        color_depth: 颜色深度（位/像素）。
        color_characteristics: 颜色特性信息（白点、三原色等）。
    """

    name: str = ""
    manufacturer: str = ""
    model: str = ""
    serial_number: str = ""
    resolution: Tuple[int, int] = (0, 0)
    refresh_rate: float = 0.0
    position: Tuple[int, int] = (0, 0)
    scale: float = 1.0
    physical_size: Tuple[int, int] = (0, 0)
    current_icc_profile: Optional[str] = None
    edid_data: Optional[bytes] = None
    edid_parsed: Dict[str, Any] = field(default_factory=dict)
    is_primary: bool = False
    connection_type: str = ""
    color_depth: int = 8
    color_characteristics: Dict[str, Any] = field(default_factory=dict)

    @property
    def width(self) -> int:
        """显示器宽度（像素）。"""
        return self.resolution[0]

    @property
    def height(self) -> int:
        """显示器高度（像素）。"""
        return self.resolution[1]

    @property
    def pixel_count(self) -> int:
        """总像素数。"""
        return self.width * self.height

    @property
    def aspect_ratio(self) -> str:
        """宽高比字符串（如 "16:9"）。"""
        if self.height == 0:
            return "Unknown"
        from math import gcd
        g = gcd(self.width, self.height)
        return f"{self.width // g}:{self.height // g}"

    @property
    def ppi(self) -> float:
        """每英寸像素数 (PPI)。

        基于物理尺寸计算。如果物理尺寸未知，返回 0.0。
        """
        w_mm, h_mm = self.physical_size
        if w_mm <= 0 or h_mm <= 0:
            return 0.0

        w_inches = w_mm / 25.4
        h_inches = h_mm / 25.4
        diagonal_inches = math.sqrt(w_inches ** 2 + h_inches ** 2)
        diagonal_pixels = math.sqrt(self.width ** 2 + self.height ** 2)

        if diagonal_inches == 0:
            return 0.0

        return diagonal_pixels / diagonal_inches

    @property
    def has_edid(self) -> bool:
        """是否有 EDID 数据。"""
        return self.edid_data is not None and len(self.edid_data) >= 128

    @property
    def white_point_xy(self) -> Optional[Tuple[float, float]]:
        """从 EDID 获取白点的 CIE xy 色度坐标。"""
        cc = self.color_characteristics
        if 'white_x' in cc and 'white_y' in cc:
            return (cc['white_x'], cc['white_y'])
        return None

    @property
    def primaries_xy(self) -> Optional[Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]]:
        """从 EDID 获取三原色的 CIE xy 色度坐标。"""
        cc = self.color_characteristics
        if all(k in cc for k in ('red_x', 'red_y', 'green_x', 'green_y', 'blue_x', 'blue_y')):
            return (
                (cc['red_x'], cc['red_y']),
                (cc['green_x'], cc['green_y']),
                (cc['blue_x'], cc['blue_y']),
            )
        return None

    @property
    def gamma_from_edid(self) -> Optional[float]:
        """从 EDID 获取 gamma 值。"""
        return self.color_characteristics.get('gamma')

    def summary(self) -> str:
        """生成显示器信息的摘要文本。"""
        lines = [
            f"显示器: {self.name}",
            f"  制造商: {self.manufacturer or 'Unknown'}",
            f"  型号: {self.model or 'Unknown'}",
            f"  序列号: {self.serial_number or 'Unknown'}",
            f"  分辨率: {self.width}x{self.height} ({self.aspect_ratio})",
            f"  刷新率: {self.refresh_rate:.1f} Hz",
            f"  位置: ({self.position[0]}, {self.position[1]})",
            f"  缩放: {self.scale:.0%}",
            f"  颜色深度: {self.color_depth} bit",
            f"  连接类型: {self.connection_type or 'Unknown'}",
            f"  主显示器: {'是' if self.is_primary else '否'}",
        ]

        if self.physical_size[0] > 0:
            lines.append(f"  物理尺寸: {self.physical_size[0]}x{self.physical_size[1]} mm")
            ppi = self.ppi
            if ppi > 0:
                lines.append(f"  PPI: {ppi:.1f}")

        if self.current_icc_profile:
            lines.append(f"  ICC Profile: {self.current_icc_profile}")

        wp = self.white_point_xy
        if wp:
            lines.append(f"  白点 xy: ({wp[0]:.4f}, {wp[1]:.4f})")

        gamma = self.gamma_from_edid
        if gamma:
            lines.append(f"  Gamma (EDID): {gamma:.2f}")

        primaries = self.primaries_xy
        if primaries:
            lines.append(
                f"  三原色 xy: R({primaries[0][0]:.4f}, {primaries[0][1]:.4f}) "
                f"G({primaries[1][0]:.4f}, {primaries[1][1]:.4f}) "
                f"B({primaries[2][0]:.4f}, {primaries[2][1]:.4f})"
            )

        return "\n".join(lines)

    def __repr__(self) -> str:
        return (
            f"DisplayInfo(name={self.name!r}, "
            f"resolution={self.resolution}, "
            f"manufacturer={self.manufacturer!r}, "
            f"model={self.model!r})"
        )


@dataclass
class DisplayComparison:
    """两个显示器之间的颜色特性比较结果。

    Attributes:
        display1: 第一个显示器信息。
        display2: 第二个显示器信息。
        white_point_delta: 白点差异 (delta_x, delta_y)。
        gamma_delta: Gamma 值差异。
        primaries_delta: 三原色差异 ((dr_x, dr_y), (dg_x, dg_y), (db_x, db_y))。
        overall_match: 整体匹配度评分 [0, 1]，1 表示完全匹配。
    """

    display1: DisplayInfo
    display2: DisplayInfo
    white_point_delta: Optional[Tuple[float, float]] = None
    gamma_delta: Optional[float] = None
    primaries_delta: Optional[
        Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]
    ] = None
    overall_match: float = 0.0

    def summary(self) -> str:
        """生成比较结果的摘要文本。"""
        lines = [
            f"显示器颜色特性比较",
            f"{'=' * 50}",
            f"显示器 1: {self.display1.name}",
            f"显示器 2: {self.display2.name}",
            f"",
        ]

        if self.white_point_delta:
            lines.append(
                f"白点差异: dx={self.white_point_delta[0]:.6f}, "
                f"dy={self.white_point_delta[1]:.6f}"
            )

        if self.gamma_delta is not None:
            lines.append(f"Gamma 差异: {self.gamma_delta:.3f}")

        if self.primaries_delta:
            lines.append(
                f"三原色差异: "
                f"R({self.primaries_delta[0][0]:.6f}, {self.primaries_delta[0][1]:.6f}) "
                f"G({self.primaries_delta[1][0]:.6f}, {self.primaries_delta[1][1]:.6f}) "
                f"B({self.primaries_delta[2][0]:.6f}, {self.primaries_delta[2][1]:.6f})"
            )

        lines.append(f"整体匹配度: {self.overall_match:.1%}")

        return "\n".join(lines)


# ══════════════════════════════════════════════
# EDID 解析器
# ══════════════════════════════════════════════

class EDIDParser:
    """EDID (Extended Display Identification Data) 解析器。

    解析标准 EDID v1.4 格式，提取显示器信息，包括：
    - 制造商 ID
    - 产品代码
    - 序列号
    - 制造日期
    - 版本
    - 显示参数（分辨率、刷新率）
    - 颜色特性（白点、三原色、gamma）
    - 显示器名称
    - 物理尺寸

    Attributes:
        data: 原始 EDID 数据。
        info: 解析后的信息字典。
    """

    # 制造商 ID 编码表（常用部分）
    _MANUFACTURER_CODES: Dict[str, str] = {
        "ACR": "Acer",
        "AOC": "AOC",
        "AUO": "AU Optronics",
        "BNQ": "BenQ",
        "BOE": "BOE",
        "CMN": "Chi Mei Innolux",
        "DEL": "Dell",
        "ENC": "EIZO",
        "GSM": "LG (GoldStar)",
        "HWP": "HP",
        "HSD": "HannStar Display",
        "HTC": "HTC",
        "HVS": "HVS",
        "IBM": "IBM",
        "IFL": "InnoLux",
        "IVM": "Iiyama",
        "LEN": "Lenovo",
        "LGD": "LG Display",
        "LPL": "LG Philips",
        "LTN": "Lite-On",
        "MAG": "MAG Innovision",
        "MAX": "Belinea",
        "MEI": "Panasonic",
        "MEL": "Mitsubishi",
        "NEC": "NEC",
        "NOK": "Nokia",
        "PHL": "Philips",
        "SAM": "Samsung",
        "SDI": "Samsung Display",
        "SEC": "Seiko Epson",
        "SHL": "Sharp",
        "SHP": "Sharp",
        "SNY": "Sony",
        "STN": "SUN",
        "TOS": "Toshiba",
        "TSB": "Toshiba",
        "VIZ": "Vizio",
        "VSC": "ViewSonic",
    }

    def __init__(self, edid_data: bytes) -> None:
        """初始化 EDID 解析器。

        Args:
            edid_data: 原始 EDID 数据（至少 128 字节）。

        Raises:
            ValueError: 如果 EDID 数据无效。
        """
        self.data = edid_data
        self.info: Dict[str, Any] = {}
        self._parse()

    def _parse(self) -> None:
        """解析 EDID 数据。"""
        data = self.data

        if len(data) < 128:
            raise ValueError(
                f"EDID 数据不足：需要至少 128 字节，实际 {len(data)} 字节"
            )

        # 验证头部签名
        if data[0:8] != b'\x00\xff\xff\xff\xff\xff\xff\x00':
            raise ValueError("无效的 EDID 头部签名")

        # 基本信息解析
        self.info['manufacturer_id'] = self._decode_manufacturer(data[8:10])
        self.info['product_code'] = int.from_bytes(data[10:12], 'little')
        self.info['serial_number'] = int.from_bytes(data[12:16], 'little')

        # 制造周和年
        week = data[16]
        year = data[17]
        if week == 0:
            self.info['manufacture_year'] = year + 2000
            self.info['manufacture_week'] = None
        else:
            self.info['manufacture_year'] = year + 1990
            self.info['manufacture_week'] = week

        # EDID 版本
        self.info['edid_version'] = f"{data[18]}.{data[19]}"

        # 基本显示参数（偏移 20）
        video_params = data[20]
        self.info['input_signal_type'] = "Digital" if (video_params & 0x80) else "Analog"

        # 色度坐标（偏移 25-34）
        self._parse_chromaticity(data[25:35])

        # Gamma（偏移 35）
        gamma_raw = data[35]
        if gamma_raw == 0xFF:
            self.info['gamma'] = None  # 在扩展数据中定义
        else:
            self.info['gamma'] = (gamma_raw + 100) / 100.0

        # 显示器尺寸（偏移 38-39），单位厘米
        width_cm = data[38]
        height_cm = data[39]
        if width_cm > 0 and height_cm > 0:
            self.info['physical_width_mm'] = width_cm * 10
            self.info['physical_height_mm'] = height_cm * 10
        else:
            self.info['physical_width_mm'] = 0
            self.info['physical_height_mm'] = 0

        # 标准分辨率（偏移 38-39 的低 4 位 + 偏移 40-41）
        # 简化：从详细时序描述中获取

        # 详细时序描述（偏移 54-125，4 个 18 字节的描述块）
        self._parse_descriptors(data[54:126])

        # 扩展数据数量
        self.info['extension_count'] = data[126]

        # 校验和验证
        checksum = sum(data[0:128]) & 0xFF
        self.info['checksum_valid'] = checksum == 0

    def _decode_manufacturer(self, data: bytes) -> str:
        """解码制造商 ID。

        EDID 中的制造商 ID 使用 2 字节编码，每个字节 5 位有效，
        转换为 3 个大写 ASCII 字母。

        Args:
            data: 2 字节的制造商 ID 数据。

        Returns:
            制造商 ID 字符串（3 个大写字母）。
        """
        # 第一个字节：bits 6-2
        # 第二个字节：bits 6-2 和 bits 1-0
        byte1 = data[0]
        byte2 = data[1]

        char1 = chr(((byte1 >> 2) & 0x1F) + ord('A') - 1)
        char2 = chr(((byte1 & 0x03) << 3) | ((byte2 >> 5) & 0x07) + ord('A') - 1)
        char3 = chr((byte2 & 0x1F) + ord('A') - 1)

        return char1 + char2 + char3

    def _parse_chromaticity(self, data: bytes) -> None:
        """解析色度坐标。

        EDID v1.4 使用 10 位编码存储白点和三原色的 xy 色度坐标。

        Args:
            data: 10 字节的色度坐标数据。
        """
        # 将 2 字节对解码为 10 位值
        def decode_byte_pair(b1: int, b2: int) -> Tuple[int, int]:
            """从两个字节中解码两个 10 位色度值。"""
            val1 = ((b1 << 2) | (b2 >> 6)) & 0x3FF
            val2 = (b2) & 0x3FF
            return val1, val2

        # 解码所有色度值
        r_x, r_y = decode_byte_pair(data[0], data[1])
        g_x, g_y = decode_byte_pair(data[2], data[3])
        b_x, b_y = decode_byte_pair(data[4], data[5])
        w_x, w_y = decode_byte_pair(data[6], data[7])

        # 转换为 [0, 1] 范围的浮点值
        self.info['red_x'] = r_x / 1024.0
        self.info['red_y'] = r_y / 1024.0
        self.info['green_x'] = g_x / 1024.0
        self.info['green_y'] = g_y / 1024.0
        self.info['blue_x'] = b_x / 1024.0
        self.info['blue_y'] = b_y / 1024.0
        self.info['white_x'] = w_x / 1024.0
        self.info['white_y'] = w_y / 1024.0

    def _parse_descriptors(self, data: bytes) -> None:
        """解析详细时序描述块。

        每个描述块 18 字节，可以包含：
        - 详细时序定义 (DTD)
        - 显示器名称
        - 序列号字符串
        - 未使用的范围限制
        - 颜色点数据

        Args:
            data: 72 字节的描述块数据（4 个 18 字节块）。
        """
        for i in range(4):
            block = data[i * 18:(i + 1) * 18]

            # 检查是否为文本描述
            if block[0:2] == b'\x00\x00':
                tag = block[3]

                if tag == 0xFC:  # 显示器名称
                    name = block[5:18].decode('ascii', errors='replace').rstrip('\n')
                    self.info['monitor_name'] = name

                elif tag == 0xFF:  # 序列号字符串
                    serial = block[5:18].decode('ascii', errors='replace').rstrip('\n')
                    self.info['serial_string'] = serial

                elif tag == 0xFE:  # 未指定文本
                    text = block[5:18].decode('ascii', errors='replace').rstrip('\n')
                    if 'unspecified' not in text.lower():
                        self.info.setdefault('extra_text', []).append(text)

            # 检查是否为详细时序定义
            elif block[0] != 0x00 and block[1] != 0x00:
                # 提取分辨率和刷新率
                pixel_clock = int.from_bytes(block[0:2], 'little') * 10  # kHz
                h_active = ((block[4] & 0x3F) << 8) | block[2]
                v_active = ((block[7] & 0x3F) << 8) | block[5]

                if h_active > 0 and v_active > 0 and pixel_clock > 0:
                    # 计算刷新率
                    h_blank = ((block[11] & 0x0F) << 8) | block[8]
                    v_blank = ((block[14] & 0x0F) << 8) | block[11] >> 4

                    total_pixels = h_active + h_blank
                    total_lines = v_active + v_blank

                    if total_pixels > 0 and total_lines > 0:
                        refresh = pixel_clock * 1000.0 / (total_pixels * total_lines)
                        self.info.setdefault('detailed_timings', []).append({
                            'width': h_active,
                            'height': v_active,
                            'refresh_rate': round(refresh, 2),
                            'pixel_clock_khz': pixel_clock,
                        })

    @property
    def manufacturer_name(self) -> str:
        """获取制造商名称。"""
        mfr_id = self.info.get('manufacturer_id', '')
        return self._MANUFACTURER_CODES.get(mfr_id, mfr_id)

    @property
    def monitor_name(self) -> str:
        """获取显示器名称。"""
        return self.info.get('monitor_name', '')

    @property
    def serial_string(self) -> str:
        """获取序列号字符串。"""
        return self.info.get('serial_string', '')


# ══════════════════════════════════════════════
# 平台检测
# ══════════════════════════════════════════════

def _detect_platform() -> str:
    """检测当前操作系统平台。"""
    return platform.system().lower()


_CURRENT_PLATFORM = _detect_platform()


# ══════════════════════════════════════════════
# Windows 实现
# ══════════════════════════════════════════════

class _WindowsDisplayManager:
    """Windows 平台的显示器管理实现。

    使用 ctypes 调用 Windows API 获取显示器信息。
    """

    def __init__(self) -> None:
        """初始化 Windows 显示器管理器。"""
        self._available = False
        try:
            import ctypes
            from ctypes import wintypes
            self._ctypes = ctypes
            self._wintypes = wintypes
            self._user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            self._setupapi = ctypes.windll.SetupAPI  # type: ignore[attr-defined]
            self._available = True
        except (ImportError, OSError, AttributeError):
            pass

    @property
    def available(self) -> bool:
        """检查 Windows API 是否可用。"""
        return self._available

    def detect_displays(self) -> List[DisplayInfo]:
        """检测所有连接的显示器。"""
        if not self._available:
            return []

        displays: List[DisplayInfo] = []

        try:
            import ctypes
            from ctypes import wintypes

            # 枚举显示设备
            def _enum_displays():
                """枚举所有显示设备。"""
                result = []
                index = 0
                while True:
                    display_device = wintypes.DISPLAY_DEVICEW()
                    display_device.cb = ctypes.sizeof(wintypes.DISPLAY_DEVICEW)

                    if not self._user32.EnumDisplayDevicesW(
                        None, index, ctypes.byref(display_device), 0
                    ):
                        break

                    result.append(display_device)
                    index += 1

                return result

            devices = _enum_displays()

            # 枚举显示设置
            def _enum_display_settings(device_name):
                """获取显示器的显示设置。"""
                dev_mode = wintypes.DEVMODEW()
                dev_mode.dmSize = ctypes.sizeof(wintypes.DEVMODEW)

                if self._user32.EnumDisplaySettingsW(
                    device_name, 0xFFFFFFFF, ctypes.byref(dev_mode)
                ):
                    return dev_mode
                return None

            # 获取主显示器信息
            primary_index = 0

            for i, device in enumerate(devices):
                info = DisplayInfo()

                # 设备名称
                info.name = device.DeviceName

                # 显示器字符串
                info.manufacturer = device.DeviceString

                # 状态标志
                state_flags = device.StateFlags
                info.is_primary = bool(state_flags & 0x00000001)

                # 显示设置
                dev_mode = _enum_display_settings(device.DeviceName)
                if dev_mode:
                    info.resolution = (dev_mode.dmPelsWidth, dev_mode.dmPelsHeight)
                    info.refresh_rate = dev_mode.dmDisplayFrequency
                    info.color_depth = dev_mode.dmBitsPerPel
                    info.position = (dev_mode.dmPositionX, dev_mode.dmPositionY)

                # 尝试获取 EDID
                edid = self._get_edid(device.DeviceID)
                if edid:
                    info.edid_data = edid
                    try:
                        parser = EDIDParser(edid)
                        info.edid_parsed = parser.info
                        info.manufacturer = parser.manufacturer_name
                        info.model = parser.monitor_name or info.model
                        info.serial_number = parser.serial_string or str(
                            parser.info.get('serial_number', '')
                        )
                        info.physical_size = (
                            parser.info.get('physical_width_mm', 0),
                            parser.info.get('physical_height_mm', 0),
                        )
                        info.color_characteristics = {
                            'red_x': parser.info.get('red_x', 0),
                            'red_y': parser.info.get('red_y', 0),
                            'green_x': parser.info.get('green_x', 0),
                            'green_y': parser.info.get('green_y', 0),
                            'blue_x': parser.info.get('blue_x', 0),
                            'blue_y': parser.info.get('blue_y', 0),
                            'white_x': parser.info.get('white_x', 0),
                            'white_y': parser.info.get('white_y', 0),
                            'gamma': parser.info.get('gamma'),
                        }
                    except ValueError:
                        pass

                # 推断连接类型
                if 'HDMI' in info.name.upper() or 'HDMI' in (info.model or '').upper():
                    info.connection_type = "HDMI"
                elif 'DP' in info.name.upper() or 'DISPLAYPORT' in (info.model or '').upper():
                    info.connection_type = "DisplayPort"
                elif 'VGA' in info.name.upper():
                    info.connection_type = "VGA"
                elif 'DVI' in info.name.upper():
                    info.connection_type = "DVI"
                else:
                    info.connection_type = "Unknown"

                displays.append(info)

        except Exception:
            pass

        return displays

    def _get_edid(self, device_id: str) -> Optional[bytes]:
        """从 Windows 注册表获取显示器的 EDID 数据。

        Args:
            device_id: 显示器设备 ID。

        Returns:
            EDID 数据字节数组，或 None。
        """
        try:
            import winreg  # type: ignore

            # 构建注册表路径
            # DISPLAY\{monitor_id}\{hash}
            if not device_id.startswith('DISPLAY\\'):
                return None

            monitor_key = f"SYSTEM\\CurrentControlSet\\Enum\\{device_id}"

            try:
                key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    monitor_key,
                )
            except OSError:
                return None

            # 查找 Device Parameters 子键
            try:
                params_key = winreg.OpenKey(key, "Device Parameters")
                edid_data, _ = winreg.QueryValueEx(params_key, "EDID")
                winreg.CloseKey(params_key)
                winreg.CloseKey(key)
                return bytes(edid_data) if edid_data else None
            except OSError:
                winreg.CloseKey(key)
                return None

        except ImportError:
            return None

    def get_display_edid(self, display_name: str) -> Optional[bytes]:
        """获取指定显示器的 EDID 数据。"""
        displays = self.detect_displays()
        for d in displays:
            if d.name == display_name:
                return d.edid_data
        return None


# ══════════════════════════════════════════════
# macOS 实现
# ══════════════════════════════════════════════

class _MacOSDisplayManager:
    """macOS 平台的显示器管理实现。

    使用 subprocess 调用系统工具获取显示器信息。
    """

    def __init__(self) -> None:
        """初始化 macOS 显示器管理器。"""
        self._system_profiler_available = shutil.which('system_profiler') is not None
        self._ioreg_available = shutil.which('ioreg') is not None

    @property
    def available(self) -> bool:
        """检查 macOS 工具是否可用。"""
        return self._system_profiler_available or self._ioreg_available

    def detect_displays(self) -> List[DisplayInfo]:
        """检测所有连接的显示器。"""
        displays: List[DisplayInfo] = []

        if self._system_profiler_available:
            displays = self._detect_via_system_profiler()

        # 补充 EDID 信息
        if self._ioreg_available:
            edid_map = self._get_edid_map()
            for display in displays:
                edid = edid_map.get(display.name)
                if edid:
                    display.edid_data = edid
                    try:
                        parser = EDIDParser(edid)
                        display.edid_parsed = parser.info
                        if not display.manufacturer:
                            display.manufacturer = parser.manufacturer_name
                        if not display.model:
                            display.model = parser.monitor_name
                        if not display.serial_number:
                            display.serial_number = parser.serial_string
                        display.physical_size = (
                            parser.info.get('physical_width_mm', 0),
                            parser.info.get('physical_height_mm', 0),
                        )
                        display.color_characteristics = {
                            'red_x': parser.info.get('red_x', 0),
                            'red_y': parser.info.get('red_y', 0),
                            'green_x': parser.info.get('green_x', 0),
                            'green_y': parser.info.get('green_y', 0),
                            'blue_x': parser.info.get('blue_x', 0),
                            'blue_y': parser.info.get('blue_y', 0),
                            'white_x': parser.info.get('white_x', 0),
                            'white_y': parser.info.get('white_y', 0),
                            'gamma': parser.info.get('gamma'),
                        }
                    except ValueError:
                        pass

        return displays

    def _detect_via_system_profiler(self) -> List[DisplayInfo]:
        """使用 system_profiler 检测显示器。"""
        displays: List[DisplayInfo] = []

        try:
            result = subprocess.run(
                ["system_profiler", "SPDisplaysDataType", "-json"],
                check=True,
                capture_output=True,
                text=True,
            )

            import json
            data = json.loads(result.stdout)

            # 解析 JSON 输出
            gpus = data.get("SPDisplaysDataType", [])
            is_first = True

            for gpu in gpus:
                ndrvs = gpu.get("spdisplays_ndrvs", [])
                for display_info in ndrvs:
                    info = DisplayInfo()
                    info.name = display_info.get("_name", "")
                    info.manufacturer = display_info.get("spdisplays_vendor", "")
                    info.model = display_info.get("_name", "")
                    info.is_primary = is_first

                    # 解析分辨率
                    resolution_str = display_info.get("_spdisplays_resolution", "")
                    if resolution_str:
                        match = re.match(r'(\d+)\s*x\s*(\d+)', resolution_str)
                        if match:
                            info.resolution = (
                                int(match.group(1)),
                                int(match.group(2)),
                            )

                    # 刷新率
                    if "spdisplays_refreshrate" in display_info:
                        info.refresh_rate = float(
                            display_info["spdisplays_refreshrate"]
                        )

                    # 连接类型
                    info.connection_type = display_info.get(
                        "spdisplays_connection_type", ""
                    )

                    # 颜色深度
                    if "spdisplays_depth" in display_info:
                        info.color_depth = int(display_info["spdisplays_depth"])

                    displays.append(info)
                    is_first = False

        except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError):
            pass

        return displays

    def _get_edid_map(self) -> Dict[str, bytes]:
        """使用 ioreg 获取所有显示器的 EDID 数据。

        Returns:
            显示器名称到 EDID 数据的映射。
        """
        edid_map: Dict[str, bytes] = {}

        try:
            result = subprocess.run(
                [
                    "ioreg", "-lw0",
                    "-r", "-c", "IODisplayConnect",
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            # 解析 ioreg 输出
            current_name: Optional[str] = None

            for line in result.stdout.split('\n'):
                line = line.strip()

                # 查找显示器名称
                if '"IODisplayPrefsKey"' in line:
                    match = re.search(r'"IODisplayPrefsKey"\s*=\s*"([^"]*)"', line)
                    if match:
                        prefs_key = match.group(1)
                        # 从 prefs key 中提取名称
                        parts = prefs_key.split('/')
                        if parts:
                            current_name = parts[-1]

                # 查找 EDID 数据
                if '"IODisplayEDID"' in line and current_name:
                    match = re.search(
                        r'"IODisplayEDID"\s*=\s*<([0-9a-fA-F]+)>',
                        line,
                    )
                    if match:
                        hex_str = match.group(1)
                        edid_data = bytes.fromhex(hex_str)
                        edid_map[current_name] = edid_data
                        current_name = None

        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

        return edid_map

    def get_display_edid(self, display_name: str) -> Optional[bytes]:
        """获取指定显示器的 EDID 数据。"""
        edid_map = self._get_edid_map()
        return edid_map.get(display_name)


# ══════════════════════════════════════════════
# Linux 实现
# ══════════════════════════════════════════════

class _LinuxDisplayManager:
    """Linux 平台的显示器管理实现。

    使用 xrandr 和 edid-decode 获取显示器信息。
    """

    def __init__(self) -> None:
        """初始化 Linux 显示器管理器。"""
        self._xrandr_available = shutil.which('xrandr') is not None
        self._edid_decode_available = shutil.which('edid-decode') is not None

    @property
    def available(self) -> bool:
        """检查 Linux 工具是否可用。"""
        return self._xrandr_available

    def detect_displays(self) -> List[DisplayInfo]:
        """检测所有连接的显示器。"""
        if not self._xrandr_available:
            return []

        displays: List[DisplayInfo] = []

        try:
            result = subprocess.run(
                ["xrandr", "--verbose"],
                check=True,
                capture_output=True,
                text=True,
            )

            current_output: Optional[str] = None
            current_info: Optional[DisplayInfo] = None
            in_edid_block = False
            edid_hex = ""

            for line in result.stdout.split('\n'):
                stripped = line.strip()

                # 检测显示器输出行
                if stripped and not stripped.startswith(' ') and ' connected' in stripped:
                    # 保存前一个显示器
                    if current_info is not None:
                        if edid_hex:
                            try:
                                edid_data = bytes.fromhex(
                                    edid_hex.replace('\n', '').replace(' ', '')
                                )
                                current_info.edid_data = edid_data
                                parser = EDIDParser(edid_data)
                                current_info.edid_parsed = parser.info
                                if not current_info.manufacturer:
                                    current_info.manufacturer = parser.manufacturer_name
                                if not current_info.model:
                                    current_info.model = parser.monitor_name
                                if not current_info.serial_number:
                                    current_info.serial_number = parser.serial_string
                                current_info.physical_size = (
                                    parser.info.get('physical_width_mm', 0),
                                    parser.info.get('physical_height_mm', 0),
                                )
                                current_info.color_characteristics = {
                                    'red_x': parser.info.get('red_x', 0),
                                    'red_y': parser.info.get('red_y', 0),
                                    'green_x': parser.info.get('green_x', 0),
                                    'green_y': parser.info.get('green_y', 0),
                                    'blue_x': parser.info.get('blue_x', 0),
                                    'blue_y': parser.info.get('blue_y', 0),
                                    'white_x': parser.info.get('white_x', 0),
                                    'white_y': parser.info.get('white_y', 0),
                                    'gamma': parser.info.get('gamma'),
                                }
                            except (ValueError, UnicodeDecodeError):
                                pass
                        displays.append(current_info)

                    # 开始新的显示器
                    current_output = stripped.split()[0]
                    current_info = DisplayInfo(name=current_output)
                    in_edid_block = False
                    edid_hex = ""

                    # 解析连接信息
                    if 'primary' in stripped:
                        current_info.is_primary = True

                    # 解析分辨率和刷新率
                    # 格式: "DP-1 connected primary 3840x2160+0+0 (normal left...)"
                    res_match = re.search(r'(\d+)x(\d+)\+(\d+)\+(\d+)', stripped)
                    if res_match:
                        current_info.resolution = (
                            int(res_match.group(1)),
                            int(res_match.group(2)),
                        )
                        current_info.position = (
                            int(res_match.group(3)),
                            int(res_match.group(4)),
                        )

                    # 解析旋转信息
                    if 'left' in stripped.split('(')[0] if '(' in stripped else '':
                        current_info.resolution = (
                            current_info.resolution[1],
                            current_info.resolution[0],
                        )

                elif current_info is not None:
                    # 解析子信息
                    if stripped.startswith('EDID:'):
                        in_edid_block = True
                        edid_hex = ""
                        continue

                    if in_edid_block:
                        if stripped.startswith('\t') or stripped.startswith(' '):
                            edid_hex += stripped.strip()
                        else:
                            in_edid_block = False

                    # 解析刷新率
                    if not in_edid_block and '*' in stripped:
                        # 当前活动模式
                        mode_match = re.search(
                            r'(\d+)x(\d+)\s+([\d.]+)\*',
                            stripped,
                        )
                        if mode_match:
                            current_info.resolution = (
                                int(mode_match.group(1)),
                                int(mode_match.group(2)),
                            )
                            current_info.refresh_rate = float(mode_match.group(3))

                    # 解析 Gamma
                    if stripped.startswith('Gamma:'):
                        gamma_match = re.search(r'([\d.]+)', stripped)
                        if gamma_match:
                            current_info.color_characteristics.setdefault(
                                'gamma', float(gamma_match.group(1))
                            )

                    # 解析 CRTC
                    if stripped.startswith('CRTC:'):
                        crtc_match = re.search(r'(\d+)', stripped)
                        if crtc_match:
                            pass  # CRTC 信息暂不使用

            # 保存最后一个显示器
            if current_info is not None:
                if edid_hex:
                    try:
                        edid_data = bytes.fromhex(
                            edid_hex.replace('\n', '').replace(' ', '')
                        )
                        current_info.edid_data = edid_data
                        parser = EDIDParser(edid_data)
                        current_info.edid_parsed = parser.info
                        if not current_info.manufacturer:
                            current_info.manufacturer = parser.manufacturer_name
                        if not current_info.model:
                            current_info.model = parser.monitor_name
                        if not current_info.serial_number:
                            current_info.serial_number = parser.serial_string
                        current_info.physical_size = (
                            parser.info.get('physical_width_mm', 0),
                            parser.info.get('physical_height_mm', 0),
                        )
                        current_info.color_characteristics = {
                            'red_x': parser.info.get('red_x', 0),
                            'red_y': parser.info.get('red_y', 0),
                            'green_x': parser.info.get('green_x', 0),
                            'green_y': parser.info.get('green_y', 0),
                            'blue_x': parser.info.get('blue_x', 0),
                            'blue_y': parser.info.get('blue_y', 0),
                            'white_x': parser.info.get('white_x', 0),
                            'white_y': parser.info.get('white_y', 0),
                            'gamma': parser.info.get('gamma'),
                        }
                    except (ValueError, UnicodeDecodeError):
                        pass
                displays.append(current_info)

        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

        # 推断连接类型
        for display in displays:
            name = display.name.upper()
            if name.startswith('DP'):
                display.connection_type = "DisplayPort"
            elif name.startswith('HDMI'):
                display.connection_type = "HDMI"
            elif name.startswith('VGA'):
                display.connection_type = "VGA"
            elif name.startswith('DVI'):
                display.connection_type = "DVI"
            elif name.startswith('eDP'):
                display.connection_type = "eDP"
            elif name.startswith('LVDS'):
                display.connection_type = "LVDS"
            elif name.startswith('VIRTUAL'):
                display.connection_type = "Virtual"

        return displays

    def get_display_edid(self, display_name: str) -> Optional[bytes]:
        """获取指定显示器的 EDID 数据。"""
        displays = self.detect_displays()
        for d in displays:
            if d.name == display_name:
                return d.edid_data
        return None


# ══════════════════════════════════════════════
# 跨平台显示器管理器
# ══════════════════════════════════════════════

class DisplayManager:
    """跨平台多显示器管理器。

    提供统一的 API 来检测和管理多显示器环境，
    自动适配 Windows、macOS 和 Linux 平台。

    使用示例::

        manager = DisplayManager()

        # 检测所有显示器
        displays = manager.detect_displays()
        for d in displays:
            print(d.summary())

        # 获取特定显示器的 EDID
        edid = manager.get_display_edid("DISPLAY1")

        # 比较两个显示器
        comparison = manager.compare_displays(displays[0], displays[1])
        print(comparison.summary())

        # 生成校正 Profile
        correction_profile = manager.generate_correction_profile(
            source_display=displays[0],
            target_display=displays[1],
        )

    Attributes:
        platform: 当前操作系统平台名称。
    """

    def __init__(self) -> None:
        """初始化显示器管理器。

        自动检测操作系统并创建对应的平台实现。
        """
        self.platform = _CURRENT_PLATFORM

        if self.platform == "windows":
            self._impl = _WindowsDisplayManager()
        elif self.platform == "darwin":
            self._impl = _MacOSDisplayManager()
        elif self.platform == "linux":
            self._impl = _LinuxDisplayManager()
        else:
            self._impl = None

        # ICC 管理器（延迟初始化）
        self._icc_manager: Optional[Any] = None

    @property
    def is_available(self) -> bool:
        """检查平台实现是否可用。"""
        if self._impl is None:
            return False
        return getattr(self._impl, 'available', True)

    @property
    def icc_manager(self) -> Any:
        """获取 ICC 管理器实例（延迟初始化）。"""
        if self._icc_manager is None:
            from calibdisplay.core.icc_manager import ICCManager
            self._icc_manager = ICCManager()
        return self._icc_manager

    def detect_displays(self) -> List[DisplayInfo]:
        """检测所有连接的显示器。

        Returns:
            检测到的显示器信息列表。如果平台不受支持，
            返回空列表。
        """
        if self._impl is None:
            return []
        return self._impl.detect_displays()

    def get_display_edid(self, display_name: str) -> Optional[bytes]:
        """获取指定显示器的 EDID 数据。

        Args:
            display_name: 显示器名称。

        Returns:
            EDID 数据字节数组，或 None。
        """
        if self._impl is None:
            return None
        return self._impl.get_display_edid(display_name)

    def get_display_by_name(self, name: str) -> Optional[DisplayInfo]:
        """按名称查找显示器。

        Args:
            name: 显示器名称（支持部分匹配）。

        Returns:
            匹配的 DisplayInfo，如果没有找到则返回 None。
        """
        for display in self.detect_displays():
            if name.lower() in display.name.lower():
                return display
        return None

    def get_primary_display(self) -> Optional[DisplayInfo]:
        """获取主显示器。

        Returns:
            主显示器的 DisplayInfo，如果没有找到则返回 None。
        """
        for display in self.detect_displays():
            if display.is_primary:
                return display
        # 如果没有标记为主显示器，返回第一个
        displays = self.detect_displays()
        return displays[0] if displays else None

    def get_display_icc_profile(self, display_name: str) -> Optional[str]:
        """获取指定显示器的当前 ICC Profile 路径。

        Args:
            display_name: 显示器名称。

        Returns:
            ICC Profile 文件路径，或 None。
        """
        display = self.get_display_by_name(display_name)
        if display and display.current_icc_profile:
            return display.current_icc_profile

        # 尝试从 ICC 管理器获取
        try:
            for dp in self.icc_manager.get_display_profiles():
                if display_name.lower() in dp.display_name.lower():
                    return dp.profile_path
        except Exception:
            pass

        return None

    def set_display_icc_profile(
        self,
        display_name: str,
        profile_path: str,
    ) -> bool:
        """设置指定显示器的 ICC Profile。

        Args:
            display_name: 显示器名称。
            profile_path: ICC Profile 文件路径。

        Returns:
            是否设置成功。
        """
        try:
            return self.icc_manager.assign_profile(profile_path, display_name)
        except Exception as e:
            raise RuntimeError(
                f"设置显示器 '{display_name}' 的 ICC Profile 失败: {e}"
            )

    def compare_displays(
        self,
        display1: DisplayInfo,
        display2: DisplayInfo,
    ) -> DisplayComparison:
        """比较两个显示器的颜色特性。

        比较白点、三原色和 gamma 值的差异。

        Args:
            display1: 第一个显示器。
            display2: 第二个显示器。

        Returns:
            DisplayComparison 比较结果。
        """
        comparison = DisplayComparison(
            display1=display1,
            display2=display2,
        )

        # 比较白点
        wp1 = display1.white_point_xy
        wp2 = display2.white_point_xy
        if wp1 and wp2:
            comparison.white_point_delta = (
                wp1[0] - wp2[0],
                wp1[1] - wp2[1],
            )

        # 比较 Gamma
        g1 = display1.gamma_from_edid
        g2 = display2.gamma_from_edid
        if g1 is not None and g2 is not None:
            comparison.gamma_delta = abs(g1 - g2)

        # 比较三原色
        p1 = display1.primaries_xy
        p2 = display2.primaries_xy
        if p1 and p2:
            comparison.primaries_delta = (
                (p1[0][0] - p2[0][0], p1[0][1] - p2[0][1]),
                (p1[1][0] - p2[1][0], p1[1][1] - p2[1][1]),
                (p1[2][0] - p2[2][0], p1[2][1] - p2[2][1]),
            )

        # 计算整体匹配度
        comparison.overall_match = self._compute_match_score(comparison)

        return comparison

    def _compute_match_score(self, comparison: DisplayComparison) -> float:
        """计算两个显示器之间的整体匹配度评分。

        评分标准：
        - 白点差异权重 40%
        - Gamma 差异权重 20%
        - 三原色差异权重 40%

        Args:
            comparison: 显示器比较结果。

        Returns:
            匹配度评分，范围 [0, 1]，1 表示完全匹配。
        """
        score = 1.0

        # 白点差异（典型范围 0-0.1）
        if comparison.white_point_delta:
            dx, dy = comparison.white_point_delta
            wp_distance = math.sqrt(dx * dx + dy * dy)
            # 距离 0.01 以内认为非常好，0.05 以上差异明显
            wp_score = max(0.0, 1.0 - wp_distance / 0.05)
            score *= wp_score

        # Gamma 差异（典型范围 0-0.5）
        if comparison.gamma_delta is not None:
            gamma_diff = comparison.gamma_delta
            gamma_score = max(0.0, 1.0 - gamma_diff / 0.3)
            score *= gamma_score

        # 三原色差异
        if comparison.primaries_delta:
            total_distance = 0.0
            for dr, dg, db in comparison.primaries_delta:
                total_distance += math.sqrt(dr[0] ** 2 + dr[1] ** 2)
                total_distance += math.sqrt(dg[0] ** 2 + dg[1] ** 2)
                total_distance += math.sqrt(db[0] ** 2 + db[1] ** 2)
            avg_distance = total_distance / 6.0
            primaries_score = max(0.0, 1.0 - avg_distance / 0.03)
            score *= primaries_score

        return max(0.0, min(1.0, score))

    def generate_correction_profile(
        self,
        source_display: DisplayInfo,
        target_display: DisplayInfo,
        output_path: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Any:
        """生成校正 Profile 以匹配两个显示器。

        创建一个 ICC Profile，使源显示器的颜色输出匹配目标显示器。
        校正基于白点差异和三原色差异。

        Args:
            source_display: 源显示器（需要校正的显示器）。
            target_display: 目标显示器（参考显示器）。
            output_path: 输出文件路径。如果为 None，使用默认路径。
            description: Profile 描述信息。

        Returns:
            创建的 ICCProfile 实例。

        Raises:
            ValueError: 如果显示器缺少必要的颜色特性信息。
            RuntimeError: 如果 Profile 生成失败。
        """
        from calibdisplay.core.icc_profile import ICCProfile, ICCVersion

        # 获取源和目标的颜色特性
        src_wp = source_display.white_point_xy
        tgt_wp = target_display.white_point_xy
        src_primaries = source_display.primaries_xy
        tgt_primaries = target_display.primaries_xy
        src_gamma = source_display.gamma_from_edid
        tgt_gamma = target_display.gamma_from_edid

        if not tgt_wp:
            raise ValueError("目标显示器缺少白点信息")
        if not tgt_primaries:
            raise ValueError("目标显示器缺少三原色信息")

        # 使用目标显示器的特性创建 Profile
        gamma = tgt_gamma if tgt_gamma is not None else 2.2

        if description is None:
            description = (
                f"CalibDisplay Correction: "
                f"{source_display.name} -> {target_display.name}"
            )

        profile = ICCProfile.create_srgb_like(
            gamma=gamma,
            white_point=tgt_wp,
            primaries_red=tgt_primaries[0],
            primaries_green=tgt_primaries[1],
            primaries_blue=tgt_primaries[2],
            description=description,
            copyright="CalibDisplay",
            version=ICCVersion.V4,
        )

        # 保存文件
        if output_path:
            profile.save(output_path)

        return profile

    def __repr__(self) -> str:
        return f"DisplayManager(platform={self.platform!r}, available={self.is_available})"
