"""Оформление: две темы рабочих страниц (тёмная и светлая), QSS и нарисованные значки."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap

from .core.config import data_dir

THEMES = {
    "dark": {
        "bg1": "#2a2b2f", "bg2": "#1b1c1f",
        "panel1": "#303136", "panel2": "#26272b",
        "card1": "#35363b", "card2": "#2b2c30", "card_hover": "#3a3b41",
        "edge_hi": "#4a4b52", "edge_lo": "#141517",
        "inset1": "#1b1c1f", "inset2": "#242529",
        "btn1": "#404146", "btn2": "#2d2e32", "btn_hover": "#494a50",
        "text": "#e3e1de", "strong": "#ffffff", "muted": "#94928f",
        "accent": "#c4603a", "accent_hi": "#da7a50", "accent_lo": "#96421f", "on_accent": "#ffffff",
        "off_bg": "#303135", "off_text": "#66666a",
        "ok": "#58b877", "warn": "#dfa04a", "idle": "#6b6a68",
    },
    "light": {
        "bg1": "#f1f1f0", "bg2": "#dededd",
        "panel1": "#ffffff", "panel2": "#f6f6f5",
        "card1": "#ffffff", "card2": "#f7f7f6", "card_hover": "#ffffff",
        "edge_hi": "#ffffff", "edge_lo": "#d2d2d0",
        "inset1": "#e6e6e5", "inset2": "#efefee",
        "btn1": "#ffffff", "btn2": "#f0f0ef", "btn_hover": "#ffffff",
        "text": "#1c1c1d", "strong": "#0a0a0b", "muted": "#77777a",
        "accent": "#111113", "accent_hi": "#38383b", "accent_lo": "#000000", "on_accent": "#ffffff",
        "off_bg": "#ececeb", "off_text": "#a9a9ab",
        "ok": "#2f8f55", "warn": "#a86a10", "idle": "#9a9a9d",
    },
}

C: dict[str, str] = dict(THEMES["dark"])
NAME = "dark"


def _grad(a: str, b: str) -> str:
    return f"qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {C[a]}, stop:1 {C[b]})"


def _pen(color: str, width: float) -> QPen:
    return QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def _canvas(size: int) -> tuple[QPixmap, QPainter]:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    return pm, p


def _asset(name: str, color: str, points: list[tuple[float, float]]) -> str:
    """Галочка / стрелка для QSS: Qt берёт их только из файла, поэтому рисуем в папку данных."""
    folder = data_dir() / "ui"
    folder.mkdir(exist_ok=True)
    f = folder / f"{name}_{NAME}.png"
    pm, p = _canvas(36)
    p.setPen(_pen(color, 4.5))
    path = QPainterPath(QPointF(*points[0]))
    for pt in points[1:]:
        path.lineTo(QPointF(*pt))
    p.drawPath(path)
    p.end()
    pm.save(str(f), "PNG")
    return f.as_posix()


# ---------------------------------------------------------------- значки навигации (сетка 24x24)
def _draw(p: QPainter, key: str) -> None:
    def line(*xy):
        for i in range(0, len(xy) - 2, 2):
            p.drawLine(QPointF(xy[i], xy[i + 1]), QPointF(xy[i + 2], xy[i + 3]))

    def circle(x, y, r):
        p.drawEllipse(QPointF(x, y), r, r)

    def rect(x, y, w, h, r=2.5):
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    if key == "clean":          # корзина
        line(4, 7, 20, 7)
        line(9, 7, 9, 4, 15, 4, 15, 7)
        line(6, 7, 7, 20, 17, 20, 18, 7)
        line(10, 11, 10, 16)
        line(14, 11, 14, 16)
    elif key == "mods":         # слои
        line(12, 3, 21, 8, 12, 13, 3, 8, 12, 3)
        line(3, 12.5, 12, 17.5, 21, 12.5)
        line(3, 17, 12, 22, 21, 17)
    elif key == "controls":     # геймпад
        rect(2.5, 7, 19, 11, 5.5)
        line(6, 12.5, 10, 12.5)
        line(8, 10.5, 8, 14.5)
        circle(15.5, 11, 0.6)
        circle(17.5, 14, 0.6)
    elif key == "presets":      # ползунки
        for y, x in ((6, 15), (12, 8), (18, 13)):
            line(3, y, x - 2.5, y)
            line(x + 2.5, y, 21, y)
            circle(x, y, 2.5)
    elif key == "game":         # молния
        line(13, 2.5, 5, 13.5, 11, 13.5, 10.5, 21.5, 19, 10, 13, 10, 13, 2.5)
    elif key == "dlss":         # чип
        rect(6, 6, 12, 12)
        rect(9.5, 9.5, 5, 5, 1)
        for t in (9, 15):
            line(t, 2.5, t, 6)
            line(t, 18, t, 21.5)
            line(2.5, t, 6, t)
            line(18, t, 21.5, t)
    elif key == "diag":         # пульс
        line(2.5, 12.5, 7, 12.5, 10, 5, 14, 19, 17, 12.5, 21.5, 12.5)
    elif key == "ai":           # искры
        for cx, cy, r in ((10, 13, 7.5), (18, 6, 3.5)):
            path = QPainterPath(QPointF(cx, cy - r))
            for x, y in ((cx + r, cy), (cx, cy + r), (cx - r, cy), (cx, cy - r)):
                path.quadTo(QPointF(cx, cy), QPointF(x, y))
            p.drawPath(path)
    elif key == "hangar":       # ангар
        path = QPainterPath(QPointF(3, 21))
        path.lineTo(3, 12)
        path.cubicTo(3, 0.5, 21, 0.5, 21, 12)
        path.lineTo(21, 21)
        p.drawPath(path)
        line(2, 21, 22, 21)
        line(12, 10, 12, 19)
        line(7, 16, 12, 13.5, 17, 16)
        line(9.5, 19, 12, 18, 14.5, 19)
    elif key == "trouble":      # лупа
        circle(10.5, 10.5, 7)
        line(15.8, 15.8, 21, 21)
        line(10.5, 7, 10.5, 11.5)
        circle(10.5, 14, 0.5)
    elif key == "home":         # домик
        line(3, 11, 12, 3.5, 21, 11)
        line(5.5, 9.5, 5.5, 20.5, 18.5, 20.5, 18.5, 9.5)
        line(10, 20.5, 10, 14, 14, 14, 14, 20.5)
    elif key == "phone":        # смартфон
        p.drawRoundedRect(QRectF(6.5, 2.5, 11, 19), 2.5, 2.5)
        line(10.5, 18.5, 13.5, 18.5)
    elif key == "bulb":         # лампочка
        circle(12, 9.5, 6)
        line(9.5, 18, 14.5, 18)
        line(10.5, 21, 13.5, 21)
    elif key == "settings":     # шестерёнка
        circle(12, 12, 6.5)
        circle(12, 12, 2.5)
        for x1, y1, x2, y2 in ((12, 2.5, 12, 5.5), (12, 18.5, 12, 21.5), (2.5, 12, 5.5, 12), (18.5, 12, 21.5, 12),
                               (5.3, 5.3, 7.4, 7.4), (16.6, 16.6, 18.7, 18.7), (5.3, 18.7, 7.4, 16.6), (16.6, 7.4, 18.7, 5.3)):
            line(x1, y1, x2, y2)
    elif key == "dark":         # луна
        path = QPainterPath(QPointF(14, 3.5))
        path.cubicTo(3, 3, 0, 19, 11, 21)
        path.cubicTo(15, 21.5, 19, 19.5, 20.5, 15.5)
        path.cubicTo(12, 18, 8.5, 9, 14, 3.5)
        p.drawPath(path)
    elif key == "light":        # солнце
        circle(12, 12, 4.5)
        for x1, y1, x2, y2 in ((12, 2, 12, 4), (12, 20, 12, 22), (2, 12, 4, 12), (20, 12, 22, 12),
                               (5, 5, 6.4, 6.4), (17.6, 17.6, 19, 19), (5, 19, 6.4, 17.6), (17.6, 6.4, 19, 5)):
            line(x1, y1, x2, y2)


def _glyph(key: str, color: str) -> QPixmap:
    pm, p = _canvas(72)
    p.scale(3, 3)
    p.setPen(_pen(color, 1.7))
    p.setBrush(Qt.NoBrush)
    _draw(p, key)
    p.end()
    return pm


def icon(key: str, color: str | None = None) -> QIcon:
    """Обычное состояние — приглушённый цвет, выбранное (checked) — цвет на акценте."""
    ic = QIcon()
    ic.addPixmap(_glyph(key, color or C["muted"]), QIcon.Normal, QIcon.Off)
    ic.addPixmap(_glyph(key, C["on_accent"]), QIcon.Normal, QIcon.On)
    return ic


# ---------------------------------------------------------------- QSS
def _qss() -> str:
    check = _asset("check", C["on_accent"], [(8, 19), (15, 26), (28, 11)])
    arrow = _asset("arrow", C["muted"], [(9, 14), (18, 23), (27, 14)])
    bevel = f"border: 1px solid {C['edge_lo']}; border-top-color: {C['edge_hi']};"
    pressed = f"border: 1px solid {C['edge_lo']}; border-bottom-color: {C['edge_hi']};"
    accent = _grad("accent_hi", "accent")
    return f"""
