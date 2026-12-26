"""Liquid glass: обои, стеклянные плитки и экраны с иконками (как на планшете)."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton, QFrame, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from . import logo, theme
from .i18n import tr


class Wallpaper:
    """Обои, растянутые «cover» под размер окна: резкие и размытые (их видно сквозь стекло)."""

    def __init__(self):
        self.src = [QPixmap(str(logo.ASSETS / n)) for n in ("wallpaper.jpg", "wallpaper_blur.jpg")]
        self.key = None
        self.cache: list[QPixmap] = []

    def get(self, size: QSize, ratio: float) -> list[QPixmap]:
        key = (size.width(), size.height(), ratio)
        if key != self.key:
            self.key, self.cache = key, []
            target = QSize(round(size.width() * ratio), round(size.height() * ratio))
            for pm in self.src:
                big = pm.scaled(target, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                cut = big.copy((big.width() - target.width()) // 2, (big.height() - target.height()) // 2,
                               target.width(), target.height())
                cut.setDevicePixelRatio(ratio)
                self.cache.append(cut)
        return self.cache


_wall: Wallpaper | None = None


def wallpaper(widget: QWidget) -> list[QPixmap]:
    global _wall
    if _wall is None:
        _wall = Wallpaper()
    return _wall.get(widget.window().size(), widget.devicePixelRatioF())


def paint_glass(p: QPainter, widget: QWidget, rect: QRectF, radius: float, lit: bool = False) -> None:
    """Стеклянная «капля»: тень, преломлённые обои, блик и светящаяся кромка."""
    sharp, blur = wallpaper(widget)
    origin = QPointF(widget.mapTo(widget.window(), widget.rect().topLeft()))
    p.save()
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.setPen(Qt.NoPen)
    for i in range(1, 7):                                    # мягкая тень
        p.setBrush(QColor(0, 0, 0, 11))
        p.drawRoundedRect(rect.adjusted(-i, -i + 4, i, i + 4), radius + i, radius + i)

    shape = QPainterPath()
    shape.addRoundedRect(rect, radius, radius)

    def backdrop(pm: QPixmap, zoom: float, clip: QPainterPath):
        p.save()
        p.setClipPath(clip)
        c = rect.center()
        p.translate(c)
        p.scale(zoom, zoom)
        p.translate(-c)
        p.drawPixmap(-origin, pm)
        p.restore()

    backdrop(blur, 1.07, shape)
    inner = QPainterPath()
    edge = max(5.0, radius * 0.28)
    inner.addRoundedRect(rect.adjusted(edge, edge, -edge, -edge), radius - edge, radius - edge)
    p.setOpacity(0.75)
    backdrop(sharp, 1.16, shape.subtracted(inner))           # линза по краю
    p.setOpacity(1)

    p.setBrush(QColor(12, 18, 30, 62 if lit else 100))
    p.drawPath(shape)
    shine = QLinearGradient(rect.topLeft(), QPointF(rect.left() + rect.width() * 0.35, rect.bottom()))
    shine.setColorAt(0, QColor(255, 255, 255, 90 if lit else 60))
    shine.setColorAt(0.45, QColor(255, 255, 255, 8))
    shine.setColorAt(1, QColor(255, 255, 255, 30))
    p.setBrush(shine)
    p.drawPath(shape)

    rim = QLinearGradient(rect.topLeft(), rect.bottomRight())
    for stop, alpha in ((0, 230), (0.32, 60), (0.68, 40), (1, 170)):
        rim.setColorAt(stop, QColor(255, 255, 255, alpha))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(rim, 1.5))
    p.drawRoundedRect(rect.adjusted(0.75, 0.75, -0.75, -0.75), radius, radius)
    p.restore()


def _font(px: int, bold: bool = False) -> QFont:
    f = QFont("Segoe UI")
    f.setPixelSize(px)
    f.setWeight(QFont.DemiBold if bold else QFont.Normal)
    return f


class GlassTile(QAbstractButton):
    """Крупная иконка функции: значок, название и короткая подпись внутри стеклянной плитки."""
    W, H = 188, 184

    def __init__(self, key: str, title: str, sub: str, tint: str):
        super().__init__()
        self.title, self.sub, self.tint = tr(title), tr(sub), QColor(tint)
        self.glyph = theme._glyph(key, "#ffffff")
        self.setText(self.title)
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        lit = self.underMouse() or self.hasFocus()
        lift = 0 if self.isDown() else (-3 if lit else 0)
        card = QRectF(self.rect()).adjusted(8, 8, -8, -12).translated(0, lift)
        paint_glass(p, self, card, 30, lit)

        badge = QRectF(card.center().x() - 34, card.top() + 16, 68, 68)
        g = QLinearGradient(badge.topLeft(), badge.bottomRight())
        g.setColorAt(0, self.tint.lighter(135))
        g.setColorAt(1, self.tint.darker(120))
        p.setPen(QPen(QColor(255, 255, 255, 120), 1))
        p.setBrush(g)
        p.drawRoundedRect(badge, 20, 20)
        p.drawPixmap(badge.adjusted(14, 14, -14, -14), self.glyph, QRectF(self.glyph.rect()))

        p.setPen(QColor("#ffffff"))
        p.setFont(_font(17, True))
        p.drawText(QRectF(card.left() + 6, badge.bottom() + 8, card.width() - 12, 24), Qt.AlignCenter, self.title)
        p.setPen(QColor(255, 255, 255, 205))
        p.setFont(_font(11))
        p.drawText(QRectF(card.left() + 10, badge.bottom() + 32, card.width() - 20, 32),
                   Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self.sub)


class GlassBar(QFrame):
    """Стеклянная панель с элементами внутри (строка состояния)."""

    def __init__(self):
        super().__init__()
        self.setObjectName("glassbar")
        self.lay = QHBoxLayout(self)
        self.lay.setContentsMargins(22, 11, 22, 15)
        self.lay.setSpacing(12)

    def paintEvent(self, _):
        p = QPainter(self)
        card = QRectF(self.rect()).adjusted(7, 4, -7, -10)     # поля — место для тени
        paint_glass(p, self, card, min(24, card.height() / 2))


class IconScreen(QWidget):
    """Экран с плитками. На главном они внизу (самолёт на обоях остаётся виден), в папке — по центру."""

    def __init__(self, tiles: list[GlassTile], title: str = ""):
        super().__init__()
        self.tiles = tiles
        v = QVBoxLayout(self)
        v.setContentsMargins(10, 10, 10, 18)
        v.addStretch(5 if not title else 1)
        if title:
            head = GlassBar()
            from .ui_common import label
            head.lay.addWidget(label(title, "glasstitle"))
            v.addWidget(head, 0, Qt.AlignHCenter)
            v.addSpacing(14)
        grid = QGridLayout()
        grid.setSpacing(4)
        for i, t in enumerate(tiles):
            grid.addWidget(t, 0, i)
        h = QHBoxLayout()
        h.addStretch()
        h.addLayout(grid)
        h.addStretch()
        v.addLayout(h)
        v.addStretch(0 if not title else 2)
