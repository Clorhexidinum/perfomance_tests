import json
from pathlib import Path

import httpx


def upload_results(hub_url: str, scenario: str, csv_path: str) -> None:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Missing report file: {path}")
    payload = {"scenario": scenario, "raw_csv": path.read_text(encoding="utf-8")}
    with httpx.Client(timeout=30.0) as client:
        response = client.post(f"{hub_url.rstrip('/')}/api/v1/results", json=payload)
        response.raise_for_status()
        print(json.dumps({"uploaded": True, "scenario": scenario}))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--hub-url", required=True)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--csv-path", required=True)
    args = parser.parse_args()
    upload_results(args.hub_url, args.scenario, args.csv_path)
