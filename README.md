# Satellite Tracker & Orbital Prediction

[**Live Website**](https://16.58.217.96/)

Satellite Tracker is a full-stack web application that tracks over **17,000 active satellites**, visualizes their positions on an interactive 3D globe, and predicts when satellites will pass over user-selected geographic locations.

The application retrieves orbital data from **CelesTrak**, stores it in **MongoDB**, and uses **SGP4 orbital propagation** to calculate satellite positions and predict future trajectories.

## Features

### Dashboard

- View an overview of satellite tracking information.
- Search for individual satellites.
- Monitor the time remaining until the next orbital data refresh.

### Satellite Directory

- Browse over 17,000 active satellites.
- Search by satellite name or NORAD ID.
- View orbital information, including altitude, inclination, latitude, longitude, and mean motion.
- Browse satellite records through infinite scrolling.

### Interactive Live Map

- Visualize satellite positions on an interactive 3D globe.
- Rotate and zoom into geographic locations.
- Search for satellites by name or NORAD ID.
- Select individual satellites to view their current position and altitude.

### Satellite Crossing Prediction

- Select a location by double-clicking the globe, entering coordinates, or searching an address.
- Customize the search radius, prediction window, and minimum elevation.
- Predict crossings for a specific satellite or the entire satellite catalog.
- Customize the number of displayed results.
- Visualize predicted satellite trajectories and crossing locations.

Each predicted crossing provides:

- Satellite name and NORAD ID
- Entry and exit times
- Time of closest approach
- Duration within the selected radius
- Minimum ground-track distance
- Maximum elevation
- Interactive trajectory visualization

## Performance and Optimization

- Implemented vectorized Haversine calculations, adaptive detection buffers, and coarse-to-fine time sampling to improve prediction efficiency.
- Reduced prediction execution time by **33%** compared with brute-force calculations in local benchmarks.
- Reduced live map API response latency by **94%**, from 2.8 seconds to 163 milliseconds through multi-level caching in local benchmarks.
- Implemented MongoDB bulk updates and automatic cache invalidation.
- Configured orbital data to refresh on request after two hours and satellite position caching for 60 seconds.

## Technologies Used

| Category | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript, Globe.gl |
| Backend | Python, Flask, REST APIs |
| Database | MongoDB Atlas, PyMongo |
| Orbital Calculations | Skyfield, SGP4, NumPy |
| Testing | Pytest |
| Cloud & Deployment | Docker, AWS EC2, Gunicorn, Nginx |
| Security | HTTPS, Let's Encrypt, Certbot |
| External Data | CelesTrak, OpenStreetMap, Photon |

## Testing

- Unit testing for distance calculations, ground speed, and crossing detection.
- Integration testing for satellite crossing predictions.
- API endpoint testing and input validation.
- Performance benchmarking against brute-force calculations.
- Scalability, memory consumption, and caching benchmarks.

## Deployment

The application is containerized using Docker and deployed on AWS EC2 using Gunicorn as the application server and Nginx as a reverse proxy.

HTTPS encryption is provided through Let's Encrypt with automated certificate renewal using Certbot.

## Data Sources

- [CelesTrak](https://celestrak.org/) – Satellite orbital data
- [OpenStreetMap](https://www.openstreetmap.org/) – Geographic map data
- [Photon](https://photon.komoot.io/) – Address and location search

## Author

**Ethan Jeong**  
University of Maryland, College Park  
Computer Science | Cybersecurity

[GitHub](https://github.com/ekjeong60) | [LinkedIn](https://www.linkedin.com/in/ethan-jeong-02a8392b8/)
