import pytest
import app

from unittest.mock import Mock


@pytest.fixture
def client():
  app.web.config["TESTING"] = True

  with app.web.test_client() as client:
    yield client

  
# Test invalid API parameters
@pytest.mark.parametrize("query", [
  "longitude=-77",
  "latitude=38.9",
  "latitude=100&longitude=-77",
  "latitude=-100&longitude=-77",
  "latitude=38.9&longitude=200",
  "latitude=38.9&longitude=-200",
  "latitude=38.9&longitude=-77&radius_km=-5",
  "latitude=38.9&longitude=-77&radius_km=1001",
  "latitude=38.9&longitude=-77&hours=0",
  "latitude=38.9&longitude=-77&hours=1001",
  "latitude=38.9&longitude=-77&minimum_elevation=100",
  "latitude=38.9&longitude=-77&minimum_elevation=-1",
  "latitude=38.9&longitude=-77&norad_id=-1",
  "latitude=38.9&longitude=-77&norad_id=abc",
  "latitude=38.9&longitude=-77&hours=abc",
  "latitude=38.9&longitude=-77&radius_km=abc",
  "latitude=38.9&longitude=-77&minimum_elevation=abc",
  "latitude=nan&longitude=-77",
  "latitude=38.9&longitude=inf"
])

def test_invalid_parameters(client, monkeypatch, query):

  mock_prediction = Mock()

  monkeypatch.setattr(
    app, "find_crossings", mock_prediction
  )

  response = client.get(f"/crossings?{query}")

  assert response.status_code == 400
  assert "error" in response.get_json()

  mock_prediction.assert_not_called()


def test_successful_crossing(client, monkeypatch):

  fake_crossings = [
    {
      "name": "ISS (ZARYA)",
      "norad_id": 25544,
      "duration_seconds": 27.0,
      "minimum_distance": 13.1,
      "maximum_elevation": 88.08
    }
  ]

  mock_prediction = Mock(return_value=fake_crossings)

  monkeypatch.setattr(
    app, "find_crossings", mock_prediction
  )

  response = client.get(
    "/crossings?latitude=38.9&longitude=-77"
    "&norad_id=25544&radius_km=100&hours=24"
  )

  data = response.get_json()

  assert response.status_code == 200
  assert data["count"] == 1
  assert data["crossings"] == fake_crossings

  mock_prediction.assert_called_once_with(
    38.9,
    -77.0,
    norad_id=25544,
    radius_km=100.0,
    hours=24.0,
    minimum_elevation=10.0
  )


def test_no_crossings(client, monkeypatch):

  mock_prediction = Mock(return_value=[])

  monkeypatch.setattr(
    app, "find_crossings", mock_prediction
  )

  response = client.get(
    "/crossings?latitude=38.9&longitude=-77"
  )

  assert response.status_code == 200

  assert response.get_json() == {
    "count": 0,
    "crossings": []
  }

  # Verify default parameters
  mock_prediction.assert_called_once_with(
    38.9,
    -77.0,
    norad_id=None,
    radius_km=25.0,
    hours=24.0,
    minimum_elevation=10.0
  )


def test_prediction_error(client, monkeypatch):

  mock_prediction = Mock(
    side_effect=ValueError("Satellite not found")
  )

  monkeypatch.setattr(
    app, "find_crossings", mock_prediction
  )

  response = client.get(
    "/crossings?latitude=38.9&longitude=-77"
    "&norad_id=999999999"
  )

  assert response.status_code == 400

  assert response.get_json() == {
    "error": "Satellite not found"
  }
