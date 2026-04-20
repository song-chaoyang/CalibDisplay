"""
CalibDisplay 色域可视化控件模块

提供 CIE 1931 xy 色度图的自定义绘制控件，支持：
- 光谱轨迹（马蹄形）绘制
- sRGB、Adobe RGB、DCI-P3 色域三角形
- 自定义 ICC 配置文件色域
- 白点标记
- 鼠标交互探索色度值
"""

import math

from PyQt6.QtWidgets import QWidget, QToolTip
from PyQt6.QtCore import Qt, QPointF, QRectF, pyqtSignal
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath,
    QLinearGradient, QRadialGradient, QPolygonF
)


# =============================================================================
# CIE 1931 色度数据
# =============================================================================

# 光谱轨迹数据点 (波长nm, x, y)
CIE_SPECTRAL_LOCUS = [
    (380, 0.1741, 0.0050), (385, 0.1740, 0.0050), (390, 0.1738, 0.0049),
    (395, 0.1736, 0.0049), (400, 0.1733, 0.0048), (405, 0.1726, 0.0048),
    (410, 0.1721, 0.0048), (415, 0.1714, 0.0051), (420, 0.1708, 0.0054),
    (425, 0.1703, 0.0059), (430, 0.1699, 0.0069), (435, 0.1691, 0.0086),
    (440, 0.1680, 0.0111), (445, 0.1663, 0.0144), (450, 0.1644, 0.0187),
    (455, 0.1611, 0.0251), (460, 0.1566, 0.0336), (465, 0.1510, 0.0446),
    (470, 0.1440, 0.0580), (475, 0.1355, 0.0739), (480, 0.1241, 0.0926),
    (485, 0.1096, 0.1132), (490, 0.0913, 0.1365), (495, 0.0699, 0.1622),
    (500, 0.0463, 0.1903), (505, 0.0211, 0.2200), (510, 0.0059, 0.2498),
    (515, 0.0032, 0.2786), (520, 0.0123, 0.3057), (525, 0.0303, 0.3298),
    (530, 0.0553, 0.3505), (535, 0.0850, 0.3674), (540, 0.1177, 0.3803),
    (545, 0.1528, 0.3894), (550, 0.1898, 0.3950), (555, 0.2276, 0.3975),
    (560, 0.2652, 0.3973), (565, 0.3016, 0.3945), (570, 0.3362, 0.3891),
    (575, 0.3683, 0.3817), (580, 0.3973, 0.3726), (585, 0.4226, 0.3623),
    (590, 0.4441, 0.3509), (595, 0.4617, 0.3389), (600, 0.4755, 0.3265),
    (605, 0.4857, 0.3139), (610, 0.4927, 0.3014), (615, 0.4970, 0.2892),
    (620, 0.4990, 0.2772), (625, 0.4990, 0.2655), (630, 0.4973, 0.2541),
    (635, 0.4941, 0.2431), (640, 0.4896, 0.2325), (645, 0.4841, 0.2225),
    (650, 0.4777, 0.2131), (655, 0.4706, 0.2042), (660, 0.4629, 0.1959),
    (665, 0.4548, 0.1881), (670, 0.4464, 0.1808), (675, 0.4378, 0.1740),
    (680, 0.4290, 0.1677), (685, 0.4202, 0.1619), (690, 0.4114, 0.1566),
    (695, 0.4028, 0.1517), (700, 0.3944, 0.1472), (705, 0.3863, 0.1431),
    (710, 0.3785, 0.1393), (715, 0.3710, 0.1359), (720, 0.3638, 0.1327),
    (725, 0.3570, 0.1298), (730, 0.3505, 0.1271), (735, 0.3443, 0.1247),
    (740, 0.3384, 0.1224), (745, 0.3328, 0.1203), (750, 0.3275, 0.1184),
    (755, 0.3224, 0.1166), (760, 0.3176, 0.1149), (765, 0.3130, 0.1134),
    (770, 0.3087, 0.1119), (775, 0.3046, 0.1106), (780, 0.3007, 0.1093),
]

