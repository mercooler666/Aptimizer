"""Менеджер модов в стиле OVGME: включение = копирование с бэкапом, выключение = откат."""
from __future__ import annotations

import json
import os
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path

from .config import Config, data_dir

TARGETS = {"user": "Mods (Saved Games)", "game": "CoreMods (папка игры)"}
PREFIX = {"user": "Mods", "game": "CoreMods"}
MOD_SUBDIRS = {"aircraft", "tech", "terrains", "services"}
# если архив содержит одну обёртку с другим именем — она будет снята при импорте
KNOWN_ROOTS = {"mods", "liveries", "scripts", "config", "missions", "kneeboard", "bazar",
               "coremods", "bin", "bin-mt", "fxo", "tracks", "data", "tech", "tools", "movies"}


@dataclass
class ModInfo:
    name: str
    files: int
    size: int
    enabled: bool


class ModError(Exception):
    pass


class ModManager:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.state_file = data_dir() / "state.json"
        self.backups = data_dir() / "backups"
        self.state = self._load()

    # ---------- состояние ----------
    def _load(self) -> dict:
        try:
            st = json.loads(self.state_file.read_text("utf-8"))
        except (OSError, ValueError):
            st = {}
        for t in TARGETS:
            st.setdefault(t, {"files": {}, "enabled": []})
        return st

    def _save(self) -> None:
        tmp = self.state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=1), "utf-8")
        tmp.replace(self.state_file)

    # ---------- пути ----------
    def source(self, target: str) -> Path | None:
        v = self.cfg.src_user if target == "user" else self.cfg.src_game
        return Path(v) if v else None

    def lib(self, target: str) -> Path:
        d = self.source(target)
        if d is None:
            raise ModError("Не указана папка, откуда копировать моды")
        d.mkdir(parents=True, exist_ok=True)
        return d

    @staticmethod
    def dest_rel(target: str, rel: str) -> str:
        """Если мод лежит «как внутри Mods/CoreMods» (aircraft/..., tech/...), добавляем префикс."""
        if rel.split("/")[0].lower() in MOD_SUBDIRS:
            return f"{PREFIX[target]}/{rel}"
        return rel

    def root(self, target: str) -> Path | None:
        r = self.cfg.user if target == "user" else self.cfg.game
        return r if r and r.is_dir() else None

    @staticmethod
    def _files(src: Path) -> list[str]:
        return sorted(p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file())

    # ---------- список ----------
    def list_mods(self, target: str) -> list[ModInfo]:
        enabled = set(self.state[target]["enabled"])
        out = []
        for d in sorted(self.lib(target).iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir():
                continue
            files = self._files(d)
            size = sum((d / f).stat().st_size for f in files)
            out.append(ModInfo(d.name, len(files), size, d.name in enabled))
        return out

    def conflicts(self, target: str, name: str) -> list[tuple[str, str]]:
        """Файлы мода, которые уже занял другой включённый мод: [(файл, мод-владелец)]."""
        src = self.lib(target) / name
        reg = self.state[target]["files"]
        res = []
        for rel in self._files(src):
            rel = self.dest_rel(target, rel)
            e = reg.get(rel.lower())
            if e and e["stack"]:
                res.append((rel, e["stack"][-1]["mod"]))
        return res

    # ---------- включение ----------
    def enable(self, target: str, name: str) -> int:
        root = self.root(target)
        if root is None:
            raise ModError(f"Не задана папка «{TARGETS[target]}» (см. Настройки)")
        st = self.state[target]
        if name in st["enabled"]:
            return 0
        src = self.lib(target) / name
        if not src.is_dir():
            raise ModError("Мод не найден в библиотеке")
        done: list[tuple[str, dict]] = []
        try:
            for srel in self._files(src):
                rel = self.dest_rel(target, srel)
                dest = root / rel
                backup = None
                if dest.is_file():
                    b = self.backups / target / name / rel
                    b.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dest, b)
                    backup = str(b)
                entry = {"mod": name, "backup": backup}
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src / srel, dest)
                item = st["files"].setdefault(rel.lower(), {"rel": rel, "stack": []})
                item["stack"].append(entry)
                done.append((rel, entry))
        except Exception:
            self._rollback(target, name, root, done)
            self._save()
            raise
        st["enabled"].append(name)
        self._save()
        return len(done)

    def _rollback(self, target, name, root, done):
        for rel, _ in reversed(done):
            self._remove_entry(target, name, rel, root)

    # ---------- выключение ----------
    def disable(self, target: str, name: str) -> int:
        root = self.root(target)
        if root is None:
            raise ModError(f"Не задана папка «{TARGETS[target]}» (см. Настройки)")
        st = self.state[target]
        rels = [v["rel"] for v in st["files"].values()
                if any(e["mod"] == name for e in v["stack"])]
        for rel in rels:
            self._remove_entry(target, name, rel, root)
        if name in st["enabled"]:
            st["enabled"].remove(name)
        shutil.rmtree(self.backups / target / name, ignore_errors=True)
        self._save()
        return len(rels)

    def _remove_entry(self, target: str, name: str, rel: str, root: Path) -> None:
        reg = self.state[target]["files"]
        key = rel.lower()
        item = reg.get(key)
        if not item:
            return
        stack = item["stack"]
        idx = next((i for i, e in enumerate(stack) if e["mod"] == name), None)
        if idx is None:
            return
        entry = stack.pop(idx)
        dest = root / item["rel"]
        if idx == len(stack):  # мод был верхним слоем -> возвращаем то, что лежало под ним
            if entry["backup"] and Path(entry["backup"]).is_file():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(entry["backup"], dest)
                os.remove(entry["backup"])
            else:
                if dest.is_file():
                    dest.unlink()
                self._prune(dest.parent, root)
        else:  # поверх лежит другой мод: передаём ему наш бэкап как «нижний слой»
            above = stack[idx]
            old = above["backup"]
            if entry["backup"] and Path(entry["backup"]).is_file():
                if old:
                    Path(old).parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(entry["backup"], old)
                else:
                    above["backup"] = entry["backup"]
            elif old and Path(old).is_file():
                os.remove(old)
                above["backup"] = None
        if not stack:
            del reg[key]

    @staticmethod
    def _prune(d: Path, root: Path) -> None:
        while d != root and root in d.parents:
            try:
                d.rmdir()
            except OSError:
                break
            d = d.parent

    # ---------- импорт в библиотеку ----------
    def import_mod(self, target: str, source: Path) -> str:
        lib = self.lib(target)
        name = source.stem if source.is_file() else source.name
        dest = lib / name
        if dest.exists():
            raise ModError(f"Мод «{name}» уже есть в библиотеке")
        try:
            if source.is_dir():
                shutil.copytree(source, dest)
            elif zipfile.is_zipfile(source):
                self._extract(source, dest)
            else:
                raise ModError("Нужна папка или .zip архив")
            self._unwrap(dest)
        except Exception:
            shutil.rmtree(dest, ignore_errors=True)
            raise
        return name

    @staticmethod
    def _extract(zpath: Path, dest: Path) -> None:
        dest.mkdir(parents=True)
        base = dest.resolve()
        with zipfile.ZipFile(zpath) as z:
            for m in z.infolist():
                if m.is_dir():
                    continue
                out = (dest / m.filename).resolve()
                if base not in out.parents:
                    raise ModError(f"Небезопасный путь в архиве: {m.filename}")
                out.parent.mkdir(parents=True, exist_ok=True)
                with z.open(m) as s, open(out, "wb") as d:
                    shutil.copyfileobj(s, d)

    @staticmethod
    def _unwrap(d: Path) -> None:
        kids = list(d.iterdir())
        if len(kids) == 1 and kids[0].is_dir() and kids[0].name.lower() not in KNOWN_ROOTS | MOD_SUBDIRS:
            inner = kids[0]
            tmp = d.with_name(d.name + ".__tmp")
            inner.rename(tmp)
            d.rmdir()
            tmp.rename(d)

    # ---------- выключение мода, положенного вручную ----------
    def owners(self, folder: Path) -> tuple[set, bool]:
        """Какие моды библиотеки положили файлы в папку: ({(цель, имя)}, все ли файлы папки их)."""
        found, known = set(), set()
        prefix = os.path.normcase(str(folder)) + os.sep
        for target in TARGETS:
            root = self.root(target)
            for item in self.state[target]["files"].values() if root else ():
                path = os.path.normcase(str(root / item["rel"]))
                if path.startswith(prefix):
                    known.add(path)
                    found.add((target, item["stack"][-1]["mod"]))
        whole = bool(known) and all(os.path.normcase(str(p)) in known for p in folder.rglob("*") if p.is_file())
        return found, whole

    def stow(self, folder: Path) -> str:
        """Переносит мод из Saved Games\\Mods в папку хранения; из библиотеки его можно включить обратно."""
        root = self.root("user")
        if root is None:
            raise ModError(f"Не задана папка «{TARGETS['user']}» (см. Настройки)")
        if self.source("user") is None:
            self.cfg.src_user = str(root.parent / "Aptimizer_Mods_Storage")
            self.cfg.save()
        mods, lib = root / "Mods", self.lib("user")
        if lib.resolve() == mods.resolve() or mods.resolve() in lib.resolve().parents:
            raise ModError("Папка хранения не должна находиться внутри Mods.")
        rel = folder.relative_to(mods)
        dest = lib / folder.name
        if dest.exists():
            raise ModError(f"Мод «{folder.name}» уже есть в папке хранения")
        inner = rel if len(rel.parts) > 1 and rel.parts[0].lower() in MOD_SUBDIRS else Path("Mods") / rel
        target = dest / inner
        try:
            target.parent.mkdir(parents=True)
            if folder.drive.lower() == target.drive.lower():
                folder.rename(target)                       # мгновенно и целиком
            else:
                shutil.copytree(folder, target)
        except OSError as e:
            shutil.rmtree(dest, ignore_errors=True)
            raise ModError(f"Не удалось переместить мод: {e}") from None
        if folder.exists():                                 # другой диск: копия готова, убираем оригинал
            try:
                shutil.rmtree(folder)
            except OSError as e:
                raise ModError(f"Копия сохранена в папке хранения, но оригинал удалён не полностью: {e}") from None
        return folder.name

    def delete_mod(self, target: str, name: str) -> None:
        if name in self.state[target]["enabled"]:
            raise ModError("Сначала выключите мод")
        shutil.rmtree(self.lib(target) / name, ignore_errors=True)
