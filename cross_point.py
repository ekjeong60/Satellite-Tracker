from skyfield.api import EarthSatellite, wgs84, load
import numpy as np


#sgp4 calculation --> satellite position in space --> lat/long on the ground for selected point --> distance from that point to satellite --> will the satellite pass
timescale = load.timescale()
# Generate future timestamps once for the entire search
# don't make a timestamp for every satellite, just make one timestamp array and use it for all satellites to save time
def generate_times(hours=24, step_seconds=30):
  current_time = timescale.now()
  total_seconds = hours * 3600

  seconds = np.append(np.arange(0, total_seconds, step_seconds), total_seconds)
  return current_time + seconds / 86400


#haversine distance(earth is curved)
#get distance between 2 points
def calculate_distance(latitude1, longitude1, latitude2, longitude2):
  earth_radius_km = 6371
  # Convert degrees to radians
  latitude1 = np.radians(latitude1)
  longitude1 = np.radians(longitude1)
  latitude2 = np.radians(latitude2)
  longitude2 = np.radians(longitude2)

  difference_latitude = latitude2 - latitude1
  difference_longitude = longitude2 - longitude1

  a = (np.sin(difference_latitude / 2) ** 2 + np.cos(latitude1) * np.cos(latitude2) * np.sin(difference_longitude / 2) ** 2)
  # Prevent floating-point rounding errors
  a = np.clip(a, 0, 1)
  c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
  return earth_radius_km * c

#coarse-search groundspeed
def calculate_groundspeed(latitudes, longitudes, step_seconds):
  # Calculate distances between consecutive points
  distances = calculate_distance(latitudes[:-1], longitudes[:-1], latitudes[1:], longitudes[1:])
  # Calculate speeds in km/s
  speeds = distances / step_seconds
  return speeds

#coarse-search detection area
def calculate_detection_radius(radius_km, ground_speeds, step_seconds):
  #safety margin
  estimated_speeds = ground_speeds * 1.2
  buffer_distance = estimated_speeds * step_seconds / 2
  return radius_km + buffer_distance
  
#find satellites that fall within detectioin area
def find_candidate_intervals(distances, detection_radius):
  # Compare the distances at both ends of each interval
  closest_endpoints = np.minimum(distances[:-1], distances[1:])
  return np.where(closest_endpoints <= detection_radius)[0] # intervals where the satellite is within the detection radius

#generate finer timestamps to add to time array for coarse search
def generate_fine_times(future_times, candidate_intervals,step_seconds, fine_step=1):
  # Generate offsets within each coarse interval
  offsets = np.arange(0, step_seconds, fine_step)
  # Get starting seconds of candidate intervals
  start_seconds = candidate_intervals * step_seconds
  # Generate fine timestamps for each candidate interval
  fine_seconds = start_seconds[:, None] + offsets
  # Combine timestamps into one array
  fine_seconds = np.unique(fine_seconds.flatten())
  # Get maximum prediction duration in seconds
  max_seconds = round(float((future_times[-1] - future_times[0]) * 86400), 6)

  # Remove timestamps exceeding the requested duration
  fine_seconds = fine_seconds[fine_seconds <= max_seconds]
  # Convert seconds into Skyfield timestamps
  return future_times[0] + fine_seconds / 86400, fine_seconds

#group consequtive qualifying indices into their own crossing
def group_crossings(valid_seconds, fine_step=1):
  if valid_seconds.size == 0:
    return []

  # Calculate differences between consecutive seconds
  differences = np.diff(valid_seconds)
  # Identify breaks in the sequence
  breaks = np.where(differences > fine_step)[0] + 1

  groups = np.split(np.arange(len(valid_seconds)), breaks)
  return groups

