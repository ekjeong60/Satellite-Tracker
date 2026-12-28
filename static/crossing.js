/*
 * Crossing prediction location management
 */
console.log("Crossings.js successfully loaded");
let selectedLocation = null;
// Store all predictions returned by the backend
let allCrossings = [];
const latitudeInput = document.getElementById("crossing-latitude");
const longitudeInput = document.getElementById("crossing-longitude");

// Currently displayed satellite trajectory
let activeTrajectory = null;
// Manage ongoing trajectory requests
let trajectoryController = null;
// Store currently displayed crossing markers
let activeCrossingMarkers = [];


// Search radius input
const radiusInput = document.getElementById("crossing-radius");
// Earth radius in kilometers
const EARTH_RADIUS_KM = 6371;

// Address search references
const addressInput = document.getElementById("address-input");
const addressSearchButton = document.getElementById("address-search-button");
const addressResults = document.getElementById("address-results");

// Prediction settings
const hoursInput = document.getElementById("crossing-hours");
const elevationInput = document.getElementById("crossing-elevation");
const satelliteSelection = document.getElementById("satellite-selection");
const noradContainer = document.getElementById("norad-container");
const noradInput = document.getElementById("crossing-norad");
const limitInput = document.getElementById("crossing-limit");
const predictButton = document.getElementById("predict-button");
const predictionStatus = document.getElementById("prediction-status");
const crossingResults = document.getElementById("crossing-results");

// Prediction sidebar management
const predictionSettingsPanel = document.getElementById("prediction-settings-panel");
const predictionResultsPanel = document.getElementById("prediction-results-panel");
const resultsSummary = document.getElementById("results-summary");
const backSearchButton = document.getElementById("back-search-button");

const crossingSort = document.getElementById("crossing-sort");
const crossingSortContainer = document.querySelector(".crossing-sort-container");

// Geographic map legend
const crossingLegend = document.getElementById("crossing-legend");

/*
 * Store selected geographic coordinates, populate input fields, and display marker on globe(with radius)
 */
function selectLocation(latitude, longitude) {
  locationError.hidden = true;
  trajectoryController?.abort();
  activeTrajectory = null;
  activeCrossingMarkers = [];
  crossingLegend.hidden = true;

  showPredictionResults(false);
  selectedLocation = {
    latitude: latitude,
    longitude: longitude
  };

  // Populate coordinate inputs
  latitudeInput.value = latitude.toFixed(5);
  longitudeInput.value = longitude.toFixed(5);

  // Display selected geographic location
  displayLocationMarker();

  // Display search radius
  displaySearchRadius();

  console.log("Selected location:", selectedLocation);
}

/*
 * Display selected location and crossing event markers
 */
function displayLocationMarker() {
  if (!selectedLocation || currentMode !== "crossing") {
    globe.htmlElementsData([]);
    return;
  }

  // Combine selected location and crossing markers
  const markers = [
    {
      ...selectedLocation,
      type: "location"
    },
    ...activeCrossingMarkers
  ];

  globe
    .htmlLat("latitude")
    .htmlLng("longitude")
    .htmlAltitude(0.00004)
    .htmlElement((marker) => {

      // Original selected location marker
      if (marker.type === "location") {
        const element = document.createElement("div");
        element.className = "location-marker";
        return element;
      }

      // Crossing event marker
      const element = document.createElement("button");
      element.type = "button";
      element.className = `crossing-marker marker-${marker.type}`;

      element.style.pointerEvents = "auto";

      // Create marker tooltip
      const tooltip = document.createElement("div");

      tooltip.className = "crossing-marker-tooltip";

      const title = document.createElement("strong");
      title.textContent = marker.label;

      const time = document.createElement("span");
      time.textContent = formatCrossingTime(marker.time);

      const coordinates = document.createElement("span");

      coordinates.textContent = `${marker.latitude.toFixed(4)}°, ` + `${marker.longitude.toFixed(4)}°`;

      tooltip.append(title, time, coordinates);

      element.appendChild(tooltip);

      // Prevent marker interaction from selecting a new location
      element.addEventListener("dblclick", (event) => {
        event.stopPropagation();
      });

      return element;

    }).htmlElementsData(markers);
}

/*
 * Retrieve coordinates when Earth is double-clicked
 */
const mapContainer = document.getElementById("satellite-map");

