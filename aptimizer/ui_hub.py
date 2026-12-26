"""Вкладка «Моды»: сетка приложений и страница Apache mods с массовой установкой и удалением."""
from __future__ import annotations

from . import tiles
from .core import cinecam, hangar, lights, mymods, smoke, sonicboom
from .core.config import backup_dir
from .ui_common import *  # noqa: F403

APPS = (("modsaved", "saved", "Saved Games Mods", "Что установлено: выключить, удалить, перенести"),
        ("modlib", "library", "Библиотека модов", "Включить, выключить, удалить, перенести"),
        ("apache", "apache", "Apache mods", "Мои моды и моды, которыми я пользуюсь"),
        ("liveries", "livery", "Ливреи", "Копирование и перенос"))
# ключ страницы, значок, название
MINE = (("phone_f15", "f15", "iPhone Duo — F-15C"), ("phone_mig29", "mig", "iPhone Duo — MiG-29A"),
        ("lights_f15", "bulb", "Гирлянда F-15C"), ("lights_c130", "bulb", "Гирлянда C-130J"),
        ("cinecam", "video", "Кинокамера"), ("emptyhangar", "vr", "Пустой ангар"),
        ("smoke", "smoke", "Дымогенератор"), ("sonicboom", "boom", "SonicBoom3D"))
_KEYS = {"phone_f15": "f15", "phone_mig29": "mig29"}


class HubPage(QWidget):
    opened = Signal(str, object)

    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.addWidget(label("Моды", "title"))
        v.addStretch(1)
        h = QHBoxLayout()
        h.setSpacing(18)
        h.addStretch()
        for key, glyph, name, hint in APPS:
            box = QVBoxLayout()
            tile = tiles.GlassTile(glyph, name, hint, size=112, width=150)
            tile.clicked.connect(lambda _=False, k=key, t=tile: self.opened.emit(k, t))
            box.addWidget(tile)
            note = label(hint, "desc", True)
            note.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
            note.setFixedWidth(150)
            box.addWidget(note, 0, Qt.AlignHCenter)
            box.addStretch()
            h.addLayout(box)
        h.addStretch()
        v.addLayout(h)
        v.addStretch(2)


def installed(cfg: Config, key: str) -> bool:
    if key == "emptyhangar":
        return hangar.state(cfg.game) == "on"
    if key == "smoke":
        return smoke.state(cfg.game) == "on"
    if not cfg.user:
        return False
    if key == "sonicboom":
        return sonicboom.installed(cfg.user)
    if key == "cinecam":
        return cinecam.installed(cfg.user)
    if key.startswith("lights"):
        return key in lights.installed(cfg.user)
    return _KEYS[key] in mymods.installed(cfg.user)


def version(cfg: Config, key: str) -> str:
    if key == "cinecam":
        return cinecam.version(cfg.user)
    if key == "sonicboom":
        return sonicboom.version(cfg.user)
    if key.startswith("lights"):
        return lights.version(cfg.user, key)
    return mymods.version(cfg.user) if key in _KEYS else ""


def apply(cfg: Config, key: str, on: bool) -> None:
    """Ставит (или обновляет) либо удаляет один мод."""
    user, game = cfg.user, cfg.game
    backups = backup_dir("settings") / "mymods"
    if key == "emptyhangar":
        (hangar.install if on else hangar.remove)(game, backup_dir("settings") / "hangar")
    elif key == "smoke":
        smoke.install(game, smoke.load(), backup_dir("settings") / "smoke") if on else smoke.remove(game)
    elif key == "sonicboom":
        (sonicboom.install if on else sonicboom.remove)(user, backup_dir("settings") / "sonicboom")
    elif key == "cinecam":
        cinecam.install(user, cinecam.load(), backups) if on else cinecam.remove(user, backups)
    elif key.startswith("lights"):
        lights.install(user, game, key, lights.latest(), backups) if on else lights.remove(user, key, backups)
    else:
        k = _KEYS[key]
        mymods.install(user, k, mymods.latest(), backups) if on else mymods.remove(user, k, backups)


