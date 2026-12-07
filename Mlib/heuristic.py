import math

def heuristic(graph, node, goal):
    lat1 = math.radians(graph.nodes[node]["y"])
    lon1 = math.radians(graph.nodes[node]["x"])
    lat2 = math.radians(graph.nodes[goal]["y"])
    lon2 = math.radians(graph.nodes[goal]["x"])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * 6_371_000 * math.atan2(
        math.sqrt(a), math.sqrt(1 - a)
    )