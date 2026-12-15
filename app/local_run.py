"""Simulacion local sin AWS: procesa data/sales.csv y muestra el JSON.

Uso: python3 app/local_run.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from lambda_handler import build_result, process_csv_text  # noqa: E402


def main():
    path = os.path.join(os.path.dirname(__file__), "..", "data", "sales.csv")
    with open(path, encoding="utf-8") as f:
        totals, valid, discarded = process_csv_text(f.read())
    print(json.dumps(build_result("input/sales.csv", totals, valid, discarded), indent=2))


if __name__ == "__main__":
    main()
