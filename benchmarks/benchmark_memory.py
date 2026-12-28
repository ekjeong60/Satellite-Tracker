import os
import gc
import psutil
import threading

from random import Random

from skyfield.api import wgs84

from satellite_be import load_satellites
from cross_point import generate_times

from benchmarks.benchmark_scalability import (
    benchmark_satellites,
    LATITUDE,
    LONGITUDE,
    HOURS,
    STEP_SECONDS
)


process = psutil.Process(os.getpid())

SATELLITE_COUNTS = [
    1, 10, 100, 500, 1000
]


def get_memory():

    return process.memory_info().rss / (1024 ** 2)


def monitor_memory(stop_event, measurements):

    while not stop_event.is_set():

        measurements.append(get_memory())

        stop_event.wait(0.01)


def run_benchmark():

    print("\nMEMORY CONSUMPTION BENCHMARK")
    print("=" * 75)

    initial_memory = get_memory()

    satellites = load_satellites()

    if not satellites:
        raise RuntimeError("No satellites found")

    Random(42).shuffle(satellites)

    database_memory = get_memory()

    print(f"Initial RAM: {initial_memory:.2f} MiB")
    print(f"After database load: {database_memory:.2f} MiB")

    future_times = generate_times(
        HOURS,
        STEP_SECONDS
    )

    point = wgs84.latlon(
        LATITUDE,
        LONGITUDE
    )

    print("=" * 75)

    print(
        f"{'Satellites':<15}"
        f"{'Before (MiB)':<17}"
        f"{'Peak (MiB)':<17}"
        f"{'Increase (MiB)':<18}"
        f"{'Time (s)'}"
    )

    print("-" * 75)

    for count in SATELLITE_COUNTS:

        if count > len(satellites):
            continue

        gc.collect()

        before = get_memory()

        measurements = [before]

        stop_event = threading.Event()

        monitor = threading.Thread(
            target=monitor_memory,
            args=(stop_event, measurements),
            daemon=True
        )

        monitor.start()

        try:

            elapsed, _ = benchmark_satellites(
                satellites[:count],
                future_times,
                point
            )

        finally:

            stop_event.set()
            monitor.join()

        measurements.append(get_memory())

        peak = max(measurements)

        increase = peak - before

        print(
            f"{count:<15}"
            f"{before:<17.2f}"
            f"{peak:<17.2f}"
            f"{increase:<18.2f}"
            f"{elapsed:.4f}",
            flush=True
        )


if __name__ == "__main__":
    run_benchmark()