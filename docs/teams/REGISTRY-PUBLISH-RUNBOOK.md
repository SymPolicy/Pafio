# Registry / Publish Runbook

**Purpose:** Route maintenance for Pafio registry reads, trust, packaging, and publish-client behavior.

**Last updated:** 2026-12-14

## Mission

Validate immutable package reads, local caching, archive preparation and
publish requests without implementing a registry service.

## Owned Surface

1. `src/PafioRegistryClient/` and `src/PafioSecurity/`
2. `src/PafioPack/` and `src/PafioPublish/`
3. `docs/registry/`
4. focused registry, pack, publish, and malicious-archive tests

## Daily Workflow

1. Verify trust metadata, immutable identity, size, digest, and archive paths.
2. Keep cache promotion atomic and offline behavior deterministic.
3. Validate the complete publish URL and send the `.pafio.src.tar` request
   without adding a route. Require HTTPS except for explicit loopback opt-in.
4. Keep server implementation out of the client.

## Change Classes

1. Small: local validation or documentation fix.
2. Medium: cache, trust, pack, or publish request behavior.
3. High: immutable object identity, archive security, or publish endpoint handling.

## Required Gates

```bash
ctest --test-dir build-codex -R 'Pack|Publish|Security|Tuf|Sync' --output-on-failure
python3 tests/interop/native-contract-source-gate.py
```

## Cross-Team Dependencies

Core / Workflow reviews dependency-visible behavior. Docs / Delivery reviews
Pafio's public registry contract.

## Handoff / Recovery

Record the client stage, immutable identity, structured failure category and
next action. Never record credentials.
