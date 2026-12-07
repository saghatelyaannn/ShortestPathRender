from pathlib import Path
import re

import osmnx as ox


CACHE_DIR = Path(__file__).resolve().parent.parent / "graph_cache"


def get_graph(city, network_type="walk"):
    CACHE_DIR.mkdir(exist_ok=True)

    city_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", city.strip().lower())
    cache_file = CACHE_DIR / f"{city_name}_{network_type}.graphml"

    if cache_file.exists():
        print(f"Loading saved {network_type} graph: {cache_file}")
        return ox.io.load_graphml(cache_file)

    print(f"Downloading {network_type} graph for {city}...")
    graph = ox.graph.graph_from_place(city, network_type=network_type)
    ox.io.save_graphml(graph, cache_file)
    print(f"Saved graph: {cache_file}")

    return graph