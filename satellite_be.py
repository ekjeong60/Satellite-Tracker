import requests
import math
from datetime import datetime, timezone, timedelta
import pandas
import json
import os

#ISS data need there 

CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php"
CACHE_DATA = "satellite_cache.json"
CACHE_TIME = timedelta(hours=2)

def get_current_active_satellites():
  #initial cache for < 2 hrs and if celestrak doesnt work
  cache = None
  #if time < 2 hrs just load from cache
  if os.path.exists(CACHE_DATA):
    with open(CACHE_DATA, "r") as data:
      cache = json.load(data)
      last_open = datetime.fromisoformat(cache["time"])
      if datetime.now(timezone.utc) - last_open < CACHE_TIME:
        print("Using cached data")
        return cache["data"]
  #loading data from requests
  params = {
    "GROUP": "active",
    "FORMAT": "TLE",
  }
  response = requests.get(CELESTRAK_URL, params=params)
  if response.status_code != 200:
    if os.path.exists(CACHE_DATA):
      return cache["data"]

  with open(CACHE_DATA, "w") as data:
    json.dump({
      "time": datetime.now(timezone.utc).isoformat(),
      "data": response.text,
    }, data)
  print("Fetched new data")
  return response.text


def parse_tle(tle):
  line_data = [line.strip() for line in tle.split("\n") if line.strip()]
  satellites = []
  #a satellite is every 3 lines so make dictorany of dictionary and add it to the satellites list
  for i in range(0, len(line_data), 3):
    sat = {line_data[i]: {
      "line1": line_data[i + 1],
      "line2": line_data[i + 2],
    }}
    satellites.append(sat)
  return satellites

def get_satellite_data(satellite):
  name = list(satellite.keys())[0]
  #line2 is important one
  line1 = satellite[name]["line1"]
  line2 = satellite[name]["line2"]
  satellite_number = int(line2[2:7])
  incliniation = math.radians(float(line2[8:16]))
  raan = math.radians(float(line2[17:25]))
  eccentricity = float("0." + line2[26:33])
  arg_of_perigee = math.radians(float(line2[34:42]))
  mean_anomaly = math.radians(float(line2[43:51]))
  mean_motion = float(line2[52:63])
  epoch = line1[18:32]
  return {
        "name": name,
        "satellite_number": satellite_number,
        "epoch": epoch,
        "inclination": incliniation,
        "raan": raan,
        "eccentricity": eccentricity,
        "arg_of_perigee": arg_of_perigee,
        "mean_anomaly": mean_anomaly,
        "mean_motion": mean_motion,
}
#make it easier to find data through names by dictionary
def format_satellites(satellites):
  data = {}
  for sat in satellites:
    s_data = get_satellite_data(sat)
    name = s_data["name"]
    data[name] = s_data
  return data

def search_satellite(sat_name, all_data):
  results = []
  for name, data in all_data.items():
    if sat_name.upper() in name.upper():
      results.append(data)
  return results
#make epoch into actual date and time
def convert_epoch(epoch):
  #last 2 digits
  year = int(epoch[0:2])
  # number of days
  days = float(epoch[2:])
  if year < 57:
    year += 2000
  else:
    year += 1900
  #request time - epoch time
  time = datetime(year, 1, 1, tzinfo = timezone.utc) + timedelta(days = days - 1)
  #time in seconds
  seconds = (datetime.now(timezone.utc) - time).total_seconds()
  return {
    "time": time,
    "seconds": seconds,
  }

def mean_motion_rad_sec(motion):
  return motion * 2 * math.pi / 86400

#starting keplers equation
def get_current_mean_anomaly(satellite_data):
  #initial mean anomoly + mean motion(current_time - epoch_time)
  times = convert_epoch(satellite_data["epoch"])
  mean_motion = mean_motion_rad_sec(satellite_data["mean_motion"])
  return (satellite_data["mean_anomaly"] + (mean_motion * (times["seconds"]))) % (2 * math.pi)

#can't be perfect just need to be within a small margin of correction/error
def get_eccentric_anomaly(mean_anomaly, eccentricity):
  error = math.inf
  past_e = mean_anomaly
  while(error > 1E-12):
    e_anomaly = past_e - eccentricity * math.sin(past_e) - mean_anomaly
    #stopping point 10E-12
    #use newtons law E(n+1) = f(en)/f'(en) 1-ecosE
    e_anomaly_prime = (1 - eccentricity * math.cos(past_e))
    new_anomaly = past_e - (e_anomaly / e_anomaly_prime)
    error = abs(past_e - new_anomaly)
    past_e = new_anomaly
  return past_e

