"""Usage: python -m gate manifest.json

manifest.json = {"today": "YYYY-MM-DD", "planned": [...], "history": {...}}
Prints one line per planned item. Exit code 2 if anything is blocked.
"""
import json
import sys

from . import load_rules
from .send_gate import check_send


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 1
    with open(argv[1]) as f:
        manifest = json.load(f)
    results = check_send(manifest["planned"], manifest.get("history", {}), manifest["today"], load_rules())
    blocked = 0
    for result in results:
        if result["reasons"]:
            blocked += 1
            print(f"BLOCK  {result['person_id']}  {', '.join(result['reasons'])}")
        else:
            print(f"SEND   {result['person_id']}")
    print(f"{len(results) - blocked} may send, {blocked} blocked")
    return 2 if blocked else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
