"""Local Next.js bridge to the same calculation used by FastAPI."""
import json
import sys
from .nutrition import analyze

try:
    payload = json.load(sys.stdin)
    print(json.dumps(analyze(payload), allow_nan=False))
except (ValueError, TypeError, KeyError) as exc:
    print(json.dumps({"error": str(exc)}))

