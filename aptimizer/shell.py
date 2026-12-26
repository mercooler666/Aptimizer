"""Оболочка окна: боковое меню, главная с приложениями и плавное открытие разделов."""
from __future__ import annotations

import random

from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRect, QRectF, QSize, QSizeF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap, QRegion
from PySide6.QtWidgets import QAbstractButton, QFrame, QGridLayout, QHBoxLayout, QLayout, QPushButton, QVBoxLayout, QWidget

from . import homegrid, logo, theme, tiles
from .i18n import tr
from .ui_common import QLabel, QPushButton, label

_cache: dict[tuple, tuple] = {}


def scaled_plane(w: int, h: int, ratio: float):
    """(самолёт Thunderbirds по размеру области, красный и синий «призраки» для глитча); рисует tools/make_art.py."""
    key = (w, h, ratio)
    if key not in _cache:
        src = _cache.setdefault("src", (QPixmap(str(logo.ASSETS / "plane_tb.png")),))[0]
        pm = src.scaled(int(w * ratio), int(h * ratio), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        pm.setDevicePixelRatio(ratio)
        ghosts = []
        for color in ("#ff2a3c", "#2a7bff"):
            g = QPixmap(pm)
            q = QPainter(g)
            q.setCompositionMode(QPainter.CompositionMode_SourceIn)
            q.fillRect(g.rect(), QColor(color))
            q.end()
            ghosts.append(g)
        for old in [k for k in _cache if k != "src"][:-3]:
            del _cache[old]
        _cache[key] = (pm, *ghosts)
    return _cache[key]


def draw_plane(p: QPainter, area: QRectF, opacity: float = 1.0, strips=()) -> None:
    """Вписывает самолёт в область; strips — [(верх 0..1, высота 0..1, сдвиг px)] для кадра глитча."""
    if area.width() < 10 or area.height() < 10:
        return
    pm, red, blue = scaled_plane(int(area.width()), int(area.height()), p.device().devicePixelRatioF())
    size = QSizeF(pm.width() / pm.devicePixelRatio(), pm.height() / pm.devicePixelRatio())
    at = QPointF(area.center().x() - size.width() / 2, area.center().y() - size.height() / 2)
    p.save()
    p.setOpacity(opacity)
    if not strips:
        p.drawPixmap(at, pm)
    else:
        cut = QRegion(QRectF(at, size).adjusted(-60, 0, 60, 0).toRect())
        bands = []
        for top, height, dx in strips:
            r = QRectF(at.x() - 60, at.y() + size.height() * top, size.width() + 120, max(2.0, size.height() * height)).toRect()
            cut -= QRegion(r)
            bands.append((r, dx))
        p.setClipRegion(cut)
        p.drawPixmap(at, pm)
        for r, dx in bands:
            p.setClipRect(r)
            p.setOpacity(opacity * 0.55)
            p.drawPixmap(at + QPointF(dx * 1.7, 0), red)
            p.drawPixmap(at + QPointF(dx * 0.3, 0), blue)
            p.setOpacity(opacity)
            p.drawPixmap(at + QPointF(dx, 0), pm)
    p.restore()


def soft_shadow(p: QPainter, rect: QRectF, radius: float) -> None:
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 4 if theme.NAME == "light" else 16))
    for i in range(1, 8):
        p.drawRoundedRect(rect.adjusted(-i, -i + 5, i, i + 5), radius + i, radius + i)
    p.restore()