#see if an individual satellite will pass over a specific point on Earth within a given time frame and radius
#returns an array of dictionaries with the satellite's name, norad_id, time of crossing, latitude, longitude, elevation, and distance from the selected point.
#multiple instances
def pass_through_point(satellite_data, selected_latitude, selected_longitude, future_times, point, radius_km=25, minimum_elevation=10, step_seconds=30):
  # format satellite for SGP4 propagation
  satellite = EarthSatellite.from_omm(timescale, satellite_data["omm"])
  # Calculate future satellite positions using SGP4, array of positions
  positions = satellite.at(future_times)   # (x,y,z) coordinates in space
  # Convert geocentric positions into geographic coordinates, degrees for latitudes and longitudes
  latitudes, longitudes = wgs84.latlon_of(positions)
  latitudes = latitudes.degrees
  longitudes = longitudes.degrees
  
  # Calculate distance from selected point at every timestamp
  distances = calculate_distance(selected_latitude, selected_longitude, latitudes, longitudes)

  #couarse search: calculate ground speed and detection radius
  ground_speeds = calculate_groundspeed(latitudes, longitudes, step_seconds)
  detection_radius = calculate_detection_radius(radius_km, ground_speeds, step_seconds)
  candidate_intervals = find_candidate_intervals(distances, detection_radius)
  if candidate_intervals.size == 0:
    return []
  # Fine search using 1-second intervals
  future_times, fine_seconds = generate_fine_times(future_times, candidate_intervals, step_seconds)
  # Recalculate satellite positions at finer intervals
  positions = satellite.at(future_times)
  latitudes, longitudes = wgs84.latlon_of(positions)
  latitudes = latitudes.degrees
  longitudes = longitudes.degrees

  #make new distances including the new intervals
  distances = calculate_distance(selected_latitude, selected_longitude, latitudes, longitudes)
  #check, if the satellite is within the specified radius and above the minimum elevation angle
  #filter by distance(timestamps)
  within_radius_indices = np.where(distances <= radius_km)[0]
  if within_radius_indices.size == 0:
    return []
  
  nearby_times = future_times[within_radius_indices]

  # Calculate satellite positions relative to the selected point
  topocentric = (satellite - point).at(nearby_times)
  # Get elevation(degrees)
  elevation, _, _= topocentric.altaz()
  elevations = elevation.degrees
  # Check if satellite meets the minimum elevation angle
  valid_indices = np.where(elevations >= minimum_elevation)[0]
  # Get original indices satisfying both conditions
  crossing_indices = within_radius_indices[valid_indices]
  # Get corresponding elapsed seconds
  valid_seconds = fine_seconds[crossing_indices]
  # Group consecutive observations
  groups = group_crossings(valid_seconds)


  #have the indices of the crossings, now we need to get the corresponding times and coordinates
  satellites_crossing =[]
  for group in groups:
    indices = crossing_indices[group]
    entry_index = indices[0]
    exit_index = indices[-1]
    #find closest index
    closest_index = indices[np.argmin(distances[indices])]
    #find max elevation
    maximum_elevation = np.max(elevations[valid_indices[group]])
    duration = fine_seconds[exit_index] - fine_seconds[entry_index]
    crossing = {
      "name": satellite_data["name"],
      "norad_id": satellite_data["norad_id"],
      "entry_time": future_times[entry_index].utc_iso(),
      "exit_time": future_times[exit_index].utc_iso(),
      "closest_time": future_times[closest_index].utc_iso(),
      "latitude": float(latitudes[closest_index]),
      "longitude": float(longitudes[closest_index]),
      "maximum_elevation": round(float(maximum_elevation), 2),
      "minimum_distance": round(float(distances[closest_index]), 2),
      "duration_seconds": float(duration)
    }
    satellites_crossing.append(crossing)
  return satellites_crossing

# Check crossings for all satellites
def find_crossings(selected_latitude, selected_longitude, norad_id=None, radius_km=25, hours=24, minimum_elevation=10, step_seconds=30):
  from satellite_be import get_satellite_by_id, load_satellites
  crossings = []
  # Generate future timestamps once for the entire search
  future_times = generate_times(hours, step_seconds)
  #create point
  point = wgs84.latlon(selected_latitude, selected_longitude)

  #get satellite or satellites(if no norad)
  if norad_id is not None:
    satellite = get_satellite_by_id(norad_id)
    if satellite is None:
      raise ValueError(f"Satellite with NORAD ID {norad_id} not found.")
    satellites = [satellite]  # Only check the specified satellite
  else:
    satellites = load_satellites()  # Check all satellites

  #calculations
  for satellite in satellites:
    results = pass_through_point(satellite, selected_latitude, selected_longitude, future_times, point, radius_km, minimum_elevation, step_seconds)
    crossings.extend(results)  #Combine results into one flat list
  # Sort by earliest upcoming crossing
  crossings.sort(key=lambda crossing: crossing["entry_time"])
  return crossings

# Generate predicted satellite ground track
def generate_trajectory(satellite_data, closest_time):
  # Create satellite from stored OMM data
  satellite = EarthSatellite.from_omm(
    timescale,
    satellite_data["omm"]
  )

  # Convert closest approach into Skyfield time
  center_time = timescale.from_datetime(closest_time)

  # Generate 10 minutes before and after closest approach
  # Sample satellite position every 5 seconds
  offsets = np.arange(-600, 601, 5)

  trajectory_times = center_time + offsets / 86400

  # Propagate all positions simultaneously
  positions = satellite.at(trajectory_times)

  # Convert satellite positions to ground coordinates
  latitudes, longitudes = wgs84.latlon_of(positions)

  coordinates = np.column_stack((
    latitudes.degrees,
    longitudes.degrees
  ))

  # Prevent invalid coordinates from reaching the frontend
  if not np.isfinite(coordinates).all():
    raise ValueError("Unable to calculate satellite trajectory")

  return coordinates.tolist()

# Calculate geographic positions at crossing event times
def generate_crossing_markers(
    satellite_data,
    entry_time,
    closest_time,
    exit_time
):

  # Create satellite from OMM data
  satellite = EarthSatellite.from_omm(
    timescale,
    satellite_data["omm"]
  )

  # Convert event timestamps into Skyfield times
  event_times = timescale.from_datetimes([
    entry_time,
    closest_time,
    exit_time
  ])

  # Calculate all three positions simultaneously
  positions = satellite.at(event_times)

  # Retrieve geographic coordinates
  latitudes, longitudes = wgs84.latlon_of(positions)

  coordinates = np.column_stack((
    latitudes.degrees,
    longitudes.degrees
  ))

  if not np.isfinite(coordinates).all():
    raise ValueError("Unable to calculate crossing markers")

  # Store each crossing event
  events = ["entry", "closest", "exit"]

  markers = {}

  for index, event in enumerate(events):

    markers[event] = {
      "latitude": float(coordinates[index][0]),
      "longitude": float(coordinates[index][1])
    }

  return markers