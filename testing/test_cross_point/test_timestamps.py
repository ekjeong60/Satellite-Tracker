import numpy as np
from cross_point import generate_times, generate_fine_times


# 24 hours with 30-second intervals
def test_generate_times():
  times = generate_times(hours=24, step_seconds=30)

  # 2880 intervals plus the final endpoint
  assert len(times) == 2881

  # Convert Skyfield time differences into seconds
  seconds = (times - times[0]) * 86400

  expected = np.arange(0, 86401, 30)

  np.testing.assert_allclose(
    seconds, expected, atol=0.00001, rtol=0
  )


# Generate finer timestamps only for candidate intervals
def test_generate_fine_times():
  times = generate_times(hours=1, step_seconds=30)

  candidate_intervals = np.array([0, 1, 3])

  fine_times, fine_seconds = generate_fine_times(
    times, candidate_intervals, 30
  )

  # Intervals 0-30, 30-60, and 90-120
  expected = np.concatenate([
    np.arange(0, 60),
    np.arange(90, 120)
  ])

  np.testing.assert_array_equal(fine_seconds, expected)

  actual_seconds = (fine_times - times[0]) * 86400

  np.testing.assert_allclose(
    actual_seconds, expected, atol=0.00001, rtol=0
  )


# Ensure fine timestamps do not exceed prediction window
def test_prediction_boundary():
  # Prediction duration of 65 seconds
  times = generate_times(
    hours=65 / 3600,
    step_seconds=30
  )

  candidate_intervals = np.array([2])

  fine_times, fine_seconds = generate_fine_times(
    times, candidate_intervals, 30
  )

  assert fine_seconds[0] == 60
  assert 64 <= fine_seconds[-1] <= 65


# No candidate intervals should return empty timestamps
def test_empty_candidate_intervals():
  times = generate_times(hours=1, step_seconds=30)

  candidate_intervals = np.array([], dtype=int)

  fine_times, fine_seconds = generate_fine_times(
    times, candidate_intervals, 30
  )

  assert fine_seconds.size == 0