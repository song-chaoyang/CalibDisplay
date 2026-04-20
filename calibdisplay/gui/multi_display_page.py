"""
CalibDisplay 多显示器管理页面模块

提供多显示器环境下的色彩匹配、比较和批量操作功能。
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QComboBox, QTableWidget, QTableWidgetItem,
    QGroupBox, QFrame, QProgressBar, QHeaderView, QSizePolicy,
    QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QBrush


class MultiDisplayPage(QWidget):
    """多显示器管理页面

    提供以下功能：
    - 可视化显示已检测到的显示器布局
    - 显示器间参数比较（白点、Gamma、原色差异）
    - 将所有显示器匹配到参考显示器
    - 单独匹配控制
    - 匹配质量指示器
    - 批量操作进度显示
    """

    # 信号
    match_all_requested = pyqtSignal(str)       # reference_display_name
    match_single_requested = pyqtSignal(str)    # target_display_name
    refresh_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._connect_signals()
        self._load_displays()

    def _setup_ui(self):
        """构建多显示器管理页面 UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # ---- 页面标题 ----
        title_label = QLabel("多显示器管理")
        title_label.setFont(QFont("Microsoft YaHei", 20, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #cdd6f4;")
        main_layout.addWidget(title_label)

        # ---- 显示器布局可视化 ----
        display_layout_frame = self._create_display_layout()
        main_layout.addWidget(display_layout_frame)

        # ---- 操作区域 ----
        action_frame = self._create_action_area()
        main_layout.addWidget(action_frame)

        # ---- 比较表格 ----
        comparison_frame = self._create_comparison_table()
        main_layout.addWidget(comparison_frame, 1)

        # ---- 批量操作进度 ----
        progress_frame = self._create_progress_area()
        main_layout.addWidget(progress_frame)

    def _create_display_layout(self) -> QFrame:
        """创建显示器布局可视化区域"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        header = QLabel("检测到的显示器")
        header.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        header.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(header)

        # 显示器可视化容器
        self._display_visual_container = QWidget()
        self._display_visual_container.setFixedHeight(160)
        self._display_visual_container.setStyleSheet("background: transparent;")
        self._display_visual_layout = QHBoxLayout(
            self._display_visual_container
        )
        self._display_visual_layout.setContentsMargins(20, 10, 20, 10)
        self._display_visual_layout.setSpacing(20)
        self._display_visual_layout.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        layout.addWidget(self._display_visual_container)

        return frame

    def _create_action_area(self) -> QFrame:
        """创建操作区域"""
        frame = QFrame()
        frame.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # 参考显示器选择
        ref_label = QLabel("参考显示器:")
        ref_label.setFont(QFont("Microsoft YaHei", 12))
        ref_label.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(ref_label)

        self._reference_combo = QComboBox()
        self._reference_combo.setMinimumWidth(200)
        self._reference_combo.setStyleSheet("""
            QComboBox {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                padding: 6px 10px;
                min-height: 24px;
            }
            QComboBox:hover {
                border-color: #89b4fa;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid #cdd6f4;
                margin-right: 8px;
            }
            QComboBox QAbstractItemView {
                background-color: #1e1e2e;
                border: 1px solid #313244;
                border-radius: 8px;
                selection-background-color: #313244;
                color: #cdd6f4;
            }
        """)
        layout.addWidget(self._reference_combo)

        # 匹配所有按钮
        self._btn_match_all = QPushButton("匹配所有显示器到参考")
        self._btn_match_all.setFixedHeight(38)
        self._btn_match_all.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa;
                color: #1e1e2e;
                border: 1px solid #89b4fa;
                border-radius: 8px;
                padding: 8px 24px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #74c7ec;
                border-color: #74c7ec;
            }
            QPushButton:disabled {
                background-color: #313244;
                color: #585b70;
                border-color: #313244;
            }
        """)
        layout.addWidget(self._btn_match_all)

        # 刷新按钮
        refresh_btn = QPushButton("刷新")
        refresh_btn.setFixedHeight(38)
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #45475a;
                border-color: #89b4fa;
            }
        """)
        refresh_btn.clicked.connect(self._on_refresh)
        layout.addWidget(refresh_btn)

        layout.addStretch()

        return frame

    def _create_comparison_table(self) -> QFrame:
        """创建显示器比较表格"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        header = QLabel("显示器参数比较")
        header.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        header.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(header)

        # 比较表格
        self._comparison_table = QTableWidget()
        self._comparison_table.setColumnCount(7)
        self._comparison_table.setHorizontalHeaderLabels([
            "显示器", "白点色温", "Gamma", "红原色 Delta",
            "绿原色 Delta", "蓝原色 Delta", "匹配质量"
        ])
        self._comparison_table.horizontalHeader().setStretchLastSection(True)
        self._comparison_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self._comparison_table.setAlternatingRowColors(True)
        self._comparison_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self._comparison_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self._comparison_table.verticalHeader().setVisible(False)
        self._comparison_table.setStyleSheet("""
            QTableWidget {
                background-color: #1e1e2e;
                alternate-background-color: #181825;
                color: #cdd6f4;
                border: none;
                border-radius: 8px;
                gridline-color: #313244;
                outline: none;
            }
            QHeaderView::section {
                background-color: #181825;
                color: #cdd6f4;
                border: none;
                border-right: 1px solid #313244;
                border-bottom: 1px solid #313244;
                padding: 8px 10px;
                font-weight: bold;
                font-size: 12px;
            }
            QTableWidget::item {
                padding: 6px 8px;
                border-radius: 4px;
            }
            QTableWidget::item:selected {
                background-color: #313244;
            }
        """)
        layout.addWidget(self._comparison_table)

        # 单独匹配按钮行
        individual_layout = QHBoxLayout()
        individual_layout.addStretch()

        self._btn_match_selected = QPushButton("匹配选中的显示器")
        self._btn_match_selected.setFixedHeight(34)
        self._btn_match_selected.setStyleSheet("""
            QPushButton {
                background-color: #313244;
                color: #89b4fa;
                border: 1px solid #89b4fa44;
                border-radius: 8px;
                padding: 6px 20px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #89b4fa22;
                border-color: #89b4fa;
            }
        """)
        individual_layout.addWidget(self._btn_match_selected)

        layout.addLayout(individual_layout)

        return frame

    def _create_progress_area(self) -> QFrame:
        """创建批量操作进度区域"""
        frame = QFrame()
        frame.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self._progress_label = QLabel("批量匹配进度:")
        self._progress_label.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(self._progress_label)

        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setFixedHeight(20)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #313244;
                border: none;
                border-radius: 4px;
                color: #cdd6f4;
                font-size: 11px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #89b4fa;
                border-radius: 4px;
            }
        """)
        layout.addWidget(self._progress_bar, 1)

        self._progress_status = QLabel("就绪")
        self._progress_status.setFixedWidth(100)
        self._progress_status.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._progress_status.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(self._progress_status)

        return frame

    # -----------------------------------------------------------------
    # 信号连接
    # -----------------------------------------------------------------
    def _connect_signals(self):
        """连接信号与槽"""
        self._btn_match_all.clicked.connect(self._on_match_all)
        self._btn_match_selected.clicked.connect(self._on_match_selected)

    # -----------------------------------------------------------------
    # 数据加载
    # -----------------------------------------------------------------
    def _load_displays(self):
        """加载显示器数据"""
        # 模拟显示器数据
        self._displays = [
            {
                "name": "主显示器",
                "resolution": "1920x1080",
                "white_point": "6500K",
                "gamma": "2.2",
                "red_delta": "0.0",
                "green_delta": "0.0",
                "blue_delta": "0.0",
                "quality": "excellent",
                "is_reference": True,
            },
            {
                "name": "副显示器",
                "resolution": "2560x1440",
                "white_point": "6800K",
                "gamma": "2.2",
                "red_delta": "1.2",
                "green_delta": "0.8",
                "blue_delta": "1.5",
                "quality": "good",
                "is_reference": False,
            },
            {
                "name": "笔记本屏幕",
                "resolution": "3840x2160",
                "white_point": "7200K",
                "gamma": "2.4",
                "red_delta": "3.1",
                "green_delta": "2.4",
                "blue_delta": "3.8",
                "quality": "fair",
                "is_reference": False,
            },
        ]

        self._update_display_visuals()
        self._update_comparison_table()
        self._update_reference_combo()

    def _update_display_visuals(self):
        """更新显示器可视化布局"""
        # 清空现有内容
        while self._display_visual_layout.count():
            item = self._display_visual_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for display in self._displays:
            monitor_widget = self._create_monitor_widget(display)
            self._display_visual_layout.addWidget(monitor_widget)

        self._display_visual_layout.addStretch()

    def _create_monitor_widget(self, display: dict) -> QFrame:
        """创建单个显示器可视化控件"""
        frame = QFrame()
        frame.setFixedSize(200, 120)
        frame.setStyleSheet("""
            QFrame {
                background-color: #1e1e2e;
                border: 2px solid #45475a;
                border-radius: 8px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        # 显示器名称
        name_label = QLabel(display["name"])
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        name_label.setStyleSheet("color: #cdd6f4; border: none;")
        layout.addWidget(name_label)

        # 分辨率
        res_label = QLabel(display["resolution"])
        res_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        res_label.setStyleSheet("color: #a6adc8; border: none; font-size: 11px;")
        layout.addWidget(res_label)

        # 质量指示器
        quality = display.get("quality", "unknown")
        quality_colors = {
            "excellent": "#a6e3a1",
            "good": "#a6e3a1",
            "fair": "#f9e2af",
            "poor": "#f38ba8",
            "unknown": "#585b70",
        }
        quality_texts = {
            "excellent": "优秀",
            "good": "良好",
            "fair": "一般",
            "poor": "较差",
            "unknown": "未知",
        }

        color = quality_colors.get(quality, "#585b70")
        text = quality_texts.get(quality, "未知")

        quality_label = QLabel(text)
        quality_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        quality_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        quality_label.setStyleSheet(f"color: {color}; border: none;")
        layout.addWidget(quality_label)

        # 参考标记
        if display.get("is_reference", False):
            ref_label = QLabel("[参考]")
            ref_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ref_label.setStyleSheet(
                "color: #89b4fa; border: none; font-size: 10px;"
            )
            layout.addWidget(ref_label)

        # 边框颜色根据质量
        border_color = color
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: #1e1e2e;
                border: 2px solid {border_color};
                border-radius: 8px;
            }}
        """)

        return frame

    def _update_comparison_table(self):
        """更新比较表格数据"""
        self._comparison_table.setRowCount(len(self._displays))

        quality_config = {
            "excellent": ("优秀", "#a6e3a1"),
            "good": ("良好", "#a6e3a1"),
            "fair": ("一般", "#f9e2af"),
            "poor": ("较差", "#f38ba8"),
            "unknown": ("未知", "#585b70"),
        }

        for row, display in enumerate(self._displays):
            items = [
                display["name"],
                display["white_point"],
                display["gamma"],
                display["red_delta"],
                display["green_delta"],
                display["blue_delta"],
            ]

            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                # Delta 值着色
                if col >= 3:
                    try:
                        delta = float(text)
                        if delta <= 1.0:
                            item.setForeground(QBrush(QColor("#a6e3a1")))
                        elif delta <= 2.0:
                            item.setForeground(QBrush(QColor("#f9e2af")))
                        else:
                            item.setForeground(QBrush(QColor("#f38ba8")))
                    except ValueError:
                        pass

                self._comparison_table.setItem(row, col, item)

            # 匹配质量列
            quality = display.get("quality", "unknown")
            quality_text, quality_color = quality_config.get(
                quality, ("未知", "#585b70")
            )
            quality_item = QTableWidgetItem(quality_text)
            quality_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            quality_item.setForeground(QBrush(QColor(quality_color)))
            quality_item.setFont(
                QFont("Microsoft YaHei", 10, QFont.Weight.Bold)
            )
            self._comparison_table.setItem(row, 6, quality_item)

    def _update_reference_combo(self):
        """更新参考显示器下拉框"""
        self._reference_combo.clear()
        for display in self._displays:
            suffix = " (参考)" if display.get("is_reference") else ""
            self._reference_combo.addItem(
                f"{display['name']}{suffix}",
                display["name"]
            )

    # -----------------------------------------------------------------
    # 槽函数
    # -----------------------------------------------------------------
    def _on_match_all(self):
        """匹配所有显示器到参考"""
        ref = self._reference_combo.currentData()
        if ref:
            self.match_all_requested.emit(ref)
            self._simulate_matching()

    def _on_match_selected(self):
        """匹配选中的显示器"""
        row = self._comparison_table.currentRow()
        if row >= 0 and row < len(self._displays):
            display = self._displays[row]
            self.match_single_requested.emit(display["name"])

    def _on_refresh(self):
        """刷新显示器列表"""
        self.refresh_requested.emit()
        self._load_displays()

    def _simulate_matching(self):
        """模拟匹配过程（演示用）"""
        self._progress_bar.setValue(0)
        self._progress_status.setText("匹配中...")
        self._progress_status.setStyleSheet("color: #f9e2af; border: none;")

        # 使用简单的定时器模拟进度
        from PyQt6.QtCore import QTimer
        self._match_progress = 0
        self._match_timer = QTimer(self)
        self._match_timer.timeout.connect(self._update_match_progress)
        self._match_timer.start(100)

    def _update_match_progress(self):
        """更新匹配进度"""
        self._match_progress += 5
        if self._match_progress >= 100:
            self._match_progress = 100
            self._match_timer.stop()
            self._progress_status.setText("完成")
            self._progress_status.setStyleSheet("color: #a6e3a1; border: none;")

            # 更新质量
            for display in self._displays:
                if not display.get("is_reference"):
                    display["quality"] = "excellent"
                    display["red_delta"] = "0.3"
                    display["green_delta"] = "0.2"
                    display["blue_delta"] = "0.4"
            self._update_comparison_table()
            self._update_display_visuals()

        self._progress_bar.setValue(self._match_progress)

    def refresh_displays(self):
        """刷新显示器数据"""
        self._load_displays()
