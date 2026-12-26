"""Показания ПК для страницы «Мониторинг»: процессор, память, диски, сеть и видеокарта NVIDIA (NVML)."""
from __future__ import annotations

import ctypes
import os
import time
from ctypes import byref, c_uint, c_ulonglong, c_void_p

import psutil


class _Util(ctypes.Structure):
    _fields_ = [("gpu", c_uint), ("memory", c_uint)]


class _Mem(ctypes.Structure):
    _fields_ = [("total", c_ulonglong), ("free", c_ulonglong), ("used", c_ulonglong)]


class Gpu:
    """Первая видеокарта NVIDIA. Без неё (или без драйвера) read() возвращает None."""

    def __init__(self):
        self.lib, self.handle, self.name = None, c_void_p(), ""
        try:
            lib = ctypes.WinDLL(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvml.dll"))
            if lib.nvmlInit_v2() or lib.nvmlDeviceGetHandleByIndex_v2(0, byref(self.handle)):
                return
            text = ctypes.create_string_buffer(96)
            if not lib.nvmlDeviceGetName(self.handle, text, 96):
                self.name = text.value.decode("utf-8", "replace")
            self.lib = lib
        except (OSError, AttributeError):
            pass

    def read(self) -> dict | None:
        if not self.lib:
            return None
        out = {"name": self.name}
        util, mem, temp = _Util(), _Mem(), c_uint()
        if not self.lib.nvmlDeviceGetUtilizationRates(self.handle, byref(util)):
            out["load"] = util.gpu
        if not self.lib.nvmlDeviceGetMemoryInfo(self.handle, byref(mem)):
            out["used"], out["total"] = mem.used, mem.total
        if not self.lib.nvmlDeviceGetTemperature(self.handle, 0, byref(temp)):
            out["temp"] = temp.value
        return out


class Sampler:
    def __init__(self, folder: str = ""):
        self.folder = folder or os.environ.get("SystemDrive", "C:") + "\\"
        self.gpu = Gpu()
        self.net, self.at = psutil.net_io_counters(), time.monotonic()
        psutil.cpu_percent(None)                       # первый вызов только запоминает точку отсчёта

    def sample(self) -> dict:
        ram = psutil.virtual_memory()
        net, at = psutil.net_io_counters(), time.monotonic()
        span = max(at - self.at, 0.001)
        down, up = (net.bytes_recv - self.net.bytes_recv) / span, (net.bytes_sent - self.net.bytes_sent) / span
        self.net, self.at = net, at
        try:
            disk = psutil.disk_usage(self.folder)
        except OSError:
            disk = None
        dcs = 0
        for p in psutil.process_iter(["name", "memory_info"]):
            if (p.info["name"] or "").lower() == "dcs.exe" and p.info["memory_info"]:
                dcs = p.info["memory_info"].rss
        return {"cpu": psutil.cpu_percent(None), "cores": psutil.cpu_count(),
                "ram": ram.percent, "ram_used": ram.total - ram.available, "ram_total": ram.total,
                "disk": disk.percent if disk else None, "disk_free": disk.free if disk else 0,
                "gpu": self.gpu.read(), "down": max(down, 0), "up": max(up, 0), "dcs": dcs}