class Sidebar(QFrame):
    """Меню разделов; чёрная «таблетка» плавно переезжает на выбранный пункт."""
    picked = Signal(str)

    def __init__(self, items, footer: list[QWidget]):
        super().__init__()
        self.setObjectName("side")
        self.setFixedWidth(196)
        self.buttons: dict[str, QPushButton] = {}
        self.glyphs: dict[str, str] = {}
        self.current = ""
        self.pill = QRectF()
        self.anim = QVariantAnimation(self, duration=300)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self._slide)
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 16, 12, 12)
        v.setSpacing(4)
        head = QHBoxLayout()
        head.setSpacing(9)
        mark = QLabel()
        self.mark = mark
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label("Aptimizer", "brand"))
        names.addWidget(label("by Apache", "muted"))
        head.addWidget(mark)
        head.addLayout(names, 1)
        v.addLayout(head)
        v.addSpacing(18)
        for key, glyph, text in items:
            b = QPushButton(text)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIconSize(QSize(18, 18))
            b.clicked.connect(lambda _=False, k=key: self.picked.emit(k))
            self.buttons[key], self.glyphs[key] = b, glyph
            v.addWidget(b)
        v.addStretch()
        for w in footer:
            v.addWidget(w)
        self.retheme()

    def retheme(self) -> None:
        self.mark.setPixmap(logo.anarchy(38, self.devicePixelRatioF(), theme.C["strong"]))
        for key, b in self.buttons.items():
            b.setIcon(theme.icon(self.glyphs[key]))
        self.update()

    def select(self, key: str) -> None:
        if key == self.current:
            return
        self.current = key
        self.anim.stop()
        if self.isVisible() and not self.pill.isNull():
            self.anim.setStartValue(self.pill)
            self.anim.setEndValue(QRectF(self.buttons[key].geometry()))
            self.anim.start()
        else:
            self._snap()

    def _mark(self) -> None:
        """Белый текст — у той кнопки, над которой сейчас «таблетка»."""
        y = self.pill.center().y()
        for b in self.buttons.values():
            b.setChecked(b.geometry().top() <= y <= b.geometry().bottom() + 4)

    def _snap(self) -> None:
        if self.current:
            self._slide(QRectF(self.buttons[self.current].geometry()))

    def _slide(self, rect) -> None:
        self.pill = rect
        self._mark()
        self.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.layout().activate()
        self._snap()

    def showEvent(self, e):
        super().showEvent(e)
        self.layout().activate()
        self._snap()

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r, radius = self.pill, self.pill.height() / 2
        if theme.NAME == "dark":
            p.setBrush(Qt.NoBrush)
            for i in range(6, 0, -1):                     # матовое свечение
                p.setPen(QPen(QColor(255, 255, 255, 7), i * 2.4))
                p.drawRoundedRect(r, radius, radius)
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0, QColor(theme.C["accent_hi"]))
        g.setColorAt(0.55, QColor(theme.C["accent"]))
        g.setColorAt(1, QColor(theme.C["accent_lo"]))
        p.setPen(QPen(QColor(255, 255, 255, 190), 1))
        p.setBrush(g)
        p.drawRoundedRect(r, radius, radius)


MIN_COLUMNS, MAX_COLUMNS = 8, 11
CELL = 76


