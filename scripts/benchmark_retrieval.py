import time

from backend.app.services.vector_retrieval_service import (
    VectorRetriever
)


queries = [
    "My laptop is running slowly.",

    "VS Code crashes unexpectedly when opening a new window.",

    "Hello, how are you?"
]


print("\n========== PERFORMANCE TEST ==========\n")


# Measure model initialization

start = time.perf_counter()

retriever = VectorRetriever()

end = time.perf_counter()

print(f"Model initialization: {end - start:.3f} seconds")


# Measure retrieval performance

for run in range(1, 4):

    print(f"\n---------- Run {run} ----------")

    for query in queries:

        start = time.perf_counter()

        results = retriever.search(
            query,
            top_k=3
        )

        end = time.perf_counter()

        print(f"\nQuery: {query}")

        print(
            f"Retrieval time: {end - start:.4f} seconds"
        )

        print(f"Results found: {len(results)}")


print("\n========== TEST COMPLETED ==========")