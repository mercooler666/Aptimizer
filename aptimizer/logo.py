"""Значок приложения (F-15) и флаги переключателя языка."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap

ASSETS = Path(__file__).resolve().parent / "assets"


def icon() -> QIcon:
    return QIcon(str(ASSETS / "icon.png"))


def flag(country: str) -> QIcon:
    """Флаг для переключателя языка: 'ua' или 'ru' (эмодзи-флагов в Windows нет)."""
    stripes = {"ua": ("#0057b7", "#ffd700"), "ru": ("#ffffff", "#0039a6", "#d52b1e")}[country]
    pm = QPixmap(60, 40)
    p = QPainter(pm)
    h = 40 / len(stripes)
    for i, c in enumerate(stripes):
        p.fillRect(QRectF(0, i * h, 60, h + 1), QColor(c))
    p.end()
    return QIcon(pm)
