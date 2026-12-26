"""Главная: значки приложений можно переставлять мышью. Здесь порядок и само перетаскивание."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtWidgets import QApplication, QGraphicsOpacityEffect, QLabel, QMenu

from .i18n import tr

def arrange(groups, saved: dict) -> list[str]:
    """Ключи приложений одним списком с учётом сохранённого порядка: новые встают в конец, исчезнувшие забываются."""
    known = [key for _title, _cols, items in groups for key, *_ in items]
    keys = saved.get("all")
    if not isinstance(keys, list):                       # порядок, сохранённый ещё по группам
        keys = [k for title, _cols, _items in groups if isinstance(saved.get(title), list) for k in saved[title]]
    order = [k for k in dict.fromkeys(k for k in keys if isinstance(k, str)) if k in known]
    return order + [k for k in known if k not in order]


def move(order: list[str], key: str, index: int) -> bool:
    """Ставит key на место index, остальные сдвигаются."""
    if key not in order or order.index(key) == index:
        return False
    order.remove(key)
    order.insert(index, key)
    return True


class DragSort(QObject):
    """Фильтр событий значков: короткое нажатие открывает приложение, протяжка — переносит значок."""

    def __init__(self, home):
        super().__init__(home)
        self.home, self.key, self.start, self.ghost = home, None, QPoint(), None

    def eventFilter(self, tile, e):
        kind = e.type()
        if kind == QEvent.MouseButtonPress and e.button() == Qt.LeftButton:
            self.key, self.start = tile.property("app"), e.globalPosition().toPoint()
        elif kind == QEvent.MouseMove and self.key and e.buttons() & Qt.LeftButton:
            pos = e.globalPosition().toPoint()
            if self.ghost is None and (pos - self.start).manhattanLength() < QApplication.startDragDistance():
                return False
            if self.ghost is None:
                self.lift(tile)
            self.ghost.move(self.home.mapFromGlobal(pos) - QPoint(self.ghost.width() // 2, 30))
            return True
        elif kind == QEvent.MouseButtonRelease and e.button() == Qt.LeftButton:
            key, self.key = self.key, None
            if self.ghost is not None:
                self.ghost.deleteLater()
                self.ghost = None
                tile.setGraphicsEffect(None)
                tile.setDown(False)                         # без этого отпускание считалось бы щелчком
                self.home.drop(key, e.globalPosition().toPoint())
                return True
        return False

    def lift(self, tile):
        self.ghost = QLabel(self.home)
        self.ghost.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.ghost.setStyleSheet("background: transparent;")
        self.ghost.setPixmap(tile.grab())
        self.ghost.resize(tile.size())
        self.ghost.show()
        self.ghost.raise_()
        dim = QGraphicsOpacityEffect(tile)
        dim.setOpacity(0.25)
        tile.setGraphicsEffect(dim)


def reset_menu(home, pos: QPoint) -> None:
    menu = QMenu(home)
    menu.addAction(tr("Вернуть стандартное расположение значков"), home.reset_order)
    menu.exec(pos)
