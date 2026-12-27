import numpy as np
from time import perf_counter
from skyfield.api import wgs84
from cross_point import pass_through_point, calculate_distance


def test_prediction_performance(orbit):

  # Generate 30-second timestamps for one hour
  coarse_times = orbit.start + np.arange(
    0, 3601, 30
  ) / 86400

  # Start optimized algorithm timer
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

  optimized_time = perf_counter() - start

  # Start brute-force algorithm timer
  start = perf_counter()

  # Calculate every second for one hour
  times = orbit.start + np.arange(3600) / 86400

  positions = orbit.sat.at(times)

  latitudes, longitudes = wgs84.latlon_of(positions)

  distances = calculate_distance(
    orbit.lat,
    orbit.lon,
    latitudes.degrees,
    longitudes.degrees
  )

  # Calculate elevation at every timestamp
  topocentric = (orbit.sat - orbit.point).at(times)

  elevation, _, _ = topocentric.altaz()

  # Check both crossing conditions
  valid = (
    (distances <= 25) &
    (elevation.degrees >= 10)
  )

  # Find beginning and ending of each crossing
  starts = np.flatnonzero(
    valid & ~np.r_[False, valid[:-1]]
  )

  ends = np.flatnonzero(
    valid & ~np.r_[valid[1:], False]
  )

  brute_force_results = [
    (times[i].utc_iso(), times[j].utc_iso())
    for i, j in zip(starts, ends)
  ]

  brute_force_time = perf_counter() - start

  # Display performance measurements
  print(f"\nOptimized time: {optimized_time:.6f} seconds")
  print(f"Brute-force time: {brute_force_time:.6f} seconds")
  print(f"Speedup: {brute_force_time / optimized_time:.2f}x")

  # Verify that both algorithms detected the same crossings
  optimized_windows = [
    (crossing["entry_time"], crossing["exit_time"])
    for crossing in optimized_results
  ]

  assert len(brute_force_results) > 0
  assert optimized_windows == brute_force_results