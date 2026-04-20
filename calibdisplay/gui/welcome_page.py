"""
CalibDisplay 欢迎页/仪表盘模块

提供应用程序的欢迎页面，包含快速启动按钮、当前显示器信息、
最近校准记录和使用提示。
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPalette, QColor


class WelcomePage(QWidget):
    """欢迎页/仪表盘

    显示应用程序概览信息，提供快速启动入口，
    展示当前显示器状态和最近校准记录。
    """

    # 快速操作信号
    start_calibration = pyqtSignal()
    open_icc_manager = pyqtSignal()
    open_multi_display = pyqtSignal()
    open_test_patterns = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        """构建欢迎页 UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(32, 24, 32, 24)
        main_layout.setSpacing(20)

        # ---- 标题区域 ----
        title_frame = self._create_title_area()
        main_layout.addWidget(title_frame)

        # ---- 快速启动按钮 ----
        quick_frame = self._create_quick_start_area()
        main_layout.addWidget(quick_frame)

        # ---- 信息区域（显示器信息 + 最近校准） ----
        info_layout = QHBoxLayout()
        info_layout.setSpacing(20)

        display_frame = self._create_display_info_card()
        recent_frame = self._create_recent_calibrations_card()

        info_layout.addWidget(display_frame, 1)
        info_layout.addWidget(recent_frame, 1)

        main_layout.addLayout(info_layout, 1)

        # ---- 提示区域 ----
        tips_frame = self._create_tips_area()
        main_layout.addWidget(tips_frame)

    def _create_title_area(self) -> QFrame:
        """创建标题区域"""
        frame = QFrame()
        frame.setObjectName("titleFrame")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        title_label = QLabel("欢迎使用 CalibDisplay")
        title_label.setObjectName("titleLabel")
        title_label.setFont(QFont("Microsoft YaHei", 26, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #cdd6f4;")

        subtitle_label = QLabel("专业显示器校准与色彩管理工具")
        subtitle_label.setObjectName("subtitleLabel")
        subtitle_label.setFont(QFont("Microsoft YaHei", 13))
        subtitle_label.setStyleSheet("color: #a6adc8;")

        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)

        return frame

    def _create_quick_start_area(self) -> QFrame:
        """创建快速启动按钮区域"""
        frame = QFrame()
        frame.setObjectName("quickStartFrame")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(16)

        section_label = QLabel("快速开始:")
        section_label.setFont(QFont("Microsoft YaHei", 13, QFont.Weight.Bold))
        section_label.setStyleSheet("color: #89b4fa;")
        section_label.setFixedWidth(80)
        layout.addWidget(section_label)

        # 快速启动按钮
        buttons_info = [
            ("开始校准", "对当前显示器进行完整校准", self.start_calibration),
            ("管理 ICC 配置", "查看和管理 ICC 配置文件", self.open_icc_manager),
            ("多显示器矫正", "匹配多个显示器的色彩表现", self.open_multi_display),
            ("测试图案", "显示专业测试图案", self.open_test_patterns),
        ]

        for text, tooltip, signal in buttons_info:
            btn = QPushButton(text)
            btn.setToolTip(tooltip)
            btn.setMinimumHeight(44)
            btn.setMinimumWidth(140)
            btn.setFont(QFont("Microsoft YaHei", 12))
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #313244;
                    color: #cdd6f4;
                    border: 1px solid #45475a;
                    border-radius: 10px;
                    padding: 10px 24px;
                    font-size: 13px;
                }
                QPushButton:hover {
                    background-color: #45475a;
                    border-color: #89b4fa;
                }
                QPushButton:pressed {
                    background-color: #585b70;
                }
            """)
            btn.clicked.connect(signal.emit)
            layout.addWidget(btn)

        layout.addStretch()

        return frame

    def _create_display_info_card(self) -> QFrame:
        """创建当前显示器信息卡片"""
        frame = QFrame()
        frame.setObjectName("displayInfoCard")
        frame.setStyleSheet("""
            QFrame#displayInfoCard {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        # 标题
        header = QLabel("当前显示器信息")
        header.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        header.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(header)

        # 分隔线
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #313244; max-height: 1px;")
        layout.addWidget(separator)

        # 信息项
        info_items = [
            ("显示器名称", "display_name", "检测中..."),
            ("分辨率", "display_resolution", "--"),
            ("刷新率", "display_refresh", "--"),
            ("色深", "display_depth", "--"),
            ("当前 ICC 配置", "display_icc", "未分配"),
        ]

        self._display_info_labels = {}

        for label_text, key, default_value in info_items:
            row = QHBoxLayout()
            row.setSpacing(8)

            key_label = QLabel(f"{label_text}:")
            key_label.setFixedWidth(110)
            key_label.setStyleSheet("color: #a6adc8; border: none;")

            value_label = QLabel(default_value)
            value_label.setObjectName(f"info_{key}")
            value_label.setStyleSheet("color: #cdd6f4; border: none;")
            value_label.setWordWrap(True)

            self._display_info_labels[key] = value_label

            row.addWidget(key_label)
            row.addWidget(value_label, 1)
            layout.addLayout(row)

        layout.addStretch()

        return frame

    def _create_recent_calibrations_card(self) -> QFrame:
        """创建最近校准记录卡片"""
        frame = QFrame()
        frame.setObjectName("recentCalibrationsCard")
        frame.setStyleSheet("""
            QFrame#recentCalibrationsCard {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        # 标题
        header = QLabel("最近校准记录")
        header.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        header.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(header)

        # 分隔线
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #313244; max-height: 1px;")
        layout.addWidget(separator)

        # 最近校准列表
        recent_items = [
            ("2026-04-18 14:30", "主显示器", "D65 / Gamma 2.2", "#a6e3a1"),
            ("2026-04-15 09:15", "主显示器", "D65 / Gamma 2.2", "#a6e3a1"),
            ("2026-04-10 16:45", "副显示器", "D50 / Gamma 1.8", "#f9e2af"),
            ("2026-04-05 11:20", "主显示器", "自定义 / L*", "#a6adc8"),
        ]

        for date_str, display, profile, color in recent_items:
            item_frame = QFrame()
            item_frame.setStyleSheet("""
                QFrame {
                    background-color: #1e1e2e;
                    border-radius: 8px;
                    border: none;
                }
            """)
            item_layout = QHBoxLayout(item_frame)
            item_layout.setContentsMargins(12, 8, 12, 8)
            item_layout.setSpacing(8)

            # 状态指示器
            indicator = QFrame()
            indicator.setFixedSize(8, 8)
            indicator.setStyleSheet(f"""
                QFrame {{
                    background-color: {color};
                    border-radius: 4px;
                }}
            """)
            item_layout.addWidget(indicator)

            date_label = QLabel(date_str)
            date_label.setFixedWidth(130)
            date_label.setStyleSheet("color: #a6adc8; border: none; font-size: 12px;")
            item_layout.addWidget(date_label)

            display_label = QLabel(display)
            display_label.setFixedWidth(80)
            display_label.setStyleSheet("color: #cdd6f4; border: none; font-size: 12px;")
            item_layout.addWidget(display_label)

            profile_label = QLabel(profile)
            profile_label.setStyleSheet("color: #a6adc8; border: none; font-size: 12px;")
            item_layout.addWidget(profile_label)

            item_layout.addStretch()

            # 查看按钮
            view_btn = QPushButton("查看")
            view_btn.setFixedSize(48, 28)
            view_btn.setStyleSheet("""
                QPushButton {
                    background-color: #313244;
                    color: #cdd6f4;
                    border: 1px solid #45475a;
                    border-radius: 6px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #45475a;
                }
            """)
            item_layout.addWidget(view_btn)

            layout.addWidget(item_frame)

        layout.addStretch()

        return frame

    def _create_tips_area(self) -> QFrame:
        """创建提示与说明区域"""
        frame = QFrame()
        frame.setObjectName("tipsArea")
        frame.setStyleSheet("""
            QFrame#tipsArea {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(8)

        header = QLabel("使用提示")
        header.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        header.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(header)

        tips = [
            "校准前请确保显示器已预热至少 30 分钟，以获得稳定的色彩表现。",
            "调整亮度时，建议使用显示器自带的亮度控制，而非仅依赖软件校准。",
            "对于色彩关键工作，推荐使用 D65 白点 (6500K) 和 Gamma 2.2。",
            "定期（每月）重新校准显示器，以确保色彩准确性。",
            "多显示器环境下，建议使用同一标准进行校准以保证一致性。",
        ]

        for tip in tips:
            tip_label = QLabel(f"  -  {tip}")
            tip_label.setWordWrap(True)
            tip_label.setStyleSheet(
                "color: #a6adc8; border: none; font-size: 12px; padding: 2px 0;"
            )
            layout.addWidget(tip_label)

        return frame

    def update_display_info(self, info: dict):
        """更新显示器信息显示

        Args:
            info: 显示器信息字典，包含 name, resolution, refresh_rate,
                  bit_depth, icc_profile 等字段
        """
        if "name" in info:
            self._display_info_labels["display_name"].setText(info["name"])
        if "resolution" in info:
            self._display_info_labels["display_resolution"].setText(
                info["resolution"]
            )
        if "refresh_rate" in info:
            self._display_info_labels["display_refresh"].setText(
                info["refresh_rate"]
            )
        if "bit_depth" in info:
            self._display_info_labels["display_depth"].setText(info["bit_depth"])
        if "icc_profile" in info:
            self._display_info_labels["display_icc"].setText(info["icc_profile"])
