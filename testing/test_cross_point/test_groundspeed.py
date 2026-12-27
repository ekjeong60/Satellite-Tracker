import numpy as np
from cross_point import calculate_groundspeed

# Stationary ground position should = zero ground speed
def test_stationary_satellite():
  latitudes = np.array([38, 38, 38])
  longitudes = np.array([-76, -76, -76])

  speeds = calculate_groundspeed(
    latitudes, longitudes, 30
  )

  np.testing.assert_allclose(speeds, [0, 0])


# Test known distances traveled over 30 seconds
def test_groundspeed():
  latitudes = np.array([0, 0, 0])
  longitudes = np.array([0, 1, 3])

  speeds = calculate_groundspeed(
    latitudes, longitudes, 30
  )

  expected = np.array([
    111.195 / 30,
    222.390 / 30
  ])

  np.testing.assert_allclose(speeds, expected, atol=0.0001)


# Test ground speed when crossing the international date line
def test_groundspeed_date_line():
  latitudes = np.array([0, 0])
  longitudes = np.array([179, -179])

  speeds = calculate_groundspeed(
    latitudes, longitudes, 60
  )

  expected = np.array([222.390 / 60])

  np.testing.assert_allclose(speeds, expected, atol=0.0001)