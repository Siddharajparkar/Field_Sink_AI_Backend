"""Old name of the one-command start; the same as: uv run python -m app"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
