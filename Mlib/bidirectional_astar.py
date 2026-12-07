
import heapq
import itertools
import math

from typing import Hashable

from Mlib.heuristic import heuristic


def bidirectional_astar(graph, start, goal):

    # Check whether start and goal exist in the graph
    if start not in graph or goal not in graph:
        return None, float("inf")

    if start == goal:
        return [start], 0.0

    counter = itertools.count()

    potential_cache: dict[Hashable, float] = {}

    # --------------------------------------------------
    # POTENTIAL FUNCTION
    # --------------------------------------------------

    def potential(node: Hashable) -> float:

        if node not in potential_cache:

            h_forward = heuristic(graph, node, goal)
            h_backward = heuristic(graph, node, start)

            potential_cache[node] = (
                h_backward - h_forward
            ) / 2.0

        return potential_cache[node]

    # --------------------------------------------------
    # EDGE LENGTH
    # --------------------------------------------------

    def edge_length(u: Hashable, v: Hashable) -> float:

        edges = graph.get_edge_data(u, v)

        if not edges:
            return float("inf")

        if graph.is_multigraph():

            return min(
                data.get("length", float("inf"))
                for data in edges.values()
            )

        return edges.get("length", float("inf"))

    # --------------------------------------------------
    # REDUCED EDGE COST
    # --------------------------------------------------

    def reduced_cost(u: Hashable, v: Hashable) -> float:

        original_cost = edge_length(u, v)

        if not math.isfinite(original_cost):
            return float("inf")

        reduced = (
            original_cost
            - potential(u)
            + potential(v)
        )

        if reduced < -1e-9:

            raise ValueError(
                f"Negative reduced edge cost: , "
                f"cost={reduced}. Check heuristic consistency."
            )

        return max(0.0, reduced)

    # --------------------------------------------------
    # INITIALIZATION
    # --------------------------------------------------

    open_forward: list = [
        (0.0, next(counter), start)
    ]

    open_backward: list = [
        (0.0, next(counter), goal)
    ]

    g_forward: dict[Hashable, float] = {
        start: 0.0
    }

    g_backward: dict[Hashable, float] = {
        goal: 0.0
    }

    came_from_forward: dict[Hashable, Hashable] = {}
    came_from_backward: dict[Hashable, Hashable] = {}

    closed_forward: set[Hashable] = set()
    closed_backward: set[Hashable] = set()

    best_distance = float("inf")
    meeting_node = None

    # --------------------------------------------------
    # QUEUE CLEANING
    # --------------------------------------------------

    def clean_queue(queue, distances, closed):

        while queue:

            queue_distance, _, queue_node = queue[0]

            if queue_node in closed:

                heapq.heappop(queue)

            elif queue_distance > distances.get(
                queue_node, float("inf")
            ):

                heapq.heappop(queue)

            else:
                break

    # --------------------------------------------------
    # UPDATE CONNECTION
    # --------------------------------------------------

    def update_connection(node: Hashable):

        nonlocal best_distance, meeting_node

        if node in g_forward and node in g_backward:

            candidate_distance = (
                g_forward[node] + g_backward[node]
            )

            if candidate_distance < best_distance:

                best_distance = candidate_distance
                meeting_node = node

    # --------------------------------------------------
    # PATH RECONSTRUCTION
    # --------------------------------------------------

    def reconstruct_path(meeting: Hashable) -> list:

        # Start -> Meeting
        forward_path = [meeting]
        forward_node = meeting

        while forward_node in came_from_forward:

            forward_node = came_from_forward[forward_node]
            forward_path.append(forward_node)

        forward_path.reverse()

        # Meeting -> Goal
        backward_path = []
        backward_node = meeting

        while backward_node in came_from_backward:

            backward_node = came_from_backward[backward_node]
            backward_path.append(backward_node)

        return forward_path + backward_path

    # --------------------------------------------------
    # BIDIRECTIONAL A*
    # --------------------------------------------------

    while open_forward or open_backward:

        clean_queue(
            open_forward,
            g_forward,
            closed_forward
        )

        clean_queue(
            open_backward,
            g_backward,
            closed_backward
        )

        # Termination condition
        if best_distance < float("inf"):

            min_forward = (
                open_forward[0][0]
                if open_forward
                else float("inf")
            )

            min_backward = (
                open_backward[0][0]
                if open_backward
                else float("inf")
            )

            if min_forward + min_backward >= best_distance:
                break

        # Select search direction
        if open_forward and open_backward:

            expand_forward = (
                open_forward[0][0]
                <= open_backward[0][0]
            )

        elif open_forward:

            expand_forward = True

        elif open_backward:

            expand_forward = False

        else:
            break

        # ==============================================
        # FORWARD SEARCH
        # ==============================================

        if expand_forward:

            current_distance, _, current_forward = (
                heapq.heappop(open_forward)
            )

            if current_forward in closed_forward:
                continue

            closed_forward.add(current_forward)

            update_connection(current_forward)

            for neighbor_forward in graph.neighbors(
                current_forward
            ):

                edge_cost = reduced_cost(
                    current_forward,
                    neighbor_forward
                )

                if not math.isfinite(edge_cost):
                    continue

                tentative_g = current_distance + edge_cost

                if tentative_g < g_forward.get(
                    neighbor_forward, float("inf")
                ):

                    g_forward[neighbor_forward] = tentative_g

                    came_from_forward[neighbor_forward] = (
                        current_forward
                    )

                    closed_forward.discard(neighbor_forward)

                    heapq.heappush(
                        open_forward,
                        (
                            tentative_g,
                            next(counter),
                            neighbor_forward
                        )
                    )

                    update_connection(neighbor_forward)

        # ==============================================
        # BACKWARD SEARCH
        # ==============================================

        else:

            current_distance, _, current_backward = (
                heapq.heappop(open_backward)
            )

            if current_backward in closed_backward:
                continue

            closed_backward.add(current_backward)

            update_connection(current_backward)

            # Traverse incoming edges
            for neighbor_backward in graph.predecessors(
                current_backward
            ):

                edge_cost = reduced_cost(
                    neighbor_backward,
                    current_backward
                )

                if not math.isfinite(edge_cost):
                    continue

                tentative_g = current_distance + edge_cost

                if tentative_g < g_backward.get(
                    neighbor_backward, float("inf")
                ):

                    g_backward[neighbor_backward] = tentative_g

                    came_from_backward[neighbor_backward] = (
                        current_backward
                    )

                    closed_backward.discard(neighbor_backward)

                    heapq.heappush(
                        open_backward,
                        (
                            tentative_g,
                            next(counter),
                            neighbor_backward
                        )
                    )

                    update_connection(neighbor_backward)

    # --------------------------------------------------
    # RESULT
    # --------------------------------------------------

    if meeting_node is None:
        return None, float("inf")

    path = reconstruct_path(meeting_node)

    # Calculate original path distance
    total_distance = sum(
        edge_length(path[i], path[i + 1])
        for i in range(len(path) - 1)
    )

    return path, total_distance
