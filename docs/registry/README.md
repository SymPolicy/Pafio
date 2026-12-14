# Registry Client Docs

**Purpose:** Define the registry trust, read, cache, pack, and publish-client behavior owned by Pafio.

**Last updated:** 2026-07-30

Pafio consumes immutable package metadata and source artifacts, verifies trust
and hashes, caches validated objects, prepares `.pafio.src.tar` archives, and
sends bounded publish requests.

Pafio contains no production registry server. Registry operators manage storage,
write authorization, promotion, and mirrors.

See [Pafio Registry Client Contract](./Pafio-Registry-Client-Contract.md).