mapContainer.addEventListener("dblclick", (event) => {

  console.log("Double click detected");

  // Only allow location selection in crossing mode
  if (currentMode !== "crossing") {
    return;
  }

  // Get position of the globe container
  const rect = mapContainer.getBoundingClientRect();

  // Calculate relative mouse coordinates
  const x = event.clientX - rect.left;
  const y = event.clientY - rect.top;

  // Convert pixel coordinates into geographic coordinates
  const coordinates = globe.toGlobeCoords(x, y);

  // Ignore clicks outside Earth
  if (!coordinates) {
    return;
  }

  // Update selected coordinates
  selectLocation(coordinates.lat, coordinates.lng);

}, true);

/*
 * Calculate geographic coordinates around a
 * selected point at a specified radius.
 */
function generateRadiusCircle(latitude, longitude, radiusKm) {

  const points = [];
  const segments = 128;

  // Convert center coordinates to radians
  const lat = latitude * Math.PI / 180;
  const lng = longitude * Math.PI / 180;

  // Calculate angular distance
  const distance = radiusKm / EARTH_RADIUS_KM;

  // Generate points around the circumference
  for (let i = 0; i < segments; i++) {

    const bearing = (2 * Math.PI * i) / segments;

    // Calculate destination latitude
    const newLat = Math.asin(
      Math.max(-1, Math.min(1,
        Math.sin(lat) * Math.cos(distance) +
        Math.cos(lat) * Math.sin(distance) * Math.cos(bearing)
      ))
    );

    // Calculate destination longitude
    const newLng = lng + Math.atan2(
      Math.sin(bearing) * Math.sin(distance) * Math.cos(lat),
      Math.cos(distance) - Math.sin(lat) * Math.sin(newLat)
    );

    // Convert back to degrees
    const latDegrees = newLat * 180 / Math.PI;
    const lngDegrees = newLng * 180 / Math.PI;

    points.push([
      latDegrees,
      ((lngDegrees + 540) % 360) - 180
    ]);

  }

  // Connect the final point to the first point
  points.push(points[0]);

  return points;
}

/*
 * Display geographic search radius
 */
function displaySearchRadius() {
  // Require crossing mode and a selected location
  if (currentMode !== "crossing" || !selectedLocation) {
    globe.pathsData([]);
    globe.polygonsData([]);
    return;
  }

  const radiusKm = Number(radiusInput.value);
  // Validate search radius
  if (!Number.isFinite(radiusKm) || radiusKm < 1 || radiusKm > 1000) {
    globe.pathsData([]);
    globe.polygonsData([]);
    return;
  }
  // Generate geographic circle
  const circle = generateRadiusCircle(
    selectedLocation.latitude,
    selectedLocation.longitude,
    radiusKm
  );
  // Convert coordinates into GeoJSON format
  const polygonCoordinates = circle.map(
    ([lat, lng]) => [lng, lat]
  );
  // Create geographic polygon
  const radiusPolygon = {
    type: "Feature",
    geometry: {
      type: "Polygon",
      coordinates: [polygonCoordinates]
    }
  };
  // Render translucent interior
  globe
    .polygonCapColor(() => "rgba(109, 40, 217, 0.20)")
    .polygonSideColor(() => "rgba(0, 0, 0, 0)")
    .polygonAltitude(0.000015)
    .polygonCapCurvatureResolution(0.2)
    .polygonsTransitionDuration(0)
    .polygonsData([radiusPolygon]);

  // Store geographic paths
    const paths = [circle];
    // Include selected satellite trajectory
    if (activeTrajectory) {
      paths.push(activeTrajectory);
    }

    // Render search radius and satellite trajectory
    globe
      .pathColor((path) =>
        path === activeTrajectory
          ? "#003B8E"
          : "#6D28D9"
      )
      .pathStroke((path) =>
        path === activeTrajectory
          ? 1.5
          : 0.4
      )
      .pathPointAlt(0.00002)
      .pathTransitionDuration(0)
      .pathsData(paths);
}


/*
 * Manual coordinate selection
 */

const setLocationButton =
  document.getElementById("set-location-button");

const locationError =
  document.getElementById("location-error");


function setManualLocation() {

  const latitude = latitudeInput.valueAsNumber;
  const longitude = longitudeInput.valueAsNumber;

  // Validate coordinates
  if (!Number.isFinite(latitude) ||
      latitude < -90 || latitude > 90) {

    locationError.textContent =
      "Latitude must be between -90 and 90.";

    locationError.hidden = false;
    return;
  }

  if (!Number.isFinite(longitude) ||
      longitude < -180 || longitude > 180) {

    locationError.textContent =
      "Longitude must be between -180 and 180.";

    locationError.hidden = false;
    return;
  }

  // Update marker and search radius
  selectLocation(latitude, longitude);

  // Move camera to selected location
  globe.pointOfView({
    lat: latitude,
    lng: longitude,
    altitude: 0.8
  }, 1200);

}


