import numpy as np

from random import Random
from statistics import median

from skyfield.api import wgs84

from satellite_be import load_satellites
from cross_point import timescale

from benchmarks.benchmark_scalability import (
    benchmark_satellites,
    LATITUDE,
    LONGITUDE,
    STEP_SECONDS
)


SATELLITE_COUNT = 50

TIME_WINDOWS = [
    1, 6, 12, 24, 48, 72, 168
]

REPETITIONS = 3


def run_benchmark():

    satellites = load_satellites()

    if not satellites:
        raise RuntimeError("No satellites found")

    Random(42).shuffle(satellites)

    satellites = satellites[:SATELLITE_COUNT]

    point = wgs84.latlon(
        LATITUDE,
        LONGITUDE
    )

    # Keep the same prediction start time
    start_time = timescale.now()

    print("\nTIME WINDOW BENCHMARK")
    print("=" * 65)

    print(f"Satellites: {len(satellites)}")

    print(
        f"{'Hours':<12}"
        f"{'Time (s)':<15}"
        f"{'Positions':<18}"
        f"{'Crossings'}"
    )

    print("-" * 65)

    for hours in TIME_WINDOWS:

        seconds = np.arange(
            0,
            hours * 3600 + 1,
            STEP_SECONDS
        )

        future_times = (
            start_time + seconds / 86400
        )

        execution_times = []

        for _ in range(REPETITIONS):

            elapsed, crossing_count = benchmark_satellites(
                satellites,
                future_times,
                point
            )

            execution_times.append(elapsed)

        median_time = median(execution_times)

        total_positions = (
            len(seconds) * len(satellites)
        )

        print(
            f"{hours:<12}"
            f"{median_time:<15.4f}"
            f"{total_positions:<18}"
            f"{crossing_count}",
            flush=True
        )


if __name__ == "__main__":
    run_benchmark()