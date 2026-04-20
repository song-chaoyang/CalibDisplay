"""
CalibDisplay 主窗口模块

提供应用程序的主窗口框架，包含菜单栏、工具栏、侧边栏导航、
状态栏以及中央堆叠页面布局。内嵌专业暗色主题样式表。
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QListWidget, QListWidgetItem, QToolBar, QStatusBar, QLabel,
    QSizePolicy, QMenu, QMessageBox, QSplitter, QFrame
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QFont, QColor, QPalette


# =============================================================================
# 专业暗色主题样式表
# =============================================================================
DARK_STYLESHEET = """
/* ==================== 全局基础样式 ==================== */
QMainWindow {
    background-color: #1e1e2e;
}

QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: "Microsoft YaHei", "Segoe UI", "Noto Sans SC", sans-serif;
    font-size: 13px;
}

/* ==================== 菜单栏 ==================== */
QMenuBar {
    background-color: #181825;
    color: #cdd6f4;
    border-bottom: 1px solid #313244;
    padding: 2px;
    font-size: 13px;
}

QMenuBar::item {
    background-color: transparent;
    padding: 6px 14px;
    border-radius: 4px;
    margin: 2px 1px;
}

QMenuBar::item:selected {
    background-color: #313244;
}

QMenuBar::item:pressed {
    background-color: #45475a;
}

/* ==================== 菜单 ==================== */
QMenu {
    background-color: #1e1e2e;
    border: 1px solid #313244;
    border-radius: 8px;
    padding: 6px;
}

QMenu::item {
    padding: 7px 36px 7px 14px;
    border-radius: 4px;
    margin: 2px 0px;
}

QMenu::item:selected {
    background-color: #313244;
}

QMenu::item:disabled {
    color: #585b70;
}

QMenu::separator {
    height: 1px;
    background-color: #313244;
    margin: 4px 10px;
}

/* ==================== 工具栏 ==================== */
QToolBar {
    background-color: #181825;
    border-bottom: 1px solid #313244;
    padding: 4px;
    spacing: 4px;
    icon-size: 20px;
}

QToolBar::separator {
    width: 1px;
    background-color: #313244;
    margin: 4px 6px;
}

QToolButton {
    background-color: transparent;
    color: #cdd6f4;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}

QToolButton:hover {
    background-color: #313244;
    border-color: #45475a;
}

QToolButton:pressed {
    background-color: #45475a;
}

/* ==================== 状态栏 ==================== */
QStatusBar {
    background-color: #181825;
    color: #a6adc8;
    border-top: 1px solid #313244;
    padding: 2px 8px;
    font-size: 12px;
}

QStatusBar::item {
    border: none;
}

QStatusBar QLabel {
    color: #a6adc8;
    padding: 0px 8px;
}

/* ==================== 侧边栏 ==================== */
QListWidget {
    background-color: #181825;
    border: none;
    border-right: 1px solid #313244;
    outline: none;
    padding: 8px 4px;
}

QListWidget::item {
    padding: 10px 14px;
    border-radius: 8px;
    margin: 2px 4px;
    color: #a6adc8;
    font-size: 13px;
}

QListWidget::item:selected {
    background-color: #313244;
    color: #cdd6f4;
}

QListWidget::item:hover:!selected {
    background-color: #1e1e2e;
}

/* ==================== 堆叠页面 ==================== */
QStackedWidget {
    background-color: #1e1e2e;
}

/* ==================== 按钮样式 ==================== */
QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 8px;
    padding: 8px 20px;
    font-size: 13px;
    min-height: 20px;
}

QPushButton:hover {
    background-color: #45475a;
    border-color: #585b70;
}

QPushButton:pressed {
    background-color: #585b70;
}

QPushButton:disabled {
    background-color: #1e1e2e;
    color: #585b70;
    border-color: #313244;
}

/* 主要操作按钮 */
QPushButton[class="primary"] {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: 1px solid #89b4fa;
    font-weight: bold;
}

QPushButton[class="primary"]:hover {
    background-color: #74c7ec;
    border-color: #74c7ec;
}

QPushButton[class="primary"]:pressed {
    background-color: #89dceb;
}

