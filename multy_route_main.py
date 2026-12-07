import osmnx as ox
import time
from Mlib.map_view import show_route
from Mlib.multy_stop_router import (
    geocode_address_to_node,
    route_through_checkpoints,
)
from Mlib.ui_input import RouteUI
from Mlib.map_cache import get_graph


def main():
    start_time = time.perf_counter()

    ui = RouteUI()
    user_input = ui.get_input()

    if user_input is None:
        return

    city, start_address, checkpoint_addresses = user_input

    print("\n========== ROUTE INFORMATION ==========")
    print("City:", city)
    print("Start:", start_address)
    print("Checkpoints:", checkpoint_addresses)
    print("\nLoading walking network...")
    try:
        graph = get_graph(city, network_type="walk")
    except Exception as error:
        print(f"Graph loading failed: {error}")
        return

    print("Graph nodes:", len(graph.nodes))
    print("Graph edges:", len(graph.edges))

    print("\nFinding locations...")
    try:
        start_node = geocode_address_to_node(graph, start_address, city)
        checkpoint_pairs = [
            (address, geocode_address_to_node(graph, address, city))
            for address in checkpoint_addresses
        ]
    except Exception as error:
        print(f"Could not find a route location: {error}")
        return

    # Keep one address for each distinct checkpoint node; skip the start node.
    unique_checkpoints = []
    seen_nodes = {start_node}
    for address, node in checkpoint_pairs:
        if node not in seen_nodes:
            unique_checkpoints.append((address, node))
            seen_nodes.add(node)
    checkpoint_pairs = unique_checkpoints
    checkpoint_nodes = [node for address, node in checkpoint_pairs]

    if not checkpoint_nodes:
        print("Enter at least one checkpoint different from the start.")
        return

    print("\nSearching for a route through every checkpoint...")
    try:
        path, distance, visit_order, used_repeats = route_through_checkpoints(
            graph,
            start_node,
            checkpoint_nodes,
            allow_repeated_edges=True,
        )
    except Exception as error:
        print(f"Route search failed: {error}")
        return

    if path is None:
        print("Could not find a route that visits every checkpoint.")
        return
    if used_repeats:
        print("Fallback route may reuse road segments.")

    print("\n========== ROUTE ==========")
    print(f"Distance: {distance:.2f} m")
    print(f"Path nodes: {len(path)}")
    print("Checkpoint node order:", visit_order)

    print("\nDisplaying route...")
    try:
        show_route(
            graph=graph,
            route=path,
            start_node=start_node,
            goal_node=path[-1],
            distance=distance,
            checkpoints=[
                (address, node)
                for node in visit_order
                for address, checkpoint_node in checkpoint_pairs
                if checkpoint_node == node
            ],
        )
    except Exception as error:
        print(f"Could not display the map: {error}")

    elapsed = time.perf_counter() - start_time

    print(f"Route search took {elapsed:.6f} seconds")

if __name__ == "__main__":
    main()
