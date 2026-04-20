"""
CalibDisplay 色彩数学核心库。

本包提供显示器校准所需的全部色彩计算功能，包括：
- 色彩空间定义和转换
- Gamma 校正和 TRC 生成
- 色差计算 (Delta E)
- 色温计算
- 色适应变换
- 色域分析

使用示例::

    from calibdisplay.core import (
        rgb_to_xyz, xyz_to_lab, delta_e_2000,
        COLOR_SPACE_SRGB, SRGB_GAMMA,
    )

    # RGB 到 Lab 转换
    import numpy as np
    rgb = np.array([0.5, 0.3, 0.1])
    xyz = rgb_to_xyz(rgb, COLOR_SPACE_SRGB)
    lab = xyz_to_lab(xyz)
"""

from calibdisplay.core.color_math import (
    # 色彩空间转换
    rgb_to_xyz,
    xyz_to_rgb,
    rgb_to_rgb,
    xyz_to_lab,
    lab_to_xyz,
    xyz_to_luv,
    luv_to_xyz,
    # Delta E 色差
    delta_e_76,
    delta_e_94,
    delta_e_2000,
    # 色温计算
    planckian_locus_xy,
    planckian_locus_xyz,
    cct_to_xy,
    xy_to_cct,
    # 色适应变换
    adapt_white_point,
    chromatic_adaptation_matrix,
    # 白点处理
    get_white_point_xyz,
    custom_white_point,
    # 辅助函数
    xy_to_xyz,
    xyz_to_xy,
    xy_to_uv,
    uv_to_xy,
    clamp_rgb,
)

from calibdisplay.core.gamma import (
    GammaType,
    GammaCurve,
    SRGB_GAMMA,
    GAMMA_22,
    GAMMA_18,
    REC709_GAMMA,
    REC2020_GAMMA,
    L_STAR_GAMMA,
    measure_gamma_from_visual_test,
    fit_gamma_curve,
    generate_gamma_table,
)

from calibdisplay.core.color_space import (
    WhitePoint,
    Primaries,
    ColorSpace,
    WHITE_POINT_D50,
    WHITE_POINT_D55,
    WHITE_POINT_D65,
    WHITE_POINT_D75,
    WHITE_POINT_A,
    WHITE_POINT_E,
    WHITE_POINT_DCIP3,
    COLOR_SPACE_SRGB,
    COLOR_SPACE_ADOBE_RGB,
    COLOR_SPACE_DCI_P3,
    COLOR_SPACE_DCI_P3_D65,
    COLOR_SPACE_REC2020,
    COLOR_SPACE_NTSC,
    COLOR_SPACE_REC709,
    COLOR_SPACES,
    get_color_space,
)

from calibdisplay.core.icc_profile import (
    ICCSignature,
    ICCVersion,
    ICCHeader,
    ICCTag,
    ICCProfile,
)

from calibdisplay.core.icc_manager import (
    ICCManager,
    ProfileInfo,
    DisplayProfileInfo,
)

from calibdisplay.core.display_manager import (
    DisplayInfo,
    DisplayComparison,
    EDIDParser,
    DisplayManager,
)

from calibdisplay.core.calibration_engine import (
    CalibrationStep,
    CalibrationResult,
    CalibrationEngine,
)

from calibdisplay.core.test_patterns import (
    TestPatternGenerator,
)

from calibdisplay.core.multi_display_correction import (
    DisplayMatchResult,
    DisplayAnalysis,
    MultiDisplayCorrection,
)

__all__ = [
    # 色彩空间转换
    "rgb_to_xyz",
    "xyz_to_rgb",
    "rgb_to_rgb",
    "xyz_to_lab",
    "lab_to_xyz",
    "xyz_to_luv",
    "luv_to_xyz",
    # Delta E 色差
    "delta_e_76",
    "delta_e_94",
    "delta_e_2000",
    # 色温计算
    "planckian_locus_xy",
    "planckian_locus_xyz",
    "cct_to_xy",
    "xy_to_cct",
    # 色适应变换
    "adapt_white_point",
    "chromatic_adaptation_matrix",
    # 白点处理
    "get_white_point_xyz",
    "custom_white_point",
    # 辅助函数
    "xy_to_xyz",
    "xyz_to_xy",
    "xy_to_uv",
    "uv_to_xy",
    "clamp_rgb",
    # Gamma 相关
    "GammaType",
    "GammaCurve",
    "SRGB_GAMMA",
    "GAMMA_22",
    "GAMMA_18",
    "REC709_GAMMA",
    "REC2020_GAMMA",
    "L_STAR_GAMMA",
    "measure_gamma_from_visual_test",
    "fit_gamma_curve",
    "generate_gamma_table",
    # 色彩空间定义
    "WhitePoint",
    "Primaries",
    "ColorSpace",
    "WHITE_POINT_D50",
    "WHITE_POINT_D55",
    "WHITE_POINT_D65",
    "WHITE_POINT_D75",
    "WHITE_POINT_A",
    "WHITE_POINT_E",
    "WHITE_POINT_DCIP3",
    "COLOR_SPACE_SRGB",
    "COLOR_SPACE_ADOBE_RGB",
    "COLOR_SPACE_DCI_P3",
    "COLOR_SPACE_DCI_P3_D65",
    "COLOR_SPACE_REC2020",
    "COLOR_SPACE_NTSC",
    "COLOR_SPACE_REC709",
    "COLOR_SPACES",
    "get_color_space",
    # ICC Profile
    "ICCSignature",
    "ICCVersion",
    "ICCHeader",
    "ICCTag",
    "ICCProfile",
    # ICC Manager
    "ICCManager",
    "ProfileInfo",
    "DisplayProfileInfo",
    # Display Manager
    "DisplayInfo",
    "DisplayComparison",
    "EDIDParser",
    "DisplayManager",
    # Calibration Engine
    "CalibrationStep",
    "CalibrationResult",
    "CalibrationEngine",
    # Test Patterns
    "TestPatternGenerator",
    # Multi-Display Correction
    "DisplayMatchResult",
    "DisplayAnalysis",
    "MultiDisplayCorrection",
]