# 标准色域三角形顶点 (R, G, B)
GAMUT_TRIANGLES = {
    "sRGB": {
        "vertices": [
            (0.6400, 0.3300),  # Red
            (0.3000, 0.6000),  # Green
            (0.1500, 0.0600),  # Blue
        ],
        "color": QColor(89, 180, 250, 120),
        "border_color": QColor(89, 180, 250),
        "label": "sRGB",
    },
    "Adobe RGB": {
        "vertices": [
            (0.6400, 0.3300),  # Red
            (0.2100, 0.7100),  # Green
            (0.1500, 0.0600),  # Blue
        ],
        "color": QColor(166, 227, 161, 100),
        "border_color": QColor(166, 227, 161),
        "label": "Adobe RGB",
    },
    "DCI-P3": {
        "vertices": [
            (0.6800, 0.3200),  # Red
            (0.2650, 0.6900),  # Green
            (0.1500, 0.0600),  # Blue
        ],
        "color": QColor(249, 226, 175, 100),
        "border_color": QColor(249, 226, 175),
        "label": "DCI-P3",
    },
}

# 标准白点
WHITE_POINTS = {
    "D50": (0.3457, 0.3585),
    "D55": (0.3324, 0.3474),
    "D65": (0.3127, 0.3290),
    "D75": (0.2990, 0.3149),
    "E":   (0.3333, 0.3333),
}


