#import os
#import time
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
#import math
from satellite_be import get_current_active_satellites, search_satellite, get_lat_lon_alt, get_seconds_until_refresh


web = Flask(__name__)
CORS(web)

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
    return render_template(
        "dashboard.html",
        seconds_remaining=get_seconds_until_refresh()
    )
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
  satellites = get_current_active_satellites()
  satellites = add_coordinates(satellites)
  print("Satellites loaded:", len(satellites))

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
  
  line2 = sat_found["line2"]
  inclination = float(line2[8:16])
  mean_motion = float(line2[52:63])
  return jsonify({"name": sat_found["name"],
        "norad_id": sat_found["norad_id"],
        "altitude": round(location["altitude_km"], 2),
        "latitude": round(location["latitude"], 2),
        "longitude": round(location["longitude"], 2),
        "inclination": inclination,
        "mean_motion": mean_motion,
        "status": "In Orbit"})

if __name__ == "__main__":
  web.run(debug=True)


  # def get_formatted_satellites():
  # satellites = get_current_active_satellites()
  # return {
  #   satellite["name"]: satellite
  #   for satellite in satellites
  # }