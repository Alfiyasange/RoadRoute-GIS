// Initialize Panvel map
const map = L.map("map", {
    zoomControl: false
}).setView([19.0, 73.1], 14);

// Street map
const streetMap = L.tileLayer(
    "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 20
    }
);

// Satellite map
const satelliteMap = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
        attribution: "Tiles &copy; Esri",
        maxZoom: 19
    }
);

// Default map
streetMap.addTo(map);

// Zoom controls
L.control.zoom({
    position: "topright"
}).addTo(map);

// Distance scale
L.control.scale({
    position: "bottomleft",
    metric: true,
    imperial: false
}).addTo(map);

// Basemap selector
L.control.layers(
    {
        "Street Map": streetMap,
        "Satellite View": satelliteMap
    },
    {},
    {
        position: "topright",
        collapsed: false
    }
).addTo(map);

let startPoint = null;
let endPoint = null;
let startMarker = null;
let endMarker = null;
let roadLayer = null;
let routeLayer = null;

const startLocation = document.getElementById("startLocation");
const endLocation = document.getElementById("endLocation");
const message = document.getElementById("message");
const routeButton = document.getElementById("routeButton");
const resetButton = document.getElementById("resetButton");
const routeResult = document.getElementById("routeResult");

function showMessage(text) {
    message.textContent = text;
}

function formatCoordinate(point) {
    return `${point.lat.toFixed(5)}, ${point.lng.toFixed(5)}`;
}

// Load road geometry from Flask.
async function loadRoads() {
    try {
        const response = await fetch("/api/roads");

        if (!response.ok) {
            throw new Error("Could not load road data.");
        }

        const data = await response.json();

       
roadLayer = L.geoJSON(data, {
    style: function (feature) {
        let type = feature.properties?.highway;

        if (Array.isArray(type)) {
            type = type[0];
        }

        if (["motorway", "motorway_link", "trunk", "trunk_link"].includes(type)) {
            return {
                color: "#d64c38",
                weight: 4,
                opacity: 0.95
            };
        }

        if (["primary", "primary_link"].includes(type)) {
            return {
                color: "#e49b35",
                weight: 3.5,
                opacity: 0.9
            };
        }

        if (["secondary", "secondary_link", "tertiary", "tertiary_link"].includes(type)) {
            return {
                color: "#477eae",
                weight: 2.7,
                opacity: 0.85
            };
        }

        return {
            color: "#929da5",
            weight: 1.5,
            opacity: 0.7
        };
    }
}).addTo(map);
        if (roadLayer.getBounds().isValid()) {
            map.fitBounds(roadLayer.getBounds(), {
                padding: [20, 20]
            });
        }

        showMessage("Road network loaded. Click the map to select your starting point.");
    } catch (error) {
        showMessage(error.message);
        console.error(error);
    }
}

// Load network statistics.
async function loadStats() {
    try {
        const response = await fetch("/api/stats");
        const data = await response.json();

        document.getElementById("statNodes").textContent =
            Number(data.nodes).toLocaleString();

        document.getElementById("statEdges").textContent =
            Number(data.edges).toLocaleString();

        document.getElementById("statComponents").textContent =
            data.connected_components;

        document.getElementById("statRoads").textContent =
            Number(data.road_features).toLocaleString();
    } catch (error) {
        console.error("Statistics error:", error);
    }
}

// Select start and destination by clicking the map.
map.on("click", function (event) {
    const point = event.latlng;

    if (routeLayer) {
        map.removeLayer(routeLayer);
        routeLayer = null;
    }

    routeResult.style.display = "none";

    if (!startPoint || endPoint) {
        startPoint = point;
        endPoint = null;

        if (startMarker) map.removeLayer(startMarker);
        if (endMarker) map.removeLayer(endMarker);

        startMarker = L.circleMarker(point, {
            radius: 8,
            color: "#ffffff",
            weight: 2,
            fillColor: "#16845e",
            fillOpacity: 1
        }).addTo(map);

        endMarker = null;

        startLocation.textContent = formatCoordinate(point);
        endLocation.textContent = "Not selected";

        showMessage("Start selected. Now click the destination on the map.");
    } else {
        endPoint = point;

        endMarker = L.circleMarker(point, {
            radius: 8,
            color: "#ffffff",
            weight: 2,
            fillColor: "#d65b54",
            fillOpacity: 1
        }).addTo(map);

        endLocation.textContent = formatCoordinate(point);

        showMessage("Both locations selected. Click Find Shortest Route.");
    }
});

