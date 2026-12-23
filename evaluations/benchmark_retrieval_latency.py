
import json
import statistics
import time
from pathlib import Path

from retrieval.semantic import search_semantic
from retrieval.hybrid import search_hybrid
from retrieval.reranker import rerank_chunks


TOP_K = 3

dataset = json.loads(
    Path("evaluations/chunk_golden_dataset.json")
    .read_text(encoding="utf-8")
)

questions = [
    case["question"]
    for case in dataset["cases"]
]


def semantic(question):
    return search_semantic(question, top_k=TOP_K)


def hybrid(question):
    candidates = search_hybrid(
        question,
        top_k=max(TOP_K * 3, 6),
    )
    return rerank_chunks(question, candidates)[:TOP_K]


methods = {
    "semantic": semantic,
    "hybrid": hybrid,
}

measurements = {
    "semantic": [],
    "hybrid": [],
}

# Warm up model initialization.
semantic(questions[0])
hybrid(questions[0])

# Alternate execution order to reduce order bias.
for trial in range(3):
    for question in questions:
        names = (
            ("semantic", "hybrid")
            if trial % 2 == 0
            else ("hybrid", "semantic")
        )

        for name in names:
            start = time.perf_counter()

            methods[name](question)

            elapsed_ms = (
                time.perf_counter() - start
            ) * 1000

            measurements[name].append(elapsed_ms)


print("\nRETRIEVAL LATENCY RESULTS")

for name, times in measurements.items():
    print(f"\n{name.upper()}")
    print(f"Requests: {len(times)}")
    print(f"Average: {statistics.mean(times):.2f} ms")
    print(f"Median: {statistics.median(times):.2f} ms")
    print(f"Minimum: {min(times):.2f} ms")
    print(f"Maximum: {max(times):.2f} ms")
