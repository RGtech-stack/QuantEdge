import ast
from pathlib import Path

FORBIDDEN_IMPORTS = {"broker", "brokerage", "pickle", "joblib"}
FORBIDDEN_CALLS = {"eval", "exec"}


def test_no_broker_or_unsafe_loader_in_source():
    root = Path(__file__).parents[1] / "src"
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert not any(
                    alias.name.split(".")[0] in FORBIDDEN_IMPORTS
                    for alias in node.names
                )
            if isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in FORBIDDEN_IMPORTS
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in FORBIDDEN_CALLS
