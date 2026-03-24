from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from excel_agent_system.ui import run_dashboard


def main() -> None:
    run_dashboard()


if __name__ == "__main__":
    main()
