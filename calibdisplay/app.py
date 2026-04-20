"""
CalibDisplay 应用程序入口点

提供 CalibDisplayApp 类和 main() 函数，负责：
- 创建 QApplication 实例
- 设置应用程序元数据
- 加载暗色主题样式表
- 初始化并显示主窗口
- 注册所有页面到主窗口
- 处理命令行参数
"""

import sys
import argparse

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


class CalibDisplayApp(QApplication):
    """CalibDisplay 应用程序类

    扩展 QApplication，提供应用程序级别的初始化和配置。
    """

    VERSION = "1.0.0"
    APP_NAME = "CalibDisplay"
    ORG_NAME = "CalibDisplay"
    ORG_DOMAIN = "calibdisplay.org"

    def __init__(self, argv: list):
        super().__init__(argv)

        # 设置应用程序元数据
        self.setApplicationName(self.APP_NAME)
        self.setApplicationVersion(self.VERSION)
        self.setOrganizationName(self.ORG_NAME)
        self.setOrganizationDomain(self.ORG_DOMAIN)

        # 设置默认字体
        self._setup_fonts()

        # 加载暗色主题
        self._setup_theme()

        # 高 DPI 支持
        self._setup_high_dpi()

    def _setup_fonts(self):
        """设置应用程序字体"""
        font = QFont("Microsoft YaHei", 10)
        font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        self.setFont(font)

    def _setup_theme(self):
        """加载暗色主题样式表"""
        # 从 main_window 模块导入样式表
        from calibdisplay.gui.main_window import DARK_STYLESHEET
        self.setStyleSheet(DARK_STYLESHEET)

    def _setup_high_dpi(self):
        """配置高 DPI 支持"""
        # PyQt6 默认支持高 DPI，此处可添加额外配置
        self.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )


def parse_arguments() -> argparse.Namespace:
    """解析命令行参数

    Returns:
        解析后的参数命名空间
    """
    parser = argparse.ArgumentParser(
        prog="CalibDisplay",
        description="专业显示器校准与色彩管理工具"
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"%(prog)s {CalibDisplayApp.VERSION}"
    )

    parser.add_argument(
        "--no-splash",
        action="store_true",
        help="不显示启动画面"
    )

    parser.add_argument(
        "--display",
        type=int, default=0,
        help="指定目标显示器编号（默认为 0）"
    )

    parser.add_argument(
        "--profile",
        type=str, default=None,
        help="指定要加载的 ICC 配置文件路径"
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式"
    )

    return parser.parse_args()


def create_main_window(args: argparse.Namespace):
    """创建并配置主窗口

    Args:
        args: 命令行参数

    Returns:
        配置好的 MainWindow 实例
    """
    from calibdisplay.gui.main_window import MainWindow
    from calibdisplay.gui.welcome_page import WelcomePage
    from calibdisplay.gui.calibration_wizard import CalibrationWizard
    from calibdisplay.gui.icc_manager_page import ICCManagerPage
    from calibdisplay.gui.multi_display_page import MultiDisplayPage
    from calibdisplay.gui.test_pattern_page import TestPatternPage

    # 创建主窗口
    window = MainWindow()

    # 创建并注册各页面
    welcome_page = WelcomePage()
    calibration_page = CalibrationWizard()
    icc_page = ICCManagerPage()
    multi_page = MultiDisplayPage()
    test_page = TestPatternPage()

    window.register_page("welcome", welcome_page)
    window.register_page("calibration", calibration_page)
    window.register_page("icc_manager", icc_page)
    window.register_page("multi_display", multi_page)
    window.register_page("test_patterns", test_page)

    # 连接欢迎页快速操作信号
    welcome_page.start_calibration.connect(
        lambda: window.switch_page("calibration")
    )
    welcome_page.open_icc_manager.connect(
        lambda: window.switch_page("icc_manager")
    )
    welcome_page.open_multi_display.connect(
        lambda: window.switch_page("multi_display")
    )
    welcome_page.open_test_patterns.connect(
        lambda: window.switch_page("test_patterns")
    )

    # 连接校准完成信号
    calibration_page.calibration_completed.connect(
        lambda params: window.statusBar().showMessage(
            f"校准完成 - Gamma: {params.get('gamma', '--')}, "
            f"白点: {params.get('white_point_temp', '--')}K",
            5000
        )
    )
    calibration_page.calibration_cancelled.connect(
        lambda: window.switch_page("welcome")
    )

    # 处理命令行参数
    if args.profile:
        window.statusBar().showMessage(f"已加载配置文件: {args.profile}", 3000)

    if args.display > 0:
        window.statusBar().showMessage(
            f"目标显示器: #{args.display}", 3000
        )

    # 刷新显示器信息
    window.refresh_display_info()

    return window


def main():
    """应用程序主入口函数"""
    # 解析命令行参数
    args = parse_arguments()

    # 创建应用程序实例
    app = CalibDisplayApp(sys.argv)

    # 创建主窗口
    window = create_main_window(args)

    # 显示主窗口
    window.show()

    # 如果指定了配置文件，跳转到 ICC 管理页面
    if args.profile:
        window.switch_page("icc_manager")

    # 执行应用程序事件循环
    exit_code = app.exec()

    # 清理资源
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
