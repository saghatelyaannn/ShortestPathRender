import heapq
from Mlib.heuristic import heuristic


def astar(graph, start, goal):
    open_set = [(heuristic(graph, start, goal), start)]
    came_from = {}
    g_score = {start: 0}
    closed_set = set()

    while open_set:
        _, current = heapq.heappop(open_set)

        if current in closed_set:
            continue

        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path, g_score[goal]

        closed_set.add(current)

        for neighbor in graph.neighbors(current):
            if neighbor in closed_set:
                continue

            edges = graph.get_edge_data(current, neighbor)
            distance = min(
                edge.get("length", float("inf"))
                for edge in edges.values()
            )

            tentative_g = g_score[current] + distance

            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g

                f_score = (
                    tentative_g + heuristic(graph, neighbor, goal)
                )
                heapq.heappush(open_set, (f_score, neighbor))

    return None, float("inf")