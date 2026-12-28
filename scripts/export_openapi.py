"""Export openapi.json. With --check, only verify that the file is up to date."""

import json
import sys
from pathlib import Path

from dice_api.api.app import create_app

TARGET = Path(__file__).resolve().parent.parent / "openapi.json"


def main() -> int:
    content = json.dumps(create_app().openapi(), indent=2, ensure_ascii=False) + "\n"
    if "--check" not in sys.argv[1:]:
        TARGET.write_text(content, encoding="utf-8", newline="\n")
        return 0
    if TARGET.exists() and TARGET.read_text(encoding="utf-8") == content:
        return 0
    print("openapi.json is out of date. Run: uv run python scripts/export_openapi.py")
    return 1


if __name__ == "__main__":
    sys.exit(main())
