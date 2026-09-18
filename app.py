import os
import time
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import math
from satellite_be import get_current_active_satellites, parse_tle, format_satellites, search_satellite, get_lat_lon_alt

web = Flask(__name__)
CORS(web)
tle = get_current_active_satellites()
satellites = parse_tle(tle=tle)
formatted_satellites = format_satellites(satellites=satellites)
def add_coordinates(satellites):
  results = []
  for satellite in satellites:
      coordinates = get_lat_lon_alt(satellite)
      satellite_with_coordinates = satellite.copy()
      satellite_with_coordinates.update(coordinates)
      results.append(satellite_with_coordinates)
  return results


CACHE_DURATION = 2 * 60 * 60
CACHE_FILE = os.path.join(
    os.path.dirname(__file__),
    "satellite_cache.json"
)

@web.route("/")
def home():
    # Refreshes the cache only if it has expired.
    get_current_active_satellites()

    if os.path.exists(CACHE_FILE):
        cache_age = time.time() - os.path.getmtime(CACHE_FILE)

        seconds_remaining = max(
            0,
            int(CACHE_DURATION - cache_age)
        )
    else:
        seconds_remaining = 0

    return render_template(
        "dashboard.html",
        seconds_remaining=seconds_remaining
    )
#initial load
@web.route("/satellites")
def get_all_satellites():
  tle = get_current_active_satellites()
  parsed_sat = parse_tle(tle)
  satellites = list(format_satellites(parsed_sat).values())
  satellites = add_coordinates(satellites)
  return render_template("satellites.html",satellites=satellites[:15]) #now can slice

#loading more satellites
@web.route("/satellites/extend")
def load_additional_satellites():
  offset = request.args.get("offset",default=0,type=int)
  tle = get_current_active_satellites()
  parsed_sat = parse_tle(tle)
  all_satellites = list(format_satellites(parsed_sat).values())
  satellites = add_coordinates(all_satellites[offset: offset + 15]) #incrmeents of 15
  return jsonify({
        "satellites": satellites,
        "has_more": offset + 15 < len(all_satellites)
    })


@web.route("/livemap")
def load_live_map():
  return render_template("live_map.html")

@web.route("/livemap/data")
def get_live_map_data():
  all_satellites = list(formatted_satellites.values())
  satellites_coordinates = add_coordinates(all_satellites)

  return jsonify(satellites_coordinates)


@web.route("/search")
def search_satellites():
  query = request.args.get("q","").lower()
  matched_sats = []
  for sat in formatted_satellites:
    if query in sat.lower():
      matched_sats.append({"name":sat})
  return jsonify(matched_sats[:5])

@web.route("/search/<name>")
def get_satellite(name):
  sat = search_satellite(name, formatted_satellites)
  if not sat:
    return jsonify({"error": "Satellite not found"}), 404
  sat_found = sat[0]
  location = get_lat_lon_alt(sat_found)

  return jsonify({"name": sat_found["name"],
        "norad_id": sat_found["satellite_number"],
        "altitude": round(location["altitude_km"], 2),
        "latitude": round(location["latitude"], 2),
        "longitude": round(location["longitude"], 2),
        "inclination": round(math.degrees(sat_found["inclination"]), 2),
        "mean_motion": sat_found["mean_motion"],
        "status": "In Orbit"})

if __name__ == "__main__":
  web.run(debug=True)