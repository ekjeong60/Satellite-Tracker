from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import math
from satellite_be import get_current_active_satellites, search_satellite, get_lat_lon_alt, get_seconds_until_refresh, get_satellite_by_id
from cross_point import find_crossings, generate_trajectory, generate_crossing_markers
from datetime import datetime, timezone
from satellite_cache import get_cached_positions

web = Flask(__name__)

def add_coordinates(satellites):
  results = []
  for satellite in satellites:
    coordinates = get_lat_lon_alt(satellite)
    satellite_with_coordinates = satellite.copy()
    satellite_with_coordinates.update(coordinates)
    results.append(satellite_with_coordinates)
  return results

@web.route("/")
def home():
  get_current_active_satellites(limit=1)
  return render_template("dashboard.html", seconds_remaining=get_seconds_until_refresh())
#initial load
@web.route("/satellites")
def get_all_satellites():
  satellites = get_current_active_satellites(limit=15)
  satellites = add_coordinates(satellites)
  return render_template("satellites.html",satellites=satellites)

#loading more satellites
@web.route("/satellites/extend")
def load_additional_satellites():
  offset = request.args.get("offset",default=0,type=int)
  if offset < 0:
    return jsonify({"error": "Invalid offset"}), 400
  all_satellites = get_current_active_satellites(offset=offset, limit = 16)
  has_more = len(all_satellites) > 15
  satellites = add_coordinates(all_satellites[:15])
  return jsonify({
    "satellites": satellites,
    "has_more": has_more
  })


@web.route("/livemap")
def load_live_map():
  return render_template("live_map.html")

@web.route("/livemap/data")
def get_live_map_data():
  satellites = get_cached_positions()
  return jsonify(satellites)


@web.route("/search")
def search_satellites():
  query = request.args.get("q","").lower()
  if not query:
    return jsonify([])
  matches = search_satellite(query)

  return jsonify(matches)

@web.route("/search/<name>")
def get_satellite(name):
  sat = search_satellite(name, limit=1)
  if not sat:
    return jsonify({"error": "Satellite not found"}), 404
  sat_found = sat[0]
  location = get_lat_lon_alt(sat_found)
  
  inclination = float(sat_found["omm"]["INCLINATION"])
  mean_motion = float(sat_found["omm"]["MEAN_MOTION"])
  return jsonify({"name": sat_found["name"],
        "norad_id": sat_found["norad_id"],
        "altitude": round(location["altitude_km"], 2),
        "latitude": round(location["latitude"], 2),
        "longitude": round(location["longitude"], 2),
        "inclination": inclination,
        "mean_motion": mean_motion,
        "status": "In Orbit"})


@web.route("/crossings")
def get_crossings():
  # Retrieve and convert user inputs
  try:
    latitude = float(request.args["latitude"])
    longitude = float(request.args["longitude"])
    radius_km = float(request.args.get("radius_km", 25))
    hours = float(request.args.get("hours", 24))
    minimum_elevation = float(request.args.get("minimum_elevation", 10))
    norad_id = request.args.get("norad_id")
    if norad_id is not None:
      norad_id = int(norad_id)
  except KeyError:
    return jsonify({
      "error": "Latitude and longitude are required"
    }), 400

  except (ValueError, TypeError):
    return jsonify({
      "error": "Parameters must be valid numbers"
    }), 400

  # Reject NaN and infinity
  if not all(math.isfinite(value) for value in [
    latitude, longitude, radius_km,
    hours, minimum_elevation
  ]):
    return jsonify({
      "error": "Parameters must be finite numbers"
    }), 400

  # Validate parameter ranges
  if not -90 <= latitude <= 90:
    return jsonify({
      "error": "Latitude must be between -90 and 90"
    }), 400

  if not -180 <= longitude <= 180:
    return jsonify({
      "error": "Longitude must be between -180 and 180"
    }), 400

  if not 0 < hours <= 1000:
    return jsonify({
      "error": "Hours must be between 0 and 1000"
    }), 400

  if not 0 < radius_km <= 1000:
    return jsonify({
      "error": "Radius must be between 0 and 1000 km"
    }), 400

  if not 0 <= minimum_elevation <= 90:
    return jsonify({
      "error": "Minimum elevation must be between 0 and 90"
    }), 400

  if norad_id is not None and norad_id <= 0:
    return jsonify({
      "error": "Invalid NORAD ID"
    }), 400
  # Restrict computationally expensive full-catalog searches
  if norad_id is None and hours > 24:
    return jsonify({
        "error": (
            "All Satellites predictions are limited "
            "to 24 hours. Select a specific satellite "
            "for longer predictions."
        )
    }), 400

  # Execute crossing prediction
  try:
    crossings = find_crossings(latitude, longitude, norad_id=norad_id, radius_km=radius_km, hours=hours, minimum_elevation=minimum_elevation)
    return jsonify({
      "count": len(crossings),
      "crossings": crossings
    })
  except ValueError as e:
    return jsonify({"error": str(e)}), 400


@web.route("/trajectory")
def get_trajectory():

  # Retrieve request parameters
  norad_id = request.args.get("norad_id", type=int)

  entry_time = request.args.get("entry_time")
  closest_time = request.args.get("closest_time")
  exit_time = request.args.get("exit_time")

  # Validate satellite identification
  if norad_id is None or norad_id <= 0:
    return jsonify({
      "error": "A valid NORAD ID is required"
    }), 400

  # Validate required timestamp
  if not closest_time:
    return jsonify({
      "error": "Closest approach time is required"
    }), 400

  # Require both entry and exit if either is provided
  if (entry_time is None) != (exit_time is None):
    return jsonify({
      "error": "Both entry and exit times are required"
    }), 400

  # Convert ISO timestamps into UTC datetime objects
  def parse_timestamp(timestamp):

    parsed_time = datetime.fromisoformat(
      timestamp.replace("Z", "+00:00")
    )

    if parsed_time.tzinfo is None:
      raise ValueError

    return parsed_time.astimezone(timezone.utc)

  try:

    closest_time = parse_timestamp(closest_time)

    if entry_time is not None:

      entry_time = parse_timestamp(entry_time)
      exit_time = parse_timestamp(exit_time)

      # Validate chronological order
      if not entry_time <= closest_time <= exit_time:
        return jsonify({
          "error": "Invalid crossing time order"
        }), 400

  except (ValueError, OverflowError):

    return jsonify({
      "error": "Invalid timestamp format"
    }), 400

  # Retrieve satellite from MongoDB
  satellite = get_satellite_by_id(norad_id)

  if satellite is None:
    return jsonify({
      "error": "Satellite not found"
    }), 404

  try:

    # Generate predicted ground track
    trajectory = generate_trajectory(
      satellite,
      closest_time
    )

    # Generate crossing event coordinates
    markers = None

    if entry_time is not None:

      markers = generate_crossing_markers(
        satellite,
        entry_time,
        closest_time,
        exit_time
      )

    # Return trajectory and crossing markers
    return jsonify({
      "name": satellite["name"],
      "norad_id": norad_id,
      "point_count": len(trajectory),
      "trajectory": trajectory,
      "markers": markers
    })

  except Exception:

    web.logger.exception(
      "Trajectory calculation failed"
    )

    return jsonify({
      "error": "Unable to calculate trajectory"
    }), 500

if __name__ == "__main__":
  web.run()
