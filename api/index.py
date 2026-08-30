import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
app = import_module("interlock.api.app").app

__all__ = ["app"]