class ApachePage(QWidget):
    opened = Signal(str, object)

    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg, self.busy = cfg, False
        self.boxes: dict[str, QCheckBox] = {}
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(10)
        v.addWidget(label("Apache mods", "title"))
        v.addWidget(label("Мои моды и моды других авторов. Отметьте несколько, чтобы установить или удалить их за один раз.", "muted", True))
        h = QHBoxLayout()
        self.all = QCheckBox("Выбрать все")
        self.all.clicked.connect(lambda on: [b.setChecked(on) for b in self.boxes.values()])
        self.on_btn = QPushButton()
        self.on_btn.setObjectName("primary")
        self.on_btn.clicked.connect(lambda: self.run(True))
        self.off_btn = QPushButton()
        self.off_btn.clicked.connect(lambda: self.run(False))
        h.addSpacing(14)
        h.addWidget(self.all)
        h.addStretch()
        h.addWidget(self.on_btn)
        h.addWidget(self.off_btn)
        v.addLayout(h)
        self.sa, self.lay = scroll_list()
        v.addWidget(self.sa, 1)
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.hide()
        v.addWidget(self.bar)
        links = QHBoxLayout()
        links.addStretch()
        for text, url in (("Мой GitHub ↗", "https://github.com/mercooler666"),
                          ("Мои файлы на форуме DCS ↗", "https://files.digitalcombatsimulator.com/en/files/myfiles/")):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, u=url: QDesktopServices.openUrl(QUrl(u)))
            links.addWidget(b)
        v.addLayout(links)

    def reload(self):
        clear_layout(self.lay)
        self.boxes = {}
        for key, glyph, name in MINE:
            have = installed(self.cfg, key)
            row = QFrame()
            row.setObjectName("row")
            h = QHBoxLayout(row)
            h.setContentsMargins(14, 6, 14, 6)
            box = QCheckBox()
            box.toggled.connect(self.count)
            self.boxes[key] = box
            h.addWidget(box)
            mark = _QLabel()
            mark.setPixmap(tiles.icon_pixmap(glyph, 34, False, self.devicePixelRatioF()))
            h.addWidget(mark)
            txt = QVBoxLayout()
            txt.setSpacing(0)
            txt.addWidget(QLabel(name))
            ver = version(self.cfg, key) if have else ""
            state = (tr("Установлен: v{v}").format(v=ver) if ver else tr("Установлен")) if have else tr("Не установлен")
            txt.addWidget(label(state, "desc"))
            h.addLayout(txt, 1)
            go = QPushButton("Открыть")
            go.clicked.connect(lambda _=False, k=key, b=go: self.opened.emit(k, b))
            h.addWidget(go)
            self.lay.insertWidget(self.lay.count() - 1, row)
        self.count()

    def picked(self, on: bool) -> list[str]:
        """Отмеченные: ставить можно любой (повторная установка обновляет), удалять — только стоящий."""
        return [k for k, b in self.boxes.items() if b.isChecked() and (on or installed(self.cfg, k))]

    def count(self, *_):
        marked = sum(b.isChecked() for b in self.boxes.values())
        self.all.setChecked(bool(marked) and marked == len(self.boxes))
        for button, on, text in ((self.on_btn, True, "Установить выбранные"), (self.off_btn, False, "Удалить выбранные")):
            n = len(self.picked(on))
            button.setText(f"{tr(text)} ({n})")
            button.setEnabled(n > 0 and not self.busy)

    def run(self, on: bool):
        keys = self.picked(on)
        if self.busy or not keys:
            return
        if not self.cfg.user:
            warn(self, "Укажите папку Saved Games\\DCS в Настройках.")
            return
        names = "\n".join("• " + tr(n) for k, _g, n in MINE if k in keys)
        question = (tr("Установить или обновить моды?") if on else tr("Удалить эти моды с компьютера?")) + "\n" + names
        for key, path in (("emptyhangar", hangar.TARGET), ("smoke", smoke.TARGET)):
            if key in keys:
                question += "\n\n" + tr("Будет изменён файл игры: {path}. Оригинал сохранится. Продолжить?").format(path=path)
        if not ask(self, question):
            return
        self.busy = True
        self.bar.show()
        self.sa.setEnabled(False)
        self.count()
        cfg = self.cfg

        def work():
            errors = []
            for key in keys:
                try:
                    apply(cfg, key, on)
                except Exception as e:                  # один сбой не должен обрывать остальные
                    errors.append((key, str(e)))
            return errors

        def done(errors, err):
            self.busy = False
            self.bar.hide()
            self.sa.setEnabled(True)
            self.reload()
            problems = [f"{tr(dict((k, n) for k, _g, n in MINE)[key])}: {tr(text)}" for key, text in errors or []]
            if err:
                problems.append(str(err))
            warn(self, "\n".join(problems)) if problems else info(self, "Готово.")
        run_async(work, done)
