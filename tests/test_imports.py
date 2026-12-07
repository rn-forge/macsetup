"""Guard: product code reaches the console through commons, never through rich, and processes never through subprocess."""

import ast
from pathlib import Path

import rn_forge.macsetup as product

SRC = Path(product.__file__).parent


def test_no_module_imports_rich():
    offenders: list[str] = []
    for path in sorted(SRC.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            if any(n == "rich" or n.startswith("rich.") for n in names):
                offenders.append(str(path.relative_to(SRC)))
    assert offenders == []


def test_no_module_imports_subprocess():
    offenders: list[str] = []
    for path in sorted(SRC.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            if any(n == "subprocess" or n.startswith("subprocess.") for n in names):
                offenders.append(str(path.relative_to(SRC)))
    assert offenders == []
