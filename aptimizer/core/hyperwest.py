"""Моды HyperWest: только просмотр. Скачивает и ставит их лаунчер автора — у него свой доступ по ключу.

Читаются каталог и состояние, которые лаунчер HyperWest сохраняет у себя, и наличие файлов модов (ничего не меняется).
Файл ключа (access.key) не открывается, к серверу HyperWest приложение не обращается.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

PAGE_URL = "https://github.com/HyperWestProd/hyperwest-launcher"


def data_dir() -> Path:
    return Path(os.environ.get("APPDATA", "")) / "HyperWestLauncher"


def launcher() -> Path | None:
    """Ярлык, который создаёт установщик лаунчера."""
    name = "HyperWest Launcher.lnk"
    for base in (os.environ.get("PUBLIC", "") + "/Desktop", str(Path.home() / "Desktop"),
                 os.environ.get("PROGRAMDATA", "") + "/Microsoft/Windows/Start Menu/Programs",
                 os.environ.get("APPDATA", "") + "/Microsoft/Windows/Start Menu/Programs"):
        if (path := Path(base) / name).is_file():
            return path
    return None


def open_launcher() -> bool:
    path = launcher()
    if path:
        os.startfile(path)
    return bool(path)


@dataclass(frozen=True)
class Mod:
    id: str
    title: str
    latest: str
    have: str          # версия по записи лаунчера, "" — он этот мод не ставил
    on_disk: bool
    changes: str

    @property
    def state(self) -> str:
        if self.have and not self.on_disk:
            return "lost"
        if self.have:
            return "ok" if self.have == self.latest else "update"
        return "manual" if self.on_disk else "none"


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text("utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _on_disk(detect: dict, roots: dict) -> bool:
    """Правила из каталога: «DCS:путь» или «SG:путь». Пути наружу из этих папок не принимаются."""
    def resolve(spec):
        root, _, rel = str(spec).partition(":")
        base = roots.get(root)
        return base / rel if base and rel and ".." not in rel.replace("\\", "/").split("/") else None

    marks = detect.get("ok") or []
    for mark in marks:
        path = resolve(mark.get("file", ""))
        try:
            if not path or str(mark.get("contains", "")) not in path.read_text("utf-8", "replace"):
                return False
        except OSError:
            return False
    present = [resolve(p) for p in detect.get("present") or []]
    if not marks and not present:
        return False
    return all(p is not None and p.exists() for p in present)


def mods(game: Path | None, user: Path | None, lang: str = "ru") -> list[Mod]:
    catalog, state = _read(data_dir() / "catalog.json"), _read(data_dir() / "state.json")
    installed = state.get("installed") or {}
    roots = {k: v for k, v in (("DCS", game), ("SG", user)) if v}
    out = []
    for m in catalog.get("mods") or []:
        if not (m.get("published") and m.get("enabled", True)):
            continue
        out.append(Mod(str(m.get("id")), str((m.get("title_i18n") or {}).get(lang) or m.get("title") or m.get("id")),
                       str(m.get("version", "")), str((installed.get(m.get("id")) or {}).get("version", "")),
                       _on_disk(m.get("detect") or {}, roots), str((m.get("changelog_i18n") or {}).get(lang) or "")))
    return out


def catalog_time() -> float | None:
    try:
        return (data_dir() / "catalog.json").stat().st_mtime
    except OSError:
        return None
