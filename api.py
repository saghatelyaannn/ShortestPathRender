import math
from functools import lru_cache

import osmnx as ox
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from Mlib.astar import astar
from Mlib.map_cache import get_graph as load_cached_graph

app = FastAPI()


PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Walking Navigation</title>

  <link
    rel="stylesheet"
    href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
  >

  <style>
    body {
      font-family: Arial, sans-serif;
      max-width: 700px;
      margin: auto;
      padding: 16px;
      color: #172554;
    }

    input, button {
      box-sizing: border-box;
      width: 100%;
      padding: 13px;
      margin: 6px 0;
      font-size: 16px;
    }

    button {
      color: white;
      background: #2563eb;
      border: 0;
      border-radius: 8px;
    }

    #map {
      height: 48vh;
      min-height: 280px;
      margin-top: 16px;
      border-radius: 10px;
    }

    #status, #next-step {
      font-size: 18px;
      font-weight: bold;
    }
  </style>
</head>

<body>
  <h1>Walking Navigation</h1>

  <input id="city" value="Maribor, Slovenia" placeholder="City">
  <input id="destination" placeholder="Destination address">
  <button id="start-button">Start navigation</button>

  <p id="status">Enter a destination and tap Start.</p>
  <p id="next-step"></p>
  <div id="map"></div>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>

  <script>
    const map = L.map("map").setView([46.5547, 15.6459], 14);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    let routeLine = null;
    let userMarker = null;
    let maneuvers = [];
    let nextManeuver = 0;
    let watchId = null;
    let lastSpoken = -1;

    function distanceMeters(a, b) {
      const earthRadius = 6371000;
      const toRadians = value => value * Math.PI / 180;

      const lat1 = toRadians(a[0]);
      const lat2 = toRadians(b[0]);
      const dLat = toRadians(b[0] - a[0]);
      const dLon = toRadians(b[1] - a[1]);

      const h = Math.sin(dLat / 2) ** 2
        + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;

      return 2 * earthRadius * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
    }

    function speak(text) {
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(
          new SpeechSynthesisUtterance(text)
        );
      }
    }

    function handlePosition(position) {
      const current = [
        position.coords.latitude,
        position.coords.longitude
      ];

      if (!userMarker) {
        userMarker = L.circleMarker(current, {
          radius: 9,
          color: "white",
          weight: 3,
          fillColor: "#2563eb",
          fillOpacity: 1
        }).addTo(map);
      } else {
        userMarker.setLatLng(current);
      }

      map.panTo(current);

      if (nextManeuver >= maneuvers.length) {
        document.getElementById("next-step").textContent =
          "You have arrived.";
        return;
      }

      let maneuver = maneuvers[nextManeuver];
      let distance = distanceMeters(current, maneuver.point);

      // Advance after reaching a maneuver point.
      while (distance < 25 && nextManeuver < maneuvers.length - 1) {
        nextManeuver++;
        maneuver = maneuvers[nextManeuver];
        distance = distanceMeters(current, maneuver.point);
      }

      if (
        nextManeuver === maneuvers.length - 1 &&
        distance < 25
      ) {
        document.getElementById("next-step").textContent =
          "You have arrived.";

        if (lastSpoken !== nextManeuver) {
          speak("You have arrived at your destination");
          lastSpoken = nextManeuver;
        }
        return;
      }

      document.getElementById("next-step").textContent =
        `${maneuver.instruction} — about ${Math.round(distance)} m`;

      // Speak each instruction once as you approach it.
      if (distance < 60 && lastSpoken !== nextManeuver) {
        speak(maneuver.instruction);
        lastSpoken = nextManeuver;
      }
    }

    function handleLocationError(error) {
      const messages = {
        1: "Permission denied. Allow location access for this website in Safari settings.",
        2: "Your location is unavailable. Turn on Location Services and try again.",
        3: "Location request timed out. Try again."
      };

      document.getElementById("status").textContent =
        `${messages[error.code] || error.message} Secure connection: ${window.isSecureContext}`;
    }

    document.getElementById("start-button").addEventListener("click", () => {
      const city = document.getElementById("city").value.trim();
      const destination =
        document.getElementById("destination").value.trim();
      const status = document.getElementById("status");

      if (!destination) {
        status.textContent = "Enter a destination first.";
        return;
      }

      if (!window.isSecureContext) {
        status.textContent =
          "GPS requires HTTPS. Open this page using its HTTPS address.";
        return;
      }

      if (!navigator.geolocation) {
        status.textContent =
          "Location is unavailable. Open the page in Safari over HTTPS.";
        return;
      }

      status.textContent =
        "Getting your location and calculating the route…";

      navigator.geolocation.getCurrentPosition(
        async position => {
          try {
            const response = await fetch("/route", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                city: city,
                destination: destination,
                latitude: position.coords.latitude,
                longitude: position.coords.longitude
              })
            });

const responseText = await response.text();
let data;

try {
  data = JSON.parse(responseText);
} catch {
  throw new Error(
    `Server returned HTTP ${response.status}. Check the Render service logs.`
  );
}

if (!response.ok) {
  throw new Error(data.detail || `Request failed (${response.status}).`);
}
            if (routeLine) {
              map.removeLayer(routeLine);
            }

            routeLine = L.polyline(data.coordinates, {
              color: "blue",
              weight: 6
            }).addTo(map);

            map.fitBounds(routeLine.getBounds(), {
              padding: [25, 25]
            });

            maneuvers = data.maneuvers;
            nextManeuver = 0;
            lastSpoken = -1;

            status.textContent =
              `Route ready. Distance: ${Math.round(data.distance_m)} m.`;

            handlePosition(position);

            if (watchId !== null) {
              navigator.geolocation.clearWatch(watchId);
            }

            watchId = navigator.geolocation.watchPosition(
              handlePosition,
              handleLocationError,
              {
                enableHighAccuracy: true,
                maximumAge: 1000,
                timeout: 15000
              }
            );
          } catch (error) {
            status.textContent = error.message;
          }
        },
        handleLocationError,
        {
          enableHighAccuracy: true,
          timeout: 15000
        }
      );
    });
  </script>