* {{ font-family: 'Segoe UI'; font-size: 13px; color: {C['text']}; }}
QDialog, QMessageBox {{ background: {_grad('bg1', 'bg2')}; }}
QStackedWidget, QScrollArea, QWidget#viewport, QWidget#inner {{ background: transparent; border: none; }}
QLabel {{ background: transparent; }}

QFrame#glassbar {{ background: transparent; border: none; }}
QLabel#glasslogo {{ font-size: 17px; font-weight: 700; color: #ffffff; }}
QLabel#glasssub {{ font-size: 11px; color: #d5dbe6; }}
QLabel#glasstext {{ font-size: 12px; color: #e4e9f2; }}
QLabel#glasstitle {{ font-size: 22px; font-weight: 700; color: #ffffff; padding: 0 14px; }}
QPushButton#glass {{ color: #ffffff; font-weight: 600; background: rgba(255,255,255,38); border: 1px solid rgba(255,255,255,90); border-radius: 16px; padding: 7px 14px; }}
QPushButton#glass:hover {{ background: rgba(255,255,255,80); }}
QLabel#title {{ font-size: 28px; font-weight: 700; color: {C['strong']}; }}
QLabel#muted, QLabel#desc {{ color: {C['muted']}; font-size: 12px; }}
QLabel#section {{ color: {C['muted']}; font-size: 11px; font-weight: 700; margin-top: 10px; margin-left: 4px; }}
QLabel#warn {{ color: {C['warn']}; font-size: 12px; }}

