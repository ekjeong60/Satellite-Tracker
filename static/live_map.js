const searchInput = document.getElementById("map-search");
const searchButton = document.getElementById("map-search-button");
const searchResults = document.getElementById("map-search-results");

let satellites = [];

/*
 * Create the globe.
 */
let hoveredSatellite = null;
let selectedSatellite = null;

const globe = Globe()(document.getElementById("satellite-map"))
  .globeImageUrl(
    "https://unpkg.com/three-globe/example/img/earth-blue-marble.jpg"
  )
  .backgroundImageUrl(
    "https://unpkg.com/three-globe/example/img/night-sky.png"
  )
  .pointLat("latitude")
  .pointLng("longitude")
  .pointAltitude(0.015)

  // Normal dots stay small, while the hovered dot becomes larger.
  .pointRadius((satellite) => {
    if (satellite === selectedSatellite) {
      return 0.35;
    }

    if (satellite === hoveredSatellite) {
      return 0.3;
    }

    return 0.16;
  })
  .pointsTransitionDuration(150)

  .pointColor((satellite) => {
    if (satellite === selectedSatellite) {
      return "#facc15";
    }

    if (satellite === hoveredSatellite) {
      return "#7dd3fc";
    }

    return "#38bdf8";
  })

  .pointLabel((satellite) => {
    return `
      <div class="satellite-tooltip">
        <strong>${satellite.name}</strong><br>
        NORAD ID: ${satellite.norad_id ?? "Unavailable"}
      </div>
    `;
  })

  .onPointHover((satellite) => {
    if (hoveredSatellite === satellite) {
      return;
    }

    hoveredSatellite = satellite;

    document.getElementById("satellite-map").style.cursor =
      satellite ? "pointer" : "grab";

    // Recalculate point sizes and colors.
    globe
      .pointRadius(globe.pointRadius())
      .pointColor(globe.pointColor());
  })

  .onPointClick((satellite) => {
    selectSatellite(satellite);
  });

/*
 * Load satellite data from Flask.
 */
async function loadSatellites() {
  try {
    const response = await fetch("/livemap/data");

    if (!response.ok) {
      throw new Error("Unable to load satellite data");
    }

    const fetchedSatellites = await response.json();

    satellites = fetchedSatellites
      .map(normalizeSatellite)
      .filter((satellite) => {
        return (
          Number.isFinite(satellite.latitude) &&
          Number.isFinite(satellite.longitude)
        );
      });

    globe.pointsData(satellites);
    resizeGlobe();
  } catch (error) {
    console.error("Satellite loading error:", error);
  }
}

/*
 * Make property names consistent with what Globe.gl needs.
 */
function normalizeSatellite(satellite) {
  return {
    ...satellite,

    name:
      satellite.name ||
      satellite.satellite_name ||
      "Unknown satellite",

    norad_id:
      satellite.norad_id ??
      satellite.satellite_number ??
      null,

    latitude: Number(satellite.latitude),

    longitude: Number(satellite.longitude),

    altitude:
      satellite.altitude ??
      satellite.altitude_km ??
      null
  };
}

/*
 * globe point or search selected.
 */
async function selectSatellite(satellite) {
  let satelliteToSelect = satellite;

  /*
   * Fetch complete satellite information when necessary.
   */
  if (
    !Number.isFinite(satelliteToSelect.latitude) ||
    !Number.isFinite(satelliteToSelect.longitude)
  ) {
    satelliteToSelect = await fetchSatelliteDetails(
      satelliteToSelect.name
    );

    if (!satelliteToSelect) {
      return;
    }
  }

  selectedSatellite = satelliteToSelect;

  // Recalculate every dot size and color.
  globe
    .pointRadius(globe.pointRadius())
    .pointColor(globe.pointColor());

  displaySatellite(satelliteToSelect);
  moveGlobeToSatellite(satelliteToSelect);
  hideSearchResults();
}

async function fetchSatelliteDetails(name) {
  try {
    const response = await fetch(
      `/search/${encodeURIComponent(name)}`
    );

    if (!response.ok) {
      throw new Error("Satellite details could not be loaded");
    }

    const satellite = await response.json();
    return normalizeSatellite(satellite);
  } catch (error) {
    console.error("Satellite detail error:", error);
    return null;
  }
}

/*
 * Update side panel.
 */
function displaySatellite(satellite) {
  document.getElementById("selected-name").textContent =
    satellite.name || "Unknown Satellite";

  document.getElementById("selected-norad").textContent =
    satellite.norad_id ?? "—";

  document.getElementById("selected-latitude").textContent =
    Number.isFinite(satellite.latitude)
      ? `${satellite.latitude.toFixed(4)}°`
      : "—";

  document.getElementById("selected-longitude").textContent =
    Number.isFinite(satellite.longitude)
      ? `${satellite.longitude.toFixed(4)}°`
      : "—";

  const altitude = Number(satellite.altitude);

  document.getElementById("selected-altitude").textContent =
    Number.isFinite(altitude)
      ? `${altitude.toFixed(2)} km`
      : "—";
}

/*
 camera movement
 */
function moveGlobeToSatellite(satellite) {
  globe.pointOfView(
    {
      lat: satellite.latitude,
      lng: satellite.longitude,
      altitude: 1.5
    },
    1000
  );
}

/*
 * Search the satellites already loaded onto the globe.
 */
function runSearch() {
  const query = searchInput.value.trim().toLowerCase();

  if (!query) {
    hideSearchResults();
    return;
  }

  const matches = satellites
    .filter((satellite) => {
      const name = String(satellite.name || "").toLowerCase();
      const noradId = String(satellite.norad_id || "").toLowerCase();

      return name.includes(query) || noradId.includes(query);
    })
    .slice(0, 8);

  showSearchResults(matches);
}

/*
 * Display clickable search results.
 */
function showSearchResults(matches) {
  searchResults.innerHTML = "";

  if (matches.length === 0) {
    const message = document.createElement("p");
    message.textContent = "No satellites found";
    searchResults.appendChild(message);
    searchResults.hidden = false;
    return;
  }

  matches.forEach((satellite) => {
    const button = document.createElement("button");

    button.type = "button";
    button.className = "search-result";
    button.innerHTML = `
      <span>${satellite.name}</span>
      <small>NORAD ${satellite.norad_id ?? "Unavailable"}</small>
`;

    button.addEventListener("click", () => {
      selectSatellite(satellite);
    });

    searchResults.appendChild(button);
  });

  searchResults.hidden = false;
}

function hideSearchResults() {
  searchResults.hidden = true;
  searchResults.innerHTML = "";
}

/*
 * Keeping globe inside panel.
 */
function resizeGlobe() {
  const mapElement = document.getElementById("satellite-map");

  globe
    .width(mapElement.clientWidth)
    .height(mapElement.clientHeight);
}

searchButton.addEventListener("click", runSearch);

searchInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    runSearch();
  }
});

window.addEventListener("resize", resizeGlobe);

let searchTimer;

searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);

  searchTimer = setTimeout(() => {
    runSearch();
  }, 200);
});

document.addEventListener("click", (event) => {
  const searchWrap = document.querySelector(
    ".satellite-search-wrap"
  );

  if (!searchWrap.contains(event.target)) {
    hideSearchResults();
  }
});

loadSatellites();