// Request shortest route from Flask.
routeButton.addEventListener("click", async function () {
    if (!startPoint || !endPoint) {
        showMessage("Please select both a start point and a destination.");
        return;
    }

    routeButton.disabled = true;
    routeButton.textContent = "Calculating...";
    showMessage("Calculating the shortest road route...");

    try {
        const response = await fetch("/api/route", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                start: [startPoint.lat, startPoint.lng],
                end: [endPoint.lat, endPoint.lng]
            })
        });

        const data = await response.json();

        if (!response.ok || data.status !== "success") {
            throw new Error(data.message || "Route calculation failed.");
        }

        if (routeLayer) {
            map.removeLayer(routeLayer);
        }

        routeLayer = L.polyline(data.route, {
            color: "#e28b32",
            weight: 6,
            opacity: 0.9,
            lineJoin: "round"
        }).addTo(map);

        map.fitBounds(routeLayer.getBounds(), {
            padding: [45, 45]
        });

        document.getElementById("distance").textContent =
            `${data.distance_km} km`;

        document.getElementById("routeNodes").textContent =
            data.nodes_in_route;

        routeResult.style.display = "block";

        showMessage(
            `Route calculated. Start snap: ${data.start_snap_distance_m} m; destination snap: ${data.end_snap_distance_m} m.`
        );

    } catch (error) {
        showMessage(error.message);
    } finally {
        routeButton.disabled = false;
        routeButton.textContent = "Find Shortest Route";
    }
});

// Clear the selected locations and route.
resetButton.addEventListener("click", function () {
    startPoint = null;
    endPoint = null;

    if (startMarker) map.removeLayer(startMarker);
    if (endMarker) map.removeLayer(endMarker);
    if (routeLayer) map.removeLayer(routeLayer);

    startMarker = null;
    endMarker = null;
    routeLayer = null;

    startLocation.textContent = "Not selected";
    endLocation.textContent = "Not selected";

    routeResult.style.display = "none";

    showMessage("Selection cleared. Click the map to select a new starting point.");

    if (roadLayer && roadLayer.getBounds().isValid()) {
        map.fitBounds(roadLayer.getBounds(), {
            padding: [20, 20]
        });
    }
});

loadRoads();
loadStats();
// Compare up to three alternative road routes.
document.getElementById("compareButton").addEventListener("click", async function () {
    if (!startPoint || !endPoint) {
        showMessage("Please select both locations first.");
        return;
    }

    const button = this;
    button.disabled = true;
    button.textContent = "Comparing Routes...";

    try {
        const response = await fetch("/api/compare-routes", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                start: [startPoint.lat, startPoint.lng],
                end: [endPoint.lat, endPoint.lng]
            })
        });

        const data = await response.json();

        if (!response.ok || data.status !== "success") {
            throw new Error(data.message || "Comparison failed.");
        }

        const colors = ["#e28b32", "#8055bd", "#168c9a"];

        if (routeLayer) {
            map.removeLayer(routeLayer);
        }

        routeLayer = L.layerGroup();

        const alternatives = document.getElementById("alternatives");
        alternatives.innerHTML = "<h4 style='margin:16px 0 10px'>Available Routes</h4>";

        data.routes.forEach((route, index) => {
            L.polyline(route.coordinates, {
                color: colors[index],
                weight: index === 0 ? 7 : 5,
                opacity: 0.9
            }).addTo(routeLayer);

            const card = document.createElement("div");
            card.style.cssText =
                "padding:10px;margin:8px 0;border:1px solid #e1e7eb;border-radius:7px;font-size:12px;";

            card.innerHTML = `
                <strong>Route ${route.route_number}</strong>
                <p>Distance: ${route.distance_km} km</p>
                <p>Extra distance: ${route.extra_distance_km} km</p>
                <p>Road nodes: ${route.nodes}</p>
            `;

            alternatives.appendChild(card);
        });

        routeLayer.addTo(map);

        if (routeLayer.getLayers().length > 0) {
            map.fitBounds(routeLayer.getBounds(), {
                padding: [40, 40]
            });
        }

        routeResult.style.display = "block";
        document.getElementById("distance").textContent =
            `${data.routes[0].distance_km} km`;

        showMessage(
            `${data.routes.length} route option(s) found. Route 1 is the shortest.`
        );

    } catch (error) {
        showMessage(error.message);
    } finally {
        button.disabled = false;
        button.textContent = "Compare Alternative Routes";
    }
});
// Search Panvel locations using OpenStreetMap Nominatim.
const searchInput = document.getElementById("locationSearch");
const searchButton = document.getElementById("searchButton");
const searchResults = document.getElementById("searchResults");

