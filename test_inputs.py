"""
test_inputs.py
==============
Runs all 7 test cases through both approaches (function_calling and json_mode)
and saves the combined results to sample_outputs/results.json.

Usage
-----
    python test_inputs.py
"""

import json
import sys
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from product_parser import parse_product

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------

TEST_INPUTS = [
    {
        "id": 1,
        "description": "Indian currency + casual language",
        "text": "Nike Air Max 90 – great for running, just ₹4,500 only!",
    },
    {
        "id": 2,
        "description": "Pipe-separated, explicit category, USD price",
        "text": "Sony WH-1000XM5 | Wireless Headphones | Electronics | $349.99",
    },
    {
        "id": 3,
        "description": "Handmade item, approximate price in rupees, vague category",
        "text": "Handmade brown leather wallet, costs approx 850 rupees, accessories",
    },
    {
        "id": 4,
        "description": "No price listed — should return null for price",
        "text": "Organic green tea powder — no price listed, health & wellness",
    },
    {
        "id": 5,
        "description": "Indian lakh number format (1,20,000)",
        "text": "ASUS ROG Strix laptop, gaming, 16GB RAM, priced at 1,20,000 INR",
    },
    {
        "id": 6,
        "description": "Euro currency, sportswear category",
        "text": "Adidas Ultraboost 22 running shoes — sleek white colorway, €179.95, sportswear",
    },
    {
        "id": 7,
        "description": "Minimal input — just name and price, no category hint",
        "text": "BlueAir 411 air purifier $99",
    },
]

# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------


def run_tests(approaches=("function_calling", "json_mode")):
    """Run every test input through each approach and collect results."""
    results = []

    for test in TEST_INPUTS:
        for approach in approaches:
            logger.info(
                "Test %d | approach=%-20s | %s",
                test["id"], approach, test["description"],
            )
            entry = {
                "test_id":     test["id"],
                "approach":    approach,
                "description": test["description"],
                "input":       test["text"],
                "output":      None,
                "error":       None,
            }
            try:
                entry["output"] = parse_product(test["text"], approach=approach)
                logger.info("  → %s", entry["output"])
            except Exception as exc:
                entry["error"] = str(exc)
                logger.error("  ✗ %s", exc)

            results.append(entry)

    return results


def save_results(results: list, path: str = "sample_outputs/results.json"):
    """Serialise results list to a JSON file."""
    out_path = Path(__file__).parent / path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    logger.info("Results saved → %s", out_path)


def print_summary(results: list):
    """Print a human-readable summary table to stdout."""
    print("\n" + "=" * 75)
    print(f"{'#':<4} {'APPROACH':<22} {'NAME':<28} {'PRICE':<10} CATEGORY")
    print("=" * 75)
    for r in results:
        if r["output"]:
            o = r["output"]
            price_str = f"{o['price']:.2f}" if o["price"] is not None else "null"
            print(
                f"{r['test_id']:<4} {r['approach']:<22} "
                f"{o['name'][:27]:<28} {price_str:<10} {o['category']}"
            )
        else:
            print(f"{r['test_id']:<4} {r['approach']:<22} ERROR: {r['error']}")
    print("=" * 75 + "\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    all_results = run_tests(approaches=("function_calling", "json_mode"))
    save_results(all_results)
    print_summary(all_results)