// Set location when button is clicked
setLocationButton.addEventListener(
  "click",
  setManualLocation
);

/*
 * Retrieve geographic locations from Photon API
 */

async function searchAddress() {

  const query = addressInput.value.trim();

  // Prevent empty or duplicate concurrent requests
  if (!query || addressSearchButton.disabled) {
    return;
  }

  addressResults.textContent = "Searching...";
  addressSearchButton.disabled = true;

  try {

    // Construct API parameters
    const params = new URLSearchParams({
      q: query,
      limit: 5
    });

    // Request matching locations
    const response = await fetch(
      `https://photon.komoot.io/api/?${params}`
    );

    if (!response.ok) {
      throw new Error("Geocoding request failed");
    }

    const data = await response.json();

    displayAddressResults(data.features);

  } catch (error) {

    console.error("Geocoding error:", error);

    addressResults.textContent =
      "Unable to retrieve locations. Please try again.";

  } finally {

    addressSearchButton.disabled = false;

  }
}

/*
 * Display clickable address search results
 */

function displayAddressResults(locations) {

  // Clear previous results
  addressResults.replaceChildren();

  if (locations.length === 0) {

    addressResults.textContent = "No locations found.";
    return;

  }

  locations.forEach((location) => {

    const properties = location.properties;

    // Extract geographic coordinates
    const [longitude, latitude] =
      location.geometry.coordinates;

    // Combine available address information
    const locationName = [
      properties.name,
      properties.housenumber,
      properties.street,
      properties.city,
      properties.state,
      properties.country
    ].filter(Boolean).join(", ");

    // Create clickable result
    const button = document.createElement("button");

    button.type = "button";
    button.className = "address-result";
    button.textContent = locationName ||
      `${latitude}, ${longitude}`;

    // Select geographic location
    button.addEventListener("click", () => {

      selectLocation(latitude, longitude);

      // Move camera toward selected location
      globe.pointOfView({
        lat: latitude,
        lng: longitude,
        altitude: 0.8
      }, 1200);

      // Display selected address
      addressInput.value = button.textContent;

      // Remove previous search results
      addressResults.replaceChildren();

    });

    addressResults.appendChild(button);

  });
}

// Search when button is clicked
addressSearchButton.addEventListener("click", searchAddress);

// Search when Enter is pressed
addressInput.addEventListener("keydown", (event) => {
   if (event.key === "Enter") {
    event.preventDefault();
    searchAddress();
  }
});

// Clear outdated results when editing search
addressInput.addEventListener("input", () => {
  addressResults.replaceChildren();
});

// Automatically redraw radius when input changes
radiusInput.addEventListener("input", displaySearchRadius);

/*
 * Toggle individual satellite selection
 */

function updateSatelliteSelection() {
  const isSpecific = satelliteSelection.value === "specific";
  // Toggle NORAD ID container
  noradContainer.hidden = !isSpecific;
  // Only require NORAD ID for individual searches
  noradInput.required = isSpecific;
  noradInput.disabled = !isSpecific;

  hoursInput.max = isSpecific ? "1000" : "24";

  if (!isSpecific && hoursInput.valueAsNumber > 24) {
    hoursInput.value = 24;
  }

  const hoursLabel = document.querySelector(
    'label[for="crossing-hours"]'
  );

  hoursLabel.textContent = isSpecific
    ? "Prediction Window (hours)"
    : "Prediction Window (max 24 hours)";
}
satelliteSelection.addEventListener(
  "change",
  updateSatelliteSelection
);

// Initialize selection state
updateSatelliteSelection();


/*
 * Request satellite crossing predictions
 * from the Flask backend.
 */

