import requests

from time import perf_counter
from statistics import median


URL = "http://127.0.0.1:5000/livemap/data"

REPETITIONS = 5


def measure_request(session):

    start = perf_counter()

    response = session.get(
        URL,
        timeout=300
    )

    response.raise_for_status()

    elapsed = perf_counter() - start

    satellites = response.json()

    response_size = (
        len(response.content) / (1024 ** 2)
    )

    return elapsed, len(satellites), response_size


def run_benchmark():

    print("\nLIVE MAP CACHE BENCHMARK")
    print("=" * 55)

    with requests.Session() as session:

        # First request after restarting Flask
        first_time, count, size = measure_request(
            session
        )

        print(f"Satellites: {count}")
        print(f"Response size: {size:.2f} MiB")
        print(f"First request: {first_time:.4f}s")

        print("\nSubsequent requests")

        cached_times = []

        for trial in range(REPETITIONS):

            elapsed, new_count, _ = measure_request(
                session
            )

            assert new_count == count

            cached_times.append(elapsed)

            print(
                f"Request {trial + 1}: "
                f"{elapsed:.4f}s"
            )

        cached_time = median(cached_times)

        speedup = first_time / cached_time

        improvement = (
            (first_time - cached_time)
            / first_time
        ) * 100

        print("\nCACHE PERFORMANCE")
        print("=" * 55)
        print(f"First request: {first_time:.4f}s")
        print(f"Median repeat request: {cached_time:.4f}s")
        print(f"Speedup: {speedup:.2f}x")
        print(f"Latency reduction: {improvement:.2f}%")

if __name__ == "__main__":
    run_benchmark()