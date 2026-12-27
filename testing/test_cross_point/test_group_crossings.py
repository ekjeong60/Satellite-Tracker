import numpy as np
from cross_point import group_crossings


# No crossing observations
def test_empty_crossings():
  seconds = np.array([])

  groups = group_crossings(seconds)

  assert groups == []


# Only one qualifying observation
def test_single_observation():
  seconds = np.array([12])

  groups = group_crossings(seconds)

  assert len(groups) == 1

  np.testing.assert_array_equal(groups[0], [0])


# Consecutive timestamps should represent one crossing
def test_single_crossing():
  seconds = np.array([12, 13, 14])

  groups = group_crossings(seconds)

  assert len(groups) == 1

  np.testing.assert_array_equal(groups[0], [0, 1, 2])


# Separate observations into three crossings
def test_multiple_crossings():
  seconds = np.array([12, 13, 50, 51, 99])

  groups = group_crossings(seconds)

  assert len(groups) == 3

  np.testing.assert_array_equal(groups[0], [0, 1])
  np.testing.assert_array_equal(groups[1], [2, 3])
  np.testing.assert_array_equal(groups[2], [4])


# Test grouping with a different time resolution
def test_custom_fine_step():
  seconds = np.array([10, 12, 14, 20])

  groups = group_crossings(seconds, fine_step=2)

  assert len(groups) == 2

  np.testing.assert_array_equal(groups[0], [0, 1, 2])
  np.testing.assert_array_equal(groups[1], [3])