async function predictCrossings() {
  // Require a selected geographic location
  if (!selectedLocation) {
    predictionStatus.textContent = "Please select a location first.";
    return;
  }
  // Retrieve prediction parameters
  const latitude = selectedLocation.latitude;
  const longitude = selectedLocation.longitude;
  const radiusKm = radiusInput.valueAsNumber;
  const hours = hoursInput.valueAsNumber;
  const minimumElevation = elevationInput.valueAsNumber;
  const selection = satelliteSelection.value;

  // Validate prediction inputs
  if (!radiusInput.reportValidity() ||
      !hoursInput.reportValidity() ||
      !elevationInput.reportValidity()) {

    return;
  }

  // Construct API parameters
  const params = new URLSearchParams({
    latitude: latitude,
    longitude: longitude,
    radius_km: radiusKm,
    hours: hours,
    minimum_elevation: minimumElevation
  });

  // Include NORAD ID for individual satellite searches
  if (selection === "specific") {

    if (!noradInput.reportValidity()) {
      return;
    }

    params.set("norad_id", noradInput.value);
  }

  // Display loading state
  predictionStatus.textContent =
    "Calculating satellite crossings...";

  predictButton.disabled = true;

  crossingResults.replaceChildren();

  try {

    // Send GET request to Flask for crossings method from backend(cross_point.py)
    const response = await fetch(`/crossings?${params}`);
    // Convert JSON response into JavaScript object
    const data = await response.json();
    // Handle backend errors
    if (!response.ok) {
      throw new Error(
        data.error || "Prediction request failed."
      );
    }
   // Store all crossing events
    allCrossings = data.crossings;
    // Reset sorting for each new prediction
    crossingSort.value = "entry_time";
    // Clear loading message
    predictionStatus.textContent = "";
    // Sort and display crossing results
    renderSortedCrossings();
    // Development debugging
    console.table(allCrossings);
  } catch (error) {
    console.error("Prediction error:", error);
    predictionStatus.textContent = error.message;
  } finally {

    // Restore prediction button
    predictButton.disabled = false;
  }
}
// Execute prediction when button is clicked
predictButton.addEventListener("click", predictCrossings);

/*
 * Switch between prediction settings
 * and satellite crossing results
 */

function showPredictionResults(showResults) {

  // Toggle sidebar visibility
  predictionSettingsPanel.hidden = showResults;

  predictionResultsPanel.hidden = !showResults;

  // Reset sidebar scroll position
  document.querySelector(".map-side-panel").scrollTop = 0;

}
// Return to previous search settings

backSearchButton.addEventListener("click", () => {
  clearTrajectory();
  showPredictionResults(false);
});
/*
 * Convert UTC timestamp into local date and time
 */

function formatCrossingTime(timestamp) {

  return new Date(timestamp).toLocaleString("en-US", {

    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    second: "2-digit",
    timeZoneName: "short"

  });

}

/*
 * Generate satellite crossing result cards
 */

function displayCrossings(crossings, totalCount) {

  // Remove previous crossing cards
  crossingResults.replaceChildren();

  // Display number of results
  resultsSummary.textContent =
    `Showing ${crossings.length} of ${totalCount} crossings`;

  // Replace settings sidebar with results
  showPredictionResults(true);
  // Handle empty predictions
  if (crossings.length === 0) {
    resultsSummary.textContent = "";
    crossingResults.innerHTML = `
      <div class="no-crossings">
        <h3>No satellites found</h3>
        <p>
          Try increasing your search radius,
          extending the prediction window,
          or lowering the minimum elevation.
        </p>
      </div>
    `;
  return;
}

  // Create a card for every crossing event
  crossings.forEach((crossing, index) => {

    const card = document.createElement("details");

    card.className = "crossing-card";

    // Automatically expand first result
    card.open = index === 0;

    // Create satellite heading
    const heading = document.createElement("summary");

    const name = document.createElement("strong");

    name.textContent = crossing.name;

    const entry = document.createElement("small");

    entry.textContent =
      formatCrossingTime(crossing.entry_time);

    heading.appendChild(name);
    heading.appendChild(entry);

    card.appendChild(heading);

    // Satellite crossing information
    const details = [

      ["NORAD ID", crossing.norad_id],

      ["Entry Time",
        formatCrossingTime(crossing.entry_time)],

      ["Closest Approach",
        formatCrossingTime(crossing.closest_time)],

      ["Exit Time",
        formatCrossingTime(crossing.exit_time)],

      ["Duration",
        `${crossing.duration_seconds} seconds`],

      ["Minimum Distance",
        `${crossing.minimum_distance} km`],

      ["Maximum Elevation",
        `${crossing.maximum_elevation}°`],

      ["Closest Latitude",
        `${crossing.latitude.toFixed(5)}°`],

      ["Closest Longitude",
        `${crossing.longitude.toFixed(5)}°`]

    ];

    // Generate information rows
    details.forEach(([label, value]) => {

      const row = document.createElement("div");

      row.className = "crossing-detail";

      const labelElement =
        document.createElement("span");

      const valueElement =
        document.createElement("strong");

      labelElement.textContent = label;
      valueElement.textContent = value;

      row.appendChild(labelElement);
      row.appendChild(valueElement);

      card.appendChild(row);

    });
    // Create trajectory visualization button
    const pathButton = document.createElement("button");

    pathButton.type = "button";
    pathButton.className = "view-path-button";
    pathButton.textContent = "View Path";

    // Retrieve selected crossing trajectory
    pathButton.addEventListener("click", () => {

      displayTrajectory(crossing, pathButton);

    });

    card.appendChild(pathButton);



    // Add completed card into results container
    crossingResults.appendChild(card);

  });
}

