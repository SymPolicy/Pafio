#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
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


LOCAL_CONTRACTS: tuple[ContractRule, ...] = (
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
    parser = argparse.ArgumentParser(prog="cli-doc-gate.py")
    parser.add_argument("--json", action="store_true", help="emit machine-readable summary")
    return parser


def check_doc_rule(rule: DocRule, root: Path = ROOT) -> dict:
    path = root / rule.path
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
            if not doc["exists"]:
                print(f"  - missing file: {label}")
                continue
            print(f"  - {label}")
            for needle in doc["missing_needles"]:
                print(f"    missing: {needle}")


def print_human(payload: dict) -> None:
    print_contracts(payload["contracts"])
    print(
        "Pafio CLI doc gate "
        + ("passed" if payload["ok"] else "failed")
        + f" ({len(payload['contracts'])} contract groups)"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    contracts = [check_contract(rule) for rule in LOCAL_CONTRACTS]
    ok = all(contract["ok"] for contract in contracts)
    payload = {"ok": ok, "contracts": contracts}
    if args.json:
        print(json.dumps(payload, sort_keys=True))
    else:
        print_human(payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
