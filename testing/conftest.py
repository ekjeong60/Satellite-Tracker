import pytest
import sys
import cross_point

from types import SimpleNamespace
from unittest.mock import Mock
from skyfield.api import EarthSatellite, wgs84


# Create a simulated satellite with OMM orbital parameters
@pytest.fixture
def orbit():

  fields = {
    "NORAD_CAT_ID": 100123,
    "OBJECT_NAME": "TEST",
    "OBJECT_ID": "2026-001A",
    "EPOCH": "2026-12-27T00:00:00.000000",
    "MEAN_MOTION": 15.2,
    "ECCENTRICITY": 0.001,
    "INCLINATION": 51.0,
    "RA_OF_ASC_NODE": 50.0,
    "ARG_OF_PERICENTER": 60.0,
    "MEAN_ANOMALY": 15.0,
    "BSTAR": 0.0,
    "MEAN_MOTION_DOT": 0.0,
    "MEAN_MOTION_DDOT": 0.0,
    "EPHEMERIS_TYPE": 0,
    "CLASSIFICATION_TYPE": "U",
    "ELEMENT_SET_NO": 999,
    "REV_AT_EPOCH": 20
  }

  # Simulate MongoDB document structure
  document = {
    "name": "TEST",
    "norad_id": 100123,
    "omm": fields
  }

  # Fixed starting time for reproducible tests
  start = cross_point.timescale.utc(2026, 12, 27)

  satellite = EarthSatellite.from_omm(
    cross_point.timescale, fields
  )

  # Select a location directly below the satellite
  # 15 seconds after the prediction starts
  latitude, longitude = wgs84.latlon_of(
    satellite.at(start + 15 / 86400)
  )

  point = wgs84.latlon(
    latitude.degrees, longitude.degrees
  )

  return SimpleNamespace(
    doc=document,
    start=start,
    sat=satellite,
    point=point,
    lat=latitude.degrees,
    lon=longitude.degrees
  )


# Simulate MongoDB retrieval without connecting to MongoDB
@pytest.fixture
def catalog(monkeypatch, orbit):

  backend = SimpleNamespace(
    get_satellite_by_id=Mock(return_value=orbit.doc),
    load_satellites=Mock(return_value=[orbit.doc])
  )

  monkeypatch.setitem(
    sys.modules, "satellite_be", backend
  )

  # Make the current time consistent across tests
  monkeypatch.setattr(
    cross_point.timescale,
    "now",
    lambda: orbit.start
  )

  return backend