"""Entry point: `python main.py <command> ...` runs the agent CLI (`python -m agent`); see README.md for the command sequence."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
