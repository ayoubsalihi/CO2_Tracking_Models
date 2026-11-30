import argparse
import re
from pathlib import Path

import yaml

from src.runner import run_experiments


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Benchmark local Ollama model configurations.")
    parser.add_argument("--config", type=Path, default=root / "config" / "experiments.yaml")
    parser.add_argument("--dataset", help="Override the question file with a path relative to the project root or an absolute path")
    parser.add_argument("--country", help="ISO 3166-1 alpha-3 code for the test machine location")
    parser.add_argument("--no-energy", action="store_true", help="Smoke test without CodeCarbon")
    parser.add_argument("--repetitions", type=int, help="Override repetitions per model")
    args = parser.parse_args()
    try:
        config = yaml.safe_load(args.config.read_text(encoding="utf-8-sig"))
        if args.dataset is not None:
            config["dataset"] = args.dataset
        if args.repetitions is not None:
            config["repetitions"] = args.repetitions
        if type(config["repetitions"]) is not int or config["repetitions"] < 1:
            raise ValueError("Repetitions must be a positive integer.")
        tags = [model["tag"] for model in config["models"]]
        if not tags or len(tags) != len(set(tags)):
            raise ValueError("Configure at least one model with unique tags.")
        tracking = config["tracking"]
        if args.no_energy:
            tracking["enabled"] = False
        if tracking["enabled"]:
            country = args.country or tracking.get("country_iso_code") or ""
            if not re.fullmatch("[A-Z]{3}", country.upper()):
                raise ValueError("Set --country or country_iso_code to the machine's three-letter country code.")
            tracking["country_iso_code"] = country.upper()
        run_experiments(config, root)
    except (KeyError, OSError, RuntimeError, ValueError, TypeError, yaml.YAMLError) as error:
        parser.exit(1, f"Benchmark failed: {error}\n")


if __name__ == "__main__":
    main()
