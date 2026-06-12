import ast
import importlib.util
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
KNOWN_IMPORT_TO_REQUIREMENT = {
    "yaml": "pyyaml",
    "dotenv": "python-dotenv",
    "jsonlines": "jsonlines",
    "networkx": "networkx",
    "numpy": "numpy",
    "pandas": "pandas",
    "requests": "requests",
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "aiohttp": "aiohttp",
    "tqdm": "tqdm",
    "pydantic": "pydantic",
}


def declared_requirements():
    names = set()
    for line in (REPO_ROOT / "requirements.txt").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name = line.split("==")[0].split(">=")[0].split("<")[0].split("[")[0].strip().lower()
        names.add(name)
    return names


def iter_python_files():
    for path in REPO_ROOT.rglob("*.py"):
        rel = path.relative_to(REPO_ROOT)
        if any(part in {".git", ".venv", "__pycache__", "tests"} for part in rel.parts):
            continue
        yield path


def external_imports(path):
    tree = ast.parse(path.read_text(), filename=str(path))
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    return imports


def test_declared_dependencies_cover_known_external_imports():
    declared = declared_requirements()
    missing = []
    for path in iter_python_files():
        for imported in external_imports(path):
            if imported in {"src"} or imported in sys.stdlib_module_names:
                continue
            requirement = KNOWN_IMPORT_TO_REQUIREMENT.get(imported)
            if requirement and requirement not in declared:
                missing.append(f"{path.relative_to(REPO_ROOT)} imports {imported} but requirements.txt lacks {requirement}")

    assert sorted(set(missing)) == []


def test_scripts_with_cli_arguments_have_main_guard():
    failures = []
    for path in list(REPO_ROOT.glob("*.py")) + list((REPO_ROOT / "scripts").glob("*.py")):
        text = path.read_text(errors="ignore")
        if "argparse" in text or "sys.argv" in text:
            if 'if __name__ == "__main__"' not in text and "if __name__ == '__main__'" not in text:
                failures.append(str(path.relative_to(REPO_ROOT)))

    assert failures == []
