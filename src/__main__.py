"""Check a library return route for invalid transitions and cycles."""

import argparse
import json
from pathlib import Path

from routes import Route


def main() -> None:
    """Read the route file and print either reachable outcomes or a diagnostic."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", type=Path, help="path to the route JSON file")
    args = parser.parse_args()
    try:
        route = Route.parse(json.loads(args.route.read_text(encoding="utf-8")))
        outcomes = route.validate()
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("Reachable outcomes: " + ", ".join(outcomes))


if __name__ == "__main__":
    main()
