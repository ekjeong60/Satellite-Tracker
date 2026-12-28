import requests
from datetime import datetime, timezone, timedelta
#spg4
from skyfield.api import EarthSatellite, load
#mongodb connection
from database import satellites_collection, refresh_collection
import re
#new data format(TLE --> OMM)
from pymongo import UpdateOne

#ISS data need there 

CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php"
CACHE_TIME = timedelta(hours=2)
timescale = load.timescale()

#get the data from mongodb and return to usable format 
#cursor --> list
def load_satellites(offset=0, limit=0):
  #format the satellite
  #ignore id
  #get name line1, line2
  #sort by norad
  satellites = satellites_collection.find({},{
      "_id": 0,
      "name": 1,
      "norad_id": 1,
      "omm": 1,
    }).sort("norad_id", 1).skip(offset).limit(limit)
  return list(satellites)


def get_current_active_satellites(offset=0, limit=0):
  # Check last successful database refresh
  refresh = refresh_collection.find_one(
    {"_id": "active_satellites"}
  )
  if refresh:
    data_age = datetime.now(timezone.utc) - refresh["updated_at"]
    if data_age < CACHE_TIME:
      print("Using satellite data from MongoDB")
      return load_satellites(offset, limit)
  # Request OMM data in JSON format
  params = {
    "GROUP": "active",
    "FORMAT": "JSON"
  }
  try:
    response = requests.get(CELESTRAK_URL, params=params, timeout=60)
    response.raise_for_status()
    # Convert JSON response into Python dictionaries
    satellites = response.json()

  except requests.RequestException:
    existing_data = load_satellites(offset, limit)
    if existing_data:
      print("CelesTrak unavailable. Using MongoDB data.")
      return existing_data
    raise

  save_satellites_to_database(satellites)

  return load_satellites(offset, limit)

# Save OMM satellite data into MongoDB
def save_satellites_to_database(satellites):
  operations = []
  updated_at = datetime.now(timezone.utc)
  if not isinstance(satellites, list) or not satellites:
    raise ValueError("Invalid satellite data")
  for satellite in satellites:
    satellite_document = {
      "name": satellite["OBJECT_NAME"],
      "norad_id": int(satellite["NORAD_CAT_ID"]),
      "omm": satellite,
      "updated_at": updated_at}
    # Prepare database update or insertion
    operations.append(
      UpdateOne({"norad_id": satellite_document["norad_id"]}, {"$set": satellite_document}, upsert=True))
  # Execute database operations in batches
  result = satellites_collection.bulk_write(operations, ordered=False)
  # Record successful refresh after writes complete
  refresh_collection.update_one(
    {"_id": "active_satellites"},
    {"$set": {"updated_at": updated_at}},
    upsert=True
  )
  print("Received:", len(satellites))
  print("Inserted:", result.upserted_count)
  print("Updated:", result.modified_count)


def search_satellite(sat_name, limit=5):
  # NORAD ID
  if sat_name.isascii() and sat_name.isdecimal() and len(sat_name) <= 9:
    satellite = get_satellite_by_id(sat_name)

    if satellite is not None:
      return [satellite]

  #by name search
  return list(satellites_collection.find(
    {
      "name": {
        "$regex": re.escape(sat_name),
        "$options": "i"
        }
    },
    {
      "_id": 0,
      "name": 1,
      "norad_id": 1,
      "omm": 1
      }).limit(limit))

def get_lat_lon_alt(satellite_data):
  # Initialize satellite using OMM orbital data
  satellite = EarthSatellite.from_omm(timescale,satellite_data["omm"])

  current_time = timescale.now()
  geocentric = satellite.at(current_time)
  subpoint = geocentric.subpoint()

  return {
    "latitude": subpoint.latitude.degrees,
    "longitude": subpoint.longitude.degrees,
    "altitude_km": subpoint.elevation.km
  }


#time for next data refreh
def get_seconds_until_refresh():
  refresh = refresh_collection.find_one({"_id": "active_satellites"})
  if not refresh:
    return 0
  data_age = datetime.now(timezone.utc) - refresh["updated_at"]
  return max(0,int((CACHE_TIME - data_age).total_seconds()))

def get_satellite_by_id(norad_id):
  return satellites_collection.find_one(
    {"norad_id": int(norad_id)},
    {
      "_id": 0,
      "name": 1,
      "norad_id": 1,
      "omm": 1
    })