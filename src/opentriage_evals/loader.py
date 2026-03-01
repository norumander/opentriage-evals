"""YAML case loader with filtering support.

Loads test cases from the ``cases/`` directory and provides filtering
by name, category, or custom predicates.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

DEFAULT_CASES_DIR = Path(__file__).resolve().parent.parent.parent / "cases"


def load_cases(
    cases_dir: Path | str | None = None,
    names: list[str] | None = None,
    tags: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Load YAML test cases from a directory.

    Args:
        cases_dir: Path to directory containing .yaml files. Defaults to the
            bundled ``cases/`` directory.
        names: If provided, only load cases whose ``name`` matches one of these.
        tags: If provided, only load cases that have at least one matching tag.

    Returns:
        List of parsed case dicts, sorted by name.
    """
    path = Path(cases_dir) if cases_dir else DEFAULT_CASES_DIR
    if not path.is_dir():
        raise FileNotFoundError(f"Cases directory not found: {path}")

    cases: list[dict[str, Any]] = []
    for yaml_file in sorted(path.glob("*.yaml")):
        with open(yaml_file) as f:
            case = yaml.safe_load(f)
        if case is None:
            continue
        if "name" not in case:
            case["name"] = yaml_file.stem

        if names and case["name"] not in names:
            continue
        if tags:
            case_tags = case.get("tags", [])
            if not any(t in case_tags for t in tags):
                continue

        case["_source_file"] = str(yaml_file)
        cases.append(case)

    return cases


def load_single_case(path: Path | str) -> dict[str, Any]:
    """Load a single YAML case file.

    Args:
        path: Path to a .yaml file.

    Returns:
        Parsed case dict.
    """
    path = Path(path)
    with open(path) as f:
        case = yaml.safe_load(f)
    if case is None:
        raise ValueError(f"Empty YAML file: {path}")
    if "name" not in case:
        case["name"] = path.stem
    case["_source_file"] = str(path)
    return case
