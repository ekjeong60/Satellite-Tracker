import numpy as np
from cross_point import (
  calculate_detection_radius,
  find_candidate_intervals
)
#testing intervals for detection radius and candidate intervals

# Test detection radius for stationary and moving satellites
def test_detection_radius():
  radius_km = 25
  ground_speeds = np.array([0, 7])
  step_seconds = 30

  radii = calculate_detection_radius(
    radius_km, ground_speeds, step_seconds
  )

  # 25 + (0 * 1.2 * 15) = 25
  # 25 + (7 * 1.2 * 15) = 151
  expected = np.array([25, 151])

  np.testing.assert_allclose(radii, expected)


# Test satellite exactly on detection boundary
def test_detection_boundary():
  distances = np.array([200, 151, 210, 300])
  detection_radius = 151

  indices = find_candidate_intervals(
    distances, detection_radius
  )

  expected = np.array([0, 1])

  np.testing.assert_array_equal(indices, expected)


# Test different detection radii for different intervals
def test_dynamic_detection():
  distances = np.array([40, 90, 60])
  detection_radius = np.array([35, 70])

  indices = find_candidate_intervals(
    distances, detection_radius
  )

  expected = np.array([1])

  np.testing.assert_array_equal(indices, expected)


# Satellite never enters detection radius
def test_no_candidates():
  distances = np.array([200, 300, 400])
  detection_radius = 151

  indices = find_candidate_intervals(
    distances, detection_radius
  )

  assert indices.size == 0