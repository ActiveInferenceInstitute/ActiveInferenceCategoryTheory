#!/usr/bin/env python3
"""Validate the repository's education-contract pointer and authored bundles.

The pointer ``education-contract.json`` must match the canonical pointer schema
and carry the SHA-256 of this repository's vendored ``specs/education/schema.json``.
Git must track the pointer, the schema, and every bundle the pointer names.
Each bundle is validated against that schema and then against the coherence
rules JSON Schema cannot express: acyclicity of hard prerequisites, agreement
between each unit's denormalised ``prerequisites`` and its inbound hard edges,
unique identifiers, and resolved glossary references.

The canonical schema and rule contract are published by the ``courses``
repository; this local gate uses the vendored schema and standard library only,
so it needs no sibling checkout, wheel, or network access.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
POINTER = Path("education-contract.json")
SCHEMA = Path("specs") / "education" / "schema.json"

SUPPORTED_KEYWORDS = frozenset(
    {
        "$schema",
        "$id",
        "$defs",
        "$ref",
        "title",
        "description",
        "type",
        "required",
        "properties",
        "additionalProperties",
        "items",
        "const",
        "enum",
        "pattern",
        "minLength",
        "minItems",
        "uniqueItems",
    }
)

TYPE_CHECKS: dict[str, type | tuple[type, ...]] = {
    "object": dict,
    "array": list,
    "string": str,
}


@dataclass(frozen=True)
class Issue:
    """One rejected document position, with the rule that rejected it."""

    code: str
    location: str
    message: str

    def __str__(self) -> str:
        return f"{self.code} {self.location}: {self.message}"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_schema(path: Path) -> dict[str, Any]:
    data = load_json(path)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must hold a JSON object")
    return data


def schema_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_ref(ref: str, root: dict[str, Any]) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"unsupported $ref {ref!r}: only local references are supported")
    node: Any = root
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            raise ValueError(f"unresolvable $ref {ref!r}")
        node = node[part]
    if not isinstance(node, dict):
        raise ValueError(f"$ref {ref!r} does not resolve to a schema object")
    return node


def unsupported_keywords(schema: dict[str, Any], where: str) -> list[Issue]:
    unknown = sorted(set(schema) - SUPPORTED_KEYWORDS)
    return [
        Issue("EC900", where, f"schema keyword {name!r} is not implemented by this validator")
        for name in unknown
    ]


def check_type(value: Any, expected: str, where: str) -> list[Issue]:
    checker = TYPE_CHECKS.get(expected)
    if checker is None:
        return [Issue("EC901", where, f"schema type {expected!r} is not implemented")]
    if not isinstance(value, checker):
        return [Issue("EC001", where, f"expected {expected}, found {type(value).__name__}")]
    return []


def unique(items: list[Any]) -> bool:
    seen = [json.dumps(item, sort_keys=True, ensure_ascii=False) for item in items]
    return len(seen) == len(set(seen))


def validate_value(
    value: Any, schema: dict[str, Any], root: dict[str, Any], where: str
) -> list[Issue]:
    if "$ref" in schema:
        return validate_value(value, resolve_ref(schema["$ref"], root), root, where)

    issues = unsupported_keywords(schema, where)

    if "const" in schema and value != schema["const"]:
        issues.append(Issue("EC002", where, f"must equal {schema['const']!r}, found {value!r}"))
    if "enum" in schema and value not in schema["enum"]:
        issues.append(Issue("EC003", where, f"{value!r} is not one of {schema['enum']}"))
    if "type" in schema:
        type_issues = check_type(value, schema["type"], where)
        if type_issues:
            return issues + type_issues

    if isinstance(value, str):
        # The vendored patterns are anchored; fullmatch prevents Python's `$`
        # from accepting a match just before a trailing newline.
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            issues.append(Issue("EC004", where, f"{value!r} does not match {schema['pattern']!r}"))
        if "minLength" in schema and len(value) < schema["minLength"]:
            issues.append(Issue("EC005", where, f"needs at least {schema['minLength']} characters"))

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            issues.append(Issue("EC006", where, f"needs at least {schema['minItems']} items"))
        if schema.get("uniqueItems") and not unique(value):
            issues.append(Issue("EC007", where, "items must be unique"))
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                issues.extend(validate_value(item, item_schema, root, f"{where}[{index}]"))

    if isinstance(value, dict):
        for name in schema.get("required", []):
            if name not in value:
                issues.append(Issue("EC008", where, f"missing required field {name!r}"))
        properties = schema.get("properties", {})
        for name, item in value.items():
            if name in properties:
                issues.extend(validate_value(item, properties[name], root, f"{where}.{name}"))
            elif schema.get("additionalProperties") is False:
                issues.append(Issue("EC009", where, f"unknown field {name!r}"))
    return issues


def validate_pointer(pointer: Any, schema_path: Path) -> list[Issue]:
    root = load_schema(schema_path)
    pointer_schema = root.get("$defs", {}).get("pointer")
    if not isinstance(pointer_schema, dict):
        raise ValueError("canonical schema has no $defs.pointer")
    return validate_value(pointer, pointer_schema, root, "$")


def as_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def duplicates(values: list[str]) -> list[str]:
    seen: set[str] = set()
    repeated: list[str] = []
    for value in values:
        if value in seen and value not in repeated:
            repeated.append(value)
        seen.add(value)
    return repeated


def cycle_members(edges: list[tuple[str, str]]) -> list[str]:
    """Return only nodes that belong to a cycle, not nodes downstream of one."""
    nodes: set[str] = set()
    outgoing: dict[str, list[str]] = defaultdict(list)
    incoming: dict[str, list[str]] = defaultdict(list)
    for source, target in edges:
        nodes.add(source)
        nodes.add(target)
        outgoing[source].append(target)
        incoming[target].append(source)

    visited: set[str] = set()
    order: list[str] = []
    for start in sorted(nodes):
        if start in visited:
            continue
        stack: list[tuple[str, bool]] = [(start, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                order.append(node)
                continue
            if node in visited:
                continue
            visited.add(node)
            stack.append((node, True))
            for target in reversed(outgoing[node]):
                if target not in visited:
                    stack.append((target, False))

    assigned: set[str] = set()
    members: list[str] = []
    for start in reversed(order):
        if start in assigned:
            continue
        assigned.add(start)
        component: list[str] = []
        stack = [start]
        while stack:
            node = stack.pop()
            component.append(node)
            for source in incoming[node]:
                if source not in assigned:
                    assigned.add(source)
                    stack.append(source)
        if len(component) > 1 or (len(component) == 1 and component[0] in outgoing[component[0]]):
            members.extend(component)
    return sorted(members)


def run_rules(document: dict[str, Any]) -> list[Issue]:
    issues: list[Issue] = []
    units = as_dicts(document.get("units"))
    edges = as_dicts(document.get("prerequisite_edges"))
    terms = as_dicts(document.get("glossary"))

    unit_ids = [str(unit.get("unit_id", "")) for unit in units]
    for repeated in duplicates(unit_ids):
        issues.append(Issue("EC101", "$.units", f"unit_id {repeated!r} is declared twice"))
    known_units = set(unit_ids)

    for index, unit in enumerate(units):
        where = f"$.units[{index}]"
        objective_ids = [
            str(o.get("objective_id", ""))
            for o in as_dicts(unit.get("objectives"))
        ]
        for repeated in duplicates(objective_ids):
            issues.append(
                Issue("EC102", where, f"objective_id {repeated!r} is declared twice in this unit")
            )
        statements = [
            str(o.get("statement", "")).strip()
            for o in as_dicts(unit.get("objectives"))
        ]
        for repeated in duplicates(statements):
            issues.append(
                Issue("EC112", where, f"objective statement repeated in this unit: {repeated!r}")
            )

    term_ids = [str(term.get("term_id", "")) for term in terms]
    for repeated in duplicates(term_ids):
        issues.append(Issue("EC103", "$.glossary", f"term_id {repeated!r} is declared twice"))
    known_terms = set(term_ids)
    folded: dict[str, str] = {}
    for term in terms:
        text = str(term.get("term", "")).strip().casefold()
        term_id = str(term.get("term_id", ""))
        if text in folded and folded[text] != term_id:
            issues.append(
                Issue(
                    "EC111",
                    "$.glossary",
                    f"{text!r} is defined twice under different ids "
                    f"({folded[text]!r} and {term_id!r})",
                )
            )
        folded.setdefault(text, term_id)

    pairs: list[tuple[str, str]] = []
    hard_pairs: list[tuple[str, str]] = []
    soft_pairs: list[tuple[str, str]] = []
    for index, edge in enumerate(edges):
        where = f"$.prerequisite_edges[{index}]"
        source = str(edge.get("from_unit", ""))
        target = str(edge.get("to_unit", ""))
        kind = str(edge.get("kind", ""))
        if source not in known_units:
            issues.append(Issue("EC106", where, f"from_unit {source!r} is not declared in $.units"))
        if target not in known_units:
            issues.append(Issue("EC106", where, f"to_unit {target!r} is not declared in $.units"))
        if source == target:
            issues.append(Issue("EC105", where, f"{source!r} cannot require itself"))
        if (source, target) in pairs:
            issues.append(Issue("EC104", where, f"edge {source!r} -> {target!r} is declared twice"))
        pairs.append((source, target))
        (hard_pairs if kind == "hard" else soft_pairs).append((source, target))

    for pair in sorted(set(hard_pairs) & set(soft_pairs)):
        issues.append(
            Issue(
                "EC109",
                "$.prerequisite_edges",
                f"{pair[0]!r} -> {pair[1]!r} is both hard and soft; pick one",
            )
        )

    for node in cycle_members([pair for pair in hard_pairs if pair[0] != pair[1]]):
        issues.append(
            Issue(
                "EC107",
                "$.prerequisite_edges",
                f"hard prerequisites form a cycle through {node!r}",
            )
        )

    inbound: dict[str, set[str]] = defaultdict(set)
    for source, target in hard_pairs:
        inbound[target].add(source)
    for index, unit in enumerate(units):
        unit_id = str(unit.get("unit_id", ""))
        declared = {str(value) for value in unit.get("prerequisites", [])}
        expected = inbound.get(unit_id, set())
        if declared != expected:
            issues.append(
                Issue(
                    "EC108",
                    f"$.units[{index}].prerequisites",
                    f"{unit_id!r} declares {sorted(declared)} but its inbound hard edges are "
                    f"{sorted(expected)}",
                )
            )

    for index, unit in enumerate(units):
        for term_id in unit.get("glossary_terms", []):
            if str(term_id) not in known_terms:
                issues.append(
                    Issue(
                        "EC110",
                        f"$.units[{index}].glossary_terms",
                        f"{str(term_id)!r} is not declared in $.glossary",
                    )
                )
    return issues


def _traversal_problem(
    path: Path, kind: str, root: Path, tracked: set[Path], tracked_directories: set[Path]
) -> str | None:
    # Follow relative symlink targets before processing the remaining components.
    pending = deque(path.parts)
    directory = root
    while pending:
        part = pending.popleft()
        if part == "..":
            if directory == root:
                return f"{kind} path escapes the repository"
            directory = directory.parent
            continue

        component = directory / part
        if component.is_symlink():
            if component not in tracked:
                return f"{kind} depends on an untracked symlink"
            target = component.readlink()
            if target.is_absolute():
                return f"{kind} depends on an absolute symlink target"
            pending.extendleft(reversed(target.parts))
            continue

        if pending:
            if not component.is_dir():
                return f"missing {kind}"
            if component not in tracked_directories:
                return f"{kind} depends on an untracked directory"
        directory = component
    return None


def _resolve_tracked_file(
    relative: str, kind: str, root: Path, tracked: set[Path], tracked_directories: set[Path]
) -> Path | str:
    path = Path(relative)
    if path.is_absolute():
        return f"{relative}: {kind} path must be relative to the repository"
    declared_path = root / path
    try:
        try:
            resolved = declared_path.resolve(strict=True)
        except (FileNotFoundError, NotADirectoryError):
            # Keep an escape distinct from an ordinary missing file.
            if not declared_path.resolve().is_relative_to(root):
                return f"{relative}: {kind} path escapes the repository"
            return f"{relative}: missing {kind}"
        if not resolved.is_relative_to(root):
            return f"{relative}: {kind} path escapes the repository"
        if not resolved.is_file():
            return f"{relative}: missing {kind}"
        if resolved not in tracked:
            return f"{relative}: untracked {kind}"
        problem = _traversal_problem(path, kind, root, tracked, tracked_directories)
        if problem is not None:
            return f"{relative}: {problem}"
        # A symlink target ending in "/." can resolve to a regular file
        # even though opening the declared fixed input fails with ENOTDIR.
        if kind in ("pointer", "schema") and not declared_path.is_file():
            return f"{relative}: missing {kind}"
    except (OSError, RuntimeError, ValueError) as exc:
        return f"{relative!r}: cannot resolve {kind} path: {exc}"
    return resolved


def check_repository(root: Path) -> list[str]:
    errors: list[str] = []
    root = root.resolve()
    # Bind Git to this checkout, including linked worktrees with a .git file.
    environment = os.environ.copy()
    for variable in (
        "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    ):
        environment.pop(variable, None)
    try:
        inventory = subprocess.run(
            ["git", "-C", str(root), "--git-dir=.git", "--work-tree=.",
             "ls-files", "--stage", "-z"],
            check=True,
            capture_output=True,
            env=environment,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        return [f"{POINTER}: cannot read Git index: {exc}"]
    tracked: set[Path] = set()
    tracked_directories = {root}
    for entry in os.fsdecode(inventory.stdout).split("\0"):
        if not entry:
            continue
        path = root / entry.split("\t", 1)[1]
        if not entry.startswith("160000 "):
            tracked.add(path)
        # Gitlinks make their parent directories reproducible, not their contents.
        parent = path.parent
        while parent not in tracked_directories:
            tracked_directories.add(parent)
            parent = parent.parent

    pointer_path = _resolve_tracked_file(
        str(POINTER), "pointer", root, tracked, tracked_directories
    )
    schema_path = _resolve_tracked_file(
        str(SCHEMA), "schema", root, tracked, tracked_directories
    )
    if isinstance(pointer_path, str) or isinstance(schema_path, str):
        return [path for path in (pointer_path, schema_path) if isinstance(path, str)]

    try:
        schema = load_schema(schema_path)
    except (OSError, ValueError) as exc:
        return [f"{SCHEMA}: unreadable: {exc}"]
    try:
        pointer = load_json(pointer_path)
    except (OSError, ValueError) as exc:
        return [f"{POINTER}: unreadable: {exc}"]

    pointer_issues = validate_pointer(pointer, schema_path)
    errors.extend(f"{POINTER}: {issue}" for issue in pointer_issues)
    if not isinstance(pointer, dict) or pointer_issues:
        return errors

    digest = schema_digest(schema_path)
    if pointer["schema_sha256"] != digest:
        errors.append(
            f"{POINTER}: schema_sha256 is {pointer['schema_sha256']!r}, "
            f"but {SCHEMA} is {digest!r}"
        )

    bundles = pointer.get("bundles", [])
    for relative in bundles:
        bundle_path = _resolve_tracked_file(relative, "bundle", root, tracked, tracked_directories)
        if isinstance(bundle_path, str):
            errors.append(bundle_path)
            continue
        try:
            document = load_json(bundle_path)
        except (OSError, ValueError) as exc:
            errors.append(f"{relative}: unreadable: {exc}")
            continue
        if not isinstance(document, dict):
            errors.append(f"{relative}: must hold a JSON object")
            continue
        issues = validate_value(document, schema, schema, "$")
        if not issues:
            issues.extend(run_rules(document))
        if issues:
            errors.extend(f"{relative}: {issue}" for issue in issues)
        else:
            units = len(document.get("units", []))
            edges = len(document.get("prerequisite_edges", []))
            terms = len(document.get("glossary", []))
            print(f"{relative}: OK -- {units} unit(s), {edges} edge(s), {terms} term(s)")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    errors = check_repository(ROOT)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"education contract: FAILED ({len(errors)} issue(s))", file=sys.stderr)
        return 1
    print("education contract: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
