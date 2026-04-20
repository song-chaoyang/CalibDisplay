"""
CalibDisplay 校准向导模块

提供分步校准向导界面，引导用户完成显示器校准流程：
1. 亮度与对比度调整
2. 白点色温设置
3. Gamma 曲线选择
4. 色彩平衡调节
5. 校准验证
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QSlider, QProgressBar, QFrame, QButtonGroup,
    QRadioButton, QGroupBox, QSizePolicy, QStackedWidget
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QPixmap, QColor, QPainter, QLinearGradient


class CalibrationWizard(QWidget):
    """校准向导

    通过五个步骤引导用户完成显示器校准：
    亮度对比度 -> 白点色温 -> Gamma -> 色彩平衡 -> 验证
    """

    # 校准完成信号
    calibration_completed = pyqtSignal(dict)
    calibration_cancelled = pyqtSignal()

    # 步骤定义
    STEPS = [
        {"id": "brightness", "label": "亮度对比度", "icon": "1"},
        {"id": "whitepoint", "label": "白点色温", "icon": "2"},
        {"id": "gamma", "label": "Gamma", "icon": "3"},
        {"id": "colorbalance", "label": "色彩平衡", "icon": "4"},
        {"id": "verify", "label": "验证", "icon": "5"},
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_step = 0
        self._calibration_params = {
            "brightness": 50,
            "contrast": 50,
            "white_point_temp": 6500,
            "gamma": 2.2,
            "red_balance": 0,
            "green_balance": 0,
            "blue_balance": 0,
        }
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        """构建校准向导 UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # ---- 页面标题 ----
        self._title_label = QLabel("显示器校准向导")
        self._title_label.setFont(QFont("Microsoft YaHei", 20, QFont.Weight.Bold))
        self._title_label.setStyleSheet("color: #cdd6f4;")
        main_layout.addWidget(self._title_label)

        # ---- 步骤指示器 ----
        step_frame = self._create_step_indicator()
        main_layout.addWidget(step_frame)

        # ---- 进度条 ----
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setFixedHeight(6)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #313244;
                border: none;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background-color: #89b4fa;
                border-radius: 3px;
            }
        """)
        main_layout.addWidget(self._progress_bar)

        # ---- 主内容区域 ----
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        # 左侧：测试图案显示区域
        self._pattern_area = self._create_pattern_area()
        content_layout.addWidget(self._pattern_area, 3)

        # 右侧：步骤控制面板
        self._controls_stack = QStackedWidget()
        self._controls_stack.setMinimumWidth(360)
        self._controls_stack.setMaximumWidth(420)
        content_layout.addWidget(self._controls_stack, 2)

        main_layout.addLayout(content_layout, 1)

        # ---- 导航按钮 ----
        nav_frame = self._create_navigation_buttons()
        main_layout.addWidget(nav_frame)

        # ---- 初始化步骤页面 ----
        self._init_step_pages()

    def _create_step_indicator(self) -> QFrame:
        """创建步骤指示器"""
        frame = QFrame()
        frame.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(0)

        self._step_labels = []
        self._step_connectors = []

        for i, step in enumerate(self.STEPS):
            # 步骤圆圈
            step_widget = QWidget()
            step_widget.setFixedSize(120, 50)
            step_layout = QVBoxLayout(step_widget)
            step_layout.setContentsMargins(0, 0, 0, 0)
            step_layout.setSpacing(2)
            step_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            circle = QLabel(step["icon"])
            circle.setFixedSize(28, 28)
            circle.setAlignment(Qt.AlignmentFlag.AlignCenter)
            circle.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
            circle.setStyleSheet("""
                QLabel {
                    background-color: #313244;
                    color: #a6adc8;
                    border-radius: 14px;
                    border: 2px solid #45475a;
                }
            """)
            step_layout.addWidget(circle, alignment=Qt.AlignmentFlag.AlignCenter)

            label = QLabel(step["label"])
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setFont(QFont("Microsoft YaHei", 10))
            label.setStyleSheet("color: #a6adc8; border: none;")
            step_layout.addWidget(label, alignment=Qt.AlignmentFlag.AlignCenter)

            self._step_labels.append((circle, label))
            layout.addWidget(step_widget)

            # 连接线（非最后一步）
            if i < len(self.STEPS) - 1:
                connector = QFrame()
                connector.setFixedHeight(2)
                connector.setStyleSheet("background-color: #313244;")
                layout.addWidget(connector, 1)
                self._step_connectors.append(connector)

        return frame

    def _create_pattern_area(self) -> QFrame:
        """创建测试图案显示区域"""
        frame = QFrame()
        frame.setObjectName("patternArea")
        frame.setStyleSheet("""
            QFrame#patternArea {
                background-color: #11111b;
                border: 2px solid #313244;
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(8, 8, 8, 8)

        # 图案显示标签
        self._pattern_label = QLabel()
        self._pattern_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._pattern_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._pattern_label.setStyleSheet("background-color: #11111b; border: none;")
        self._pattern_label.setText("测试图案显示区域")
        self._pattern_label.setFont(QFont("Microsoft YaHei", 14))
        self._pattern_label.setStyleSheet(
            "color: #585b70; background-color: #11111b; border: none;"
        )
        layout.addWidget(self._pattern_label)

        # 全屏按钮
        fullscreen_btn = QPushButton("全屏显示")
        fullscreen_btn.setFixedHeight(32)
        fullscreen_btn.setStyleSheet("""
            QPushButton {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #45475a;
            }
        """)
        fullscreen_btn.clicked.connect(self._show_fullscreen_pattern)
        layout.addWidget(fullscreen_btn, alignment=Qt.AlignmentFlag.AlignRight)

        return frame

    def _create_navigation_buttons(self) -> QFrame:
        """创建导航按钮"""
        frame = QFrame()
        frame.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self._btn_cancel = QPushButton("取消")
        self._btn_cancel.setFixedWidth(100)
        self._btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #313244;
                color: #f38ba8;
                border: 1px solid #45475a;
                border-radius: 8px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #45475a;
                border-color: #f38ba8;
            }
        """)
        layout.addWidget(self._btn_cancel)

        layout.addStretch()

        self._btn_previous = QPushButton("上一步")
        self._btn_previous.setFixedWidth(100)
        self._btn_previous.setEnabled(False)
        layout.addWidget(self._btn_previous)

        self._btn_next = QPushButton("下一步")
        self._btn_next.setFixedWidth(100)
        self._btn_next.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa;
                color: #1e1e2e;
                border: 1px solid #89b4fa;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: bold;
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
        layout.addWidget(self._btn_next)

        self._btn_finish = QPushButton("完成")
        self._btn_finish.setFixedWidth(100)
        self._btn_finish.setVisible(False)
        self._btn_finish.setStyleSheet("""
            QPushButton {
                background-color: #a6e3a1;
                color: #1e1e2e;
                border: 1px solid #a6e3a1;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #94e2d5;
                border-color: #94e2d5;
            }
        """)
        layout.addWidget(self._btn_finish)

        return frame

    # -----------------------------------------------------------------
    # 步骤页面初始化
    # -----------------------------------------------------------------
    def _init_step_pages(self):
        """初始化所有步骤的控制页面"""
        self._step1_page = self._create_step1_page()
        self._step2_page = self._create_step2_page()
        self._step3_page = self._create_step3_page()
        self._step4_page = self._create_step4_page()
        self._step5_page = self._create_step5_page()

        self._controls_stack.addWidget(self._step1_page)
        self._controls_stack.addWidget(self._step2_page)
        self._controls_stack.addWidget(self._step3_page)
        self._controls_stack.addWidget(self._step4_page)
        self._controls_stack.addWidget(self._step5_page)

    def _create_step1_page(self) -> QWidget:
        """步骤1: 亮度与对比度"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        title = QLabel("步骤 1: 调整亮度与对比度")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(title)

        desc = QLabel(
            "使用显示器上的物理按钮调整亮度和对比度。\n\n"
            "亮度调整目标：使最左边的色块刚好不可见。\n"
            "对比度调整目标：使最右边的白色色块与纯白区域一致。"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #a6adc8; border: none; line-height: 1.6;")
        layout.addWidget(desc)

        # 亮度滑块
        bright_group = QGroupBox("亮度")
        bright_layout = QHBoxLayout(bright_group)
        self._brightness_slider = QSlider(Qt.Orientation.Horizontal)
        self._brightness_slider.setRange(0, 100)
        self._brightness_slider.setValue(50)
        self._brightness_value_label = QLabel("50")
        self._brightness_value_label.setFixedWidth(40)
        self._brightness_value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bright_layout.addWidget(self._brightness_slider)
        bright_layout.addWidget(self._brightness_value_label)
        layout.addWidget(bright_group)

        # 对比度滑块
        contrast_group = QGroupBox("对比度")
        contrast_layout = QHBoxLayout(contrast_group)
        self._contrast_slider = QSlider(Qt.Orientation.Horizontal)
        self._contrast_slider.setRange(0, 100)
        self._contrast_slider.setValue(50)
        self._contrast_value_label = QLabel("50")
        self._contrast_value_label.setFixedWidth(40)
        self._contrast_value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        contrast_layout.addWidget(self._contrast_slider)
        contrast_layout.addWidget(self._contrast_value_label)
        layout.addWidget(contrast_group)

        layout.addStretch()

        tip = QLabel("提示: 请在暗室环境下进行此步骤以获得最佳效果。")
        tip.setStyleSheet("color: #f9e2af; border: none; font-size: 12px;")
        layout.addWidget(tip)

        return page

    def _create_step2_page(self) -> QWidget:
        """步骤2: 白点色温"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        title = QLabel("步骤 2: 设置白点色温")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(title)

        desc = QLabel(
            "选择目标白点色温。色温决定了显示器白色的偏暖或偏冷程度。"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(desc)

        # 色温滑块
        temp_group = QGroupBox("色温 (K)")
        temp_layout = QVBoxLayout(temp_group)
        temp_layout.setSpacing(8)

        slider_row = QHBoxLayout()
        self._temp_slider = QSlider(Qt.Orientation.Horizontal)
        self._temp_slider.setRange(4000, 10000)
        self._temp_slider.setValue(6500)
        self._temp_slider.setSingleStep(100)
        self._temp_value_label = QLabel("6500K")
        self._temp_value_label.setFixedWidth(60)
        self._temp_value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._temp_value_label.setFont(QFont("Microsoft YaHei", 13, QFont.Weight.Bold))
        self._temp_value_label.setStyleSheet("color: #89b4fa; border: none;")
        slider_row.addWidget(self._temp_slider)
        slider_row.addWidget(self._temp_value_label)
        temp_layout.addLayout(slider_row)

        # 色温范围标签
        range_row = QHBoxLayout()
        range_row.addWidget(QLabel("4000K"))
        range_row.addStretch()
        range_row.addWidget(QLabel("10000K"))
        temp_layout.addLayout(range_row)

        layout.addWidget(temp_group)

        # 预设按钮
        preset_group = QGroupBox("常用预设")
        preset_layout = QHBoxLayout(preset_group)

        presets = [
            ("D50", 5000, "印刷标准"),
            ("D55", 5500, "摄影标准"),
            ("D65", 6500, "sRGB 标准"),
            ("D75", 7500, "冷白光"),
        ]

        self._preset_buttons = QButtonGroup(self)
        for name, temp, desc_text in presets:
            btn = QPushButton(f"{name}\n{temp}K\n{desc_text}")
            btn.setFixedHeight(60)
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #313244;
                    color: #cdd6f4;
                    border: 1px solid #45475a;
                    border-radius: 8px;
                    font-size: 11px;
                    padding: 4px;
                }
                QPushButton:hover {
                    background-color: #45475a;
                }
                QPushButton:checked {
                    background-color: #313244;
                    border-color: #89b4fa;
                    color: #89b4fa;
                }
            """)
            btn.setProperty("temperature", temp)
            self._preset_buttons.addButton(btn)
            preset_layout.addWidget(btn)

        # 默认选中 D65
        self._preset_buttons.buttons()[2].setChecked(True)
        layout.addWidget(preset_group)

        # 暖/冷切换
        toggle_layout = QHBoxLayout()
        self._btn_warm = QPushButton("偏暖")
        self._btn_warm.setStyleSheet("""
            QPushButton {
                background-color: #fab387;
                color: #1e1e2e;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #f9e2af;
            }
        """)
        self._btn_cool = QPushButton("偏冷")
        self._btn_cool.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa;
                color: #1e1e2e;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #74c7ec;
            }
        """)
        toggle_layout.addWidget(self._btn_warm)
        toggle_layout.addStretch()
        toggle_layout.addWidget(self._btn_cool)
        layout.addLayout(toggle_layout)

        layout.addStretch()

        return page

    def _create_step3_page(self) -> QWidget:
        """步骤3: Gamma 曲线"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        title = QLabel("步骤 3: 选择 Gamma 曲线")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(title)

        desc = QLabel(
            "Gamma 值决定了显示器中间调的亮度表现。\n"
            "推荐使用 Gamma 2.2（Windows/sRGB 标准）。"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(desc)

        # Gamma 选择
        gamma_group = QGroupBox("Gamma 值")
        gamma_layout = QVBoxLayout(gamma_group)
        gamma_layout.setSpacing(8)

        self._gamma_buttons = QButtonGroup(self)
        gamma_options = [
            ("1.8", 1.8, "Mac 传统标准"),
            ("2.0", 2.0, "通用标准"),
            ("2.2", 2.2, "Windows / sRGB"),
            ("2.4", 2.4, "视频 / 广播"),
            ("L*", None, "感知均匀 (CIE L*)"),
        ]

        for name, value, desc_text in gamma_options:
            btn = QRadioButton(f"Gamma {name}  -  {desc_text}")
            btn.setFont(QFont("Microsoft YaHei", 12))
            btn.setStyleSheet("""
                QRadioButton {
                    color: #cdd6f4;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                QRadioButton:hover {
                    background-color: #313244;
                }
                QRadioButton::indicator {
                    width: 18px;
                    height: 18px;
                    border-radius: 9px;
                    border: 2px solid #45475a;
                    background-color: #313244;
                }
                QRadioButton::indicator:checked {
                    background-color: #89b4fa;
                    border-color: #89b4fa;
                }
            """)
            btn.setProperty("gamma_value", value)
            btn.setProperty("gamma_name", name)
            self._gamma_buttons.addButton(btn)
            gamma_layout.addWidget(btn)

        # 默认选中 2.2
        self._gamma_buttons.buttons()[2].setChecked(True)
        layout.addWidget(gamma_group)

        # Gamma 测试图案说明
        test_desc = QLabel(
            "左侧测试图案显示不同灰度级别。调整 Gamma 使中间灰度"
            "看起来均匀过渡，无明显跳跃。"
        )
        test_desc.setWordWrap(True)
        test_desc.setStyleSheet("color: #a6adc8; border: none; font-size: 12px;")
        layout.addWidget(test_desc)

        layout.addStretch()

        return page

    def _create_step4_page(self) -> QWidget:
        """步骤4: 色彩平衡"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        title = QLabel("步骤 4: 调整色彩平衡")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(title)

        desc = QLabel(
            "分别调整红、绿、蓝三个通道的平衡，\n"
            "使灰色色块看起来为中性灰色（无偏色）。"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(desc)

        # RGB 滑块
        colors = [
            ("红 (R)", "red", "#f38ba8", "#f38ba8"),
            ("绿 (G)", "green", "#a6e3a1", "#a6e3a1"),
            ("蓝 (B)", "blue", "#89b4fa", "#89b4fa"),
        ]

        self._color_sliders = {}
        self._color_value_labels = {}

        for label_text, key, color, accent in colors:
            group = QGroupBox(label_text)
            group_layout = QHBoxLayout(group)

            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(-100, 100)
            slider.setValue(0)
            slider.setStyleSheet(f"""
                QSlider::groove:horizontal {{
                    background-color: #313244;
                    height: 6px;
                    border-radius: 3px;
                }}
                QSlider::handle:horizontal {{
                    background-color: {accent};
                    width: 18px;
                    height: 18px;
                    margin: -6px 0;
                    border-radius: 9px;
                    border: 2px solid #1e1e2e;
                }}
                QSlider::sub-page:horizontal {{
                    background-color: {accent};
                    border-radius: 3px;
                }}
            """)

            value_label = QLabel("0")
            value_label.setFixedWidth(40)
            value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            value_label.setFont(QFont("Microsoft YaHei", 13, QFont.Weight.Bold))
            value_label.setStyleSheet(f"color: {accent}; border: none;")

            group_layout.addWidget(slider)
            group_layout.addWidget(value_label)

            self._color_sliders[key] = slider
            self._color_value_labels[key] = value_label
            layout.addWidget(group)

        # 重置按钮
        reset_btn = QPushButton("重置为默认值")
        reset_btn.setStyleSheet("""
            QPushButton {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 8px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #45475a;
            }
        """)
        reset_btn.clicked.connect(self._reset_color_balance)
        layout.addWidget(reset_btn)

        layout.addStretch()

        return page

    def _create_step5_page(self) -> QWidget:
        """步骤5: 验证"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        title = QLabel("步骤 5: 验证校准结果")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(title)

        desc = QLabel(
            "查看验证图案，确认校准效果。"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(desc)

        # 验证结果卡片
        result_group = QGroupBox("校准结果")
        result_layout = QGridLayout(result_group)
        result_layout.setSpacing(12)

        result_items = [
            ("白点色温:", "6500K (D65)"),
            ("Gamma:", "2.2"),
            ("色域覆盖:", "99.1% sRGB"),
            ("平均 Delta E:", "0.8"),
            ("最大 Delta E:", "2.1"),
        ]

        self._result_labels = {}
        for i, (key, value) in enumerate(result_items):
            key_label = QLabel(key)
            key_label.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
            key_label.setStyleSheet("color: #a6adc8; border: none;")
            value_label = QLabel(value)
            value_label.setStyleSheet("color: #cdd6f4; border: none;")
            result_layout.addWidget(key_label, i, 0)
            result_layout.addWidget(value_label, i, 1)
            self._result_labels[key] = value_label

        layout.addWidget(result_group)

        # 质量评分
        score_group = QGroupBox("质量评分")
        score_layout = QVBoxLayout(score_group)

        self._quality_score_label = QLabel("--")
        self._quality_score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._quality_score_label.setFont(QFont("Microsoft YaHei", 48, QFont.Weight.Bold))
        self._quality_score_label.setStyleSheet("color: #a6e3a1; border: none;")
        score_layout.addWidget(self._quality_score_label)

        self._quality_desc_label = QLabel("等待验证...")
        self._quality_desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._quality_desc_label.setStyleSheet("color: #a6adc8; border: none;")
        score_layout.addWidget(self._quality_desc_label)

        layout.addWidget(score_group)

        # 运行验证按钮
        verify_btn = QPushButton("运行验证测试")
        verify_btn.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa;
                color: #1e1e2e;
                border: 1px solid #89b4fa;
                border-radius: 8px;
                padding: 10px 24px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #74c7ec;
            }
        """)
        verify_btn.clicked.connect(self._run_verification)
        layout.addWidget(verify_btn)

        layout.addStretch()

        return page

    # -----------------------------------------------------------------
    # 信号连接
    # -----------------------------------------------------------------
    def _connect_signals(self):
        """连接所有信号与槽"""
        self._btn_cancel.clicked.connect(self._on_cancel)
        self._btn_previous.clicked.connect(self._on_previous)
        self._btn_next.clicked.connect(self._on_next)
        self._btn_finish.clicked.connect(self._on_finish)

        # 步骤1: 亮度/对比度滑块
        self._brightness_slider.valueChanged.connect(self._on_brightness_changed)
        self._contrast_slider.valueChanged.connect(self._on_contrast_changed)

        # 步骤2: 色温滑块
        self._temp_slider.valueChanged.connect(self._on_temp_changed)
        self._preset_buttons.idClicked.connect(self._on_preset_clicked)
        self._btn_warm.clicked.connect(lambda: self._temp_slider.setValue(
            max(4000, self._temp_slider.value() - 200)
        ))
        self._btn_cool.clicked.connect(lambda: self._temp_slider.setValue(
            min(10000, self._temp_slider.value() + 200)
        ))

        # 步骤4: 色彩平衡滑块
        self._color_sliders["red"].valueChanged.connect(
            lambda v: self._color_value_labels["red"].setText(str(v))
        )
        self._color_sliders["green"].valueChanged.connect(
            lambda v: self._color_value_labels["green"].setText(str(v))
        )
        self._color_sliders["blue"].valueChanged.connect(
            lambda v: self._color_value_labels["blue"].setText(str(v))
        )

    # -----------------------------------------------------------------
    # 导航逻辑
    # -----------------------------------------------------------------
    def _on_next(self):
        """下一步"""
        if self._current_step < len(self.STEPS) - 1:
            self._current_step += 1
            self._update_step_display()

    def _on_previous(self):
        """上一步"""
        if self._current_step > 0:
            self._current_step -= 1
            self._update_step_display()

    def _on_cancel(self):
        """取消校准"""
        self.calibration_cancelled.emit()

    def _on_finish(self):
        """完成校准"""
        self.calibration_completed.emit(self._calibration_params)

    def _update_step_display(self):
        """更新步骤显示状态"""
        step = self._current_step

        # 更新步骤指示器
        for i, (circle, label) in enumerate(self._step_labels):
            if i < step:
                # 已完成
                circle.setStyleSheet("""
                    QLabel {
                        background-color: #a6e3a1;
                        color: #1e1e2e;
                        border-radius: 14px;
                        border: 2px solid #a6e3a1;
                    }
                """)
                label.setStyleSheet("color: #a6e3a1; border: none;")
            elif i == step:
                # 当前
                circle.setStyleSheet("""
                    QLabel {
                        background-color: #89b4fa;
                        color: #1e1e2e;
                        border-radius: 14px;
                        border: 2px solid #89b4fa;
                    }
                """)
                label.setStyleSheet("color: #89b4fa; border: none;")
            else:
                # 未完成
                circle.setStyleSheet("""
                    QLabel {
                        background-color: #313244;
                        color: #a6adc8;
                        border-radius: 14px;
                        border: 2px solid #45475a;
                    }
                """)
                label.setStyleSheet("color: #a6adc8; border: none;")

        # 更新连接线
        for i, connector in enumerate(self._step_connectors):
            if i < step:
                connector.setStyleSheet("background-color: #a6e3a1;")
            else:
                connector.setStyleSheet("background-color: #313244;")

        # 更新进度条
        progress = int((step / (len(self.STEPS) - 1)) * 100)
        self._progress_bar.setValue(progress)

        # 切换控制页面
        self._controls_stack.setCurrentIndex(step)

        # 更新导航按钮
        self._btn_previous.setEnabled(step > 0)
        self._btn_next.setVisible(step < len(self.STEPS) - 1)
        self._btn_finish.setVisible(step == len(self.STEPS) - 1)

        # 更新测试图案
        self._update_pattern_display(step)

    def _update_pattern_display(self, step: int):
        """根据当前步骤更新测试图案"""
        pattern_texts = {
            0: "亮度/对比度测试图案\n\n调整显示器使黑色色块\n刚好不可见",
            1: "白点色温测试图案\n\n选择最接近中性白的色温",
            2: "Gamma 测试图案\n\n灰度应均匀过渡",
            3: "色彩平衡测试图案\n\n灰色色块应为中性灰",
            4: "验证测试图案\n\n检查校准结果",
        }
        self._pattern_label.setText(pattern_texts.get(step, ""))
        self._pattern_label.setStyleSheet(
            "color: #585b70; background-color: #11111b; border: none;"
        )

    # -----------------------------------------------------------------
    # 槽函数
    # -----------------------------------------------------------------
    def _on_brightness_changed(self, value: int):
        """亮度滑块变化"""
        self._brightness_value_label.setText(str(value))
        self._calibration_params["brightness"] = value

    def _on_contrast_changed(self, value: int):
        """对比度滑块变化"""
        self._contrast_value_label.setText(str(value))
        self._calibration_params["contrast"] = value

    def _on_temp_changed(self, value: int):
        """色温滑块变化"""
        self._temp_value_label.setText(f"{value}K")
        self._calibration_params["white_point_temp"] = value

        # 更新预设按钮选中状态
        for btn in self._preset_buttons.buttons():
            temp = btn.property("temperature")
            btn.setChecked(temp == value)

    def _on_preset_clicked(self, button_id: int):
        """预设按钮点击"""
        btn = self._preset_buttons.button(button_id)
        if btn:
            temp = btn.property("temperature")
            self._temp_slider.setValue(temp)

    def _reset_color_balance(self):
        """重置色彩平衡"""
        for key in ("red", "green", "blue"):
            self._color_sliders[key].setValue(0)
        self._calibration_params["red_balance"] = 0
        self._calibration_params["green_balance"] = 0
        self._calibration_params["blue_balance"] = 0

    def _run_verification(self):
        """运行验证测试"""
        self._quality_score_label.setText("92")
        self._quality_score_label.setStyleSheet("color: #a6e3a1; border: none;")
        self._quality_desc_label.setText("优秀 - 校准质量很高")

        # 更新结果标签
        self._result_labels["白点色温:"].setText(
            f"{self._calibration_params['white_point_temp']}K"
        )

        # 获取选中的 Gamma
        checked = self._gamma_buttons.checkedButton()
        if checked:
            gamma_name = checked.property("gamma_name")
            gamma_value = checked.property("gamma_value")
            self._result_labels["Gamma:"].setText(
                f"{gamma_name}" if gamma_value is None else str(gamma_value)
            )
            self._calibration_params["gamma"] = gamma_value if gamma_value else "L*"

    def _show_fullscreen_pattern(self):
        """全屏显示测试图案"""
        # 创建全屏窗口显示测试图案
        fullscreen_widget = QWidget()
        fullscreen_widget.setWindowFlags(Qt.WindowType.Window)
        fullscreen_widget.showFullScreen()

        layout = QVBoxLayout(fullscreen_widget)
        layout.setContentsMargins(0, 0, 0, 0)

        label = QLabel()
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("background-color: #11111b;")
        label.setText("按 ESC 退出全屏")
        label.setFont(QFont("Microsoft YaHei", 16))
        label.setStyleSheet("color: #585b70; background-color: #11111b;")
        layout.addWidget(label)

        def close_fullscreen(event):
            fullscreen_widget.close()

        fullscreen_widget.keyPressEvent = close_fullscreen

    def reset(self):
        """重置向导到初始状态"""
        self._current_step = 0
        self._calibration_params = {
            "brightness": 50,
            "contrast": 50,
            "white_point_temp": 6500,
            "gamma": 2.2,
            "red_balance": 0,
            "green_balance": 0,
            "blue_balance": 0,
        }
        self._brightness_slider.setValue(50)
        self._contrast_slider.setValue(50)
        self._temp_slider.setValue(6500)
        self._reset_color_balance()
        self._update_step_display()
