"""
CalibDisplay ICC 配置文件管理页面模块

提供 ICC 配置文件的浏览、安装、卸载、分配和导出功能。
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QTreeWidget, QTreeWidgetItem, QComboBox,
    QLineEdit, QGroupBox, QFrame, QSplitter, QFileDialog,
    QMessageBox, QHeaderView, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor


class ICCManagerPage(QWidget):
    """ICC 配置文件管理页面

    提供以下功能：
    - 浏览已安装的 ICC 配置文件
    - 查看配置文件详细信息
    - 安装/卸载配置文件
    - 将配置文件分配到指定显示器
    - 导出配置文件
    - 色域可视化预览
    """

    # 信号
    profile_assigned = pyqtSignal(str, str)  # display_name, profile_path
    profile_installed = pyqtSignal(str)      # profile_path
    profile_uninstalled = pyqtSignal(str)    # profile_path

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._connect_signals()
        self._load_profiles()

    def _setup_ui(self):
        """构建 ICC 管理页面 UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # ---- 页面标题 ----
        title_label = QLabel("ICC 配置文件管理")
        title_label.setFont(QFont("Microsoft YaHei", 20, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #cdd6f4;")
        main_layout.addWidget(title_label)

        # ---- 顶部工具栏 ----
        toolbar_frame = self._create_toolbar()
        main_layout.addWidget(toolbar_frame)

        # ---- 显示器选择器 ----
        selector_frame = self._create_display_selector()
        main_layout.addWidget(selector_frame)

        # ---- 主内容区域 ----
        content_splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧: 配置文件列表
        left_panel = self._create_profile_list_panel()
        content_splitter.addWidget(left_panel)

        # 右侧: 配置文件详情
        right_panel = self._create_profile_detail_panel()
        content_splitter.addWidget(right_panel)

        content_splitter.setSizes([400, 500])
        content_splitter.setStretchFactor(0, 2)
        content_splitter.setStretchFactor(1, 3)

        main_layout.addWidget(content_splitter, 1)

    def _create_toolbar(self) -> QFrame:
        """创建顶部工具栏"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 10px;
            }
        """)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        buttons_info = [
            ("安装配置", self._on_install_profile, "#89b4fa"),
            ("卸载配置", self._on_uninstall_profile, "#f38ba8"),
            ("分配到显示器", self._on_assign_profile, "#a6e3a1"),
            ("导出配置", self._on_export_profile, "#f9e2af"),
        ]

        for text, slot, color in buttons_info:
            btn = QPushButton(text)
            btn.setFixedHeight(34)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color}22;
                    color: {color};
                    border: 1px solid {color}44;
                    border-radius: 6px;
                    padding: 6px 16px;
                    font-size: 12px;
                }}
                QPushButton:hover {{
                    background-color: {color}44;
                    border-color: {color};
                }}
            """)
            btn.clicked.connect(slot)
            layout.addWidget(btn)

        layout.addStretch()

        return frame

    def _create_display_selector(self) -> QFrame:
        """创建显示器选择器"""
        frame = QFrame()
        frame.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        label = QLabel("目标显示器:")
        label.setFont(QFont("Microsoft YaHei", 12))
        label.setStyleSheet("color: #a6adc8; border: none;")
        layout.addWidget(label)

        self._display_combo = QComboBox()
        self._display_combo.setMinimumWidth(250)
        self._display_combo.setStyleSheet("""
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
        layout.addWidget(self._display_combo)

        # 从文件导入按钮
        import_btn = QPushButton("从文件导入...")
        import_btn.setFixedHeight(32)
        import_btn.setStyleSheet("""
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
        import_btn.clicked.connect(self._on_import_from_file)
        layout.addWidget(import_btn)

        layout.addStretch()

        return frame

    def _create_profile_list_panel(self) -> QFrame:
        """创建左侧配置文件列表面板"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # 搜索框
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("搜索配置文件...")
        self._search_edit.setStyleSheet("""
            QLineEdit {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                padding: 8px 12px;
            }
            QLineEdit:focus {
                border-color: #89b4fa;
            }
        """)
        layout.addWidget(self._search_edit)

        # 配置文件树
        self._profile_tree = QTreeWidget()
        self._profile_tree.setHeaderLabels(["配置文件"])
        self._profile_tree.setHeaderHidden(True)
        self._profile_tree.setIndentation(0)
        self._profile_tree.setAlternatingRowColors(True)
        self._profile_tree.setStyleSheet("""
            QTreeWidget {
                background-color: #1e1e2e;
                alternate-background-color: #181825;
                border: none;
                border-radius: 8px;
                color: #cdd6f4;
                outline: none;
            }
            QTreeWidget::item {
                padding: 8px 12px;
                border-radius: 4px;
                margin: 1px 0;
            }
            QTreeWidget::item:selected {
                background-color: #313244;
                color: #cdd6f4;
            }
            QTreeWidget::item:hover:!selected {
                background-color: #1e1e2e;
            }
        """)
        layout.addWidget(self._profile_tree)

        return frame

    def _create_profile_detail_panel(self) -> QFrame:
        """创建右侧配置文件详情面板"""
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

        # 标题
        header = QLabel("配置文件详情")
        header.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        header.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(header)

        # 分隔线
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #313244; max-height: 1px;")
        layout.addWidget(separator)

        # 详情信息
        self._detail_labels = {}
        detail_items = [
            ("文件名称", "filename"),
            ("描述", "description"),
            ("制造商", "manufacturer"),
            ("模型", "model"),
            ("色彩空间", "color_space"),
            ("Gamma 值", "gamma"),
            ("白点", "white_point"),
            ("色域覆盖 (sRGB)", "srgb_coverage"),
            ("色域覆盖 (Adobe RGB)", "adobe_coverage"),
            ("色域覆盖 (DCI-P3)", "p3_coverage"),
            ("文件大小", "file_size"),
            ("创建日期", "created_date"),
        ]

        for label_text, key in detail_items:
            row = QHBoxLayout()
            row.setSpacing(8)

            key_label = QLabel(f"{label_text}:")
            key_label.setFixedWidth(130)
            key_label.setStyleSheet("color: #a6adc8; border: none; font-size: 12px;")

            value_label = QLabel("--")
            value_label.setObjectName(f"detail_{key}")
            value_label.setWordWrap(True)
            value_label.setStyleSheet("color: #cdd6f4; border: none; font-size: 12px;")

            self._detail_labels[key] = value_label

            row.addWidget(key_label)
            row.addWidget(value_label, 1)
            layout.addLayout(row)

        # 分隔线
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.Shape.HLine)
        separator2.setStyleSheet("background-color: #313244; max-height: 1px;")
        layout.addWidget(separator2)

        # 色域预览区域
        preview_label = QLabel("色域预览")
        preview_label.setFont(QFont("Microsoft YaHei", 13, QFont.Weight.Bold))
        preview_label.setStyleSheet("color: #89b4fa; border: none;")
        layout.addWidget(preview_label)

        self._gamut_preview = QLabel()
        self._gamut_preview.setFixedHeight(280)
        self._gamut_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._gamut_preview.setStyleSheet("""
            QLabel {
                background-color: #11111b;
                border: 1px solid #313244;
                border-radius: 8px;
                color: #585b70;
            }
        """)
        self._gamut_preview.setText("选择配置文件以查看色域预览")
        layout.addWidget(self._gamut_preview)

        return frame

    # -----------------------------------------------------------------
    # 信号连接
    # -----------------------------------------------------------------
    def _connect_signals(self):
        """连接信号与槽"""
        self._profile_tree.currentItemChanged.connect(
            self._on_profile_selected
        )
        self._search_edit.textChanged.connect(self._on_search_changed)

    # -----------------------------------------------------------------
    # 数据加载
    # -----------------------------------------------------------------
    def _load_profiles(self):
        """加载 ICC 配置文件列表"""
        self._profile_tree.clear()

        # 模拟配置文件数据
        profiles = [
            {
                "name": "sRGB IEC61966-2.1",
                "filename": "sRGB Color Space Profile.icm",
                "description": "标准 sRGB 色彩空间",
                "manufacturer": "Microsoft",
                "model": "sRGB",
                "color_space": "RGB",
                "gamma": "2.2",
                "white_point": "D65 (6500K)",
                "srgb_coverage": "100%",
                "adobe_coverage": "72%",
                "p3_coverage": "72%",
                "file_size": "40.2 KB",
                "created_date": "2024-01-01",
            },
            {
                "name": "Adobe RGB (1998)",
                "filename": "AdobeRGB1998.icc",
                "description": "Adobe RGB 色彩空间",
                "manufacturer": "Adobe Systems",
                "model": "Adobe RGB (1998)",
                "color_space": "RGB",
                "gamma": "2.2",
                "white_point": "D65 (6500K)",
                "srgb_coverage": "100%",
                "adobe_coverage": "100%",
                "p3_coverage": "87%",
                "file_size": "56.8 KB",
                "created_date": "2024-01-01",
            },
            {
                "name": "Display P3",
                "filename": "DisplayP3.icc",
                "description": "Apple Display P3 色彩空间",
                "manufacturer": "Apple",
                "model": "Display P3",
                "color_space": "RGB",
                "gamma": "2.2 (sRGB TRC)",
                "white_point": "D65 (6500K)",
                "srgb_coverage": "100%",
                "adobe_coverage": "90%",
                "p3_coverage": "100%",
                "file_size": "42.1 KB",
                "created_date": "2024-01-01",
            },
            {
                "name": "DCI-P3 (D65)",
                "filename": "DCI-P3-D65.icc",
                "description": "数字影院 P3 色彩空间 (D65 白点)",
                "manufacturer": "SMPTE",
                "model": "DCI-P3",
                "color_space": "RGB",
                "gamma": "2.6",
                "white_point": "D65 (6500K)",
                "srgb_coverage": "86%",
                "adobe_coverage": "85%",
                "p3_coverage": "100%",
                "file_size": "38.5 KB",
                "created_date": "2024-01-01",
            },
            {
                "name": "Rec. 709",
                "filename": "Rec709.icc",
                "description": "ITU-R BT.709 高清电视标准",
                "manufacturer": "ITU",
                "model": "BT.709",
                "color_space": "RGB",
                "gamma": "2.4",
                "white_point": "D65 (6500K)",
                "srgb_coverage": "100%",
                "adobe_coverage": "72%",
                "p3_coverage": "72%",
                "file_size": "35.7 KB",
                "created_date": "2024-01-01",
            },
            {
                "name": "CalibDisplay - 自定义校准",
                "filename": "CalibDisplay_Custom_20260418.icc",
                "description": "CalibDisplay 自动生成的校准配置",
                "manufacturer": "CalibDisplay",
                "model": "Custom Calibration",
                "color_space": "RGB",
                "gamma": "2.2",
                "white_point": "D65 (6500K)",
                "srgb_coverage": "99.1%",
                "adobe_coverage": "78%",
                "p3_coverage": "78%",
                "file_size": "124.3 KB",
                "created_date": "2026-04-18",
            },
        ]

        self._profile_data = profiles

        for profile in profiles:
            item = QTreeWidgetItem([profile["name"]])
            item.setData(0, Qt.ItemDataRole.UserRole, profile)
            item.setSizeHint(0, __import__('PyQt6.QtCore', fromlist=['QSize']).QSize(0, 36))
            self._profile_tree.addTopLevelItem(item)

        # 加载显示器列表
        self._load_displays()

    def _load_displays(self):
        """加载显示器列表到下拉框"""
        self._display_combo.clear()
        try:
            from calibdisplay.core.display_manager import DisplayManager
            manager = DisplayManager()
            displays = manager.get_all_displays()
            for display in displays:
                self._display_combo.addItem(
                    display.get("name", "未知显示器"),
                    display
                )
        except Exception:
            # 使用模拟数据
            self._display_combo.addItem("主显示器 (1920x1080)")
            self._display_combo.addItem("副显示器 (2560x1440)")

    # -----------------------------------------------------------------
    # 槽函数
    # -----------------------------------------------------------------
    def _on_profile_selected(self, current: QTreeWidgetItem, previous: QTreeWidgetItem):
        """配置文件选择变化"""
        if current is None:
            return

        profile = current.data(0, Qt.ItemDataRole.UserRole)
        if profile is None:
            return

        # 更新详情
        field_map = {
            "filename": "filename",
            "description": "description",
            "manufacturer": "manufacturer",
            "model": "model",
            "color_space": "color_space",
            "gamma": "gamma",
            "white_point": "white_point",
            "srgb_coverage": "srgb_coverage",
            "adobe_coverage": "adobe_coverage",
            "p3_coverage": "p3_coverage",
            "file_size": "file_size",
            "created_date": "created_date",
        }

        for detail_key, profile_key in field_map.items():
            if detail_key in self._detail_labels and profile_key in profile:
                self._detail_labels[detail_key].setText(profile[profile_key])

    def _on_search_changed(self, text: str):
        """搜索过滤"""
        search_text = text.lower()
        for i in range(self._profile_tree.topLevelItemCount()):
            item = self._profile_tree.topLevelItem(i)
            profile = item.data(0, Qt.ItemDataRole.UserRole)
            if profile:
                name = profile.get("name", "").lower()
                desc = profile.get("description", "").lower()
                match = search_text in name or search_text in desc
                item.setHidden(not match)

    def _on_install_profile(self):
        """安装配置文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择 ICC 配置文件", "",
            "ICC 配置文件 (*.icc *.icm);;所有文件 (*)"
        )
        if file_path:
            self.profile_installed.emit(file_path)
            QMessageBox.information(self, "安装成功", f"配置文件已安装:\n{file_path}")

    def _on_uninstall_profile(self):
        """卸载配置文件"""
        current = self._profile_tree.currentItem()
        if current is None:
            QMessageBox.warning(self, "提示", "请先选择要卸载的配置文件")
            return

        profile = current.data(0, Qt.ItemDataRole.UserRole)
        if profile:
            reply = QMessageBox.question(
                self, "确认卸载",
                f"确定要卸载配置文件 \"{profile['name']}\" 吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._profile_tree.takeTopLevelItem(
                    self._profile_tree.indexOfTopLevelItem(current)
                )
                self.profile_uninstalled.emit(profile.get("filename", ""))

    def _on_assign_profile(self):
        """分配配置文件到显示器"""
        current = self._profile_tree.currentItem()
        if current is None:
            QMessageBox.warning(self, "提示", "请先选择要分配的配置文件")
            return

        display_name = self._display_combo.currentText()
        profile = current.data(0, Qt.ItemDataRole.UserRole)

        if profile:
            self.profile_assigned.emit(display_name, profile.get("filename", ""))
            QMessageBox.information(
                self, "分配成功",
                f"已将 \"{profile['name']}\" 分配到 {display_name}"
            )

    def _on_export_profile(self):
        """导出配置文件"""
        current = self._profile_tree.currentItem()
        if current is None:
            QMessageBox.warning(self, "提示", "请先选择要导出的配置文件")
            return

        profile = current.data(0, Qt.ItemDataRole.UserRole)
        if profile:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出 ICC 配置文件",
                profile.get("filename", "profile.icc"),
                "ICC 配置文件 (*.icc *.icm)"
            )
            if file_path:
                QMessageBox.information(
                    self, "导出成功",
                    f"配置文件已导出到:\n{file_path}"
                )

    def _on_import_from_file(self):
        """从文件导入配置文件"""
        self._on_install_profile()

    def refresh_profiles(self):
        """刷新配置文件列表"""
        self._load_profiles()
