"""
CalibDisplay 测试图案页面模块

提供各种专业测试图案的浏览、预览和全屏显示功能。
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QComboBox, QDoubleSpinBox, QGroupBox, QFrame,
    QScrollArea, QFileDialog, QSizePolicy, QTabWidget
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QPixmap, QPainter, QColor


class TestPatternPage(QWidget):
    """测试图案页面

    提供以下测试图案类别：
    - 灰阶测试: 灰阶条、灰阶渐变、黑位/白位检测
    - 色温测试: 色温渐变、白平衡测试
    - Gamma 测试: Gamma 棋盘、Gamma 渐变
    - 色彩测试: 色彩条、色域测试、肤色参考
    - 几何测试: 网格线、圆形、对焦测试
    """

    # 信号
    fullscreen_requested = pyqtSignal(str)  # pattern_id
    pattern_saved = pyqtSignal(str)         # file_path

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        """构建测试图案页面 UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # ---- 页面标题 ----
        title_label = QLabel("测试图案")
        title_label.setFont(QFont("Microsoft YaHei", 20, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #cdd6f4;")
        main_layout.addWidget(title_label)

        # ---- 自定义参数区域 ----
        params_frame = self._create_custom_params()
        main_layout.addWidget(params_frame)

        # ---- 图案分类选项卡 ----
        self._tab_widget = QTabWidget()
        self._tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #313244;
                border-radius: 12px;
                background-color: #1e1e2e;
                padding: 8px;
            }
            QTabBar::tab {
                background-color: #181825;
                color: #a6adc8;
                border: 1px solid #313244;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 10px 20px;
                margin-right: 2px;
                font-size: 13px;
            }
            QTabBar::tab:selected {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border-bottom: 2px solid #89b4fa;
            }
            QTabBar::tab:hover:!selected {
                background-color: #313244;
            }
        """)
        main_layout.addWidget(self._tab_widget, 1)

        # ---- 初始化各分类选项卡 ----
        self._init_grayscale_tab()
        self._init_colortemp_tab()
        self._init_gamma_tab()
        self._init_color_tab()
        self._init_geometry_tab()

    def _create_custom_params(self) -> QFrame:
        """创建自定义参数区域"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 12px;
            }
        """)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(16)

        params_label = QLabel("自定义参数:")
        params_label.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        params_label.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(params_label)

        # Gamma 值
        gamma_label = QLabel("Gamma:")
        gamma_label.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(gamma_label)

        self._gamma_spin = QDoubleSpinBox()
        self._gamma_spin.setRange(1.0, 3.0)
        self._gamma_spin.setValue(2.2)
        self._gamma_spin.setSingleStep(0.1)
        self._gamma_spin.setDecimals(1)
        self._gamma_spin.setFixedWidth(80)
        self._gamma_spin.setStyleSheet("""
            QDoubleSpinBox {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                padding: 4px 8px;
            }
            QDoubleSpinBox:focus {
                border-color: #89b4fa;
            }
        """)
        layout.addWidget(self._gamma_spin)

        # 色温
        temp_label = QLabel("色温(K):")
        temp_label.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(temp_label)

        self._temp_spin = QDoubleSpinBox()
        self._temp_spin.setRange(4000, 10000)
        self._temp_spin.setValue(6500)
        self._temp_spin.setSingleStep(100)
        self._temp_spin.setDecimals(0)
        self._temp_spin.setFixedWidth(100)
        self._temp_spin.setStyleSheet("""
            QDoubleSpinBox {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                padding: 4px 8px;
            }
            QDoubleSpinBox:focus {
                border-color: #89b4fa;
            }
        """)
        layout.addWidget(self._temp_spin)

        layout.addStretch()

        # 保存按钮
        save_btn = QPushButton("保存为 PNG")
        save_btn.setFixedHeight(34)
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                padding: 6px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #45475a;
                border-color: #89b4fa;
            }
        """)
        save_btn.clicked.connect(self._on_save_pattern)
        layout.addWidget(save_btn)

        return frame

    # -----------------------------------------------------------------
    # 图案分类选项卡
    # -----------------------------------------------------------------
    def _create_pattern_grid(self, patterns: list) -> QScrollArea:
        """创建图案网格布局

        Args:
            patterns: 图案列表，每项为 (name, description, pattern_id) 元组
        """
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea {
                background-color: #1e1e2e;
                border: none;
            }
        """)

        container = QWidget()
        container.setStyleSheet("background-color: #1e1e2e;")
        layout = QGridLayout(container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        for i, (name, description, pattern_id) in enumerate(patterns):
            card = self._create_pattern_card(name, description, pattern_id)
            layout.addWidget(card, i // 3, i % 3)

        scroll.setWidget(container)
        return scroll

    def _create_pattern_card(self, name: str, description: str,
                              pattern_id: str) -> QFrame:
        """创建单个图案卡片

        Args:
            name: 图案名称
            description: 图案描述
            pattern_id: 图案唯一标识
        """
        card = QFrame()
        card.setFixedSize(220, 200)
        card.setStyleSheet("""
            QFrame {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 12px;
            }
            QFrame:hover {
                border-color: #89b4fa;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12, 12, 12, 12)
        card_layout.setSpacing(8)

        # 预览缩略图
        preview = QLabel()
        preview.setFixedSize(196, 100)
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview.setStyleSheet("""
            QLabel {
                background-color: #11111b;
                border: 1px solid #313244;
                border-radius: 8px;
                color: #585b70;
                font-size: 11px;
            }
        """)
        preview.setText(f"{name}\n预览")
        card_layout.addWidget(preview)

        # 图案名称
        name_label = QLabel(name)
        name_label.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        name_label.setStyleSheet("color: #cdd6f4; border: none;")
        card_layout.addWidget(name_label)

        # 描述
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #a6adc8; border: none; font-size: 11px;")
        card_layout.addWidget(desc_label)

        # 全屏按钮
        fullscreen_btn = QPushButton("全屏显示")
        fullscreen_btn.setFixedHeight(28)
        fullscreen_btn.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa;
                color: #1e1e2e;
                border: none;
                border-radius: 6px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #74c7ec;
            }
        """)
        fullscreen_btn.clicked.connect(
            lambda checked, pid=pattern_id: self._on_fullscreen(pid)
        )
        card_layout.addWidget(fullscreen_btn)

        return card

    def _init_grayscale_tab(self):
        """初始化灰阶测试选项卡"""
        patterns = [
            ("灰阶条", "16 级灰阶色块，检测灰阶显示能力", "grayscale_bars"),
            ("灰阶渐变", "连续灰阶渐变，检测色带和断层", "grayscale_gradient"),
            ("黑位检测", "检测显示器暗部细节还原能力", "black_level"),
            ("白位检测", "检测显示器高光溢出情况", "white_level"),
            ("灰阶棋盘", "棋盘格灰阶测试，检测 Gamma 准确性", "grayscale_checker"),
            ("灰阶阶梯", "精确灰阶阶梯，用于 Gamma 验证", "grayscale_steps"),
        ]
        tab = self._create_pattern_grid(patterns)
        self._tab_widget.addTab(tab, "灰阶测试")

    def _init_colortemp_tab(self):
        """初始化色温测试选项卡"""
        patterns = [
            ("色温渐变", "从暖色到冷色的连续渐变", "colortemp_gradient"),
            ("白平衡测试", "多个白色色块，检测白平衡准确性", "white_balance"),
            ("色温阶梯", "离散色温级别对比", "colortemp_steps"),
            ("D 系列光源", "D50/D55/D65/D75 光源对比", "d_illuminants"),
            ("灰卡参考", "标准灰卡色块参考", "gray_card"),
        ]
        tab = self._create_pattern_grid(patterns)
        self._tab_widget.addTab(tab, "色温测试")

    def _init_gamma_tab(self):
        """初始化 Gamma 测试选项卡"""
        patterns = [
            ("Gamma 棋盘", "棋盘格 Gamma 测试", "gamma_checker"),
            ("Gamma 渐变", "不同 Gamma 值的灰度渐变", "gamma_gradient"),
            ("Gamma 对比", "多个 Gamma 值并列对比", "gamma_comparison"),
            ("Gamma 阶梯", "精确 Gamma 阶梯测试", "gamma_steps"),
        ]
        tab = self._create_pattern_grid(patterns)
        self._tab_widget.addTab(tab, "Gamma 测试")

    def _init_color_tab(self):
        """初始化色彩测试选项卡"""
        patterns = [
            ("色彩条", "标准 RGB/CMYK 色彩条", "color_bars"),
            ("色域测试", "sRGB/AdobeRGB/P3 色域色块", "gamut_test"),
            ("肤色参考", "标准肤色色块参考", "skin_tones"),
            ("色彩渐变", "RGB 通道渐变测试", "color_gradient"),
            ("原色测试", "纯红/绿/蓝原色测试", "primary_colors"),
            ("补色测试", "青/品红/黄补色测试", "secondary_colors"),
        ]
        tab = self._create_pattern_grid(patterns)
        self._tab_widget.addTab(tab, "色彩测试")

    def _init_geometry_tab(self):
        """初始化几何测试选项卡"""
        patterns = [
            ("网格线", "精确网格线，检测几何失真", "grid_lines"),
            ("同心圆", "同心圆测试，检测线性失真", "concentric_circles"),
            ("对焦测试", "对焦精度测试图案", "focus_test"),
            ("分辨率测试", "线条对测试，检测分辨率极限", "resolution_test"),
            ("色差测试", "色差检测图案", "chromatic_aberration"),
        ]
        tab = self._create_pattern_grid(patterns)
        self._tab_widget.addTab(tab, "几何测试")

    # -----------------------------------------------------------------
    # 信号连接
    # -----------------------------------------------------------------
    def _connect_signals(self):
        """连接信号与槽"""
        pass  # 按钮信号在创建时已连接

    # -----------------------------------------------------------------
    # 槽函数
    # -----------------------------------------------------------------
    def _on_fullscreen(self, pattern_id: str):
        """全屏显示测试图案"""
        self.fullscreen_requested.emit(pattern_id)

        # 创建全屏窗口
        fullscreen_widget = QWidget()
        fullscreen_widget.setWindowFlags(Qt.WindowType.Window)
        fullscreen_widget.showFullScreen()

        layout = QVBoxLayout(fullscreen_widget)
        layout.setContentsMargins(0, 0, 0, 0)

        label = QLabel()
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("background-color: #11111b;")
        label.setText(f"测试图案: {pattern_id}\n\n按 ESC 退出全屏")
        label.setFont(QFont("Microsoft YaHei", 16))
        label.setStyleSheet("color: #585b70; background-color: #11111b;")
        layout.addWidget(label)

        def close_fullscreen(event):
            fullscreen_widget.close()

        fullscreen_widget.keyPressEvent = close_fullscreen

    def _on_save_pattern(self):
        """保存当前图案为 PNG"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存测试图案", "test_pattern.png",
            "PNG 图片 (*.png);;所有文件 (*)"
        )
        if file_path:
            # 生成简单的测试图案
            pixmap = QPixmap(1920, 1080)
            pixmap.fill(QColor(128, 128, 128))
            painter = QPainter(pixmap)
            painter.setFont(QFont("Microsoft YaHei", 24))
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter,
                             "CalibDisplay 测试图案")
            painter.end()

            pixmap.save(file_path, "PNG")
            self.pattern_saved.emit(file_path)

    def generate_pattern(self, pattern_id: str, width: int = 1920,
                          height: int = 1080) -> QPixmap:
        """生成指定测试图案

        Args:
            pattern_id: 图案标识符
            width: 图案宽度
            height: 图案高度

        Returns:
            生成的 QPixmap 图案
        """
        pixmap = QPixmap(width, height)
        pixmap.fill(QColor(128, 128, 128))

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 根据 pattern_id 生成不同图案
        if pattern_id == "grayscale_bars":
            self._draw_grayscale_bars(painter, width, height)
        elif pattern_id == "color_bars":
            self._draw_color_bars(painter, width, height)
        elif pattern_id == "grid_lines":
            self._draw_grid_lines(painter, width, height)
        else:
            # 默认: 显示图案名称
            painter.setFont(QFont("Microsoft YaHei", 24))
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(
                pixmap.rect(), Qt.AlignmentFlag.AlignCenter,
                f"测试图案: {pattern_id}"
            )

        painter.end()
        return pixmap

    def _draw_grayscale_bars(self, painter: QPainter, width: int, height: int):
        """绘制灰阶条图案"""
        num_bars = 16
        bar_width = width / num_bars

        for i in range(num_bars):
            gray = int((i / (num_bars - 1)) * 255)
            painter.fillRect(
                int(i * bar_width), 0, int(bar_width) + 1, height,
                QColor(gray, gray, gray)
            )

    def _draw_color_bars(self, painter: QPainter, width: int, height: int):
        """绘制色彩条图案"""
        colors = [
            (255, 255, 255), (255, 255, 0), (0, 255, 255), (0, 255, 0),
            (255, 0, 255), (255, 0, 0), (0, 0, 255), (0, 0, 0),
        ]
        bar_width = width / len(colors)

        for i, (r, g, b) in enumerate(colors):
            painter.fillRect(
                int(i * bar_width), 0, int(bar_width) + 1, height,
                QColor(r, g, b)
            )

    def _draw_grid_lines(self, painter: QPainter, width: int, height: int):
        """绘制网格线图案"""
        painter.fillRect(0, 0, width, height, QColor(0, 0, 0))
        painter.setPen(QColor(128, 128, 128))

        # 垂直线
        spacing = 50
        for x in range(0, width, spacing):
            painter.drawLine(x, 0, x, height)

        # 水平线
        for y in range(0, height, spacing):
            painter.drawLine(0, y, width, y)

        # 中心十字线
        painter.setPen(QColor(255, 0, 0))
        painter.drawLine(width // 2, 0, width // 2, height)
        painter.drawLine(0, height // 2, width, height // 2)
