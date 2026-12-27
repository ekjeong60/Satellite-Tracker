//getting the satelite data after searching
async function searchSatellite() {
  const input = document.getElementById("satellite-input");
  const satelliteName = input.value.trim();

  if (!satelliteName) {
    return;
  }

  try {
    const response = await fetch(
      `/search/${encodeURIComponent(satelliteName)}`
    );

    if (!response.ok) {
      throw new Error(`Search failed: ${response.status}`);
    }

    const data = await response.json();

    console.log("Satellite returned:", data);
    recordSatelliteSearch(data);

    // Handle different possible property names from Flask.
    const name =
      data.name ||
      data.satellite_name ||
      satelliteName;

    const noradId =
      data.norad_id ??
      data.satellite_number ??
      "--";

    const altitude = Number(
      data.altitude ?? data.altitude_km
    );

    const latitude = Number(data.latitude);
    const longitude = Number(data.longitude);

    document.getElementById("selected-name").textContent = name;

    document.getElementById("selected-status").textContent =
      data.status || "In Orbit";

    document.getElementById("selected-altitude").textContent =
      Number.isFinite(altitude)
        ? `${altitude.toFixed(2)} km`
        : "--";

    document.getElementById("selected-latitude").textContent =
      Number.isFinite(latitude)
        ? `${latitude.toFixed(4)}°`
        : "--";

    document.getElementById("selected-longitude").textContent =
      Number.isFinite(longitude)
        ? `${longitude.toFixed(4)}°`
        : "--";

    document.getElementById("selected-norad").textContent =
      noradId;
  } catch (error) {
    console.error("Dashboard search error:", error);

    document.getElementById("selected-name").textContent =
      "Satellite not found";

    document.getElementById("selected-status").textContent = "--";
    document.getElementById("selected-altitude").textContent = "--";
    document.getElementById("selected-latitude").textContent = "--";
    document.getElementById("selected-longitude").textContent = "--";
    document.getElementById("selected-norad").textContent = "--";
  }
}

let sessionStats = JSON.parse(
  sessionStorage.getItem("satelliteSessionStats")
) || {
  trackedSatellites: [],
  inOrbitSatellites: [],
  signalsReceived: 0
};

function saveSessionStats() {
  sessionStorage.setItem(
    "satelliteSessionStats",
    JSON.stringify(sessionStats)
  );
}

function displaySessionStats() {
  document.getElementById("satellites-tracked").textContent =
    sessionStats.trackedSatellites.length;

  document.getElementById("satellites-in-orbit").textContent =
    sessionStats.inOrbitSatellites.length;

  document.getElementById("signals-received").textContent =
    sessionStats.signalsReceived;
}
/*add count*/
function recordSatelliteSearch(satellite) {
  const satelliteId = String(
    satellite.norad_id ?? satellite.name
  );


  if (!sessionStats.trackedSatellites.includes(satelliteId)) {
    sessionStats.trackedSatellites.push(satelliteId);
  }

  if (
    satellite.status === "In Orbit" &&
    !sessionStats.inOrbitSatellites.includes(satelliteId)
  ) {
    sessionStats.inOrbitSatellites.push(satelliteId);
  }

  /*
   * Every successful search counts as a received signal,
   * including searching the same satellite again.
   */
  sessionStats.signalsReceived++;

  saveSessionStats();
  displaySessionStats();
}
displaySessionStats();
//making the dropdown when searching
async function getSuggestions() {
  const input = document.getElementById("satellite-input").value;
  const suggestionsBox = document.getElementById("suggestions");
  if (input.length == 0) {
    suggestionsBox.innerHTML = "";
    return;
  }

  const response = await fetch(`/search?q=${encodeURIComponent(input)}`);
  const data = await response.json();
  suggestionsBox.innerHTML = "";

  for(let i = 0; i < data.length; i++) {
    const satellite = data[i]
    const option = document.createElement("div");

    option.textContent = satellite.name;
    option.className = "suggestion-item";
    option.addEventListener("click", function () {
      document.getElementById("satellite-input").value = satellite.name;
      suggestionsBox.innerHTML = "";
      searchSatellite();
    });
    suggestionsBox.appendChild(option);
  }
}
let searchTimeout;

document.getElementById("satellite-input").addEventListener("input", () => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(getSuggestions, 300);
    });
document.getElementById("satellite-input").addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        searchSatellite();
    }
});

/*cache refresh coutndown*/
const refreshElement =
  document.getElementById("next-refresh");

let secondsRemaining = Number(
  refreshElement.dataset.seconds
);

function updateRefreshCountdown() {
  const hours = Math.floor(secondsRemaining / 3600);

  const minutes = Math.floor(
    (secondsRemaining % 3600) / 60
  );

  const seconds = secondsRemaining % 60;

  refreshElement.textContent =
    `${hours}h ${String(minutes).padStart(2, "0")}m ` +
    `${String(seconds).padStart(2, "0")}s`;

  if (secondsRemaining <= 0) {
    refreshElement.textContent = "Refresh pending";
    return;
  }

  secondsRemaining--;
}

updateRefreshCountdown();

setInterval(updateRefreshCountdown, 1000);