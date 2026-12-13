import json
import math
import os

import networkx as nx
from flask import Flask, jsonify, request, render_template

app = Flask(__name__)

GRAPH_PATH = "data/panvel_roads.graphml"
ROADS_PATH = "data/panvel_roads.geojson"

# Load the road network once when the application starts.
print("Loading Panvel road network...")
G = nx.read_graphml(GRAPH_PATH, force_multigraph=True)
# Build a directed graph for alternative route calculations.
ROUTE_GRAPH = nx.DiGraph()

for u, v, key, attributes in G.edges(keys=True, data=True):
    weight = float(attributes.get("length_m", 0))

    if not ROUTE_GRAPH.has_edge(u, v):
        ROUTE_GRAPH.add_edge(u, v, weight=weight)
    else:
        ROUTE_GRAPH[u][v]["weight"] = min(
            ROUTE_GRAPH[u][v]["weight"], weight
        )

# Convert node IDs and coordinates into usable values.
nodes = {
    node: (float(data["x"]), float(data["y"]))
    for node, data in G.nodes(data=True)
}

with open(ROADS_PATH, encoding="utf-8") as file:
    road_data = json.load(file)

print("Road network loaded successfully.")
print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two geographic coordinates in metres."""
    radius = 6371000

    lat1, lon1, lat2, lon2 = map(
        math.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))

def find_nearest_node(lat, lon):
    """Find the nearest road-network node to a coordinate."""
    nearest_node = None
    minimum_distance = float("inf")

    for node, (node_lon, node_lat) in nodes.items():
        distance = haversine_distance(
            lat, lon, node_lat, node_lon
        )

        if distance < minimum_distance:
            minimum_distance = distance
            nearest_node = node

    return nearest_node, minimum_distance

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/stats")
def network_stats():
    """Return road network statistics."""
    components = list(nx.weakly_connected_components(G))

    return jsonify({
        "status": "success",
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "connected_components": len(components),
        "largest_component_nodes": max(
            (len(component) for component in components),
            default=0
        ),
        "road_features": len(road_data["features"])
    })

@app.route("/api/roads")
def get_roads():
    """Return Panvel road geometry."""
    return jsonify(road_data)

@app.route("/api/route", methods=["POST"])
def calculate_route():
    """Calculate the shortest route between two coordinates."""
    try:
        data = request.get_json(silent=True) or {}

        start = data.get("start")
        end = data.get("end")

        if not isinstance(start, list) or not isinstance(end, list):
            return jsonify({
                "status": "error",
                "message": "Start and end must be [latitude, longitude]."
            }), 400

        if len(start) != 2 or len(end) != 2:
            return jsonify({
                "status": "error",
                "message": "Each coordinate must contain latitude and longitude."
            }), 400

        start_lat, start_lon = map(float, start)
        end_lat, end_lon = map(float, end)

        for lat, lon in [(start_lat, start_lon), (end_lat, end_lon)]:
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                return jsonify({
                    "status": "error",
                    "message": "Invalid geographic coordinates."
                }), 400

        source, start_snap_distance = find_nearest_node(
            start_lat, start_lon
        )
        target, end_snap_distance = find_nearest_node(
            end_lat, end_lon
        )

        if source == target:
            return jsonify({
                "status": "error",
                "message": "Start and destination are too close together."
            }), 400

        path = nx.shortest_path(
            G,
            source=source,
            target=target,
            weight="length_m"
        )

        total_distance = 0
        route_coordinates = []

        for node in path:
            lon, lat = nodes[node]
            route_coordinates.append([lat, lon])

        for u, v in zip(path, path[1:]):
            edge_options = G.get_edge_data(u, v)

            if not edge_options:
                continue

            shortest_edge = min(
                edge_options.values(),
                key=lambda edge: float(edge.get("length_m", float("inf")))
            )

            total_distance += float(shortest_edge.get("length_m", 0))

        return jsonify({
            "status": "success",
            "distance_m": round(total_distance, 2),
            "distance_km": round(total_distance / 1000, 3),
            "nodes_in_route": len(path),
            "start_snap_distance_m": round(start_snap_distance, 2),
            "end_snap_distance_m": round(end_snap_distance, 2),
            "route": route_coordinates
        })

    except nx.NetworkXNoPath:
        return jsonify({
            "status": "error",
            "message": "No connected road route exists between these locations."
        }), 404

    except (ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "Please provide valid numeric coordinates."
        }), 400

    except Exception as error:
        app.logger.exception("Route calculation failed")
        return jsonify({
            "status": "error",
            "message": "Route calculation failed."
        }), 500
@app.route("/api/compare-routes", methods=["POST"])
def compare_routes():
    try:
        data = request.get_json(silent=True) or {}

        start = data.get("start")
        end = data.get("end")

        if not isinstance(start, list) or not isinstance(end, list):
            return jsonify({
                "status": "error",
                "message": "Select both locations first."
            }), 400

        if len(start) != 2 or len(end) != 2:
            return jsonify({
                "status": "error",
                "message": "Invalid coordinates."
            }), 400

        start_lat, start_lon = map(float, start)
        end_lat, end_lon = map(float, end)

        for lat, lon in [(start_lat, start_lon), (end_lat, end_lon)]:
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                return jsonify({
                    "status": "error",
                    "message": "Invalid geographic coordinates."
                }), 400

        source, _ = find_nearest_node(start_lat, start_lon)
        target, _ = find_nearest_node(end_lat, end_lon)

        if source == target:
            return jsonify({
                "status": "error",
                "message": "Select two different locations."
            }), 400

        if not nx.has_path(ROUTE_GRAPH, source, target):
            return jsonify({
                "status": "error",
                "message": "No connected road route exists."
            }), 404

        alternatives = []

        paths = nx.shortest_simple_paths(
            ROUTE_GRAPH,
            source,
            target,
            weight="weight"
        )

        for index, path in enumerate(paths):
            if index >= 3:
                break

            distance = sum(
                ROUTE_GRAPH[u][v]["weight"]
                for u, v in zip(path, path[1:])
            )

            coordinates = [
                [nodes[node][1], nodes[node][0]]
                for node in path
            ]

            alternatives.append({
                "route_number": index + 1,
                "distance_km": round(distance / 1000, 3),
                "nodes": len(path),
                "coordinates": coordinates
            })

        shortest_distance = alternatives[0]["distance_km"]

        for route in alternatives:
            route["extra_distance_km"] = round(
                route["distance_km"] - shortest_distance, 3
            )

        return jsonify({
            "status": "success",
            "routes": alternatives
        })

    except nx.NetworkXNoPath:
        return jsonify({
            "status": "error",
            "message": "No connected route exists."
        }), 404

    except Exception:
        app.logger.exception("Route comparison failed")
        return jsonify({
            "status": "error",
            "message": "Route comparison failed."
        }), 500
if __name__ == "__main__":
    app.run(debug=True)
