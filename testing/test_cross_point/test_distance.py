import pytest
import numpy as np
from cross_point import calculate_distance

# Test that identical coordinates return zero distance
def test_same_coordinates():
  # Arrange
  latitude = 38.9897
  longitude = -76.9378
  # Act
  distance = calculate_distance(latitude, longitude, latitude, longitude)
  # Assert
  assert distance == pytest.approx(0)

# One degree of latitude is approximately 111.195 km
def test_one_degree_latitude():
  distance = calculate_distance(0, 0, 1, 0)
  assert distance == pytest.approx(111.195, abs=0.001)

# Maximum distance between two points on Earth
def test_opposite_points():
  distance = calculate_distance(0, 0, 0, 180)

  assert distance == pytest.approx(20015.087, abs=0.001)

# Make sure longitude wraps around correctly
def test_international_date_line():
  distance = calculate_distance(0, 179, 0, -179)

  assert distance == pytest.approx(222.390, abs=0.001)

# Different longitudes at the North Pole represent the same point
def test_north_pole():
  distance = calculate_distance(90, 0, 90, 90)

  assert distance == pytest.approx(0, abs=0.001)


# Distance from A to B should equal distance from B to A
def test_symmetry():
  distance1 = calculate_distance(38, -76, -20, 45)
  distance2 = calculate_distance(-20, 45, 38, -76)

  assert distance1 == pytest.approx(distance2)


# Test multiple satellite positions simultaneously
def test_vectorization():
  latitudes = np.array([0, 1, 2])
  longitudes = np.array([0, 0, 0])

  distances = calculate_distance(
    0, 0, latitudes, longitudes
  )

  expected = np.array([0, 111.195, 222.390])

  np.testing.assert_allclose(distances, expected, atol=0.001)