QPushButton {{ min-height: 18px; padding: 7px 16px; border-radius: 16px; {bevel} background: {_grad('btn1', 'btn2')}; }}
QPushButton:hover {{ background: {C['btn_hover']}; }}
QPushButton:pressed {{ background: {_grad('inset1', 'inset2')}; {pressed} }}
QPushButton:disabled {{ color: {C['off_text']}; background: {C['off_bg']}; border-color: {C['off_bg']}; }}
QPushButton#primary {{ background: {accent}; color: {C['on_accent']}; font-weight: 600; padding: 9px 26px; border-radius: 18px;
    border: 1px solid {C['accent_lo']}; border-top-color: {C['accent_hi']}; }}
QPushButton#primary:hover {{ background: {C['accent_hi']}; }}
QPushButton#primary:pressed {{ background: {C['accent_lo']}; }}
QPushButton#primary:disabled {{ background: {C['off_bg']}; color: {C['off_text']}; border-color: {C['off_bg']}; }}
QPushButton#icon {{ padding: 7px 0; }}

QFrame#segbar {{ background: {_grad('inset1', 'inset2')}; {pressed} border-radius: 19px; }}
QPushButton#seg {{ background: transparent; border: 1px solid transparent; border-radius: 15px; padding: 5px 16px; color: {C['muted']}; }}
QPushButton#seg:hover {{ color: {C['text']}; }}
QPushButton#seg:checked {{ background: {accent}; color: {C['on_accent']}; border-color: {C['accent_lo']}; border-top-color: {C['accent_hi']}; }}

