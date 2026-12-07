
"""Reusable helpers for routes through multiple walking checkpoints."""

from itertools import permutations

import osmnx as ox

from Mlib.astar import astar


def geocode_address_to_node(graph, address, city):
    """Geocode an address and return its nearest node in graph."""

    location = None

    for query in (f"{address}, {city}", address):
        try:
            location = ox.geocode(query)
        except Exception:
            location = None

        if location is not None:
            break

    if location is None:
        raise ValueError(f"Could not geocode address: {address}")

    try:
        return ox.distance.nearest_nodes(
            graph,
            X=location[1],
            Y=location[0]
        )
    except Exception as error:
        raise ValueError(
            f"Could not match address to the walking graph: {address}"
        ) from error


def _assemble_route(
    graph,
    start_node,
    checkpoint_order,
    avoid_repeated_edges,
    path_cache,
):
    """Assemble a complete route using cached A* results."""

    stops = (start_node,) + tuple(checkpoint_order)
    route = []
    used_edges = set()
    total_distance = 0.0

    for segment_start, segment_goal in zip(stops, stops[1:]):

        # Create a unique key for this directed node pair.
        key = (segment_start, segment_goal)

        # Calculate the A* path only if it is not cached.
        if key not in path_cache:
            path_cache[key] = astar(
                graph,
                segment_start,
                segment_goal
            )

        # Reuse the previously calculated result.
        segment, distance = path_cache[key]

        if segment is None:
            return None

        # Identify all edges in the current segment.
        segment_edges = {
            frozenset((u, v))
            for u, v in zip(segment, segment[1:])
        }

        # Reject routes containing previously used edges.
        if avoid_repeated_edges and used_edges.intersection(segment_edges):
            return None

        used_edges.update(segment_edges)

        # Combine segments without duplicating connecting nodes.
        route.extend(segment if not route else segment[1:])

        # Accumulate total route distance.
        total_distance += distance

    return route, total_distance


def route_through_checkpoints(
    graph,
    start_node,
    checkpoint_nodes,
    allow_repeated_edges=True,
):
    """
    Find a short route visiting every checkpoint.

    Uses A* caching to avoid repeated path calculations.

    First searches for a route without repeated undirected edges.
    If none is found and allow_repeated_edges is True,
    searches again allowing repeated edges.

    Returns:
        (route, distance, checkpoint_order, repeated)

    If no route exists:
        (None, inf, None, False)
    """

    # Remove duplicate checkpoints and the starting node.
    checkpoints = list(dict.fromkeys(
        node for node in checkpoint_nodes
        if node != start_node
    ))

    if not checkpoints:
        raise ValueError(
            "Provide at least one checkpoint beyond the start."
        )

    # Cache shared between all checkpoint orders and both search modes.
    path_cache = {}

    # First try without repeated edges.
    # If necessary, try again allowing repeated edges.
    search_modes = (
        (False, True) if allow_repeated_edges else (False,)
    )

    for allow_repeats in search_modes:

        best = None

        # Generate all possible checkpoint orders.
        for order in permutations(checkpoints):

            result = _assemble_route(
                graph,
                start_node,
                order,
                avoid_repeated_edges=not allow_repeats,
                path_cache=path_cache,
            )

            if result is None:
                continue

            route, distance = result

            # Keep the shortest valid route.
            if best is None or distance < best[1]:
                best = (
                    route,
                    distance,
                    order,
                    allow_repeats
                )

        # Return the best route from the first successful search mode.
        if best is not None:
            return best

    return None, float("inf"), None, False
