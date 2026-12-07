
import os
import csv
import math
import random
import sys
import time
import statistics

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCHMARK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_DIR)

import osmnx as ox
import matplotlib.pyplot as plt
import numpy as np

from Mlib.astar import astar
from Mlib.bidirectional_astar import bidirectional_astar


# ==============================
# CONFIGURATION
# ==============================

CITY = "Vanadzor, Armenia"
NUMBER_OF_ROUTES = 1000
REPETITIONS = 10
RANDOM_SEED = 42

random.seed(RANDOM_SEED)


# ==============================
# DOWNLOAD GRAPH ONCE
# ==============================

print("Downloading walking network...")

G = ox.graph.graph_from_place(
    CITY,
    network_type="walk"
)

print(f"Nodes: {len(G.nodes)}")
print(f"Edges: {len(G.edges)}")


# ==============================
# SELECT RANDOM ROUTES
# ==============================

def geographic_distance(a, b):
    """Approximate straight-line distance in meters."""

    lat1, lon1 = G.nodes[a]["y"], G.nodes[a]["x"]
    lat2, lon2 = G.nodes[b]["y"], G.nodes[b]["x"]

    lat = math.radians((lat1 + lat2) / 2)

    dx = (lon2 - lon1) * 111320 * math.cos(lat)
    dy = (lat2 - lat1) * 111320

    return math.sqrt(dx * dx + dy * dy)


def generate_routes(number):
    nodes = list(G.nodes)
    routes = []
    attempts = 0
    max_attempts = number * 100

    while len(routes) < number and attempts < max_attempts:
        attempts += 1

        start, goal = random.sample(nodes, 2)

        distance = geographic_distance(start, goal)

        # Avoid very short or excessively long routes.
        if not 500 <= distance <= 3000:
            continue

        # Check that both algorithms can find a route.
        path1, dist1 = astar(G, start, goal)
        path2, dist2 = bidirectional_astar(G, start, goal)

        if path1 is None or path2 is None:
            continue

        if not math.isclose(dist1, dist2, rel_tol=1e-9, abs_tol=1e-6):
            print("Warning: different route distances!")
            continue

        routes.append((start, goal))

        print(f"Selected route {len(routes)}/{number}")

    if len(routes) < number:
        raise RuntimeError(
            f"Could only generate {len(routes)} valid routes."
        )

    return routes


# ==============================
# BENCHMARK
# ==============================

def benchmark(routes):

    results = []

    for index, (start, goal) in enumerate(routes, 1):

        astar_times = []
        bidirectional_times = []

        astar_distance = None
        bidirectional_distance = None

        print(f"\nTesting route {index}/{len(routes)}")

        # Warm-up
        astar(G, start, goal)
        bidirectional_astar(G, start, goal)

        for repetition in range(REPETITIONS):

            # Alternate execution order to reduce ordering bias.
            if repetition % 2 == 0:
                algorithms = [
                    ("astar", astar),
                    ("bidirectional", bidirectional_astar)
                ]
            else:
                algorithms = [
                    ("bidirectional", bidirectional_astar),
                    ("astar", astar)
                ]

            for name, algorithm in algorithms:

                start_time = time.perf_counter()

                path, distance = algorithm(G, start, goal)

                elapsed = time.perf_counter() - start_time

                if name == "astar":
                    astar_times.append(elapsed)
                    astar_distance = distance
                    astar_path_nodes = len(path)

                else:
                    bidirectional_times.append(elapsed)
                    bidirectional_distance = distance
                    bidirectional_path_nodes = len(path)

        # Convert seconds to milliseconds.
        astar_ms = [t * 1000 for t in astar_times]
        bidirectional_ms = [t * 1000 for t in bidirectional_times]

        a_avg = statistics.mean(astar_ms)
        b_avg = statistics.mean(bidirectional_ms)

        speedup = b_avg / a_avg

        valid = math.isclose(
            astar_distance,
            bidirectional_distance,
            rel_tol=1e-9,
            abs_tol=1e-6
        )

        result = {
            "route": index,
            "start_node": start,
            "goal_node": goal,
            "distance_m": astar_distance,
            "astar_nodes": astar_path_nodes,
            "bidirectional_nodes": bidirectional_path_nodes,
            "astar_avg_ms": a_avg,
            "astar_median_ms": statistics.median(astar_ms),
            "astar_min_ms": min(astar_ms),
            "astar_max_ms": max(astar_ms),
            "bidirectional_avg_ms": b_avg,
            "bidirectional_median_ms": statistics.median(bidirectional_ms),
            "bidirectional_min_ms": min(bidirectional_ms),
            "bidirectional_max_ms": max(bidirectional_ms),
            "astar_speedup": speedup,
            "distances_equal": valid
        }

        results.append(result)

        print(f"A*: {a_avg:.4f} ms")
        print(f"Bidirectional A*: {b_avg:.4f} ms")
        print(f"A* is {speedup:.2f}x faster")
        print(f"Equal distances: {valid}")

    return results


