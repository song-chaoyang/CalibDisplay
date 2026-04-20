"""
CalibDisplay GUI 模块

提供基于 PyQt6 的图形用户界面，包含以下组件：
- MainWindow: 主窗口
- WelcomePage: 欢迎页/仪表盘
- CalibrationWizard: 校准向导
- ICCManagerPage: ICC 配置文件管理
- MultiDisplayPage: 多显示器管理
- TestPatternPage: 测试图案
- widgets: 自定义控件
"""

from calibdisplay.gui.main_window import MainWindow

__all__ = ["MainWindow"]
