# Satellite Tracker(Satellite Crossing Stll IP)

Satellite Tracker is a Flask-based web application that tracks satellite positions, visualizes orbital data, and predicts when satellites will pass over user-selected geographic locations.

The application retrieves orbital data from **CelesTrak** and stores it in a **MongoDB NoSQL database**, utilizing a two-hour caching mechanism to reduce redundant external API requests. Using Skyfield’s **SGP4 orbital propagation model**, the application calculates satellite positions and displays them on an interactive 3D globe.

## Features

### Interactive Satellite Tracking

- Visualize satellite positions on an interactive 3D globe.
- Search for satellites by name or NORAD ID.
- View satellite information, including latitude, longitude, altitude, inclination, and mean motion.
- Browse satellite records through database-level pagination and infinite scrolling.

### Satellite Crossing Prediction

The crossing prediction feature allows users to determine which satellites will pass over a selected geographic area and when. Users can select a point on an interactive map and customize the following parameters:

- **Search Radius:** Maximum ground-track distance from the selected location.
- **Prediction Window:** How far into the future to search for satellite crossings.
- **Minimum Elevation:** Minimum angle above the observer's horizon required for a qualifying pass.

Using Skyfield’s SGP4 orbital propagation model, the application predicts future satellite positions and converts them into geographic ground-track coordinates. NumPy vectorization enables efficient processing of multiple timestamps, while the Haversine formula calculates the surface distance between each predicted ground-track position and the selected location.

Qualifying crossings are returned with their predicted entry and exit times, closest approach distance, and maximum elevation. This functionality supports location-based satellite discovery, observation planning, and orbital path analysis.

### Data Management and Optimization

- Retrieve and parse Two-Line Element (TLE) orbital data from CelesTrak.
- Store and update satellite records in MongoDB using unique NORAD identifiers.
- Implement two-hour data caching to minimize redundant API requests.
- Utilize database indexing and pagination to improve retrieval performance.
- Implement debounced search requests to reduce unnecessary database queries.
- Use NumPy vectorization to optimize orbital predictions and geographic distance calculations.

## Technologies Used

| Technology | Purpose |
|------------|---------|
| Python | Backend development and computational logic |
| Flask | Web server, routing, and REST API endpoints |
| MongoDB | NoSQL database storage and caching |
| PyMongo | MongoDB integration |
| Skyfield | Astronomical calculations and coordinate transformations |
| SGP4 | Satellite orbital propagation |
| NumPy | Vectorized numerical computations |
| CelesTrak | Satellite orbital data retrieval |
| Globe.gl | Interactive 3D Earth visualization |
| JavaScript | Frontend functionality and asynchronous requests |
| HTML & CSS | User interface structure and styling |
