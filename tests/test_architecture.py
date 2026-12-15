import ast
from pathlib import Path


FORBIDDEN_IMPORTS = {
    "argparse",
    "streamlit",
    "tkinter",
    "dashboard.cli",
    "dashboard.interfaces",
}


def test_core_and_domain_do_not_import_interface_modules():
    source_root = Path(__file__).parents[1] / "src" / "dashboard"
    protected_dirs = [source_root / "core", source_root / "domain"]
    violations = []

    for folder in protected_dirs:
        for path in folder.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    modules = [node.module]
                else:
                    continue
                for module in modules:
                    if module in FORBIDDEN_IMPORTS or module.startswith(
                        "dashboard.interfaces."
                    ):
                        violations.append(f"{path}: {module}")

    assert not violations, "\n".join(violations)