/* 危险操作按钮 */
QPushButton[class="danger"] {
    background-color: #f38ba8;
    color: #1e1e2e;
    border: 1px solid #f38ba8;
    font-weight: bold;
}

QPushButton[class="danger"]:hover {
    background-color: #eba0ac;
    border-color: #eba0ac;
}

/* ==================== 输入控件 ==================== */
QLineEdit, QSpinBox, QDoubleSpinBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 10px;
    selection-background-color: #45475a;
    selection-color: #cdd6f4;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #89b4fa;
}

QComboBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 10px;
    min-width: 100px;
}

QComboBox:hover {
    border-color: #585b70;
}

QComboBox:focus {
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
    outline: none;
}

/* ==================== 滑块 ==================== */
QSlider::groove:horizontal {
    height: 6px;
    background-color: #313244;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background-color: #89b4fa;
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
    border: 2px solid #1e1e2e;
}

QSlider::handle:horizontal:hover {
    background-color: #74c7ec;
}

QSlider::sub-page:horizontal {
    background-color: #89b4fa;
    border-radius: 3px;
}

QSlider::groove:vertical {
    width: 6px;
    background-color: #313244;
    border-radius: 3px;
}

QSlider::handle:vertical {
    background-color: #89b4fa;
    width: 18px;
    height: 18px;
    margin: 0 -6px;
    border-radius: 9px;
    border: 2px solid #1e1e2e;
}

QSlider::sub-page:vertical {
    background-color: #89b4fa;
    border-radius: 3px;
}

/* ==================== 滚动条 ==================== */
QScrollBar:vertical {
    background-color: #181825;
    width: 10px;
    border: none;
    margin: 0;
}

