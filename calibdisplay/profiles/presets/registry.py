"""
预设 ICC 配置文件注册表

包含主流显示器厂商的预设 ICC 配置文件定义，
涵盖 Dell、LG、Samsung、ASUS、BenQ、Apple、Acer、ViewSonic、HP、AOC 等品牌。
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class PresetProfile:
    """预设 ICC 配置文件数据类

    Attributes:
        name: 配置文件显示名称
        manufacturer: 制造商名称
        model: 显示器型号
        color_space: 色彩空间 (sRGB, Adobe RGB, DCI-P3, Rec.709 等)
        gamma: 伽马值 (如 2.2, 2.4, sRGB 等)
        white_point: 白点色温 (如 D65, D50, D93 等)
        description: 配置文件描述
        filename: 生成的 ICC 文件名
        gamut_coverage_srgb: sRGB 色域覆盖率 (百分比)
        gamut_coverage_adobe_rgb: Adobe RGB 色域覆盖率 (百分比)
    """

    name: str
    manufacturer: str
    model: str
    color_space: str
    gamma: str
    white_point: str
    description: str
    filename: str
    gamut_coverage_srgb: float
    gamut_coverage_adobe_rgb: float


# ---------------------------------------------------------------------------
# 预设配置文件列表 - 按制造商分组
# ---------------------------------------------------------------------------

PRESET_PROFILES: List[PresetProfile] = [
    # ==================== Dell ====================
    PresetProfile(
        name="Dell U2720Q",
        manufacturer="Dell",
        model="U2720Q",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Dell UltraSharp U2720Q 4K IPS 显示器，覆盖 99% sRGB 色域",
        filename="Dell_U2720Q.icc",
        gamut_coverage_srgb=99.0,
        gamut_coverage_adobe_rgb=70.0,
    ),
    PresetProfile(
        name="Dell U2723QE",
        manufacturer="Dell",
        model="U2723QE",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Dell UltraSharp U2723QE 4K IPS Black 显示器，覆盖 98% DCI-P3 色域",
        filename="Dell_U2723QE.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=95.0,
    ),
    PresetProfile(
        name="Dell S2721QS",
        manufacturer="Dell",
        model="S2721QS",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Dell S2721QS 4K IPS 显示器，覆盖 99% sRGB 色域",
        filename="Dell_S2721QS.icc",
        gamut_coverage_srgb=99.0,
        gamut_coverage_adobe_rgb=72.0,
    ),
    PresetProfile(
        name="Dell S2419H",
        manufacturer="Dell",
        model="S2419H",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Dell S2419H 23.8 英寸 IPS 显示器，覆盖 99% sRGB 色域",
        filename="Dell_S2419H.icc",
        gamut_coverage_srgb=99.0,
        gamut_coverage_adobe_rgb=72.0,
    ),
    PresetProfile(
        name="Dell AW3423DW",
        manufacturer="Dell",
        model="AW3423DW",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="Alienware AW3423DW QD-OLED 曲面显示器，覆盖 99.3% DCI-P3 色域",
        filename="Dell_AW3423DW.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=97.0,
    ),
    PresetProfile(
        name="Dell U3223QE",
        manufacturer="Dell",
        model="U3223QE",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Dell UltraSharp U3223QE 4K IPS Black 显示器，覆盖 98% DCI-P3 色域",
        filename="Dell_U3223QE.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=95.0,
    ),

    # ==================== LG ====================
    PresetProfile(
        name="LG 27UK850-W",
        manufacturer="LG",
        model="27UK850-W",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="LG 27UK850-W 4K IPS HDR 显示器，覆盖 99% sRGB 色域",
        filename="LG_27UK850-W.icc",
        gamut_coverage_srgb=99.0,
        gamut_coverage_adobe_rgb=78.0,
    ),
    PresetProfile(
        name="LG 27GP950-B",
        manufacturer="LG",
        model="27GP950-B",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="LG UltraGear 27GP950-B 4K Nano IPS 电竞显示器，覆盖 98% DCI-P3 色域",
        filename="LG_27GP950-B.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=95.0,
    ),
    PresetProfile(
        name="LG 27UL850-W",
        manufacturer="LG",
        model="27UL850-W",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="LG 27UL850-W 4K IPS HDR 显示器，覆盖 99% sRGB 色域",
        filename="LG_27UL850-W.icc",
        gamut_coverage_srgb=99.0,
        gamut_coverage_adobe_rgb=78.0,
    ),
    PresetProfile(
        name="LG 32UN880-B",
        manufacturer="LG",
        model="32UN880-B",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="LG UltraFine Ergo 32UN880-B 4K IPS 显示器，覆盖 95% DCI-P3 色域",
        filename="LG_32UN880-B.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=90.0,
    ),
    PresetProfile(
        name="LG 27GN950-B",
        manufacturer="LG",
        model="27GN950-B",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="LG UltraGear 27GN950-B 4K Nano IPS 电竞显示器，覆盖 98% DCI-P3 色域",
        filename="LG_27GN950-B.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=95.0,
    ),

    # ==================== Samsung ====================
    PresetProfile(
        name="Samsung Odyssey G7",
        manufacturer="Samsung",
        model="Odyssey G7 (S28AG70)",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="Samsung Odyssey G7 28 英寸 4K IPS 电竞显示器，覆盖 95% DCI-P3 色域",
        filename="Samsung_Odyssey_G7.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=90.0,
    ),
    PresetProfile(
        name="Samsung S34J55W",
        manufacturer="Samsung",
        model="S34J55W",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Samsung S34J55W 34 英寸超宽 IPS 显示器，覆盖 99% sRGB 色域",
        filename="Samsung_S34J55W.icc",
        gamut_coverage_srgb=99.0,
        gamut_coverage_adobe_rgb=75.0,
    ),
    PresetProfile(
        name="Samsung C27F591",
        manufacturer="Samsung",
        model="C27F591",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Samsung C27F591 27 英寸曲面 VA 显示器，覆盖 115% sRGB 色域",
        filename="Samsung_C27F591.icc",
        gamut_coverage_srgb=115.0,
        gamut_coverage_adobe_rgb=82.0,
    ),
    PresetProfile(
        name="Samsung UH750",
        manufacturer="Samsung",
        model="UH750",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="Samsung UH750 28 英寸 4K QLED 显示器，覆盖 95% DCI-P3 色域",
        filename="Samsung_UH750.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=90.0,
    ),
    PresetProfile(
        name="Samsung S27A600U",
        manufacturer="Samsung",
        model="S27A600U",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Samsung S27A600U 27 英寸 QHD IPS 显示器，覆盖 99% sRGB 色域",
        filename="Samsung_S27A600U.icc",
        gamut_coverage_srgb=99.0,
        gamut_coverage_adobe_rgb=72.0,
    ),

    # ==================== ASUS ====================
    PresetProfile(
        name="ASUS PA278QV",
        manufacturer="ASUS",
        model="PA278QV",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="ASUS ProArt PA278QV 27 英寸 IPS 专业显示器，覆盖 100% sRGB 色域",
        filename="ASUS_PA278QV.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=80.0,
    ),
    PresetProfile(
        name="ASUS ProArt PA32UCG",
        manufacturer="ASUS",
        model="ProArt PA32UCG",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="ASUS ProArt PA32UCG 32 英寸 Mini LED 专业显示器，覆盖 99% DCI-P3 色域",
        filename="ASUS_ProArt_PA32UCG.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=99.0,
    ),
    PresetProfile(
        name="ASUS VG27AQ",
        manufacturer="ASUS",
        model="VG27AQ",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="ASUS TUF VG27AQ 27 英寸 QHD IPS 电竞显示器，覆盖 130% sRGB 色域",
        filename="ASUS_VG27AQ.icc",
        gamut_coverage_srgb=130.0,
        gamut_coverage_adobe_rgb=85.0,
    ),
    PresetProfile(
        name="ASUS MG279Q",
        manufacturer="ASUS",
        model="MG279Q",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="ASUS MG279Q 27 英寸 QHD IPS 电竞显示器，覆盖 100% sRGB 色域",
        filename="ASUS_MG279Q.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=82.0,
    ),

    # ==================== BenQ ====================
    PresetProfile(
        name="BenQ PD2700U",
        manufacturer="BenQ",
        model="PD2700U",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="BenQ PD2700U 27 英寸 4K IPS 专业显示器，覆盖 100% sRGB 色域",
        filename="BenQ_PD2700U.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=80.0,
    ),
    PresetProfile(
        name="BenQ SW2700PT",
        manufacturer="BenQ",
        model="SW2700PT",
        color_space="Adobe RGB",
        gamma="2.2",
        white_point="D65",
        description="BenQ SW2700PT 27 英寸 QHD AHVA 专业摄影显示器，覆盖 99% Adobe RGB 色域",
        filename="BenQ_SW2700PT.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=99.0,
    ),
    PresetProfile(
        name="BenQ EW3270U",
        manufacturer="BenQ",
        model="EW3270U",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="BenQ EW3270U 32 英寸 4K HDR 显示器，覆盖 95% DCI-P3 色域",
        filename="BenQ_EW3270U.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=90.0,
    ),

    # ==================== Apple ====================
    PresetProfile(
        name="Apple Studio Display",
        manufacturer="Apple",
        model="Studio Display",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="Apple Studio Display 27 英寸 5K Retina 显示器，覆盖 99% DCI-P3 色域",
        filename="Apple_Studio_Display.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=97.0,
    ),
    PresetProfile(
        name="Apple Thunderbolt Display",
        manufacturer="Apple",
        model="Thunderbolt Display",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Apple Thunderbolt Display 27 英寸 IPS 显示器，覆盖 99% sRGB 色域",
        filename="Apple_Thunderbolt_Display.icc",
        gamut_coverage_srgb=99.0,
        gamut_coverage_adobe_rgb=72.0,
    ),
    PresetProfile(
        name="Apple iMac 24",
        manufacturer="Apple",
        model="iMac 24\"",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="Apple iMac 24 英寸 4.5K Retina 显示器，覆盖 99% DCI-P3 色域",
        filename="Apple_iMac_24.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=97.0,
    ),
    PresetProfile(
        name="Apple MacBook Pro 16",
        manufacturer="Apple",
        model="MacBook Pro 16\"",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="Apple MacBook Pro 16 英寸 Liquid Retina XDR 显示器，覆盖 99% DCI-P3 色域",
        filename="Apple_MacBook_Pro_16.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=99.0,
    ),

    # ==================== Acer ====================
    PresetProfile(
        name="Acer Predator X27",
        manufacturer="Acer",
        model="Predator X27",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="Acer Predator X27 27 英寸 4K IPS 电竞显示器，覆盖 99% DCI-P3 色域",
        filename="Acer_Predator_X27.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=95.0,
    ),
    PresetProfile(
        name="Acer Nitro XV272U",
        manufacturer="Acer",
        model="Nitro XV272U",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="Acer Nitro XV272U 27 英寸 QHD IPS 电竞显示器，覆盖 130% sRGB 色域",
        filename="Acer_Nitro_XV272U.icc",
        gamut_coverage_srgb=130.0,
        gamut_coverage_adobe_rgb=85.0,
    ),

    # ==================== ViewSonic ====================
    PresetProfile(
        name="ViewSonic VP2768a",
        manufacturer="ViewSonic",
        model="VP2768a",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="ViewSonic VP2768a 27 英寸 QHD IPS 专业显示器，覆盖 100% sRGB 色域",
        filename="ViewSonic_VP2768a.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=82.0,
    ),
    PresetProfile(
        name="ViewSonic VX2758-2KP-MHD",
        manufacturer="ViewSonic",
        model="VX2758-2KP-MHD",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="ViewSonic VX2758-2KP-MHD 27 英寸 QHD IPS 电竞显示器，覆盖 115% sRGB 色域",
        filename="ViewSonic_VX2758-2KP-MHD.icc",
        gamut_coverage_srgb=115.0,
        gamut_coverage_adobe_rgb=80.0,
    ),

    # ==================== HP ====================
    PresetProfile(
        name="HP Z27k G3",
        manufacturer="HP",
        model="Z27k G3",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="HP Z27k G3 27 英寸 4K IPS 专业显示器，覆盖 100% sRGB 色域",
        filename="HP_Z27k_G3.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=80.0,
    ),
    PresetProfile(
        name="HP DreamColor Z31x",
        manufacturer="HP",
        model="DreamColor Z31x",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="HP DreamColor Z31x 31 英寸 4K IPS 专业显示器，覆盖 100% DCI-P3 色域",
        filename="HP_DreamColor_Z31x.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=99.0,
    ),

    # ==================== AOC ====================
    PresetProfile(
        name="AOC Q27G2U",
        manufacturer="AOC",
        model="Q27G2U",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="AOC Q27G2U 27 英寸 QHD IPS 电竞显示器，覆盖 115% sRGB 色域",
        filename="AOC_Q27G2U.icc",
        gamut_coverage_srgb=115.0,
        gamut_coverage_adobe_rgb=80.0,
    ),
    PresetProfile(
        name="AOC AG273QCX",
        manufacturer="AOC",
        model="AG273QCX",
        color_space="sRGB",
        gamma="2.2",
        white_point="D65",
        description="AOC AG273QCX 27 英寸 QHD VA 曲面电竞显示器，覆盖 115% sRGB 色域",
        filename="AOC_AG273QCX.icc",
        gamut_coverage_srgb=115.0,
        gamut_coverage_adobe_rgb=82.0,
    ),

    # ==================== 通用配置文件 ====================
    PresetProfile(
        name="sRGB 参考配置",
        manufacturer="通用",
        model="sRGB Reference",
        color_space="sRGB",
        gamma="sRGB",
        white_point="D65",
        description="标准 sRGB 色彩空间参考配置文件，适用于标准色域显示器校准",
        filename="sRGB_Reference.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=72.0,
    ),
    PresetProfile(
        name="Adobe RGB 参考配置",
        manufacturer="通用",
        model="Adobe RGB Reference",
        color_space="Adobe RGB",
        gamma="2.2",
        white_point="D65",
        description="Adobe RGB (1998) 色彩空间参考配置文件，适用于广色域专业显示器校准",
        filename="Adobe_RGB_Reference.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=100.0,
    ),
    PresetProfile(
        name="DCI-P3 参考配置",
        manufacturer="通用",
        model="DCI-P3 Reference",
        color_space="DCI-P3",
        gamma="2.6",
        white_point="D65",
        description="DCI-P3 数字电影色彩空间参考配置文件，适用于影视后期显示器校准",
        filename="DCI_P3_Reference.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=90.0,
    ),
    PresetProfile(
        name="自定义广色域配置",
        manufacturer="通用",
        model="Custom Wide Gamut",
        color_space="DCI-P3",
        gamma="2.2",
        white_point="D65",
        description="自定义广色域配置文件，基于 DCI-P3 色彩空间，适用于高端显示器校准",
        filename="Custom_Wide_Gamut.icc",
        gamut_coverage_srgb=100.0,
        gamut_coverage_adobe_rgb=95.0,
    ),
]


def get_presets_for_manufacturer(manufacturer: str) -> List[PresetProfile]:
    """按制造商筛选预设配置文件

    Args:
        manufacturer: 制造商名称（不区分大小写）

    Returns:
        该制造商的所有预设配置文件列表
    """
    manufacturer_lower = manufacturer.lower()
    return [
        p for p in PRESET_PROFILES
        if p.manufacturer.lower() == manufacturer_lower
    ]


def search_presets(query: str) -> List[PresetProfile]:
    """搜索预设配置文件

    在名称、制造商、型号和描述中搜索匹配项。

    Args:
        query: 搜索关键词（不区分大小写）

    Returns:
        匹配的预设配置文件列表
    """
    query_lower = query.lower()
    results = []
    for profile in PRESET_PROFILES:
        searchable = (
            f"{profile.name} {profile.manufacturer} {profile.model} "
            f"{profile.color_space} {profile.description}"
        ).lower()
        if query_lower in searchable:
            results.append(profile)
    return results


def get_preset_by_name(name: str) -> Optional[PresetProfile]:
    """按名称获取预设配置文件

    Args:
        name: 配置文件名称（精确匹配，不区分大小写）

    Returns:
        匹配的预设配置文件，未找到则返回 None
    """
    name_lower = name.lower()
    for profile in PRESET_PROFILES:
        if profile.name.lower() == name_lower:
            return profile
    return None
