"""Мониторинг ПК в стиле cyberpunk: неоновые панели, графики и все параметры. Опрос и анимация — только при открытой странице."""
from __future__ import annotations

from collections import deque

from PySide6.QtGui import QFont, QGuiApplication, QLinearGradient, QPen, QPolygonF
from PySide6.QtCore import QPointF

from .core import monitor
from .ui_common import *  # noqa: F403

GB = 1024 ** 3
BG, PANEL = QColor("#07050f"), QColor("#0e0a1c")
CYAN, PINK, YELLOW, RED = QColor("#00f0ff"), QColor("#ff2a6d"), QColor("#fcee0a"), QColor("#ff3b3b")
TEXT, DIM = QColor("#e8faff"), QColor("#7f8db3")
GAP, HISTORY = 12, 60


def alpha(c: QColor, a: int) -> QColor:
    c = QColor(c)
    c.setAlpha(a)
    return c


class Board(QWidget):
    """Всё табло рисуется целиком: панели в две колонки, в узком окне — в одну."""

    def __init__(self):
        super().__init__()
        self.data: dict = {}
        self.shown: dict[str, float] = {}
        self.history = {k: deque([0.0] * HISTORY, maxlen=HISTORY) for k in ("cpu", "gpu", "ram", "down", "up")}
        self.phase = 0.0
        self.setMinimumWidth(360)
        self.setAccessibleName(tr("Мониторинг"))

    def feed(self, d: dict):
        self.data = d
        gpu = d["gpu"] or {}
        for key, value in (("cpu", d["cpu"]), ("gpu", gpu.get("load", 0)), ("ram", d["ram"]),
                           ("down", d["down"] / 1e6), ("up", d["up"] / 1e6)):
            self.history[key].append(float(value))
        self.setAccessibleDescription(f"CPU {d['cpu']:.0f}%, RAM {d['ram']:.0f}%, GPU {gpu.get('load', '—')}%")
        self.setMinimumHeight(sum(self._heights(self.width())) // (2 if self.width() >= 640 else 1) + 60)
        self.update()

    def step(self):
        self.phase = (self.phase + 1.6) % 1000
        gpu = self.data.get("gpu") or {}
        targets = {f"c{i}": v for i, v in enumerate(self.data.get("per_core", []))}
        targets.update(cpu=self.data.get("cpu", 0), gpu=gpu.get("load", 0), ram=self.data.get("ram", 0),
                       vram=100 * gpu.get("used", 0) / gpu["total"] if gpu.get("total") else 0)
        for key, value in targets.items():
            self.shown[key] = self.shown.get(key, 0.0) + (value - self.shown.get(key, 0.0)) * 0.14
        self.update()

    # ---------- примитивы ----------
    def _text(self, p, x, y, w, text, size=12, color=TEXT, bold=False, right=False):
        f = QFont("Consolas")
        f.setPixelSize(size)
        f.setBold(bold)
        p.setFont(f)
        p.setPen(color)
        text = p.fontMetrics().elidedText(str(text), Qt.ElideRight, int(w))
        p.drawText(QRectF(x, y, w, size + 6), (Qt.AlignRight if right else Qt.AlignLeft) | Qt.AlignVCenter, text)

    def _panel(self, p, r: QRectF, title: str, accent: QColor):
        cut = 16
        shape = QPolygonF([QPointF(r.left(), r.top()), QPointF(r.right() - cut, r.top()), QPointF(r.right(), r.top() + cut),
                           QPointF(r.right(), r.bottom()), QPointF(r.left() + cut, r.bottom()), QPointF(r.left(), r.bottom() - cut)])
        for width, a in ((7, 22), (3, 45)):
            p.setPen(QPen(alpha(accent, a), width))
            p.setBrush(Qt.NoBrush)
            p.drawPolygon(shape)
        p.setPen(QPen(alpha(accent, 170), 1))
        p.setBrush(PANEL)
        p.drawPolygon(shape)
        p.fillRect(QRectF(r.left(), r.top(), 4, 26), accent)
        self._text(p, r.left() + 14, r.top() + 5, r.width() - 40, "// " + tr(title).upper(), 13, accent, True)

    def _bar(self, p, x, y, w, percent, color, height=10, cells=32):
        step = w / cells
        lit = round(cells * max(0, min(percent, 100)) / 100)
        for i in range(cells):
            c = (RED if i >= cells * 0.88 else color) if i < lit else alpha(color, 30)
            p.fillRect(QRectF(x + i * step, y, max(step - 2, 1), height), c)

    def _graph(self, p, r: QRectF, values, color, top=100.0):
        p.setPen(QPen(alpha(color, 30), 1))
        for i in range(5):
            y = r.top() + r.height() * i / 4
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
        points = [QPointF(r.left() + r.width() * i / (HISTORY - 1), r.bottom() - r.height() * min(v / top, 1))
                  for i, v in enumerate(values)]
        fill = QLinearGradient(0, r.top(), 0, r.bottom())
        fill.setColorAt(0, alpha(color, 90))
        fill.setColorAt(1, alpha(color, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(fill)
        p.drawPolygon(QPolygonF([QPointF(r.left(), r.bottom()), *points, QPointF(r.right(), r.bottom())]))
        p.setBrush(Qt.NoBrush)
        for width, a in ((5, 45), (1.6, 255)):
            p.setPen(QPen(alpha(color, a), width))
            p.drawPolyline(QPolygonF(points))

    def _rows(self, p, x, y, w, rows, step=19):
        for name, value in rows:
            self._text(p, x, y, w * 0.5, tr(name), 12, DIM)
            self._text(p, x + w * 0.3 if len(str(value)) > 24 else x + w * 0.5, y, w * 0.7 if len(str(value)) > 24 else w * 0.5, value, 12, TEXT, right=True)
            y += step
        return y

    # ---------- панели ----------
    def _cpu(self, p, r, d):
        x, y, w = r.left() + 14, r.top() + 32, r.width() - 28
        self._text(p, x, y, w, d["info"]["cpu_name"], 12, DIM)
        self._text(p, x, y + 18, w * 0.4, f"{self.shown.get('cpu', 0):.0f}%", 40, CYAN, True)
        self._rows(p, x + w * 0.36, y + 24, w * 0.64, (("Частота", f"{d['mhz'] / 1000:.2f} GHz"),
                   ("Ядра / потоки", f"{d['info']['physical']} / {d['info']['threads']}")))
        cores = len(d["per_core"]) or 1
        step, base = w / cores, y + 118
        for i in range(cores):
            value = self.shown.get(f"c{i}", 0)
            p.fillRect(QRectF(x + i * step, base - 46, max(step - 2, 1), 46), alpha(CYAN, 26))
            p.fillRect(QRectF(x + i * step, base - 46 * value / 100, max(step - 2, 1), 46 * value / 100), RED if value > 88 else CYAN)
        self._graph(p, QRectF(x, base + 10, w, r.bottom() - base - 24), self.history["cpu"], CYAN)

    def _gpu(self, p, r, d):
        x, y, w = r.left() + 14, r.top() + 32, r.width() - 28
        g = d["gpu"]
        if not g:
            self._text(p, x, y, w, tr("Видеокарта NVIDIA не найдена"), 12, DIM)
            return
        self._text(p, x, y, w, g.get("name", ""), 12, DIM)
        self._text(p, x, y + 18, w * 0.4, f"{self.shown.get('gpu', 0):.0f}%", 40, PINK, True)
        temp = g.get("temp")
        self._text(p, x, y + 66, w * 0.4, "—" if temp is None else f"{temp} °C", 22,
                   RED if (temp or 0) > 82 else YELLOW, True)
        power = f"{g['power'] / 1000:.0f} W" + (f" / {g['limit'] / 1000:.0f} W" if "limit" in g else "") if "power" in g else "—"
        self._rows(p, x + w * 0.36, y + 24, w * 0.64, (
            ("Ядро", f"{g['clock']} MHz" if "clock" in g else "—"), ("Память", f"{g['mem_clock']} MHz" if "mem_clock" in g else "—"),
            ("Мощность", power), ("Вентилятор", f"{g['fan']}%" if "fan" in g else "—"), ("Драйвер", g.get("driver", "—"))))
        self._graph(p, QRectF(x, y + 128, w, r.bottom() - y - 142), self.history["gpu"], PINK)

    def _memory(self, p, r, d):
        x, y, w = r.left() + 14, r.top() + 32, r.width() - 28
        g = d["gpu"] or {}
        rows = [("Память", self.shown.get("ram", 0), f"{d['ram_used'] / GB:.1f} / {d['ram_total'] / GB:.0f} GB", YELLOW),
                ("Файл подкачки", 100 * d["swap_used"] / d["swap_total"] if d["swap_total"] else 0,
                 f"{d['swap_used'] / GB:.1f} / {d['swap_total'] / GB:.0f} GB", CYAN)]
        if g.get("total"):
            rows.insert(1, ("Видеопамять", self.shown.get("vram", 0), f"{g['used'] / GB:.1f} / {g['total'] / GB:.0f} GB", PINK))
        for name, percent, text, color in rows:
            self._text(p, x, y, w * 0.5, tr(name), 12, DIM)
            self._text(p, x + w * 0.4, y, w * 0.6, f"{text} · {percent:.0f}%", 12, TEXT, right=True)
            self._bar(p, x, y + 21, w, percent, color, 12)
            y += 42
        self._graph(p, QRectF(x, y + 4, w, r.bottom() - y - 18), self.history["ram"], YELLOW)

    def _network(self, p, r, d):
        x, y, w = r.left() + 14, r.top() + 32, r.width() - 28
        self._text(p, x, y, w / 2, f"↓ {d['down'] / 1e6:.2f} MB/s", 20, CYAN, True)
        self._text(p, x + w / 2, y, w / 2, f"↑ {d['up'] / 1e6:.2f} MB/s", 20, PINK, True, right=True)
        self._rows(p, x, y + 30, w, (("Принято с запуска ПК", f"{d['received'] / GB:.1f} GB"),
                                     ("Отправлено", f"{d['sent'] / GB:.1f} GB")))
        top = max(1.0, *self.history["down"], *self.history["up"])
        box = QRectF(x, y + 74, w, r.bottom() - y - 88)
        self._graph(p, box, self.history["down"], CYAN, top)
        self._graph(p, box, self.history["up"], PINK, top)

    def _storage(self, p, r, d):
        x, y, w = r.left() + 14, r.top() + 32, r.width() - 28
        for disk in d["disks"]:
            self._text(p, x, y, w * 0.3, disk["name"], 13, TEXT, True)
            self._text(p, x + w * 0.3, y, w * 0.7, tr("свободно {n} GB").format(n=f"{disk['free'] / GB:.0f}")
                       + f" / {disk['total'] / GB:.0f} GB", 12, DIM, right=True)
            self._bar(p, x, y + 20, w, disk["percent"], CYAN, 8)
            y += 36

    def _system(self, p, r, d):
        x, y, w = r.left() + 14, r.top() + 32, r.width() - 28
        up = int(d["uptime"])
        screens = ", ".join(f"{round(s.geometry().width() * s.devicePixelRatio())}×{round(s.geometry().height() * s.devicePixelRatio())}"
                            f" @{s.refreshRate():.0f}" for s in QGuiApplication.screens())
        y = self._rows(p, x, y, w, (
            ("Система", d["info"]["os"]), ("Плата", d["info"]["board"] or "—"), ("BIOS", d["info"]["bios"] or "—"),
            ("Мониторы", screens), ("Работает", f"{up // 86400}d {up % 86400 // 3600}h {up % 3600 // 60}m"),
            ("Процессов", d["processes"]), ("Память DCS", f"{d['dcs'] / GB:.1f} GB" if d["dcs"] else tr("DCS закрыт"))))
        self._text(p, x, y + 6, w, tr("Больше всего памяти"), 12, YELLOW, True)
        self._rows(p, x, y + 28, w, [(name, f"{size / GB:.2f} GB") for name, size in d["top"]])

    def _heights(self, width):
        disks = max(1, len(self.data.get("disks", [])))
        return [300, 300, 250, 250, max(100, 44 + disks * 36), 350]

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), BG)
        grid = alpha(CYAN, 14)
        for x in range(0, self.width(), 32):
            p.fillRect(x, 0, 1, self.height(), grid)
        for y in range(0, self.height(), 32):
            p.fillRect(0, y, self.width(), 1, grid)
        d = self.data
        if not d:
            self._text(p, 16, 16, self.width() - 32, tr("Считываю датчики…"), 14, CYAN, True)
            return
        columns = 2 if self.width() >= 640 else 1
        w = (self.width() - GAP * (columns + 1)) / columns
        tops = [float(GAP)] * columns
        panels = (("Процессор", CYAN, self._cpu), ("Видеокарта", PINK, self._gpu), ("Память", YELLOW, self._memory),
                  ("Сеть", CYAN, self._network), ("Диски", PINK, self._storage), ("Система", YELLOW, self._system))
        for (title, accent, draw), height in zip(panels, self._heights(self.width())):
            col = tops.index(min(tops))
            r = QRectF(GAP + col * (w + GAP), tops[col], w, height)
            self._panel(p, r, title, accent)
            draw(p, r, d)
            tops[col] += height + GAP
        if self.minimumHeight() != int(max(tops)):
            self.setMinimumHeight(int(max(tops)))
        scan = (self.phase * 3) % (self.height() + 120) - 60          # бегущая строка развёртки
        glow = QLinearGradient(0, scan - 40, 0, scan + 2)
        glow.setColorAt(0, alpha(CYAN, 0))
        glow.setColorAt(1, alpha(CYAN, 26))
        p.fillRect(QRectF(0, scan - 40, self.width(), 42), glow)


class MonitorPage(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.sampler: monitor.Sampler | None = None
        self.pending = False
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.addWidget(label("Мониторинг", "title"))
        v.addWidget(label("Температуру процессора Windows без драйвера не отдаёт.", "muted", True))
        self.board = Board()
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)
        sa.setWidget(self.board)
        v.addWidget(sa, 1)
        self.poll_timer = QTimer(self, interval=1000, timeout=self.request)
        self.anim = QTimer(self, interval=33, timeout=self.animate)

    def reload(self):
        self.request()

    def showEvent(self, e):
        super().showEvent(e)
        self.poll_timer.start()
        self.anim.start()

    def hideEvent(self, e):
        self.poll_timer.stop()
        self.anim.stop()
        super().hideEvent(e)

    def animate(self):
        if not self.window().isMinimized():
            self.board.step()

    def request(self):
        if self.pending or self.window().isMinimized():
            return
        self.pending = True
        game = str(self.cfg.game) if self.cfg.game else ""

        def work():
            if self.sampler is None:
                self.sampler = monitor.Sampler(game)
            return self.sampler.sample()
        run_async(work, self.show_sample)

    def show_sample(self, d, err):
        self.pending = False
        if d and not err:
            self.board.feed(d)