QScrollBar::handle:vertical {
    background-color: #45475a;
    min-height: 30px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:vertical:hover {
    background-color: #585b70;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
}

QScrollBar:horizontal {
    background-color: #181825;
    height: 10px;
    border: none;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background-color: #45475a;
    min-width: 30px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #585b70;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
}

/* ==================== 进度条 ==================== */
QProgressBar {
    background-color: #313244;
    border: none;
    border-radius: 4px;
    text-align: center;
    color: #cdd6f4;
    font-size: 12px;
    min-height: 20px;
}

QProgressBar::chunk {
    background-color: #89b4fa;
    border-radius: 4px;
}

/* ==================== 分组框 ==================== */
QGroupBox {
    background-color: #1e1e2e;
    border: 1px solid #313244;
    border-radius: 8px;
    margin-top: 12px;
    padding: 16px 12px 12px 12px;
    font-weight: bold;
    color: #cdd6f4;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 4px 12px;
    color: #89b4fa;
    font-size: 13px;
}

/* ==================== 选项卡 ==================== */
QTabWidget::pane {
    border: 1px solid #313244;
    border-radius: 8px;
    background-color: #1e1e2e;
    padding: 4px;
}

QTabBar::tab {
    background-color: #181825;
    color: #a6adc8;
    border: 1px solid #313244;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 8px 16px;
    margin-right: 2px;
}

QTabBar::tab:selected {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border-bottom: 2px solid #89b4fa;
}

QTabBar::tab:hover:!selected {
    background-color: #313244;
}

/* ==================== 表格 ==================== */
QTableWidget, QTableView {
    background-color: #1e1e2e;
    alternate-background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 8px;
    gridline-color: #313244;
    selection-background-color: #313244;
    selection-color: #cdd6f4;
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

QTableWidget::item, QTableView::item {
    padding: 6px 8px;
}

/* ==================== 树形控件 ==================== */
QTreeWidget, QTreeView {
    background-color: #1e1e2e;
    alternate-background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 8px;
    outline: none;
}

QTreeWidget::item, QTreeView::item {
    padding: 6px 4px;
    border-radius: 4px;
    margin: 1px 0;
}

QTreeWidget::item:selected, QTreeView::item:selected {
    background-color: #313244;
    color: #cdd6f4;
}

QTreeWidget::item:hover:!selected, QTreeView::item:hover:!selected {
    background-color: #1e1e2e;
}

/* ==================== 文本编辑 ==================== */
QTextEdit, QPlainTextEdit {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 8px;
    padding: 8px;
    selection-background-color: #45475a;
}

/* ==================== 标签 ==================== */
QLabel {
    background-color: transparent;
    color: #cdd6f4;
}

QLabel[class="title"] {
    font-size: 22px;
    font-weight: bold;
    color: #cdd6f4;
}

QLabel[class="subtitle"] {
    font-size: 14px;
    color: #a6adc8;
}

QLabel[class="accent"] {
    color: #89b4fa;
    font-weight: bold;
}

QLabel[class="success"] {
    color: #a6e3a1;
}

QLabel[class="warning"] {
    color: #f9e2af;
}

QLabel[class="error"] {
    color: #f38ba8;
}

/* ==================== 分割器 ==================== */
QSplitter::handle {
    background-color: #313244;
}

QSplitter::handle:horizontal {
    width: 2px;
}

QSplitter::handle:vertical {
    height: 2px;
}

/* ==================== 工具提示 ==================== */
QToolTip {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}

/* ==================== 消息框 ==================== */
QMessageBox {
    background-color: #1e1e2e;
}

QMessageBox QLabel {
    color: #cdd6f4;
    font-size: 13px;
}

/* ==================== 复选框 ==================== */
QCheckBox {
    color: #cdd6f4;
    spacing: 8px;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid #45475a;
    background-color: #313244;
}

QCheckBox::indicator:checked {
    background-color: #89b4fa;
    border-color: #89b4fa;
}

QCheckBox::indicator:hover {
    border-color: #89b4fa;
}

/* ==================== 单选按钮 ==================== */
QRadioButton {
    color: #cdd6f4;
    spacing: 8px;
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

QRadioButton::indicator:hover {
    border-color: #89b4fa;
}

/* ==================== 滚动区域 ==================== */
QScrollArea {
    background-color: #1e1e2e;
    border: none;
}

QScrollArea > QWidget > QWidget {
    background-color: #1e1e2e;
}

/* ==================== 对话框 ==================== */
QDialog {
    background-color: #1e1e2e;
    color: #cdd6f4;
}
"""


class MainWindow(QMainWindow):
    """CalibDisplay 主窗口

    提供应用程序的完整框架，包括菜单栏、工具栏、侧边栏导航、
    状态栏以及中央堆叠页面布局。采用专业暗色主题设计，
    适合色彩关键工作环境。
    """

    # 页面切换信号
    page_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("CalibDisplay - 显示器校准工具")
        self.setMinimumSize(1200, 750)
        self.resize(1400, 850)

        # 初始化页面引用
        self._pages = {}
        self._current_page = "welcome"

        # 设置 UI
        self._setup_ui()
        self._setup_menu_bar()
        self._setup_toolbar()
        self._setup_sidebar()
        self._setup_central_widget()
        self._setup_status_bar()
        self._connect_signals()

        # 加载默认页面
        self.switch_page("welcome")

    # -----------------------------------------------------------------
    # UI 构建
    # -----------------------------------------------------------------
    def _setup_ui(self):
        """设置主窗口基本 UI 属性"""
        self.setStyleSheet(DARK_STYLESHEET)

    def _setup_menu_bar(self):
        """创建菜单栏"""
        menu_bar = self.menuBar()

        # ---- 文件菜单 ----
        file_menu = menu_bar.addMenu("文件(&F)")

        self._action_new_calibration = QAction("新建校准(&N)", self)
        self._action_new_calibration.setShortcut("Ctrl+N")
        self._action_new_calibration.setStatusTip("开始新的显示器校准")
        file_menu.addAction(self._action_new_calibration)

        self._action_open_profile = QAction("打开配置(&O)", self)
        self._action_open_profile.setShortcut("Ctrl+O")
        self._action_open_profile.setStatusTip("打开已保存的校准配置文件")
        file_menu.addAction(self._action_open_profile)

        self._action_save_profile = QAction("保存配置(&S)", self)
        self._action_save_profile.setShortcut("Ctrl+S")
        self._action_save_profile.setStatusTip("保存当前校准配置")
        file_menu.addAction(self._action_save_profile)

        file_menu.addSeparator()

        self._action_exit = QAction("退出(&Q)", self)
        self._action_exit.setShortcut("Ctrl+Q")
        self._action_exit.setStatusTip("退出应用程序")
        file_menu.addAction(self._action_exit)

        # ---- 工具菜单 ----
        tools_menu = menu_bar.addMenu("工具(&T)")

        self._action_icc_manager = QAction("ICC 配置管理(&I)", self)
        self._action_icc_manager.setShortcut("Ctrl+I")
        self._action_icc_manager.setStatusTip("管理显示器 ICC 配置文件")
        tools_menu.addAction(self._action_icc_manager)

        self._action_multi_display = QAction("多显示器矫正(&M)", self)
        self._action_multi_display.setShortcut("Ctrl+M")
        self._action_multi_display.setStatusTip("多显示器匹配与矫正")
        tools_menu.addAction(self._action_multi_display)

        self._action_test_patterns = QAction("测试图案(&P)", self)
        self._action_test_patterns.setShortcut("Ctrl+P")
        self._action_test_patterns.setStatusTip("显示各种测试图案")
        tools_menu.addAction(self._action_test_patterns)

        tools_menu.addSeparator()

        self._action_preferences = QAction("首选项(&R)", self)
        self._action_preferences.setStatusTip("应用程序设置")
        tools_menu.addAction(self._action_preferences)

        # ---- 帮助菜单 ----
        help_menu = menu_bar.addMenu("帮助(&H)")

        self._action_documentation = QAction("文档(&D)", self)
        self._action_documentation.setShortcut("F1")
        self._action_documentation.setStatusTip("查看帮助文档")
        help_menu.addAction(self._action_documentation)

        self._action_about = QAction("关于(&A)", self)
        self._action_about.setStatusTip("关于 CalibDisplay")
        help_menu.addAction(self._action_about)

    def _setup_toolbar(self):
        """创建工具栏"""
        toolbar = QToolBar("主工具栏")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(20, 20))
        self.addToolBar(toolbar)

        # 新建校准
        self._tool_new = QAction("新建校准", self)
        self._tool_new.setToolTip("开始新的显示器校准 (Ctrl+N)")
        toolbar.addAction(self._tool_new)

        # 打开配置
        self._tool_open = QAction("打开配置", self)
        self._tool_open.setToolTip("打开已保存的校准配置 (Ctrl+O)")
        toolbar.addAction(self._tool_open)

        # 保存配置
        self._tool_save = QAction("保存配置", self)
        self._tool_save.setToolTip("保存当前校准配置 (Ctrl+S)")
        toolbar.addAction(self._tool_save)

        toolbar.addSeparator()

        # ICC 管理
        self._tool_icc = QAction("ICC 管理", self)
        self._tool_icc.setToolTip("ICC 配置文件管理 (Ctrl+I)")
        toolbar.addAction(self._tool_icc)

        # 多显示器
        self._tool_multi = QAction("多显示器", self)
        self._tool_multi.setToolTip("多显示器匹配与矫正 (Ctrl+M)")
        toolbar.addAction(self._tool_multi)

        # 测试图案
        self._tool_patterns = QAction("测试图案", self)
        self._tool_patterns.setToolTip("显示测试图案 (Ctrl+P)")
        toolbar.addAction(self._tool_patterns)

    def _setup_sidebar(self):
        """创建侧边栏导航"""
        self._sidebar = QListWidget()
        self._sidebar.setFixedWidth(180)
        self._sidebar.setSpacing(2)
        self._sidebar.setObjectName("sidebar")

        # 导航项目
        nav_items = [
            ("welcome", "首页"),
            ("calibration", "校准向导"),
            ("icc_manager", "ICC 管理"),
            ("multi_display", "多显示器"),
            ("test_patterns", "测试图案"),
        ]

        for page_id, label in nav_items:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, page_id)
            item.setSizeHint(QSize(160, 42))
            self._sidebar.addItem(item)

    def _setup_central_widget(self):
        """创建中央区域（侧边栏 + 堆叠页面）"""
        central_widget = QWidget()
        central_layout = QHBoxLayout(central_widget)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)

        # 侧边栏
        self._sidebar_frame = QFrame()
        self._sidebar_frame.setObjectName("sidebarFrame")
        sidebar_layout = QVBoxLayout(self._sidebar_frame)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # 侧边栏标题
        sidebar_title = QLabel("  CalibDisplay")
        sidebar_title.setObjectName("sidebarTitle")
        sidebar_title.setFixedHeight(48)
        sidebar_title.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        sidebar_layout.addWidget(sidebar_title)
        sidebar_layout.addWidget(self._sidebar)

        # 页面堆叠
        self._stack = QStackedWidget()
        self._stack.setObjectName("pageStack")

        # 布局
        central_layout.addWidget(self._sidebar_frame)
        central_layout.addWidget(self._stack, 1)

        self.setCentralWidget(central_widget)

    def _setup_status_bar(self):
        """创建状态栏"""
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)

        # 显示器信息
        self._status_display_label = QLabel("显示器: 检测中...")
        self._status_display_label.setMinimumWidth(200)
        self._status_bar.addWidget(self._status_display_label)

        # 分辨率信息
        self._status_resolution_label = QLabel("分辨率: --")
        self._status_resolution_label.setMinimumWidth(150)
        self._status_bar.addWidget(self._status_resolution_label)

        # ICC 配置信息
        self._status_icc_label = QLabel("ICC: --")
        self._status_icc_label.setMinimumWidth(200)
        self._status_bar.addWidget(self._status_icc_label)

        # 右侧状态
        self._status_right_label = QLabel("就绪")
        self._status_bar.addPermanentWidget(self._status_right_label)

    # -----------------------------------------------------------------
    # 信号连接
    # -----------------------------------------------------------------
    def _connect_signals(self):
        """连接所有信号与槽"""
        # 侧边栏导航
        self._sidebar.currentRowChanged.connect(self._on_sidebar_clicked)

        # 文件菜单
        self._action_new_calibration.triggered.connect(
            lambda: self.switch_page("calibration")
        )
        self._action_open_profile.triggered.connect(self._on_open_profile)
        self._action_save_profile.triggered.connect(self._on_save_profile)
        self._action_exit.triggered.connect(self.close)

        # 工具菜单
        self._action_icc_manager.triggered.connect(
            lambda: self.switch_page("icc_manager")
        )
        self._action_multi_display.triggered.connect(
            lambda: self.switch_page("multi_display")
        )
        self._action_test_patterns.triggered.connect(
            lambda: self.switch_page("test_patterns")
        )
        self._action_preferences.triggered.connect(self._on_preferences)

        # 帮助菜单
        self._action_documentation.triggered.connect(self._on_documentation)
        self._action_about.triggered.connect(self._on_about)

        # 工具栏
        self._tool_new.triggered.connect(
            lambda: self.switch_page("calibration")
        )
        self._tool_open.triggered.connect(self._on_open_profile)
        self._tool_save.triggered.connect(self._on_save_profile)
        self._tool_icc.triggered.connect(
            lambda: self.switch_page("icc_manager")
        )
        self._tool_multi.triggered.connect(
            lambda: self.switch_page("multi_display")
        )
        self._tool_patterns.triggered.connect(
            lambda: self.switch_page("test_patterns")
        )

    # -----------------------------------------------------------------
    # 公共方法
    # -----------------------------------------------------------------
    def switch_page(self, page_name: str):
        """切换到指定页面

        Args:
            page_name: 页面标识符，支持 'welcome', 'calibration',
                       'icc_manager', 'multi_display', 'test_patterns'
        """
        page_map = {
            "welcome": 0,
            "calibration": 1,
            "icc_manager": 2,
            "multi_display": 3,
            "test_patterns": 4,
        }

        if page_name not in page_map:
            return

        index = page_map[page_name]
        self._stack.setCurrentIndex(index)
        self._sidebar.setCurrentRow(index)
        self._current_page = page_name
        self._status_right_label.setText(f"当前: {self._get_page_label(page_name)}")
        self.page_changed.emit(page_name)

    def refresh_display_info(self):
        """刷新状态栏中的显示器信息

        从 DisplayManager 获取当前显示器信息并更新状态栏显示。
        """
        try:
            from calibdisplay.core.display_manager import DisplayManager
            manager = DisplayManager()
            info = manager.get_primary_display_info()

            display_name = info.get("name", "未知显示器")
            resolution = info.get("resolution", "--")
            icc_profile = info.get("icc_profile", "未分配")

            self._status_display_label.setText(f"显示器: {display_name}")
            self._status_resolution_label.setText(f"分辨率: {resolution}")
            self._status_icc_label.setText(f"ICC: {icc_profile}")
        except Exception:
            self._status_display_label.setText("显示器: 不可用")
            self._status_resolution_label.setText("分辨率: --")
            self._status_icc_label.setText("ICC: --")

    def register_page(self, page_name: str, page_widget: QWidget):
        """注册页面到堆叠控件

        Args:
            page_name: 页面标识符
            page_widget: 页面控件实例
        """
        page_map = {
            "welcome": 0,
            "calibration": 1,
            "icc_manager": 2,
            "multi_display": 3,
            "test_patterns": 4,
        }

        if page_name in page_map:
            index = page_map[page_name]
            # 替换已有页面
            if self._stack.count() > index:
                old = self._stack.widget(index)
                if old is not None:
                    self._stack.removeWidget(old)
            # 插入或添加页面
            while self._stack.count() <= index:
                self._stack.addWidget(QWidget())
            self._stack.removeWidget(self._stack.widget(index))
            self._stack.insertWidget(index, page_widget)
            self._pages[page_name] = page_widget

    def get_page(self, page_name: str) -> QWidget | None:
        """获取已注册的页面控件

        Args:
            page_name: 页面标识符

        Returns:
            页面控件实例，未找到返回 None
        """
        return self._pages.get(page_name)

    # -----------------------------------------------------------------
    # 内部方法
    # -----------------------------------------------------------------
    def _on_sidebar_clicked(self, row: int):
        """侧边栏点击处理"""
        page_names = ["welcome", "calibration", "icc_manager",
                       "multi_display", "test_patterns"]
        if 0 <= row < len(page_names):
            self.switch_page(page_names[row])

    def _get_page_label(self, page_name: str) -> str:
        """获取页面的中文标签"""
        labels = {
            "welcome": "首页",
            "calibration": "校准向导",
            "icc_manager": "ICC 管理",
            "multi_display": "多显示器",
            "test_patterns": "测试图案",
        }
        return labels.get(page_name, page_name)

    def _on_open_profile(self):
        """打开配置文件"""
        from PyQt6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开校准配置", "",
            "CalibDisplay 配置文件 (*.cdp);;所有文件 (*)"
        )
        if file_path:
            self._status_right_label.setText(f"已加载: {file_path}")

    def _on_save_profile(self):
        """保存配置文件"""
        from PyQt6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存校准配置", "",
            "CalibDisplay 配置文件 (*.cdp)"
        )
        if file_path:
            self._status_right_label.setText(f"已保存: {file_path}")

    def _on_preferences(self):
        """显示首选项对话框"""
        QMessageBox.information(self, "首选项", "首选项对话框（开发中）")

    def _on_documentation(self):
        """显示帮助文档"""
        QMessageBox.information(
            self, "文档",
            "CalibDisplay 文档\n\n"
            "版本: 1.0.0\n"
            "请访问项目 Wiki 获取详细使用说明。"
        )

    def _on_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self, "关于 CalibDisplay",
            "<h3>CalibDisplay</h3>"
            "<p>专业显示器校准工具</p>"
            "<p>版本: 1.0.0</p>"
            "<br>"
            "<p>功能特性:</p>"
            "<ul>"
            "<li>显示器亮度与对比度校准</li>"
            "<li>白点色温调整</li>"
            "<li>Gamma 曲线设置</li>"
            "<li>色彩平衡调节</li>"
            "<li>ICC 配置文件管理</li>"
            "<li>多显示器匹配</li>"
            "<li>专业测试图案</li>"
            "</ul>"
            "<br>"
            "<p>适用于色彩关键工作流程，如摄影后期、"
            "视频编辑、平面设计等领域。</p>"
        )

    def showEvent(self, event):
        """窗口显示时刷新显示器信息"""
        super().showEvent(event)
        self.refresh_display_info()
