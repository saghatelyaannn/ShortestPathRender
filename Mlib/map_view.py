import os
import webbrowser
from html import escape

import folium


def show_route(
    graph,
    route,
    start_node,
    goal_node,
    distance,
    checkpoints=None,
):
    """
    checkpoints should be a list of (address, graph_node) pairs.
    Example: [("Hayk Square, Vanadzor, Armenia", 123456)]
    """
    checkpoints = checkpoints or []

    # Convert route nodes to latitude and longitude.
    route_coordinates = [
        (graph.nodes[node]["y"], graph.nodes[node]["x"])
        for node in route
    ]

    start_point = (
        graph.nodes[start_node]["y"],
        graph.nodes[start_node]["x"],
    )

    goal_point = (
        graph.nodes[goal_node]["y"],
        graph.nodes[goal_node]["x"],
    )

    # Center the map on the route.
    center_lat = sum(lat for lat, lon in route_coordinates) / len(route_coordinates)
    center_lon = sum(lon for lat, lon in route_coordinates) / len(route_coordinates)

    route_map = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=16,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    # Starting point marker.
    folium.Marker(
        location=start_point,
        tooltip="Start",
        popup="Starting point",
        icon=folium.Icon(color="green", icon="play", prefix="fa"),
    ).add_to(route_map)

    # Add a flag marker for each checkpoint.
    for number, (address, node) in enumerate(checkpoints, start=1):
        checkpoint_point = (
            graph.nodes[node]["y"],
            graph.nodes[node]["x"],
        )
        safe_address = escape(address)

        folium.Marker(
            location=checkpoint_point,
            tooltip=f"Checkpoint {number}: {safe_address}",
            popup=f"Checkpoint {number}: {safe_address}",
            icon=folium.Icon(color="blue", icon="flag", prefix="fa"),
        ).add_to(route_map)

    # Final destination marker.
    folium.Marker(
        location=goal_point,
        tooltip="Destination",
        popup="Destination",
        icon=folium.Icon(color="red", icon="flag", prefix="fa"),
    ).add_to(route_map)

    # Draw the route.
    folium.PolyLine(
        locations=route_coordinates,
        color="blue",
        weight=5,
        opacity=0.9,
        tooltip=f"Walking distance: {distance / 1000:.2f} km",
    ).add_to(route_map)

    # Fit the map to the entire route.
    route_map.fit_bounds(route_coordinates, padding=(30, 30))

    # Save and open the map.
    output_file = os.path.abspath("walking_route.html")
    route_map.save(output_file)

    print(f"Map saved to: {output_file}")
    webbrowser.open_new_tab("file://" + output_file)