/*
 * Sort stored crossing predictions without
 * requesting additional backend calculations.
 */
function renderSortedCrossings() {
  clearTrajectory();
  // Copy results to preserve original API response
  const sortedCrossings = [...allCrossings];

  const sortBy = crossingSort.value;

  switch (sortBy) {

    case "entry_time":
      sortedCrossings.sort((a, b) =>
        Date.parse(a.entry_time) - Date.parse(b.entry_time)
      );
      break;

    case "minimum_distance":
      sortedCrossings.sort((a, b) =>
        a.minimum_distance - b.minimum_distance
      );
      break;

    case "maximum_elevation":
      sortedCrossings.sort((a, b) =>
        b.maximum_elevation - a.maximum_elevation
      );
      break;

    case "duration_seconds":
      sortedCrossings.sort((a, b) =>
        b.duration_seconds - a.duration_seconds
      );
      break;
  }

  // Apply maximum results AFTER sorting
  const limit = limitInput.value;

  const displayedCrossings =
    limit === "all"
      ? sortedCrossings
      : sortedCrossings.slice(0, Number(limit));

  // Hide sorting when no satellites are found
  crossingSortContainer.hidden = allCrossings.length === 0;

  // Render sorted satellite cards
  displayCrossings(displayedCrossings, allCrossings.length);
}

// Automatically update results when sorting changes
crossingSort.addEventListener("change", renderSortedCrossings);

/*
 * Retrieve and display a predicted satellite trajectory.
 */
async function displayTrajectory(crossing, button) {

  // Cancel any previous trajectory request
  trajectoryController?.abort();

  const controller = new AbortController();
  trajectoryController = controller;

  // Construct API parameters
  // Retrieve trajectory and crossing event coordinates
  const params = new URLSearchParams({
    norad_id: crossing.norad_id,
    entry_time: crossing.entry_time,
    closest_time: crossing.closest_time,
    exit_time: crossing.exit_time
  });

  button.disabled = true;
  button.textContent = "Loading Path...";

  try {

    const response = await fetch(
      `/trajectory?${params}`,
      { signal: controller.signal }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        data.error || "Unable to retrieve trajectory"
      );
    }

    if (
      !Array.isArray(data.trajectory) ||
      data.trajectory.length < 2
    ) {
      throw new Error("Invalid trajectory data");
    }

    // Ignore outdated requests
    if (
      controller.signal.aborted ||
      currentMode !== "crossing"
    ) {
      return;
    }

    // Store predicted satellite trajectory
    activeTrajectory = data.trajectory;

    // Display map legend
    crossingLegend.hidden = false;

    // Store crossing event markers
    activeCrossingMarkers = [];

    if (data.markers) {
      activeCrossingMarkers = [
        {
          ...data.markers.entry,
          type: "entry",
          label: "Entry Point",
          time: crossing.entry_time
        },
        {
          ...data.markers.closest,
          type: "closest",
          label: "Closest Approach",
          time: crossing.closest_time
        },
        {
          ...data.markers.exit,
          type: "exit",
          label: "Exit Point",
          time: crossing.exit_time
        }
      ];
    }

    // Display all geographic markers
    displayLocationMarker();

    // Render trajectory alongside search radius
    displaySearchRadius();
    // Focus globe on closest approach
    globe.pointOfView(
      {
        lat: crossing.latitude,
        lng: crossing.longitude,
        altitude: 0.8
      },
      1200
    );

    // Reset previously selected buttons
    document.querySelectorAll(".view-path-button")
      .forEach((item) => {
        item.classList.remove("active");
        item.textContent = "View Path";
      });

    button.classList.add("active");
    button.textContent = "Viewing Path";

    console.log(
      "Trajectory loaded:",
      data.point_count,
      "coordinates"
    );

  } catch (error) {
    if (error.name !== "AbortError") {
      console.error("Trajectory error:", error);
      button.textContent = "Retry Path";
    }

  } finally {
    button.disabled = false;
    if (controller.signal.aborted) {
      button.textContent = "View Path";
    }
  }
}

/*
 * Clear satellite trajectory and crossing markers
 */
function clearTrajectory() {

  // Cancel pending trajectory requests
  trajectoryController?.abort();
  trajectoryController = null;

  // Clear trajectory and event coordinates
  activeTrajectory = null;
  activeCrossingMarkers = [];
  crossingLegend.hidden = true;

  // Preserve user-selected location and radius
  displayLocationMarker();
  displaySearchRadius();
}