class GamutWidget(QWidget):
    """CIE 1931 xy 色度图控件

    使用 QPainter 自定义绘制 CIE 1931 xy 色度图，包含：
    - 光谱轨迹（马蹄形曲线）
    - 可选色域三角形（sRGB、Adobe RGB、DCI-P3）
    - 白点标记
    - 鼠标交互显示色度坐标
    - 图例
    """

    # 鼠标交互信号
    chromaticity_hovered = pyqtSignal(float, float)  # x, y

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(400, 350)
        self.setSizePolicy(
            __import__('PyQt6.QtWidgets', fromlist=['QSizePolicy']).QSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Expanding
            )
        )

        # 显示选项
        self._show_srgb = True
        self._show_adobe_rgb = True
        self._show_dci_p3 = True
        self._show_white_points = True
        self._show_spectral_locus = True
        self._show_labels = True

        # 自定义色域
        self._custom_gamut = None  # {"vertices": [(x,y),...], "color": QColor, "label": str}

        # 鼠标位置
        self._mouse_pos = None
        self.setMouseTracking(True)

        # 图表范围
        self._x_min, self._x_max = 0.0, 0.80
        self._y_min, self._y_max = 0.0, 0.85

        # 边距
        self._margin_left = 50
        self._margin_right = 30
        self._margin_top = 20
        self._margin_bottom = 40

    # -----------------------------------------------------------------
    # 属性设置
    # -----------------------------------------------------------------
    def set_show_srgb(self, show: bool):
        """设置是否显示 sRGB 色域"""
        self._show_srgb = show
        self.update()

    def set_show_adobe_rgb(self, show: bool):
        """设置是否显示 Adobe RGB 色域"""
        self._show_adobe_rgb = show
        self.update()

    def set_show_dci_p3(self, show: bool):
        """设置是否显示 DCI-P3 色域"""
        self._show_dci_p3 = show
        self.update()

    def set_show_white_points(self, show: bool):
        """设置是否显示白点标记"""
        self._show_white_points = show
        self.update()

    def set_show_labels(self, show: bool):
        """设置是否显示标签"""
        self._show_labels = show
        self.update()

    def set_custom_gamut(self, gamut: dict | None):
        """设置自定义色域

        Args:
            gamut: 色域字典，格式为:
                   {"vertices": [(x1,y1), (x2,y2), (x3,y3)],
                    "color": QColor,
                    "label": str}
        """
        self._custom_gamut = gamut
        self.update()

    # -----------------------------------------------------------------
    # 坐标转换
    # -----------------------------------------------------------------
    def _cie_to_pixel(self, cx: float, cy: float) -> QPointF:
        """将 CIE xy 坐标转换为像素坐标"""
        plot_w = self.width() - self._margin_left - self._margin_right
        plot_h = self.height() - self._margin_top - self._margin_bottom

        px = self._margin_left + (cx - self._x_min) / (self._x_max - self._x_min) * plot_w
        py = self._margin_top + (1.0 - (cy - self._y_min) / (self._y_max - self._y_min)) * plot_h

        return QPointF(px, py)

    def _pixel_to_cie(self, px: float, py: float) -> tuple[float, float]:
        """将像素坐标转换为 CIE xy 坐标"""
        plot_w = self.width() - self._margin_left - self._margin_right
        plot_h = self.height() - self._margin_top - self._margin_bottom

        cx = self._x_min + (px - self._margin_left) / plot_w * (self._x_max - self._x_min)
        cy = self._y_min + (1.0 - (py - self._margin_top) / plot_h) * (self._y_max - self._y_min)

        return cx, cy

    # -----------------------------------------------------------------
    # 绘制
    # -----------------------------------------------------------------
    def paintEvent(self, event):
        """主绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 背景
        self._draw_background(painter)

        # 网格
        self._draw_grid(painter)

        # 光谱轨迹
        if self._show_spectral_locus:
            self._draw_spectral_locus(painter)

        # 色域三角形
        if self._show_dci_p3:
            self._draw_gamut_triangle(painter, GAMUT_TRIANGLES["DCI-P3"])
        if self._show_adobe_rgb:
            self._draw_gamut_triangle(painter, GAMUT_TRIANGLES["Adobe RGB"])
        if self._show_srgb:
            self._draw_gamut_triangle(painter, GAMUT_TRIANGLES["sRGB"])

        # 自定义色域
        if self._custom_gamut is not None:
            self._draw_gamut_triangle(painter, self._custom_gamut)

        # 白点
        if self._show_white_points:
            self._draw_white_points(painter)

        # 坐标轴标签
        if self._show_labels:
            self._draw_axis_labels(painter)

        # 图例
        if self._show_labels:
            self._draw_legend(painter)

        # 鼠标十字线
        if self._mouse_pos is not None:
            self._draw_crosshair(painter)

        painter.end()

    def _draw_background(self, painter: QPainter):
        """绘制背景"""
        painter.fillRect(self.rect(), QColor("#11111b"))

        # 绘图区域背景
        plot_rect = QRectF(
            self._margin_left, self._margin_top,
            self.width() - self._margin_left - self._margin_right,
            self.height() - self._margin_top - self._margin_bottom
        )
        painter.fillRect(plot_rect, QColor("#181825"))

        # 边框
        painter.setPen(QPen(QColor("#313244"), 1))
        painter.drawRect(plot_rect)

    def _draw_grid(self, painter: QPainter):
        """绘制网格线"""
        painter.setPen(QPen(QColor("#313244"), 0.5))

        # 垂直网格线 (x 轴)
        for x_val in [i * 0.1 for i in range(1, 9)]:
            if x_val > self._x_max:
                break
            p1 = self._cie_to_pixel(x_val, self._y_min)
            p2 = self._cie_to_pixel(x_val, self._y_max)
            painter.drawLine(p1, p2)

        # 水平网格线 (y 轴)
        for y_val in [i * 0.1 for i in range(1, 9)]:
            if y_val > self._y_max:
                break
            p1 = self._cie_to_pixel(self._x_min, y_val)
            p2 = self._cie_to_pixel(self._x_max, y_val)
            painter.drawLine(p1, p2)

    def _draw_spectral_locus(self, painter: QPainter):
        """绘制光谱轨迹（马蹄形）"""
        if not CIE_SPECTRAL_LOCUS:
            return

        # 创建路径
        path = QPainterPath()
        first_point = self._cie_to_pixel(
            CIE_SPECTRAL_LOCUS[0][1], CIE_SPECTRAL_LOCUS[0][2]
        )
        path.moveTo(first_point)

        for _, x, y in CIE_SPECTRAL_LOCUS[1:]:
            point = self._cie_to_pixel(x, y)
            path.lineTo(point)

        # 闭合底部直线
        last_point = self._cie_to_pixel(
            CIE_SPECTRAL_LOCUS[-1][1], CIE_SPECTRAL_LOCUS[-1][2]
        )
        path.lineTo(last_point)
        path.closeSubpath()

        # 填充光谱区域（淡色）
        gradient = QRadialGradient(
            self._cie_to_pixel(0.33, 0.33), 300
        )
        gradient.setColorAt(0, QColor(255, 255, 255, 30))
        gradient.setColorAt(1, QColor(255, 255, 255, 5))
        painter.fillPath(path, gradient)

        # 绘制光谱轨迹线
        pen = QPen(QColor("#a6adc8"), 1.5)
        painter.setPen(pen)
        painter.drawPath(path)

        # 在关键波长处绘制彩色点
        key_wavelengths = [435, 460, 490, 520, 550, 580, 610, 650, 700]
        for wl in key_wavelengths:
            for data_wl, x, y in CIE_SPECTRAL_LOCUS:
                if abs(data_wl - wl) < 3:
                    point = self._cie_to_pixel(x, y)
                    # 根据波长计算颜色
                    color = self._wavelength_to_color(data_wl)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QBrush(color))
                    painter.drawEllipse(point, 3, 3)
                    break

    def _draw_gamut_triangle(self, painter: QPainter, gamut: dict):
        """绘制色域三角形"""
        vertices = gamut["vertices"]
        fill_color = gamut.get("color", QColor(89, 180, 250, 80))
        border_color = gamut.get("border_color", QColor(89, 180, 250))
        label = gamut.get("label", "")

        if len(vertices) < 3:
            return

        # 创建三角形路径
        polygon = QPolygonF()
        for x, y in vertices:
            point = self._cie_to_pixel(x, y)
            polygon.append(point)

        # 填充
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(fill_color))
        painter.drawPolygon(polygon)

        # 边框
        painter.setPen(QPen(border_color, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolygon(polygon)

        # 顶点标记
        for x, y in vertices:
            point = self._cie_to_pixel(x, y)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(border_color))
            painter.drawEllipse(point, 4, 4)

        # 标签
        if self._show_labels and label:
            # 计算三角形中心
            cx = sum(v[0] for v in vertices) / len(vertices)
            cy = sum(v[1] for v in vertices) / len(vertices)
            center = self._cie_to_pixel(cx, cy)

            painter.setPen(QPen(border_color))
            font = QFont("Microsoft YaHei", 9, QFont.Weight.Bold)
            painter.setFont(font)
            painter.drawText(center, label)

    def _draw_white_points(self, painter: QPainter):
        """绘制白点标记"""
        for name, (x, y) in WHITE_POINTS.items():
            point = self._cie_to_pixel(x, y)

            # 外圈
            painter.setPen(QPen(QColor("#cdd6f4"), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(point, 6, 6)

            # 内圈
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("#cdd6f4")))
            painter.drawEllipse(point, 3, 3)

            # 标签
            if self._show_labels:
                painter.setPen(QPen(QColor("#cdd6f4")))
                font = QFont("Microsoft YaHei", 8)
                painter.setFont(font)
                painter.drawText(
                    QPointF(point.x() + 8, point.y() - 4),
                    name
                )

    def _draw_axis_labels(self, painter: QPainter):
        """绘制坐标轴标签"""
        painter.setPen(QPen(QColor("#a6adc8")))
        font = QFont("Microsoft YaHei", 9)
        painter.setFont(font)

        # X 轴标签
        for x_val in [i * 0.1 for i in range(0, 9)]:
            if x_val > self._x_max:
                break
            point = self._cie_to_pixel(x_val, self._y_min)
            text_point = QPointF(point.x(), point.y() + 16)
            painter.drawText(text_point, f"{x_val:.1f}")

        # Y 轴标签
        for y_val in [i * 0.1 for i in range(0, 9)]:
            if y_val > self._y_max:
                break
            point = self._cie_to_pixel(self._x_min, y_val)
            text_point = QPointF(point.x() - 35, point.y() + 4)
            painter.drawText(text_point, f"{y_val:.1f}")

        # 轴标题
        font_title = QFont("Microsoft YaHei", 10, QFont.Weight.Bold)
        painter.setFont(font_title)
        painter.setPen(QPen(QColor("#cdd6f4")))

        # X 轴标题
        x_center = self._cie_to_pixel(
            (self._x_min + self._x_max) / 2, self._y_min
        )
        painter.drawText(
            QPointF(x_center.x() - 20, x_center.y() + 35),
            "x (色度坐标)"
        )

        # Y 轴标题
        y_center = self._cie_to_pixel(
            self._x_min, (self._y_min + self._y_max) / 2
        )
        painter.save()
        painter.translate(y_center.x() - 45, y_center.y())
        painter.rotate(-90)
        painter.drawText(QPointF(-30, 0), "y (色度坐标)")
        painter.restore()

    def _draw_legend(self, painter: QPainter):
        """绘制图例"""
        legend_x = self.width() - self._margin_right - 140
        legend_y = self._margin_top + 10

        # 图例背景
        legend_rect = QRectF(legend_x - 8, legend_y - 4, 145, 100)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(24, 24, 37, 200)))
        painter.drawRoundedRect(legend_rect, 6, 6)
        painter.setPen(QPen(QColor("#313244"), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(legend_rect, 6, 6)

        font = QFont("Microsoft YaHei", 9)
        painter.setFont(font)

        items = []
        if self._show_srgb:
            items.append(("sRGB", GAMUT_TRIANGLES["sRGB"]["border_color"]))
        if self._show_adobe_rgb:
            items.append(("Adobe RGB", GAMUT_TRIANGLES["Adobe RGB"]["border_color"]))
        if self._show_dci_p3:
            items.append(("DCI-P3", GAMUT_TRIANGLES["DCI-P3"]["border_color"]))
        if self._custom_gamut:
            items.append((
                self._custom_gamut.get("label", "自定义"),
                self._custom_gamut.get("border_color", QColor("#cdd6f4"))
            ))

        for i, (label, color) in enumerate(items):
            y = legend_y + 8 + i * 20

            # 色块
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(color))
            painter.drawRect(QRectF(legend_x, y, 14, 14))

            # 标签
            painter.setPen(QPen(QColor("#cdd6f4")))
            painter.drawText(QPointF(legend_x + 20, y + 12), label)

    def _draw_crosshair(self, painter: QPainter):
        """绘制鼠标十字线和坐标"""
        mx, my = self._mouse_pos

        # 检查是否在绘图区域内
        plot_left = self._margin_left
        plot_right = self.width() - self._margin_right
        plot_top = self._margin_top
        plot_bottom = self.height() - self._margin_bottom

        if not (plot_left <= mx <= plot_right and plot_top <= my <= plot_bottom):
            return

        # 十字线
        painter.setPen(QPen(QColor("#cdd6f4"), 0.5, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(mx, plot_top), QPointF(mx, plot_bottom))
        painter.drawLine(QPointF(plot_left, my), QPointF(plot_right, my))

        # 坐标值
        cx, cy = self._pixel_to_cie(mx, my)
        if 0 <= cx <= 0.8 and 0 <= cy <= 0.9:
            coord_text = f"({cx:.3f}, {cy:.3f})"

            # 坐标背景
            font = QFont("Consolas", 9)
            painter.setFont(font)
            fm = painter.fontMetrics()
            text_width = fm.horizontalAdvance(coord_text)
            text_height = fm.height()

            bg_rect = QRectF(
                mx + 10, my - text_height - 4,
                text_width + 8, text_height + 4
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(24, 24, 37, 220)))
            painter.drawRoundedRect(bg_rect, 4, 4)

            painter.setPen(QPen(QColor("#cdd6f4")))
            painter.drawText(QPointF(mx + 14, my - 6), coord_text)

            # 十字中心点
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("#cdd6f4")))
            painter.drawEllipse(QPointF(mx, my), 3, 3)

    # -----------------------------------------------------------------
    # 鼠标事件
    # -----------------------------------------------------------------
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        self._mouse_pos = (event.position().x(), event.position().y())

        cx, cy = self._pixel_to_cie(*self._mouse_pos)
        if 0 <= cx <= 0.8 and 0 <= cy <= 0.9:
            self.chromaticity_hovered.emit(cx, cy)
            QToolTip.showText(
                event.globalPosition().toPoint(),
                f"x={cx:.4f}, y={cy:.4f}",
                self
            )

        self.update()

    def leaveEvent(self, event):
        """鼠标离开事件"""
        self._mouse_pos = None
        QToolTip.hideText()
        self.update()

    # -----------------------------------------------------------------
    # 辅助方法
    # -----------------------------------------------------------------
    @staticmethod
    def _wavelength_to_color(wavelength: int) -> QColor:
        """将可见光波长转换为近似 RGB 颜色

        Args:
            wavelength: 波长 (nm), 范围 380-780

        Returns:
            近似 RGB 颜色
        """
        gamma = 0.8

        if 380 <= wavelength < 440:
            r = -(wavelength - 440) / (440 - 380)
            g = 0.0
            b = 1.0
        elif 440 <= wavelength < 490:
            r = 0.0
            g = (wavelength - 440) / (490 - 440)
            b = 1.0
        elif 490 <= wavelength < 510:
            r = 0.0
            g = 1.0
            b = -(wavelength - 510) / (510 - 490)
        elif 510 <= wavelength < 580:
            r = (wavelength - 510) / (580 - 510)
            g = 1.0
            b = 0.0
        elif 580 <= wavelength < 645:
            r = 1.0
            g = -(wavelength - 645) / (645 - 580)
            b = 0.0
        elif 645 <= wavelength <= 780:
            r = 1.0
            g = 0.0
            b = 0.0
        else:
            r = g = b = 0.0

        # 边缘衰减
        if 380 <= wavelength < 420:
            factor = 0.3 + 0.7 * (wavelength - 380) / (420 - 380)
        elif 645 < wavelength <= 780:
            factor = 0.3 + 0.7 * (780 - wavelength) / (780 - 645)
        else:
            factor = 1.0

        r = int(255 * (r * factor) ** gamma)
        g = int(255 * (g * factor) ** gamma)
        b = int(255 * (b * factor) ** gamma)

        return QColor(
            max(0, min(255, r)),
            max(0, min(255, g)),
            max(0, min(255, b))
        )