# ==============================
# SAVE CSV
# ==============================

def save_results(results):

    filename = os.path.join(BENCHMARK_DIR, "benchmark_results.csv")

    with open(filename, "w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults saved to {filename}")


# ==============================
# GENERATE HISTOGRAMS
# ==============================

def plot_results(results):

    astar_times = [
        r["astar_avg_ms"] for r in results
    ]

    bidirectional_times = [
        r["bidirectional_avg_ms"] for r in results
    ]

    x = np.arange(len(results))
    width = 0.4

    # Chart 1: Compare every route.
    plt.figure(figsize=(15, 7))

    plt.bar(
        x - width / 2,
        astar_times,
        width,
        label="A*"
    )

    plt.bar(
        x + width / 2,
        bidirectional_times,
        width,
        label="Bidirectional A*"
    )

    plt.xlabel("Route number")
    plt.ylabel("Average execution time (ms)")
    plt.title("A* vs Bidirectional A* - 30 Routes")
    plt.xticks(x, [str(i + 1) for i in x])
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    plt.savefig(os.path.join(BENCHMARK_DIR, "route_comparison.png"), dpi=300)
    plt.show()

    # Chart 2: Distribution of execution times.
    plt.figure(figsize=(9, 6))

    plt.hist(
        astar_times,
        bins=10,
        alpha=0.7,
        label="A*"
    )

    plt.hist(
        bidirectional_times,
        bins=10,
        alpha=0.7,
        label="Bidirectional A*"
    )

    plt.xlabel("Average execution time (ms)")
    plt.ylabel("Number of routes")
    plt.title("Execution Time Distribution")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        os.path.join(BENCHMARK_DIR, "execution_time_histogram.png"),
        dpi=300
    )
    plt.show()

    # Chart 3: Overall average.
    plt.figure(figsize=(7, 5))

    plt.bar(
        ["A*", "Bidirectional A*"],
        [
            statistics.mean(astar_times),
            statistics.mean(bidirectional_times)
        ]
    )

    plt.ylabel("Average execution time (ms)")
    plt.title("Overall Average Execution Time")
    plt.tight_layout()

    plt.savefig(os.path.join(BENCHMARK_DIR, "overall_comparison.png"), dpi=300)
    plt.show()


# ==============================
# MAIN
# ==============================

if __name__ == "__main__":

    routes = generate_routes(NUMBER_OF_ROUTES)

    results = benchmark(routes)

    save_results(results)

    plot_results(results)

    print("\n========== FINAL RESULTS ==========")

    all_astar = [
        r["astar_avg_ms"] for r in results
    ]

    all_bidirectional = [
        r["bidirectional_avg_ms"] for r in results
    ]

    print(f"Routes tested: {len(results)}")
    print(f"Repetitions per route: {REPETITIONS}")

    print(
        f"A* overall average: "
        f"{statistics.mean(all_astar):.4f} ms"
    )

    print(
        f"Bidirectional overall average: "
        f"{statistics.mean(all_bidirectional):.4f} ms"
    )

    print(
        f"Overall speedup: "
        f"{statistics.mean(all_bidirectional) / statistics.mean(all_astar):.2f}x"
    )

    print(
        f"Validated routes: "
        f"{sum(r['distances_equal'] for r in results)}/{len(results)}"
    )
