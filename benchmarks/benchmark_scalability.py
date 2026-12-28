from time import perf_counter
from statistics import median
from random import Random

from skyfield.api import wgs84

from satellite_be import load_satellites

from cross_point import (
    generate_times,
    pass_through_point
)


LATITUDE = 38.90
LONGITUDE = -77.03

RADIUS_KM = 25
HOURS = 24
MINIMUM_ELEVATION = 10
STEP_SECONDS = 30

SATELLITE_COUNTS = [
    1, 10, 50, 100, 500, 1000
]

REPETITIONS = 3


def benchmark_satellites(
    satellites,
    future_times,
    point
):

    crossings = []

    start = perf_counter()

    for satellite in satellites:

        results = pass_through_point(
            satellite,
            LATITUDE,
            LONGITUDE,
            future_times,
            point,
            RADIUS_KM,
            MINIMUM_ELEVATION,
            STEP_SECONDS
        )

        crossings.extend(results)

    crossings.sort(
        key=lambda crossing: crossing["entry_time"]
    )

    elapsed = perf_counter() - start

    return elapsed, len(crossings)


def run_benchmark():

    print("\nSATELLITE SCALABILITY BENCHMARK")
    print("=" * 75)

    # Measure database retrieval separately
    start = perf_counter()

    satellites = load_satellites()

    database_time = perf_counter() - start

    if not satellites:
        raise RuntimeError("No satellites found")

    print(f"Database time: {database_time:.4f}s")
    print(f"Total satellites: {len(satellites)}")
    print(f"Prediction window: {HOURS} hours")

    # Reproducible random sample
    Random(42).shuffle(satellites)

    future_times = generate_times(
        HOURS,
        STEP_SECONDS
    )

    point = wgs84.latlon(
        LATITUDE,
        LONGITUDE
    )

    # Warm up Skyfield
    benchmark_satellites(
        satellites[:1],
        future_times,
        point
    )

    print("=" * 75)

    print(
        f"{'Satellites':<15}"
        f"{'Time (s)':<15}"
        f"{'ms/Satellite':<18}"
        f"{'Satellites/s':<16}"
        f"{'Crossings'}"
    )

    print("-" * 75)

    for count in SATELLITE_COUNTS:

        if count > len(satellites):
            continue

        sample = satellites[:count]

        execution_times = []

        for _ in range(REPETITIONS):

            elapsed, crossing_count = benchmark_satellites(
                sample,
                future_times,
                point
            )

            execution_times.append(elapsed)

        median_time = median(execution_times)

        milliseconds = (
            median_time / count
        ) * 1000

        throughput = count / median_time

        print(
            f"{count:<15}"
            f"{median_time:<15.4f}"
            f"{milliseconds:<18.4f}"
            f"{throughput:<16.2f}"
            f"{crossing_count}",
            flush=True
        )


if __name__ == "__main__":
    run_benchmark()