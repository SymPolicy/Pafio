#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class DocRule:
    path: str
    needles: tuple[str, ...]


@dataclass(frozen=True)
class ContractRule:
    key: str
    summary: str
    docs: tuple[DocRule, ...]


CONTRACTS: tuple[ContractRule, ...] = (
    ContractRule(
        key="pafio.project_surface",
        summary="Pafio manifest, lock, sync, workflow, and external compiler boundaries stay aligned",
        docs=(
            DocRule(
                "docs/governance/Pafio-Manifest-and-Lock-Conventions.md",
                (
                    "`pafio.toml`",
                    "[pafio]",
                    "[build]",
                    "implicit-std = true",
                    "`pafio.lock`",
                    "`.pafio/resolution-v1.json`",
                    "`single-version-v1`",
                    "`sync` is the sole public lock-refresh",
                ),
            ),
            DocRule(
                "docs/governance/Pafio-CLI-Contract.md",
                (
                    "new  init  doctor  metadata  add  remove  sync  tree",
                    "check  build  run  test  vendor  pack  publish",
                    "`--locked`",
                    "`--offline`",
                    "`--frozen`",
                    "`--styio-bin`, `PAFIO_STYIO_BIN`, then `styio`",
                    "`pafio doctor` is read-only",
                ),
            ),
        ),
    ),
    ContractRule(
        key="pafio.machine_contracts",
        summary="Pafio metadata and workflow JSON ownership stays narrow",
        docs=(
            DocRule(
                "docs/governance/Pafio-CLI-Contract.md",
                (
                    "`pafio metadata --json` emits metadata v1",
                    "package, workspace,",
                    "dependencies, targets, lock, resolution, and vendor state",
                    "`pafio --json check|build|run|test`",
                    "target intent",
                    "Styio process status",
                    "Styio owns concrete",
                ),
            ),
        ),
    ),
    ContractRule(
        key="pafio.registry_client",
        summary="Pafio documents only registry client behavior",
        docs=(
            DocRule(
                "docs/registry/README.md",
                (
                    "Pafio contains no production registry server",
                ),
            ),
            DocRule(
                "docs/registry/Pafio-Registry-Client-Contract.md",
                (
                    "`.pafio.src.tar`",
                    "the configured registry endpoint",
                    "Pafio does not implement registry storage",
                    "not an integration surface",
                    "in metadata v1",
                    "Supply the full publish URL with `--registry`;",
                    "Pafio does not append a path.",
                    "The URL must not contain credentials, a query, or\na fragment.",
                    "Remote publish requires `https://`; plaintext `http://` requires\n"
                    "`--allow-plaintext-http` and a loopback endpoint.",
                    "does not follow redirects",
                    "Pafio does not implement registry storage, signing, write authorization,",
                ),
            ),
            DocRule(
                "docs/governance/Pafio-CLI-Contract.md",
                (
                    "Non-dry-run `publish` requires the full publish endpoint in `--registry`, not\n"
                    "a registry base URL.",
                ),
            ),
        ),
    ),
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ecosystem-cli-doc-gate.py")
    parser.add_argument("--workspace-root", type=Path, help="also check a fixed workspace")
    parser.add_argument("--require-workspace", action="store_true", help="fail on missing checkouts")
    parser.add_argument("--json", action="store_true", help="emit machine-readable summary")
    return parser


def check_doc_rule(rule: DocRule, root: Path = ROOT) -> dict:
    path = root / rule.path
    if not path.resolve().is_relative_to(root):
        raise ValueError("document outside checkout")
    result = {
        "path": rule.path,
        "exists": path.is_file(),
        "missing_needles": [],
        "ok": False,
    }
    if not result["exists"]:
        return result
    text = path.read_text(encoding="utf-8")
    result["missing_needles"] = [needle for needle in rule.needles if needle not in text]
    result["ok"] = not result["missing_needles"]
    return result


def check_contract(contract: ContractRule) -> dict:
    docs = [check_doc_rule(rule) for rule in contract.docs]
    return {
        "key": contract.key,
        "summary": contract.summary,
        "ok": all(doc["ok"] for doc in docs),
        "docs": docs,
    }


def unique_fields(pairs: list[tuple]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate policy field")
    return result


def read_policy(workspace: Path) -> tuple[dict, Path]:
    # Trust is provisioned with the operator's interpreter, not selected by
    # the project, a workspace file, a command argument or a search path.
    prefix = Path(sys.prefix).resolve()
    directory = prefix / "share" / "pafio"
    binding = directory / "workspace.sha256"
    policy = directory / "workspace.json"
    if os.name != "posix" or prefix.is_relative_to(workspace) or prefix.is_relative_to(ROOT):
        raise ValueError("unsupported policy location")
    for path in (prefix, directory.parent, directory, binding, policy):
        info = path.lstat()
        expected = stat.S_ISREG if path in (binding, policy) else stat.S_ISDIR
        if not expected(info.st_mode) or info.st_uid not in (0, os.geteuid()) or info.st_mode & 0o022:
            raise ValueError("untrusted policy location")
        if path in (binding, policy) and (info.st_mode & 0o222 or info.st_nlink != 1):
            raise ValueError("unprotected policy file")
    raw = policy.read_bytes()
    if hashlib.sha256(raw).hexdigest() != binding.read_text(encoding="ascii").strip():
        raise ValueError("policy binding mismatch")
    data = json.loads(raw, object_pairs_hook=unique_fields)
    if not isinstance(data, dict) or set(data) != {"version", "expires", "checkouts", "groups"}:
        raise ValueError("invalid policy fields")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("unsupported policy")
    if not isinstance(data["expires"], int) or data["expires"] <= time.time():
        raise ValueError("expired policy")
    return data, directory


def workspace_checks(workspace: Path) -> tuple[list[str], list[dict]]:
    data, directory = read_policy(workspace)
    names, groups = data["checkouts"], data["groups"]
    if not isinstance(names, list) or not names or not isinstance(groups, list) or not groups:
        raise ValueError("empty policy")
    roots = []
    for name in names:
        if not isinstance(name, str) or not name or Path(name).name != name or name == "..":
            raise ValueError("invalid checkout")
        root = (workspace / name).resolve()
        if directory.is_relative_to(root) or root.is_relative_to(directory):
            raise ValueError("checkout overlaps policy")
        if any(root.is_relative_to(other) or other.is_relative_to(root) for other in roots):
            raise ValueError("overlapping checkout")
        roots.append(root)

    missing = [f"checkout-{i}" for i, root in enumerate(roots, 1) if not root.is_dir()]
    used = set()
    results = []
    for index, group in enumerate(groups, 1):
        if not isinstance(group, list) or not group:
            raise ValueError("empty group")
        docs = []
        for position, spec in enumerate(group, 1):
            if not isinstance(spec, dict) or set(spec) != {"checkout", "path", "requires"}:
                raise ValueError("invalid requirement")
            checkout, path, terms = spec["checkout"], spec["path"], spec["requires"]
            if type(checkout) is not int or not 1 <= checkout <= len(roots):
                raise ValueError("invalid checkout index")
            if (
                not isinstance(path, str) or not path.endswith(".md")
                or Path(path).is_absolute() or ".." in Path(path).parts
            ):
                raise ValueError("invalid document path")
            if not isinstance(terms, list) or not terms or not all(
                isinstance(t, str) and t.strip() for t in terms
            ):
                raise ValueError("invalid terms")
            used.add(checkout)
            if missing:
                continue
            doc = check_doc_rule(DocRule(path, tuple(terms)), roots[checkout - 1])
            # Policy data never belongs in a public log, even on failure.
            doc["repository"] = f"checkout-{checkout}"
            doc["path"] = f"document-{position}"
            doc["missing_needles"] = [
                f"requirement-{n}" for n, term in enumerate(terms, 1) if term in doc["missing_needles"]
            ]
            docs.append(doc)
        results.append({
            "key": f"workspace.{index}",
            "summary": f"Workspace group {index}",
            "ok": all(doc["ok"] for doc in docs),
            "docs": docs,
        })
    if len(used) != len(roots):
        raise ValueError("unchecked checkout")
    return missing, [] if missing else results


def print_contracts(contracts: Sequence[dict]) -> None:
    for contract in contracts:
        status = "OK" if contract["ok"] else "FAIL"
        print(f"[{status}] {contract['key']}: {contract['summary']}")
        if contract["ok"]:
            continue
        for doc in contract["docs"]:
            if doc["ok"]:
                continue
            label = doc["path"]
            if "repository" in doc:
                label = f"{doc['repository']}:{label}"
            if not doc["exists"]:
                print(f"  - missing file: {label}")
                continue
            print(f"  - {label}")
            for needle in doc["missing_needles"]:
                print(f"    missing: {needle}")


def print_human(payload: dict) -> None:
    print_contracts(payload["contracts"])
    status = payload.get("cross_repository_status")
    if status in ("skipped", "failed_missing"):
        label = "[SKIP]" if status == "skipped" else "[FAIL]"
        print(f"{label} missing checkouts: " + ", ".join(payload["missing_repositories"]))
    elif status == "failed_policy":
        print("[FAIL] workspace policy or input unavailable or invalid")
    print(
        "ecosystem CLI doc gate "
        + ("passed" if payload["ok"] else "failed")
        + f" ({len(payload['contracts'])} contract groups)"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.require_workspace and args.workspace_root is None:
        parser.error("--require-workspace requires --workspace-root")
    contracts = [check_contract(rule) for rule in CONTRACTS]
    ok = all(contract["ok"] for contract in contracts)
    payload = {"contracts": contracts}
    if args.workspace_root is not None:
        missing = []
        try:
            missing, results = workspace_checks(args.workspace_root.resolve())
            if missing:
                status = "failed_missing" if args.require_workspace else "skipped"
            else:
                contracts.extend(results)
                status = "checked"
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            status = "failed_policy"
        ok = status in ("checked", "skipped") and all(item["ok"] for item in contracts)
        payload.update(cross_repository_status=status, missing_repositories=missing)
    payload["ok"] = ok
    if args.json:
        print(json.dumps(payload, sort_keys=True))
    else:
        print_human(payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