class HomeBar(QAbstractButton):
    """Полоска внизу, как на iPhone: нажатие возвращает на главную."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(220, 24)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover)
        self.setToolTip(tr("На главную (Alt+Home)"))
        self.setAccessibleName(tr("На главную (Alt+Home)"))
        self.setShortcut("Alt+Home")

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        hot = self.underMouse() or self.hasFocus()
        w, h = (160, 7) if hot else (134, 5)
        color = QColor(theme.C["strong"])
        color.setAlpha(255 if hot else 170)
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        y = (self.height() - h) / 2 + (1 if self.isDown() else 0)
        p.drawRoundedRect(QRectF((self.width() - w) / 2, y, w, h), h / 2, h / 2)


class Home(QWidget):
    """Главная, как экран iPhone: самолёт с глитчем вместо обоев, значки приложений поверх него."""
    opened = Signal(str, object)
    opened_ic = Signal()

    def __init__(self, groups, cfg):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(2, 0, 2, 4)
        self.hero = label("DCS\nAptimizer", "hero")
        v.addWidget(self.hero, 0, Qt.AlignLeft)
        self.ic = QPushButton("Integrity check: …")
        self.ic.setObjectName("chip")
        self.ic.setCursor(Qt.PointingHandCursor)
        self.ic.setFixedHeight(34)
        self.ic.clicked.connect(self.opened_ic.emit)
        self.ic_state = "unknown"
        v.addSpacing(6)
        v.addWidget(self.ic, 0, Qt.AlignLeft)
        v.addStretch()
        self.panel = QWidget()                           # без подложки: значки лежат прямо на самолёте
        self.grid = QGridLayout(self.panel)
        self.grid.setContentsMargins(4, 0, 4, 8)
        self.grid.setHorizontalSpacing(0)
        self.grid.setVerticalSpacing(10)
        self.grid.setSizeConstraint(QLayout.SetNoConstraint)     # число колонок не должно мешать сужать окно
        self.panel.setMinimumWidth(MIN_COLUMNS * CELL + 8)
        self.cfg, self.groups, self.columns = cfg, groups, MIN_COLUMNS
        self.order = homegrid.arrange(groups, cfg.home_order)
        self.drag = homegrid.DragSort(self)
        self.tiles = {}
        for _title, _cols, items in groups:
            for key, glyph, name, hint in items:
                tile = tiles.GlassTile(glyph, name, hint, size=56, width=CELL)
                tile.setProperty("app", key)
                tile.installEventFilter(self.drag)
                tile.clicked.connect(lambda _=False, k=key, w=tile: self.opened.emit(k, w))
                self.tiles[key] = tile
        self.place()
        self.panel.setContextMenuPolicy(Qt.CustomContextMenu)
        self.panel.customContextMenuRequested.connect(lambda p: homegrid.reset_menu(self, self.panel.mapToGlobal(p)))
        self.panel.setToolTip(tr("Значки можно переставлять мышью; правая кнопка — вернуть как было."))
        v.addWidget(self.panel)
        # глитч: редкая короткая вспышка; не крутится, пока окно не активно или запущена DCS
        self.calm = False
        self.strips: list = []
        self.frames = 0
        self.wait = QTimer(self, singleShot=True, timeout=self._burst)
        self.step = QTimer(self, interval=45, timeout=self._frame)

    # ---- порядок значков
    def place(self):
        while self.grid.count():
            self.grid.takeAt(0)
        for column in range(MAX_COLUMNS):
            used = column < self.columns
            self.grid.setColumnMinimumWidth(column, CELL if used else 0)
            self.grid.setColumnStretch(column, 1 if used else 0)
        for i, key in enumerate(self.order):
            self.grid.addWidget(self.tiles[key], i // self.columns, i % self.columns)
        rows = (len(self.order) + self.columns - 1) // self.columns
        self.panel.setFixedHeight(rows * 92 + (rows - 1) * 10 + 8)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        columns = max(MIN_COLUMNS, min(MAX_COLUMNS, self.width() // 94))
        if columns != self.columns:
            self.columns = columns
            self.place()

    def drop(self, key, pos):
        """pos — глобальная точка, где отпустили значок."""
        if not self.panel.rect().contains(self.panel.mapFromGlobal(pos)):
            return
        for other, tile in self.tiles.items():
            if other != key and tile.rect().contains(tile.mapFromGlobal(pos)):
                if homegrid.move(self.order, key, self.order.index(other)):
                    self.place()
                    self.save_order()
                return

    def reset_order(self):
        self.order = homegrid.arrange(self.groups, {})
        self.place()
        self.save_order()

    def save_order(self):
        self.cfg.home_order = {"all": list(self.order)}
        self.cfg.save()
        self.update()

    def _burst(self):
        if self.calm or not self.isVisible() or not self.window().isActiveWindow():
            self.wait.start(1500)
            return
        self.frames = random.randint(5, 9)
        self.step.start()

    def _frame(self):
        self.frames -= 1
        if self.frames <= 0:
            self.strips = []
            self.step.stop()
            self.wait.start(random.randint(2200, 4800))
        else:
            self.strips = [(random.random() * 0.94, random.uniform(0.008, 0.08), random.choice((-1, 1)) * random.uniform(5, 26))
                           for _ in range(random.randint(2, 6))]
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        self.wait.start(700)

    def hideEvent(self, e):
        self.wait.stop()
        self.step.stop()
        self.strips = []
        super().hideEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        # самолёт во весь экран, чуть приглушён, чтобы значки читались
        draw_plane(p, QRectF(0, 30, self.width(), self.height() - 40), 0.72 if theme.NAME == "dark" else 0.6, self.strips)

    def set_ic(self, state: str) -> None:
        self.ic_state = state
        text = {"ok": "IC: пройдёте (оценка)", "warn": "IC: есть риск", "bad": "IC: не пройдёте (оценка)",
                "unknown": "IC: неизвестно"}[state]
        self.ic.setText("●  " + tr(text))
        color = theme.C[{"ok": "ok", "warn": "warn", "bad": "bad", "unknown": "idle"}[state]]
        self.ic.setStyleSheet(f"color: {color}; font-weight: 600; padding: 4px 14px;")

    def retheme(self) -> None:
        self.set_ic(self.ic_state)
        self.update()


def paint_background(p: QPainter, size: QSize, plane_alpha: float = 0.0) -> None:
    g = QLinearGradient(0, 0, size.width(), size.height())
    g.setColorAt(0, QColor(theme.C["bg1"]))
    g.setColorAt(1, QColor(theme.C["bg2"]))
    p.fillRect(QRect(QPoint(0, 0), size), g)
    if plane_alpha > 0:                # на рабочих страницах самолёт едва виден за стеклом, в пределах панели
        draw_plane(p, QRectF(250, 100, size.width() - 310, size.height() - 160), 0.09 * plane_alpha)


def paint_panel(p: QPainter, rect: QRectF, opacity: float = 1.0) -> None:
    """Матовая панель под рабочей страницей."""
    p.save()
    p.setOpacity(opacity)
    soft_shadow(p, rect, 26)
    p.setRenderHint(QPainter.Antialiasing)
    fill = QColor(theme.C["panel1"])
    fill.setAlpha(228)
    p.setPen(QColor(255, 255, 255, 255 if theme.NAME == "light" else 28))
    p.setBrush(fill)
    p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 26, 26)
    p.restore()


def snapshot(widget: QWidget) -> QPixmap:
    """Снимок страницы без фона окна: его рисует сама анимация."""
    ratio = widget.devicePixelRatioF()
    pm = QPixmap(widget.size() * ratio)
    pm.setDevicePixelRatio(ratio)
    pm.fill(Qt.transparent)
    # явно QWidget.render: у некоторых страниц есть свой метод render()
    QWidget.render(widget, pm, QPoint(), QRegion(), QWidget.DrawChildren)
    return pm


class Transition(QWidget):
    """Открытие раздела: старый экран гаснет, новый вырастает из нажатой строки.

    Анимируются готовые снимки, поэтому плавность не зависит от тяжести страницы.
    """

    def __init__(self, window: QWidget):
        super().__init__(window)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.anim = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=340)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self._tick)
        self.anim.finished.connect(self.hide)
        self.t = 0.0
        self.old = self.new = None
        self.hide()

    def play(self, old, new, origin: QRect | None) -> None:
        """old/new: (снимок, область в окне, есть ли панель)."""
        self.anim.stop()
        self.old, self.new, self.origin, self.t = old, new, origin, 0.0
        self.setGeometry(self.window().rect())
        self.raise_()
        self.show()
        self.anim.start()

    def stop(self) -> None:
        self.anim.stop()
        self.hide()

    def _tick(self, t) -> None:
        self.t = t
        self.update()

    def paintEvent(self, _):
        t = self.t
        (old_pm, old_rect, old_panel), (new_pm, new_rect, new_panel) = self.old, self.new
        area = old_rect.united(new_rect).adjusted(-10, -10, 10, 14)
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.setClipRect(area)                  # меню и шапка остаются живыми
        ease = min(1.0, t * 1.6)
        paint_background(p, self.size(), (1.0 if old_panel else 0.0) * (1 - ease) + (1.0 if new_panel else 0.0) * ease)

        fade = max(0.0, 1.0 - t * 2.2)
        if old_panel and not new_panel:
            paint_panel(p, QRectF(old_rect), fade)
        p.setOpacity(fade)
        p.drawPixmap(old_rect.topLeft(), old_pm)
        p.setOpacity(1)

        target = QRectF(new_rect)
        if self.origin is None:
            start = target.adjusted(10, 22, -10, 22)
        else:
            start = QRectF(self.origin)
        rect = QRectF(start.x() + (target.x() - start.x()) * t, start.y() + (target.y() - start.y()) * t,
                      start.width() + (target.width() - start.width()) * t,
                      start.height() + (target.height() - start.height()) * t)
        if new_panel:
            if old_panel:                    # панель остаётся на месте, меняется только содержимое
                paint_panel(p, QRectF(new_rect))
                rect = target if self.origin is None else rect
            else:
                paint_panel(p, rect, min(1.0, 0.35 + t * 1.3))
        p.setOpacity(max(0.0, min(1.0, (t - 0.2) / 0.65)))
        scale = rect.width() / target.width()
        p.translate(rect.topLeft())
        p.scale(scale, scale)
        p.setClipRect(QRectF(0, 0, target.width(), rect.height() / scale), Qt.IntersectClip)
        p.drawPixmap(0, 0, new_pm)
