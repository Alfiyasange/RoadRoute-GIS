
import osmnx as ox
import networkx as nx

# Project configuration
PLACE = "Panvel, Maharashtra, India"
OUTPUT = "data"

os.makedirs(OUTPUT, exist_ok=True)

print("Downloading Panvel road network...")

try:
    # Download drivable road network
    G = ox.graph_from_place(
        PLACE,
        network_type="drive",
        simplify=True
    )

    # Project network
    G = ox.project_graph(G)

    # Save road network
    ox.save_graphml(G, f"{OUTPUT}/panvel_roads.graphml")

    # Export road segments as GeoJSON
    edges = ox.graph_to_gdfs(
        G,
        nodes=False,
        edges=True
    )
    edges.to_file(
        f"{OUTPUT}/panvel_roads.geojson",
        driver="GeoJSON"
    )

    print("\nDOWNLOAD SUCCESSFUL")
    print("Road nodes:", len(G.nodes))
    print("Road segments:", len(G.edges))
    print("Network saved in data folder")

except Exception as e:
    print("Download failed:", e)
