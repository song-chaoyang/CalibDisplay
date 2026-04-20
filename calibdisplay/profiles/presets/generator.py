"""
预设 ICC 配置文件生成器

根据预设配置文件注册表中的定义，批量生成 ICC 配置文件。
生成的 ICC 文件可用于显示器色彩校准。
"""

import os
import logging
from typing import Optional

from .registry import PresetProfile, PRESET_PROFILES

logger = logging.getLogger(__name__)


class PresetProfileGenerator:
    """预设 ICC 配置文件生成器

    根据预设配置文件注册表中的定义，使用 ICCProfile 工具
    生成对应的 ICC 配置文件并保存到指定目录。

    Usage:
        generator = PresetProfileGenerator()
        generator.generate_all("/path/to/output")
    """

    def __init__(self):
        """初始化生成器"""
        self._generated_count = 0
        self._skipped_count = 0

    def generate_all(self, output_dir: str) -> int:
        """生成所有预设 ICC 配置文件

        遍历 PRESET_PROFILES 列表，为每个预设生成对应的 ICC 文件。

        Args:
            output_dir: ICC 文件输出目录，不存在时自动创建

        Returns:
            成功生成的 ICC 文件数量
        """
        os.makedirs(output_dir, exist_ok=True)
        self._generated_count = 0
        self._skipped_count = 0

        logger.info(f"开始生成预设 ICC 配置文件，输出目录: {output_dir}")
        logger.info(f"共 {len(PRESET_PROFILES)} 个预设配置文件待生成")

        for preset in PRESET_PROFILES:
            try:
                self.generate_preset(preset, output_dir)
            except Exception as e:
                logger.error(
                    f"生成配置文件 '{preset.name}' 失败: {e}"
                )
                self._skipped_count += 1

        logger.info(
            f"生成完成: 成功 {self._generated_count} 个, "
            f"跳过/失败 {self._skipped_count} 个"
        )
        return self._generated_count

    def generate_preset(self, preset: PresetProfile, output_dir: str) -> str:
        """生成单个预设 ICC 配置文件

        根据预设参数创建 ICC 配置文件并保存。

        Args:
            preset: 预设配置文件定义
            output_dir: ICC 文件输出目录

        Returns:
            生成的 ICC 文件完整路径

        Raises:
            ImportError: 当 ICCProfile 模块不可用时
            RuntimeError: 当 ICC 文件生成失败时
        """
        output_path = os.path.join(output_dir, preset.filename)

        # 如果文件已存在则跳过
        if os.path.exists(output_path):
            logger.debug(f"配置文件已存在，跳过: {preset.filename}")
            self._skipped_count += 1
            return output_path

        logger.info(f"正在生成: {preset.name} -> {preset.filename}")

        try:
            icc_data = self._create_icc_profile(preset)
            with open(output_path, "wb") as f:
                f.write(icc_data)
            self._generated_count += 1
            logger.info(f"成功生成: {preset.filename}")
            return output_path
        except ImportError:
            logger.warning(
                "ICCProfile 模块不可用，将生成占位 ICC 文件。"
                "请安装完整的 ICC 配置文件生成依赖。"
            )
            icc_data = self._create_placeholder_icc(preset)
            with open(output_path, "wb") as f:
                f.write(icc_data)
            self._generated_count += 1
            logger.info(f"生成占位文件: {preset.filename}")
            return output_path
        except Exception as e:
            raise RuntimeError(
                f"生成 ICC 配置文件 '{preset.name}' 失败: {e}"
            ) from e

    def _create_icc_profile(self, preset: PresetProfile) -> bytes:
        """创建 ICC 配置文件数据

        使用 ICCProfile 工具根据预设参数创建 ICC 配置文件。

        Args:
            preset: 预设配置文件定义

        Returns:
            ICC 配置文件的二进制数据
        """
        from calibdisplay.profiles.icc_profile import ICCProfile

        # 解析伽马值
        gamma_value = self._parse_gamma(preset.gamma)

        # 解析白点
        white_point = self._parse_white_point(preset.white_point)

        # 解析色彩空间
        primaries = self._get_primaries(preset.color_space)

        # 创建 ICC 配置文件
        profile = ICCProfile.create_srgb_like(
            description=preset.description,
            gamma=gamma_value,
            white_point=white_point,
            primaries=primaries,
        )

        return profile.to_bytes()

    def _create_placeholder_icc(self, preset: PresetProfile) -> bytes:
        """创建占位 ICC 配置文件

        当 ICCProfile 模块不可用时，创建一个最小的 ICC 文件头作为占位。

        Args:
            preset: 预设配置文件定义

        Returns:
            最小 ICC 文件的二进制数据
        """
        # ICC 文件头 (128 字节)
        header = bytearray(128)

        # 配置文件大小占位 (将在后面更新)
        # 配置文件签名 'acsp'
        header[36:40] = b"acsp"

        # 主版本号 (4.0.0.0)
        header[8] = 4
        header[9] = 0x30  # 4.3.0.0

        # 配置文件/设备类: 'mntr' (显示器)
        header[12:16] = b"mntr"

        # 颜色空间: 'RGB '
        header[16:20] = b"RGB "

        # PCS: 'XYZ '
        header[20:24] = b"XYZ "

        # 主要平台: 'APPL'
        header[40:44] = b"APPL"

        # 渲染意图: 感知 (0)
        header[64:68] = (0).to_bytes(4, "big")

        # PCS 照明体 XYZ: D65
        # X = 0.9642, Y = 1.0000, Z = 0.8249 (sRGB D65)
        import struct
        xyz_values = [
            int(0.9642 * 65536),
            int(1.0000 * 65536),
            int(0.8249 * 65536),
        ]
        for i, val in enumerate(xyz_values):
            struct.pack_into(">I", header, 68 + i * 4, val)

        # 写入描述标签
        desc_text = preset.description.encode("utf-8")
        tag_count = 3  # desc, wtpt, rXYZ

        # 构建标签表
        tag_table_size = 4 + tag_count * 12  # 计数 + 每个标签 12 字节
        data_offset = 128 + tag_table_size

        # 简单的 ICC 数据
        tag_table = bytearray()
        tag_table.extend(struct.pack(">I", tag_count))

        # 描述标签 'desc'
        tag_table.extend(b"desc")
        tag_table.extend(struct.pack(">I", data_offset))
        tag_table.extend(struct.pack(">I", len(desc_text) + 8))
        data_offset += len(desc_text) + 8

        # 白点标签 'wtpt'
        tag_table.extend(b"wtpt")
        tag_table.extend(struct.pack(">I", data_offset))
        tag_table.extend(struct.pack(">I", 20))
        data_offset += 20

        # 红色 XYZ 标签 'rXYZ'
        tag_table.extend(b"rXYZ")
        tag_table.extend(struct.pack(">I", data_offset))
        tag_table.extend(struct.pack(">I", 20))

        # 描述数据
        desc_data = struct.pack(">I", 0) + desc_text + b"\x00\x00"

        # 白点数据 (D65 XYZ)
        wtpt_data = bytearray(20)
        wtpt_data[0:4] = b"XYZ "
        d65_xyz = [
            int(0.9505 * 65536),
            int(1.0000 * 65536),
            int(1.0890 * 65536),
        ]
        for i, val in enumerate(d65_xyz):
            struct.pack_into(">I", wtpt_data, 8 + i * 4, val)

        # 红色 XYZ 数据 (sRGB 红色)
        rxyz_data = bytearray(20)
        rxyz_data[0:4] = b"XYZ "
        r_xyz = [
            int(0.4361 * 65536),
            int(0.2225 * 65536),
            int(0.0139 * 65536),
        ]
        for i, val in enumerate(r_xyz):
            struct.pack_into(">I", rxyz_data, 8 + i * 4, val)

        # 组合所有数据
        result = header + tag_table + desc_data + bytes(wtpt_data) + bytes(rxyz_data)

        # 更新配置文件大小
        total_size = len(result)
        struct.pack_into(">I", result, 0, total_size)

        return bytes(result)

    @staticmethod
    def _parse_gamma(gamma_str: str) -> float:
        """解析伽马值字符串

        Args:
            gamma_str: 伽马值字符串，如 '2.2', '2.4', 'sRGB'

        Returns:
            浮点数伽马值
        """
        gamma_str = gamma_str.strip().lower()
        if gamma_str == "srgb":
            return 2.2  # sRGB 近似值
        try:
            return float(gamma_str)
        except ValueError:
            logger.warning(f"无法解析伽马值 '{gamma_str}'，使用默认值 2.2")
            return 2.2

    @staticmethod
    def _parse_white_point(white_point_str: str) -> tuple:
        """解析白点色温字符串

        Args:
            white_point_str: 白点字符串，如 'D65', 'D50', 'D93'

        Returns:
            (x, y) 色度坐标元组
        """
        white_points = {
            "d50": (0.3457, 0.3585),
            "d55": (0.3324, 0.3474),
            "d65": (0.3127, 0.3290),
            "d75": (0.2990, 0.3149),
            "d93": (0.2830, 0.2970),
            "9300k": (0.2830, 0.2970),
            "6500k": (0.3127, 0.3290),
            "5000k": (0.3457, 0.3585),
        }
        key = white_point_str.strip().lower()
        if key in white_points:
            return white_points[key]
        logger.warning(
            f"未知白点 '{white_point_str}'，使用默认值 D65"
        )
        return white_points["d65"]

    @staticmethod
    def _get_primaries(color_space: str) -> tuple:
        """获取色彩空间的三原色坐标

        Args:
            color_space: 色彩空间名称

        Returns:
            (rx, ry, gx, gy, bx, by) 三原色色度坐标元组
        """
        primaries = {
            "srgb": (
                0.6400, 0.3300,  # 红
                0.3000, 0.6000,  # 绿
                0.1500, 0.0600,  # 蓝
            ),
            "adobe rgb": (
                0.6400, 0.3300,  # 红
                0.2100, 0.7100,  # 绿
                0.1500, 0.0600,  # 蓝
            ),
            "dci-p3": (
                0.6800, 0.3200,  # 红
                0.2650, 0.6900,  # 绿
                0.1500, 0.0600,  # 蓝
            ),
            "rec.709": (
                0.6400, 0.3300,  # 红
                0.3000, 0.6000,  # 绿
                0.1500, 0.0600,  # 蓝
            ),
            "rec.2020": (
                0.7080, 0.2920,  # 红
                0.1700, 0.7970,  # 绿
                0.1310, 0.0460,  # 蓝
            ),
        }
        key = color_space.strip().lower()
        if key in primaries:
            return primaries[key]
        logger.warning(
            f"未知色彩空间 '{color_space}'，使用 sRGB 三原色"
        )
        return primaries["srgb"]