def get_true_anomaly(mean_anomaly, eccentricity):
  eccentric_anomaly = get_eccentric_anomaly(mean_anomaly=mean_anomaly, eccentricity=eccentricity)
  true_a = 2 * math.atan(math.sqrt((1 + eccentricity) / (1 - eccentricity)) * math.tan(eccentric_anomaly / 2))
  return true_a
  
#finding the distnace from satellite to the earth center
def get_semi_major_axis(satellite_data):
   earth_mu = 398600.44
   n = mean_motion_rad_sec(satellite_data["mean_motion"])
   sma = (earth_mu / (n**2))**(1/3)
   return sma

def get_radius(satellite_data):
  a = get_semi_major_axis(satellite_data=satellite_data)
  eccentricity = satellite_data["eccentricity"]
  mean_anomaly = get_current_mean_anomaly(satellite_data=satellite_data)
  theta = get_true_anomaly(mean_anomaly=mean_anomaly, eccentricity=eccentricity)
  r = (a * (1 - eccentricity**2)) / (1 + eccentricity * math.cos(theta))
  return r

#x,y orbital coords
def get_spatial_cords(satellite_data):
  r = get_radius(satellite_data=satellite_data)
  mean_anomally = get_current_mean_anomaly(satellite_data=satellite_data)
  true_anomaly = get_true_anomaly(mean_anomaly=mean_anomally, eccentricity=satellite_data["eccentricity"])
  return (r * math.cos(true_anomaly), r * math.sin(true_anomaly))

def get_eci(satellite_data):
  (x, y) = get_spatial_cords(satellite_data=satellite_data)
  omega = satellite_data["arg_of_perigee"]
  inclination = satellite_data["inclination"]
  cap_omega = satellite_data["raan"]

  r11 = math.cos(cap_omega) * math.cos(omega) -  math.sin(cap_omega) * math.sin(omega) * math.cos(inclination)
  r12 = -math.cos(cap_omega) * math.sin(omega) - math.sin(cap_omega) * math.cos(omega) * math.cos(inclination)

  r21 = math.sin(cap_omega) * math.cos(omega) + math.cos(cap_omega) * math.sin(omega) * math.cos(inclination)
  r22 = -math.sin(cap_omega) * math.sin(omega) + math.cos(cap_omega) * math.cos(omega) * math.cos(inclination)

  r31 = math.sin(omega) * math.sin(inclination)
  r32 = math.cos(omega) * math.sin(inclination)

  x_eci = r11 * x + r12 * y
  y_eci = r21 * x + r22 * y
  z_eci = r31 * x + r32 * y
  return (x_eci, y_eci, z_eci)

def get_gmst():
  current_time = datetime.now(timezone.utc)
  year = current_time.year
  month = current_time.month
  day = current_time.day
  hour = current_time.hour
  minute = current_time.minute
  second = current_time.second
  ts = pandas.Timestamp(year=year, month=month, day=day, hour=hour, minute=minute, second=second, tz = "utc")
  julian_date = ts.to_julian_date()
  t = (julian_date - 2451545.0) / 36525.0
  gmst = 280.46061837 + 360.98564736629 * (julian_date - 2451545.0) + 0.000387933 * t**2 - (t**3 / 38710000)
  gmst %= 360
  return math.radians(gmst)


def get_ecef(satellite_data):
  (x_eci, y_eci, z_eci) = get_eci(satellite_data=satellite_data)
  gmst = get_gmst()
  x_ecef = (math.cos(gmst) * x_eci + math.sin(gmst) * y_eci)
  y_ecef = (-math.sin(gmst) * x_eci + math.cos(gmst) * y_eci)
  z_ecef = z_eci
  return (x_ecef, y_ecef, z_ecef)
#in Km
def get_lat_lon_alt(satellite_data):
  x,y,z = get_ecef(satellite_data=satellite_data)
  semi_major = 6378.137
  semi_minor = 6356.752
  long = math.atan2(y, x)
  es = (semi_major**2 - semi_minor**2) / (semi_major**2)
  pvr = (semi_major**2 - semi_minor**2) / (semi_minor**2)
  p = math.sqrt(x**2 + y**2)
  theta = math.atan2(z * semi_major, p * semi_minor)
  lat = math.atan2(z + pvr * semi_minor * math.sin(theta)**3, p - es * semi_major * math.cos(theta) ** 3)
  n = semi_major / math.sqrt(1 - es * math.sin(lat)**2)
  alt = p / math.cos(lat) - n
  return {
      "latitude": math.degrees(lat),
      "longitude": math.degrees(long),
      "altitude_km": alt
  }