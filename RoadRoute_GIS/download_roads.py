import os
import osmnx as ox
import time

os.makedirs("data", exist_ok=True)

# Alternative Overpass server
ox.settings.overpass_url = "https://overpass.kumi.systems/api"
ox.settings.requests_timeout = 180
ox.settings.overpass_rate_limit = True

print("Downloading Panvel road network...")

for attempt in range(3):
    try:
        G = ox.graph_from_place(
            "Panvel, Maharashtra, India",
            network_type="drive",
            simplify=True
        )

        G = ox.project_graph(G)

        ox.save_graphml(G, "data/panvel_roads.graphml")

        edges = ox.graph_to_gdfs(
            G, nodes=False, edges=True
        )

        edges.to_file(
            "data/panvel_roads.geojson",
            driver="GeoJSON"
        )

        print("\nSUCCESS!")
        print("Road nodes:", len(G.nodes))
        print("Road segments:", len(G.edges))
        print("Files saved in data/")

        break

    except Exception as e:
        print(f"Attempt {attempt + 1} failed: {e}")

        if attempt < 2:
            time.sleep(5)

else:
    print("Download unavailable. We will use a fallback dataset.")
