"""
Run the cleanup cases against a live Ollama model, make sure you have the model installed on
your computer before you run this test script.

Examples:
    python -m tests.benchmark_cleanup --model qwen3:4b-q4_K_M
    python -m tests.benchmark_cleanup --model qwen3:1.7b
    python -m tests.benchmark_cleanup --model qwen3:0.6b
"""

import argparse
import time

from cleanup import clean_text
from tests.cleanup_cases import TEST_CASES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=None, help="Ollama model to benchmark")
    parser.add_argument("--limit", type=int, default=None, help="Only run the first N cases")
    args = parser.parse_args()

    cases = TEST_CASES[:args.limit]
    passed = 0
    total_time = 0.0
    model_load_times = []

    print(f"Running {len(cases)} cleanup cases")
    for index, (raw, expected) in enumerate(cases, start=1):
        started = time.perf_counter()
        metrics = {}
        actual = clean_text(raw, model=args.model, metrics=metrics)
        elapsed = time.perf_counter() - started
        total_time += elapsed
        if "model_load_seconds" in metrics:
            model_load_times.append(metrics["model_load_seconds"])
        is_match = actual == expected
        passed += is_match
        status = "PASS" if is_match else "FAIL"
        print(f"[{status}] {index:02d} · {elapsed:.2f}s")
        if not is_match:
            print(f"  expected: {expected}")
            print(f"  actual:   {actual}")

    average = total_time / len(cases) if cases else 0.0
    score = passed / len(cases) if cases else 0.0
    print(f"\nExact matches: {passed}/{len(cases)} ({score:.1%})")
    print(f"Total time: {total_time:.2f}s · Average: {average:.2f}s")
    if model_load_times:
        print(
            "Model load: "
            f"first {model_load_times[0]:.2f}s · "
            f"average {sum(model_load_times) / len(model_load_times):.2f}s"
        )


if __name__ == "__main__":
    main()
