"""The machine's figures, read as the hub's deckhands read them."""

from datetime import UTC, datetime, timedelta

from custom_components.watchstander.figures import (
    CpuTimes,
    MachineFigures,
    Memory,
    cpu_percent,
    read_cpu_times,
    read_memory,
)

MONDAY = datetime(2026, 11, 23, 3, 0, tzinfo=UTC)


def stat(busy: int, idle: int) -> str:
    """A /proc/stat whose first line has this much busy (user) and idle time, plus a core line that must be skipped."""
    return f"cpu  {busy} 0 0 {idle} 0 0 0 0 0 0\ncpu0 1 2 3 4 5 6 7 8 0 0\nintr 12345\n"


def test_reads_the_processor_times() -> None:
    # user 100, system 50, idle 800, iowait 50: idle and iowait count as idle; guest (the last two) is left out.
    assert read_cpu_times("cpu  100 0 50 800 50 0 0 0 7 7\n") == CpuTimes(busy=150, total=1000)
    assert read_cpu_times("intr 1 2 3\n") is None


def test_the_processor_share_between_two_readings() -> None:
    assert cpu_percent(CpuTimes(150, 1000), CpuTimes(250, 1200)) == 50.0
    assert cpu_percent(CpuTimes(150, 1000), CpuTimes(150, 1000)) is None
    assert cpu_percent(CpuTimes(150, 1000), CpuTimes(100, 1100)) == 0.0


def test_reads_the_memory_with_and_without_the_cache() -> None:
    meminfo = "MemTotal:  4000000 kB\nMemFree:  1000000 kB\nMemAvailable:  2500000 kB\nCached:  900000 kB\n"
    assert read_memory(meminfo) == Memory(total=4_096_000_000, used=1_536_000_000, used_with_cache=3_072_000_000)

    # An old system without MemAvailable: free, buffers, cache and reclaimable slab are available.
    old = "MemTotal: 1000 kB\nMemFree: 100 kB\nBuffers: 50 kB\nCached: 200 kB\nSReclaimable: 50 kB\n"
    assert read_memory(old) == Memory(total=1_024_000, used=614_400, used_with_cache=921_600)

    assert read_memory("SwapTotal: 0 kB\n") is None


def test_now_is_since_the_reading_before_and_the_average_over_the_last_hour() -> None:
    readings = iter([stat(100, 900), stat(110, 990), stat(170, 1050), stat(1000, 9000), stat(1100, 9900)])
    files = {"/proc/meminfo": "MemTotal: 1000 kB\nMemFree: 500 kB\nMemAvailable: 600 kB\n"}
    slept: list[float] = []

    def read_file(path: str) -> str | None:
        return next(readings) if path == "/proc/stat" else files.get(path)

    figures = MachineFigures(read_file=read_file, sleep=slept.append)

    # The first reading measures over a second; there is no average yet.
    first = figures.read(MONDAY, "host")
    assert slept == [1.0]
    assert (first["cpuNow"], first["cpuAverage"], first["cpuAverageSince"]) == (10.0, None, None)
    assert (first["kind"], first["memoryTotal"], first["memoryUsed"], first["memoryUsedWithCache"]) == ("host", 1_024_000, 409_600, 512_000)

    # A minute later: since the reading before, with no waiting; the average starts at the first reading.
    second = figures.read(MONDAY + timedelta(minutes=1, seconds=1), "host")
    assert slept == [1.0]
    assert second["cpuNow"] == 50.0
    assert second["cpuAverage"] == 50.0
    assert second["cpuAverageSince"] == (MONDAY + timedelta(seconds=1)).isoformat()

    # Two hours later: the readings before are too old, so it measures over a second again.
    third = figures.read(MONDAY + timedelta(hours=2), "host")
    assert slept == [1.0, 1.0]
    assert (third["cpuNow"], third["cpuAverage"]) == (10.0, None)


def test_without_the_files_the_figures_are_left_out() -> None:
    use = MachineFigures(read_file=lambda _path: None, sleep=lambda _seconds: None).read(MONDAY, "docker")
    assert use == {
        "kind": "docker",
        "cpuNow": None,
        "cpuAverage": None,
        "cpuAverageSince": None,
        "memoryTotal": None,
        "memoryUsed": None,
        "memoryUsedWithCache": None,
    }
