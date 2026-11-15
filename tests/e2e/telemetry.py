"""Télémétrie GPU du banc E2E (MVP-03).

- NVML (`pynvml`) : VRAM totale utilisée sur la carte (bureau Windows compris) ;
- Windows PDH (`pdh.dll` via ctypes, sans dépendance) : compteurs « GPU Process Memory » par processus —
  `Dedicated Usage` (VRAM réelle) et `Shared Usage` (mémoire partagée système : un débordement VRAM s'y voit).

Un échantillonneur en tâche de fond relève les deux sources toutes les `interval_s` secondes pendant tout le run
(tours, forge, relance), et `mark(label)` fige un relevé instantané « à chaque tour ».
"""

from __future__ import annotations

import ctypes
import re
import sys
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass, field
from typing import Any

import psutil

GIB = 1024**3
PDH_FMT_LARGE = 0x00000400
PDH_MORE_DATA = 0x800007D2
_PID_RE = re.compile(r"pid_(\d+)_")


class _FmtValue(ctypes.Structure):
    _fields_ = [("CStatus", wintypes.DWORD), ("largeValue", ctypes.c_longlong)]


class _FmtItem(ctypes.Structure):
    _fields_ = [("szName", wintypes.LPWSTR), ("FmtValue", _FmtValue)]


class PdhGpuProcessMemory:
    """Compteurs `\\GPU Process Memory(*)\\{Dedicated,Shared} Usage` (instances réévaluées à chaque collecte)."""

    def __init__(self) -> None:
        self._pdh = ctypes.WinDLL("pdh.dll")
        self._query = wintypes.HANDLE()
        self._check(self._pdh.PdhOpenQueryW(None, None, ctypes.byref(self._query)))
        self._counters = {}
        for kind in ("Dedicated Usage", "Shared Usage"):
            handle = wintypes.HANDLE()
            self._check(self._pdh.PdhAddEnglishCounterW(self._query, f"\\GPU Process Memory(*)\\{kind}", None,
                                                        ctypes.byref(handle)))
            self._counters[kind] = handle

    @staticmethod
    def _check(status: int) -> None:
        if status != 0:
            raise OSError(f"PDH error 0x{status & 0xFFFFFFFF:08X}")

    def _array(self, handle) -> dict[int, int]:
        size, count = wintypes.DWORD(0), wintypes.DWORD(0)
        status = self._pdh.PdhGetFormattedCounterArrayW(handle, PDH_FMT_LARGE, ctypes.byref(size),
                                                        ctypes.byref(count), None)
        if status & 0xFFFFFFFF != PDH_MORE_DATA:
            return {}
        buffer = (ctypes.c_byte * size.value)()
        self._check(self._pdh.PdhGetFormattedCounterArrayW(handle, PDH_FMT_LARGE, ctypes.byref(size),
                                                           ctypes.byref(count), buffer))
        items = ctypes.cast(buffer, ctypes.POINTER(_FmtItem))
        per_pid: dict[int, int] = {}
        for i in range(count.value):
            match = _PID_RE.search(items[i].szName or "")
            if match and items[i].FmtValue.CStatus in (0, 1):  # PDH_CSTATUS_VALID_DATA / NEW_DATA
                pid = int(match.group(1))
                per_pid[pid] = per_pid.get(pid, 0) + int(items[i].FmtValue.largeValue)
        return per_pid

    def sample(self) -> dict[int, tuple[int, int]]:
        """{pid: (dedicated_bytes, shared_bytes)}"""
        self._check(self._pdh.PdhCollectQueryData(self._query))
        dedicated = self._array(self._counters["Dedicated Usage"])
        shared = self._array(self._counters["Shared Usage"])
        return {pid: (dedicated.get(pid, 0), shared.get(pid, 0)) for pid in set(dedicated) | set(shared)}

    def close(self) -> None:
        self._pdh.PdhCloseQuery(self._query)


