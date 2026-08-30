import subprocess
import sys
from pathlib import Path


def test_vercel_entrypoint_imports_without_pythonpath() -> None:
    project_root = Path(__file__).resolve().parents[2]
    isolated_import = """
import importlib.abc
import runpy
import sys
from pathlib import Path

backend = (Path.cwd() / "backend").resolve()
sys.path = [entry for entry in sys.path if not entry or Path(entry).resolve() != backend]

class ProjectImportGuard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        search_paths = {Path(entry).resolve() for entry in sys.path if entry}
        if fullname == "interlock" and backend not in search_paths:
            raise ModuleNotFoundError(
                "interlock must be importable from the bundled backend directory"
            )
        return None

sys.meta_path.insert(0, ProjectImportGuard())
runpy.run_path("api/index.py", run_name="__main__")
"""

    result = subprocess.run(
        [sys.executable, "-I", "-c", isolated_import],
        cwd=project_root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 0, result.stderr