let searchMarker = null;

async function searchLocations() {
    const query = searchInput.value.trim();

    if (query.length < 2) {
        showMessage("Enter at least two characters to search.");
        return;
    }

    searchButton.disabled = true;
    searchButton.textContent = "Searching...";
    searchResults.style.display = "none";
    searchResults.replaceChildren();

    try {
        const url =
            "https://nominatim.openstreetmap.org/search?format=jsonv2" +
            "&q=" + encodeURIComponent(query) +
            "&viewbox=73.095,19.010,73.145,18.970" +
            "&bounded=1&countrycodes=in&limit=5";

        const response = await fetch(url);

        if (!response.ok) {
            throw new Error("Location search service is unavailable.");
        }

        const results = await response.json();

        if (!results.length) {
            showMessage("No matching Panvel locations found.");
            return;
        }

        results.forEach(result => {
            const item = document.createElement("div");
            item.className = "search-result";

            const name = document.createElement("p");
            name.textContent = result.display_name;

            const startButton = document.createElement("button");
            startButton.textContent = "Set as Start";
            startButton.addEventListener("click", () => {
                selectSearchLocation(result, "start");
            });

            const endButton = document.createElement("button");
            endButton.textContent = "Set as Destination";
            endButton.addEventListener("click", () => {
                selectSearchLocation(result, "end");
            });

            item.append(name, startButton, endButton);
            searchResults.appendChild(item);
        });

        searchResults.style.display = "block";
        showMessage("Select a search result as your start or destination.");

    } catch (error) {
        showMessage(error.message);
    } finally {
        searchButton.disabled = false;
        searchButton.textContent = "Search";
    }
}

function selectSearchLocation(result, type) {
    const point = L.latLng(
        Number(result.lat),
        Number(result.lon)
    );

    if (searchMarker) {
        map.removeLayer(searchMarker);
    }

    searchMarker = L.marker(point)
        .addTo(map)
        .bindPopup(result.display_name);

    map.setView(point, 17);
    searchMarker.openPopup();

    if (type === "start") {
        startPoint = point;

        if (startMarker) map.removeLayer(startMarker);

        startMarker = L.circleMarker(point, {
            radius: 8,
            color: "#ffffff",
            weight: 2,
            fillColor: "#16845e",
            fillOpacity: 1
        }).addTo(map);

        startLocation.textContent = result.display_name;

    } else {
        endPoint = point;

        if (endMarker) map.removeLayer(endMarker);

        endMarker = L.circleMarker(point, {
            radius: 8,
            color: "#ffffff",
            weight: 2,
            fillColor: "#d65b54",
            fillOpacity: 1
        }).addTo(map);

        endLocation.textContent = result.display_name;
    }

    if (routeLayer) {
        map.removeLayer(routeLayer);
        routeLayer = null;
    }

    routeResult.style.display = "none";
    searchResults.style.display = "none";

    showMessage(
        type === "start"
            ? "Start location selected. Now select a destination."
            : "Destination selected. You can now calculate the route."
    );
}

searchButton.addEventListener("click", searchLocations);

searchInput.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        searchLocations();
    }
});