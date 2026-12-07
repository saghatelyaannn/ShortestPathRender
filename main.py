import statistics
import time

import osmnx as ox

from Mlib.astar import astar
from Mlib.map_view import show_route
from Mlib.ui_input import RouteUI


def run_astar(graph, start_node, goal_node, runs=5):
    times = []
    path = None
    distance = float("inf")

    for _ in range(runs):
        start_time = time.perf_counter()
        path, distance = astar(graph, start_node, goal_node)
        times.append(time.perf_counter() - start_time)

        if path is None:
            return None, float("inf"), None

    timings = {
        "average": statistics.mean(times),
        "median": statistics.median(times),
        "min": min(times),
        "max": max(times),
    }

    return path, distance, timings


def main():
    ui = RouteUI()
    user_input = ui.get_input()

    if user_input is None:
        return

    city, start_address, goal_address = user_input

    print("\n========== ROUTE INFORMATION ==========")
    print("City:", city)
    print("Start:", start_address)
    print("Destination:", goal_address)

    print("\nDownloading walking network...")
    try:
        graph = ox.graph.graph_from_place(city, network_type="walk")
    except Exception as error:
        print(f"Graph download failed: {error}")
        return

    print("Graph nodes:", len(graph.nodes))
    print("Graph edges:", len(graph.edges))

    print("\nFinding locations...")
    try:
        start_location = ox.geocode(f"{start_address}, {city}")
        goal_location = ox.geocode(f"{goal_address}, {city}")
    except Exception as error:
        print(f"Geocoding failed: {error}")
        return

    if start_location is None or goal_location is None:
        print("Could not find one or both addresses.")
        return

    try:
        start_node = ox.distance.nearest_nodes(
            graph, X=start_location[1], Y=start_location[0]
        )
        goal_node = ox.distance.nearest_nodes(
            graph, X=goal_location[1], Y=goal_location[0]
        )
    except Exception as error:
        print(f"Nearest node search failed: {error}")
        return

    print("\nRunning A*...")
    try:
        path, distance, timings = run_astar(graph, start_node, goal_node)
    except Exception as error:
        print(f"A* failed: {error}")
        return

    if path is None:
        print("A* could not find a route.")
        return

    print("\n========== A* ROUTE ==========")
    print(f"Distance: {distance:.2f} m")
    print(f"Path nodes: {len(path)}")
    print(f"Average time: {timings['average']:.6f} s")
    print(f"Median time: {timings['median']:.6f} s")
    print(f"Minimum time: {timings['min']:.6f} s")
    print(f"Maximum time: {timings['max']:.6f} s")

    print("\nDisplaying A* route...")
    try:
        show_route(
            graph=graph,
            route=path,
            start_node=start_node,
            goal_node=goal_node,
            distance=distance,
        )
    except Exception as error:
        print(f"Could not display the map: {error}")


if __name__ == "__main__":
    main()