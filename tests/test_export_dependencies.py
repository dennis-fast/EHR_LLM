import ast
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def imports_module(path, module_name):
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name == module_name for alias in node.names):
                return True
        if isinstance(node, ast.ImportFrom):
            if node.module == module_name:
                return True
    return False


def test_scripts_that_import_pandas_have_declared_dependency():
    requirement_text = (REPO_ROOT / "requirements.txt").read_text()
    pandas_scripts = sorted(
        str(path.relative_to(REPO_ROOT))
        for path in list(REPO_ROOT.glob("*.py")) + list((REPO_ROOT / "scripts").glob("*.py"))
        if imports_module(path, "pandas")
    )

    assert not pandas_scripts or "pandas" in requirement_text
