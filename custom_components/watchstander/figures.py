"""How busy the machine is: the processor and the memory, read from the same files and in the same way as the hub's
deckhands read them, so that the numbers compare. Linux only; elsewhere the figures are left out."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
import time
from typing import Any

# The average is over the last hour; "now" is since the reading before, when it is recent.
AVERAGE_OVER = timedelta(hours=1)
RECENT_FOR = timedelta(minutes=2)
SAMPLE_SECONDS = 1.0


@dataclass(frozen=True, slots=True)
class CpuTimes:
    """The processor's time since start, in ticks: busy, and in all."""

    busy: int
    total: int


@dataclass(frozen=True, slots=True)
class Memory:
    """The memory, in bytes: all there is, in use without the cache, in use with it."""

    total: int
    used: int
    used_with_cache: int


def read_cpu_times(proc_stat: str) -> CpuTimes | None:
    """The first line of /proc/stat: "cpu  user nice system idle iowait irq softirq steal ...". Idle is idle and
    iowait; guest time is already counted in user, so it is left out."""
    for line in proc_stat.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0] != "cpu":
            continue
        values = [int(part) if part.isdigit() else 0 for part in parts[1:9]]
        total = sum(values)
        idle = values[3] + (values[4] if len(values) > 4 else 0)
        return CpuTimes(busy=total - idle, total=total)
    return None


def cpu_percent(before: CpuTimes, after: CpuTimes) -> float | None:
    """The share of the time the processor was busy between two readings, in percent, to one decimal."""
    total = after.total - before.total
    if total <= 0:
        return None
    busy = min(max(after.busy - before.busy, 0), total)
    return round(100.0 * busy / total, 1)


def read_memory(meminfo: str) -> Memory | None:
    """/proc/meminfo: in use without the cache is all there is less what is available (MemAvailable, or on old systems
    free, buffers, cache and reclaimable slab); in use with the cache is all there is less what is free."""
    values: dict[str, int] = {}
    for line in meminfo.splitlines():
        name, colon, rest = line.partition(":")
        parts = rest.split()
        if colon and name.strip() and parts and parts[0].isdigit():
            values[name.strip()] = int(parts[0]) * 1024
    total = values.get("MemTotal", 0)
    free = values.get("MemFree")
    if total <= 0 or free is None:
        return None
    available = values.get("MemAvailable")
    if available is None:
        available = free + values.get("Buffers", 0) + values.get("Cached", 0) + values.get("SReclaimable", 0)
    return Memory(
        total=total,
        used=min(max(total - available, 0), total),
        used_with_cache=min(max(total - free, 0), total),
    )


def _read_file(path: str) -> str | None:
    try:
        with open(path, encoding="ascii", errors="replace") as file:
            return file.read()
    except OSError:
        return None


class MachineFigures:
    """Keeps the processor readings of the last hour, for the figure "on average"."""

    def __init__(
        self,
        read_file: Callable[[str], str | None] = _read_file,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._read_file = read_file
        self._sleep = sleep
        self._readings: deque[tuple[datetime, CpuTimes]] = deque()

    def read(self, now: datetime, kind: str) -> dict[str, Any]:
        """The machine's figures, as the hub takes them. Blocking (it reads files, and may wait a second): run it in
        the executor."""
        cpu_now: float | None = None
        cpu_average: float | None = None
        average_since: datetime | None = None
        current = self._cpu()
        if current is not None:
            before: CpuTimes | None = None
            if self._readings and now > self._readings[-1][0] and now - self._readings[-1][0] <= RECENT_FOR:
                before = self._readings[-1][1]
            else:
                # No recent reading (the first one, or after a pause): measure over a second instead.
                self._sleep(SAMPLE_SECONDS)
                after = self._cpu()
                if after is not None:
                    before, current = current, after
                    now += timedelta(seconds=SAMPLE_SECONDS)
            if before is not None:
                cpu_now = cpu_percent(before, current)

            while self._readings and now - self._readings[0][0] > AVERAGE_OVER:
                self._readings.popleft()
            if self._readings and now > self._readings[0][0]:
                cpu_average = cpu_percent(self._readings[0][1], current)
                average_since = self._readings[0][0]
            self._readings.append((now, current))

        text = self._read_file("/proc/meminfo")
        memory = read_memory(text) if text is not None else None
        return {
            "kind": kind,
            "cpuNow": cpu_now,
            "cpuAverage": cpu_average,
            "cpuAverageSince": average_since.isoformat() if average_since else None,
            "memoryTotal": memory.total if memory else None,
            "memoryUsed": memory.used if memory else None,
            "memoryUsedWithCache": memory.used_with_cache if memory else None,
        }

    def _cpu(self) -> CpuTimes | None:
        text = self._read_file("/proc/stat")
        return read_cpu_times(text) if text is not None else None
