"""
应用程序配置模块

管理 CalibDisplay 的所有配置项，包括应用程序设置、校准默认值、
配置文件目录和最近文件列表。配置以 JSON 格式保存和加载。

Usage:
    from calibdisplay.utils.config import Config

    config = Config()
    config.load()
    config.settings.language = "zh_CN"
    config.save()
"""

import json
import os
import copy
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any


# ---------------------------------------------------------------------------
# 应用程序设置
# ---------------------------------------------------------------------------

@dataclass
class AppSettings:
    """应用程序界面设置

    Attributes:
        language: 界面语言 (zh_CN, en_US)
        theme: 界面主题 (light, dark, system)
        window_width: 窗口宽度（像素）
        window_height: 窗口高度（像素）
        window_x: 窗口 X 坐标
        window_y: 窗口 Y 坐标
        window_maximized: 窗口是否最大化
        show_toolbar: 是否显示工具栏
        show_statusbar: 是否显示状态栏
    """

    language: str = "zh_CN"
    theme: str = "system"
    window_width: int = 1200
    window_height: int = 800
    window_x: int = 100
    window_y: int = 100
    window_maximized: bool = False
    show_toolbar: bool = True
    show_statusbar: bool = True


# ---------------------------------------------------------------------------
# 校准默认值
# ---------------------------------------------------------------------------

@dataclass
class CalibrationDefaults:
    """校准默认参数

    Attributes:
        target_color_space: 目标色彩空间 (sRGB, Adobe RGB, DCI-P3)
        gamma: 默认伽马值 (2.2, 2.4, sRGB)
        white_point: 默认白点 (D65, D50, D93)
        luminance: 目标亮度 (cd/m^2)
        black_level: 黑色水平 (cd/m^2)
        contrast_ratio: 目标对比度
    """

    target_color_space: str = "sRGB"
    gamma: str = "2.2"
    white_point: str = "D65"
    luminance: float = 120.0
    black_level: float = 0.5
    contrast_ratio: float = 1000.0


# ---------------------------------------------------------------------------
# 配置文件目录设置
# ---------------------------------------------------------------------------

@dataclass
class ProfileDirectories:
    """配置文件目录设置

    Attributes:
        preset_dir: 预设配置文件目录
        generated_dir: 生成的配置文件目录
        custom_dir: 自定义配置文件目录
        import_dir: 导入配置文件目录
    """

    preset_dir: str = ""
    generated_dir: str = ""
    custom_dir: str = ""
    import_dir: str = ""

    def get_defaults(self) -> "ProfileDirectories":
        """获取默认目录路径

        Returns:
            使用默认路径的新 ProfileDirectories 实例
        """
        base_dir = os.path.join(
            os.path.expanduser("~"), ".calibdisplay"
        )
        return ProfileDirectories(
            preset_dir=os.path.join(base_dir, "profiles", "presets"),
            generated_dir=os.path.join(base_dir, "profiles", "generated"),
            custom_dir=os.path.join(base_dir, "profiles", "custom"),
            import_dir=os.path.join(base_dir, "profiles", "import"),
        )


# ---------------------------------------------------------------------------
# 主配置类
# ---------------------------------------------------------------------------

@dataclass
class Config:
    """CalibDisplay 应用程序配置

    管理应用程序的所有配置项，支持从 JSON 文件加载和保存。

    Attributes:
        settings: 应用程序界面设置
        calibration: 校准默认参数
        directories: 配置文件目录设置
        recent_files: 最近打开的文件列表
        max_recent_files: 最大最近文件数量
    """

    settings: AppSettings = field(default_factory=AppSettings)
    calibration: CalibrationDefaults = field(default_factory=CalibrationDefaults)
    directories: ProfileDirectories = field(default_factory=ProfileDirectories)
    recent_files: List[str] = field(default_factory=list)
    max_recent_files: int = 10

    # 配置文件默认路径
    CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".calibdisplay")
    CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

    def __post_init__(self):
        """初始化后设置默认目录"""
        if not self.directories.preset_dir:
            defaults = self.directories.get_defaults()
            self.directories = defaults

    def load(self, config_path: Optional[str] = None) -> bool:
        """从 JSON 文件加载配置

        如果配置文件不存在，则使用默认值并创建配置文件。

        Args:
            config_path: 配置文件路径，默认为 CONFIG_FILE

        Returns:
            是否成功加载配置文件
        """
        if config_path is None:
            config_path = self.CONFIG_FILE

        if not os.path.exists(config_path):
            # 配置文件不存在，使用默认值并保存
            self.save(config_path)
            return False

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # 恢复设置
            if "settings" in data:
                self._update_dataclass(self.settings, data["settings"])
            if "calibration" in data:
                self._update_dataclass(self.calibration, data["calibration"])
            if "directories" in data:
                self._update_dataclass(self.directories, data["directories"])
            if "recent_files" in data:
                self.recent_files = data["recent_files"][:self.max_recent_files]
            if "max_recent_files" in data:
                self.max_recent_files = data["max_recent_files"]

            return True
        except (json.JSONDecodeError, IOError) as e:
            # 配置文件损坏，使用默认值
            import logging
            logger = logging.getLogger("calibdisplay.config")
            logger.warning(f"加载配置文件失败: {e}，使用默认配置")
            return False

    def save(self, config_path: Optional[str] = None) -> bool:
        """保存配置到 JSON 文件

        Args:
            config_path: 配置文件路径，默认为 CONFIG_FILE

        Returns:
            是否成功保存
        """
        if config_path is None:
            config_path = self.CONFIG_FILE

        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(config_path), exist_ok=True)

            data = {
                "settings": asdict(self.settings),
                "calibration": asdict(self.calibration),
                "directories": asdict(self.directories),
                "recent_files": self.recent_files,
                "max_recent_files": self.max_recent_files,
            }

            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)

            return True
        except IOError as e:
            import logging
            logger = logging.getLogger("calibdisplay.config")
            logger.error(f"保存配置文件失败: {e}")
            return False

    def add_recent_file(self, filepath: str) -> None:
        """添加最近打开的文件

        将文件路径添加到最近文件列表，如果已存在则移到最前面，
        超过最大数量时移除最旧的记录。

        Args:
            filepath: 文件路径
        """
        # 规范化路径
        filepath = os.path.normpath(filepath)

        # 如果已存在，先移除
        if filepath in self.recent_files:
            self.recent_files.remove(filepath)

        # 添加到列表开头
        self.recent_files.insert(0, filepath)

        # 限制列表长度
        self.recent_files = self.recent_files[:self.max_recent_files]

    def clear_recent_files(self) -> None:
        """清空最近文件列表"""
        self.recent_files.clear()

    def reset_to_defaults(self) -> None:
        """重置所有配置为默认值"""
        self.settings = AppSettings()
        self.calibration = CalibrationDefaults()
        self.directories = ProfileDirectories().get_defaults()
        self.recent_files.clear()
        self.max_recent_files = 10

    def get_as_dict(self) -> Dict[str, Any]:
        """获取配置字典

        Returns:
            包含所有配置项的字典
        """
        return {
            "settings": asdict(self.settings),
            "calibration": asdict(self.calibration),
            "directories": asdict(self.directories),
            "recent_files": self.recent_files,
            "max_recent_files": self.max_recent_files,
        }

    @staticmethod
    def _update_dataclass(obj: Any, data: Dict[str, Any]) -> None:
        """使用字典数据更新 dataclass 实例

        Args:
            obj: dataclass 实例
            data: 更新数据字典
        """
        for key, value in data.items():
            if hasattr(obj, key):
                setattr(obj, key, value)
