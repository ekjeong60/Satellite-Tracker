import pytest
from cross_point import find_crossings


# Test crossing that occurs between coarse timestamps
def test_individual_crossing(orbit, catalog):

  crossings = find_crossings(
    orbit.lat,
    orbit.lon,
    norad_id=100123,
    hours=60 / 3600,
    step_seconds=30
  )

  # Verify only one satellite was retrieved
  catalog.get_satellite_by_id.assert_called_once_with(100123)
  catalog.load_satellites.assert_not_called()

  assert len(crossings) == 1

  crossing = crossings[0]

  assert crossing["norad_id"] == 100123

  assert crossing["closest_time"] == "2026-12-27T00:00:15Z"

  assert crossing["minimum_distance"] == pytest.approx(
    0, abs=0.01
  )

  assert crossing["maximum_elevation"] == pytest.approx(
    90, abs=0.01
  )

  assert crossing["entry_time"] < crossing["closest_time"]
  assert crossing["closest_time"] < crossing["exit_time"]
  assert crossing["duration_seconds"] > 0


# Check that multiple satellite results are sorted correctly
def test_multiple_satellites(orbit, catalog):

  # Create another satellite slightly behind the first
  fields = dict(
    orbit.doc["omm"],
    NORAD_CAT_ID=100124,
    MEAN_ANOMALY=13.0
  )

  later_satellite = {
    "name": "LATER",
    "norad_id": 100124,
    "omm": fields
  }

  # Return satellites in reverse arrival order
  catalog.load_satellites.return_value = [
    later_satellite,
    orbit.doc
  ]

  crossings = find_crossings(
    orbit.lat,
    orbit.lon,
    hours=2 / 60,
    radius_km=60
  )

  assert len(crossings) == 2

  assert crossings[0]["norad_id"] == 100123
  assert crossings[1]["norad_id"] == 100124

  assert crossings[0]["entry_time"] < crossings[1]["entry_time"]


# Search for a satellite that does not exist
def test_invalid_satellite(orbit, catalog):

  catalog.get_satellite_by_id.return_value = None

  with pytest.raises(ValueError, match="not found"):
    find_crossings(
      orbit.lat,
      orbit.lon,
      norad_id=999999
    )


# Satellite cannot reach the selected location during this window
def test_no_crossings(catalog):

  crossings = find_crossings(
    -90,
    0,
    hours=1 / 60
  )

  assert crossings == []


# Verify the minimum elevation filter
def test_elevation_filter(orbit, catalog):

  # Move observer slightly away from the ground track
  latitude = orbit.lat + 0.15

  low_elevation = find_crossings(
    latitude,
    orbit.lon,
    hours=1 / 60,
    radius_km=50,
    minimum_elevation=10
  )

  high_elevation = find_crossings(
    latitude,
    orbit.lon,
    hours=1 / 60,
    radius_km=50,
    minimum_elevation=89.99
  )

  assert len(low_elevation) > 0
  assert high_elevation == []