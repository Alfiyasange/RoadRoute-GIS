import json
import os
import networkx as nx
from pyproj import Transformer

INPUT = "data/panvel_roads.geojson"
OUTPUT = "data/panvel_roads.graphml"

# Panvel uses UTM Zone 43N for distance calculations.
transformer = Transformer.from_crs(
    "EPSG:4326", "EPSG:32643", always_xy=True
)

# Keep roads suitable for vehicle route planning.
excluded = {
    "footway", "path", "pedestrian", "steps",
    "track", "construction", "cycleway", "proposed"
}

def lines_from_geometry(geometry):
    if geometry["type"] == "LineString":
        return [geometry["coordinates"]]
    if geometry["type"] == "MultiLineString":
        return geometry["coordinates"]
    return []

def clean_name(value):
    if value is None:
        return ""
    if isinstance(value, (list, dict)):
        return str(value)
    return str(value)

print("Reading Panvel road dataset...")

with open(INPUT, encoding="utf-8") as file:
    data = json.load(file)

G = nx.MultiDiGraph()
used = 0

for feature in data["features"]:
    props = feature.get("properties") or {}
    geometry = feature.get("geometry")

    if not geometry:
        continue

    highway = props.get("highway")
    if isinstance(highway, list):
        highway = highway[0] if highway else None

    if not highway or highway in excluded:
        continue

    oneway = str(props.get("oneway", "")).lower()
    reverse_only = oneway == "-1"
    is_oneway = oneway in {"yes", "true", "1", "-1"}

    name = clean_name(props.get("name"))
    osmid = clean_name(props.get("@id") or props.get("id"))

    for line in lines_from_geometry(geometry):
        coords = [(float(p[0]), float(p[1])) for p in line]

        for a, b in zip(coords, coords[1:]):
            if a == b:
                continue

            ax, ay = transformer.transform(*a)
            bx, by = transformer.transform(*b)

            length = ((bx - ax)**2 + (by - ay)**2)**0.5

            u = (round(a[0], 7), round(a[1], 7))
            v = (round(b[0], 7), round(b[1], 7))

            G.add_node(u, x=u[0], y=u[1])
            G.add_node(v, x=v[0], y=v[1])

            attributes = {
                "length_m": float(length),
                "highway": str(highway),
                "name": name,
                "osmid": osmid
            }

            if reverse_only:
                G.add_edge(v, u, **attributes)
            else:
                G.add_edge(u, v, **attributes)
                if not is_oneway:
                    G.add_edge(v, u, **attributes)

            used += 1

os.makedirs("data", exist_ok=True)
nx.write_graphml(G, OUTPUT)

components = list(nx.weakly_connected_components(G))

print("\nROAD NETWORK CREATED SUCCESSFULLY")
print("Input road features:", len(data["features"]))
print("Road segments processed:", used)
print("Graph nodes:", G.number_of_nodes())
print("Graph edges:", G.number_of_edges())
print("Connected components:", len(components))
print("Saved:", OUTPUT)