QFrame#row {{ background: {_grad('card1', 'card2')}; {bevel} border-radius: 16px; }}
QFrame#row:hover {{ background: {C['card_hover']}; }}
QFrame#row QLabel, QFrame#row QCheckBox {{ background: transparent; }}

QCheckBox {{ spacing: 9px; background: transparent; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 6px; border: 1px solid {C['idle']}; background: {_grad('inset1', 'inset2')}; }}
QCheckBox::indicator:checked {{ background: {accent}; border: 1px solid {C['accent_lo']}; image: url("{check}"); }}
QCheckBox::indicator:disabled {{ background: {C['off_bg']}; }}

QLineEdit, QComboBox {{ min-height: 18px; background: {_grad('inset1', 'inset2')}; {pressed} border-radius: 12px; padding: 7px 12px;
    selection-background-color: {C['accent']}; selection-color: {C['on_accent']}; }}
QLineEdit:focus, QComboBox:focus {{ border: 1px solid {C['accent']}; }}
QComboBox QLineEdit {{ background: transparent; border: none; padding: 0; min-height: 0; }}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox::down-arrow {{ image: url("{arrow}"); width: 13px; height: 13px; }}
QComboBox QAbstractItemView {{ background: {C['card2']}; border: 1px solid {C['edge_lo']}; padding: 4px; outline: none;
    selection-background-color: {C['accent']}; selection-color: {C['on_accent']}; }}

QProgressBar {{ background: {C['inset1']}; {pressed} border-radius: 5px; min-height: 8px; max-height: 8px; color: transparent; }}
QProgressBar::chunk {{ background: {accent}; border-radius: 4px; }}

QScrollBar:vertical {{ background: transparent; width: 9px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {C['btn1'] if NAME == 'dark' else C['edge_lo']}; border-radius: 4px; min-height: 36px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QMenu {{ background: {C['card2']}; border: 1px solid {C['edge_lo']}; padding: 5px; }}
QMenu::item {{ padding: 7px 18px; border-radius: 8px; }}
QMenu::item:selected {{ background: {C['accent']}; color: {C['on_accent']}; }}
QToolTip {{ background: {C['card1']}; color: {C['text']}; border: 1px solid {C['accent']}; padding: 5px 8px; }}
QTextBrowser, QPlainTextEdit {{ background: {_grad('inset1', 'inset2')}; {pressed} border-radius: 16px; padding: 10px;
    selection-background-color: {C['accent']}; selection-color: {C['on_accent']}; }}
"""


def apply(app, name: str) -> None:
    global NAME
    NAME = name if name in THEMES else "dark"
    C.clear()
    C.update(THEMES[NAME])
    # заголовок окна и системные диалоги — в тон теме
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark if NAME == "dark" else Qt.ColorScheme.Light)
    pal = QPalette()
    for role, key in ((QPalette.Window, "bg2"), (QPalette.Base, "inset2"), (QPalette.Button, "btn2"),
                      (QPalette.Text, "text"), (QPalette.WindowText, "text"), (QPalette.ButtonText, "text"),
                      (QPalette.PlaceholderText, "muted"), (QPalette.Highlight, "accent"),
                      (QPalette.HighlightedText, "on_accent"), (QPalette.Link, "warn")):
        pal.setColor(role, QColor(C[key]))
    app.setPalette(pal)
    app.setStyleSheet(_qss())