</body>
</html>
"""


class RouteRequest(BaseModel):
    city: str
    destination: str
    latitude: float
    longitude: float


@lru_cache(maxsize=2)
def get_graph(city):
    return load_cached_graph(city, network_type="walk")

def bearing(point_a, point_b):
    lat1, lon1 = map(math.radians, point_a)
    lat2, lon2 = map(math.radians, point_b)
    delta_lon = lon2 - lon1

    x = math.sin(delta_lon) * math.cos(lat2)
    y = (
            math.cos(lat1) * math.sin(lat2)
            - math.sin(lat1) * math.cos(lat2) * math.cos(delta_lon)
            )

    return (math.degrees(math.atan2(x, y)) + 360) % 360


def edge_data(graph, start, end):
    edges = graph.get_edge_data(start, end) or {}
    return min(
            edges.values(),
            key=lambda edge: edge.get("length", float("inf")),
            default={}
            )


def make_maneuvers(graph, route):
    maneuvers = []

    for i in range(1, len(route) - 1):
        previous = route[i - 1]
        current = route[i]
        following = route[i + 1]

        previous_point = (
                graph.nodes[previous]["y"],
                graph.nodes[previous]["x"]
                )
        current_point = (
                graph.nodes[current]["y"],
                graph.nodes[current]["x"]
                )
        following_point = (
                graph.nodes[following]["y"],
                graph.nodes[following]["x"]
                )

        incoming = bearing(previous_point, current_point)
        outgoing = bearing(current_point, following_point)
        angle = (outgoing - incoming + 180) % 360 - 180

        if abs(angle) < 30:
            continue

        if angle >= 150 or angle <= -150:
            instruction = "Turn around"
        elif angle > 0:
            instruction = "Turn right"
        else:
            instruction = "Turn left"

        street = edge_data(graph, current, following).get("name")

        if isinstance(street, list):
            street = street[0] if street else None

        if street:
            instruction += f" onto {street}"

        maneuvers.append({
            "instruction": instruction,
            "point": list(current_point)
            })

    goal = route[-1]
    maneuvers.append({
        "instruction": "You have arrived at your destination",
        "point": [
            graph.nodes[goal]["y"],
            graph.nodes[goal]["x"]
            ]
        })

    return maneuvers


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE


@app.post("/route")
def get_route(request: RouteRequest):
    try:
        graph = get_graph(request.city)

        destination_location = ox.geocode(
                f"{request.destination}, {request.city}"
                )

        if destination_location is None:
            raise HTTPException(
                    status_code=404,
                    detail="Destination not found."
                    )

        start_node = ox.distance.nearest_nodes(
                graph,
                X=request.longitude,
                Y=request.latitude
                )

        destination_node = ox.distance.nearest_nodes(
                graph,
                X=destination_location[1],
                Y=destination_location[0]
                )

        # Uses your A* algorithm to find the route.
        route, distance = astar(graph, start_node, destination_node)

        if route is None:
            raise HTTPException(
                    status_code=404,
                    detail="No route found."
                    )

        return {
                "distance_m": distance,
                "coordinates": [
                    [graph.nodes[node]["y"], graph.nodes[node]["x"]]
                    for node in route
                    ],
                "maneuvers": make_maneuvers(graph, route)
                }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
                status_code=500,
                detail=str(error)
                )
