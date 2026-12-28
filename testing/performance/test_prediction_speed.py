import numpy as np

from time import perf_counter
from statistics import median
from skyfield.api import wgs84

from cross_point import (
    pass_through_point,
    calculate_distance
)


def test_prediction_performance(orbit):

    repetitions = 5

    optimized_times = []
    brute_force_times = []

    # Generate 30-second timestamps
    coarse_times = orbit.start + np.arange(
        0, 3601, 30
    ) / 86400

    # Generate 1-second timestamps
    fine_times = orbit.start + np.arange(
        0, 3600, 1
    ) / 86400

    for _ in range(repetitions):

        # Optimized algorithm
        start = perf_counter()

        optimized_results = pass_through_point(
            orbit.doc,
            orbit.lat,
            orbit.lon,
            coarse_times,
            orbit.point,
            radius_km=25,
            minimum_elevation=10,
            step_seconds=30
        )

        optimized_times.append(
            perf_counter() - start
        )

        # Brute-force algorithm
        start = perf_counter()

        positions = orbit.sat.at(fine_times)

        latitudes, longitudes = wgs84.latlon_of(
            positions
        )

        distances = calculate_distance(
            orbit.lat,
            orbit.lon,
            latitudes.degrees,
            longitudes.degrees
        )

        # Calculate elevation every second
        topocentric = (
            orbit.sat - orbit.point
        ).at(fine_times)

        elevation, _, _ = topocentric.altaz()

        # Check crossing conditions
        valid = (
            (distances <= 25) &
            (elevation.degrees >= 10)
        )

        # Identify crossing boundaries
        starts = np.flatnonzero(
            valid & ~np.r_[False, valid[:-1]]
        )

        ends = np.flatnonzero(
            valid & ~np.r_[valid[1:], False]
        )

        brute_force_results = [
            (
                fine_times[i].utc_iso(),
                fine_times[j].utc_iso()
            )
            for i, j in zip(starts, ends)
        ]

        brute_force_times.append(
            perf_counter() - start
        )

        # Compare crossing intervals
        optimized_windows = [
            (
                crossing["entry_time"],
                crossing["exit_time"]
            )
            for crossing in optimized_results
        ]

        assert len(brute_force_results) > 0

        assert optimized_windows == brute_force_results

    optimized_time = median(optimized_times)
    brute_force_time = median(brute_force_times)

    speedup = brute_force_time / optimized_time

    improvement = (
        (brute_force_time - optimized_time)
        / brute_force_time
    ) * 100

    print("\nALGORITHM PERFORMANCE")
    print("=" * 50)

    print(f"Trials: {repetitions}")
    print(f"Optimized: {optimized_time:.6f} seconds")
    print(f"Brute Force: {brute_force_time:.6f} seconds")
    print(f"Speedup: {speedup:.2f}x")
    print(f"Execution time reduction: {improvement:.2f}%")
    print("Crossing intervals match successfully")