def engine_role(pid: int) -> str | None:
    """`llama` (llama-server), `comfyui` (ComfyUI main.py) ou None."""
    try:
        process = psutil.Process(pid)
        name = process.name().lower()
        if name.startswith("llama-server"):
            return "llama"
        if name.startswith("python") and any("comfyui" in part.lower() or part.endswith("main.py")
                                             for part in process.cmdline()):
            cwd = process.cwd().lower()
            if "comfyui" in cwd or any("comfyui" in p.lower() for p in process.cmdline()):
                return "comfyui"
    except (psutil.Error, OSError):
        return None
    return None


@dataclass
class Sample:
    t: float
    device_used: int
    engines: dict[str, tuple[int, int]]  # role -> (dedicated, shared)
    label: str | None = None


@dataclass
class GpuTelemetry:
    interval_s: float = 0.5
    gpu_index: int = 0
    samples: list[Sample] = field(default_factory=list)
    marks: list[Sample] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        import pynvml

        self._nvml = pynvml
        pynvml.nvmlInit()
        self._handle = pynvml.nvmlDeviceGetHandleByIndex(self.gpu_index)
        self.device_total = pynvml.nvmlDeviceGetMemoryInfo(self._handle).total
        self._pdh = PdhGpuProcessMemory() if sys.platform == "win32" else None
        self._roles: dict[int, str | None] = {}
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._run, name="gpu-telemetry", daemon=True)
        self.t0 = time.perf_counter()

    def _role(self, pid: int) -> str | None:
        if pid not in self._roles:
            self._roles[pid] = engine_role(pid)
        return self._roles[pid]

    def read(self, label: str | None = None) -> Sample:
        device = self._nvml.nvmlDeviceGetMemoryInfo(self._handle).used
        engines: dict[str, tuple[int, int]] = {}
        if self._pdh is not None:
            for pid, (dedicated, shared) in self._pdh.sample().items():
                role = self._role(pid)
                if role:
                    d, s = engines.get(role, (0, 0))
                    engines[role] = (d + dedicated, s + shared)
        return Sample(round(time.perf_counter() - self.t0, 2), device, engines, label)

    def _run(self) -> None:
        while not self._stop.wait(self.interval_s):
            try:
                sample = self.read()
            except Exception as exc:  # noqa: BLE001 — la télémétrie ne doit jamais casser le banc
                self.errors.append(repr(exc))
                continue
            with self._lock:
                self.samples.append(sample)

    def start(self) -> GpuTelemetry:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=5)
        if self._pdh is not None:
            self._pdh.close()
        self._nvml.nvmlShutdown()

    def mark(self, label: str) -> Sample:
        sample = self.read(label)
        with self._lock:
            self.marks.append(sample)
            self.samples.append(sample)
        return sample

    # ------------------------------------------------------------------ bilan
    def peak(self, role: str | None = None, kind: int = 0) -> tuple[int, Sample | None]:
        """Pic de VRAM : carte entière (role=None) ou d'un moteur (`kind` 0 = dédiée, 1 = partagée)."""
        with self._lock:
            samples = list(self.samples)
        best, at = 0, None
        for s in samples:
            value = s.device_used if role is None else s.engines.get(role, (0, 0))[kind]
            if value > best:
                best, at = value, s
        return best, at

    def summary(self) -> dict[str, Any]:
        def gib(v: int) -> float:
            return round(v / GIB, 3)

        out: dict[str, Any] = {"samples": len(self.samples), "marks": len(self.marks),
                               "device_total_gib": gib(self.device_total), "telemetry_errors": self.errors[:5]}
        device, at = self.peak()
        out["device_peak_gib"] = gib(device)
        out["device_peak_at"] = at.label or f"t={at.t}s" if at else None
        for role in ("llama", "comfyui"):
            dedicated, at_d = self.peak(role, 0)
            shared, _ = self.peak(role, 1)
            out[f"{role}_dedicated_peak_gib"] = gib(dedicated)
            out[f"{role}_shared_peak_gib"] = gib(shared)
            out[f"{role}_dedicated_peak_at"] = (at_d.label or f"t={at_d.t}s") if at_d else None
        engines = [max((s.engines.get("llama", (0, 0))[0], s.engines.get("comfyui", (0, 0))[0]))
                   for s in self.samples]
        out["engine_peak_gib"] = gib(max(engines, default=0))
        return out
