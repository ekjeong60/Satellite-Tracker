from time import perf_counter
from threading import Lock

from skyfield.api import EarthSatellite

from database import refresh_collection

from satellite_be import (
    get_current_active_satellites,
    load_satellites,
    timescale
)


# Geographic coordinate cache duration in seconds
POSITION_CACHE_TIME = 60

# Store constructed Skyfield satellite objects
satellite_objects = []

# Store calculated geographic coordinates
position_cache = None

# Track database and coordinate updates
last_database_update = None
last_position_update = None

# Prevent simultaneous cache rebuilding
cache_lock = Lock()


def get_cached_positions():

    global satellite_objects
    global position_cache
    global last_database_update
    global last_position_update

    with cache_lock:

        # Check whether orbital data needs refreshing
        get_current_active_satellites(limit=1)

        # Retrieve latest successful database update
        refresh = refresh_collection.find_one(
            {"_id": "active_satellites"}
        )

        database_update = (
            refresh["updated_at"] if refresh else None
        )

        # Rebuild satellite objects after database updates
        if (
            not satellite_objects or
            database_update != last_database_update
        ):

            print("Building satellite object cache...")

            start = perf_counter()

            satellites = load_satellites()

            satellite_objects = [
                {
                    "name": satellite["name"],
                    "norad_id": satellite["norad_id"],
                    "object": EarthSatellite.from_omm(
                        timescale,
                        satellite["omm"]
                    )
                }
                for satellite in satellites
            ]

            last_database_update = database_update

            # Invalidate previous geographic coordinates
            position_cache = None
            last_position_update = None

            print(
                f"Cached {len(satellite_objects)} satellites "
                f"in {perf_counter() - start:.2f} seconds"
            )

        # Return previously calculated coordinates
        if (
            position_cache is not None and
            last_position_update is not None and
            perf_counter() - last_position_update
            < POSITION_CACHE_TIME
        ):

            print("Using cached satellite coordinates")

            return position_cache

        # Calculate updated geographic coordinates
        print("Calculating satellite coordinates...")

        start = perf_counter()

        current_time = timescale.now()

        positions = []

        for satellite in satellite_objects:

            geocentric = satellite["object"].at(current_time)

            subpoint = geocentric.subpoint()

            positions.append({
                "name": satellite["name"],
                "norad_id": satellite["norad_id"],
                "latitude": subpoint.latitude.degrees,
                "longitude": subpoint.longitude.degrees,
                "altitude_km": subpoint.elevation.km
            })

        # Save calculated coordinates
        position_cache = positions

        last_position_update = perf_counter()

        print(
            f"Calculated {len(positions)} positions "
            f"in {perf_counter() - start:.2f} seconds"
        )

        return position_cache