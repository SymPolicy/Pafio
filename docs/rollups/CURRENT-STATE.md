# Current State

**Purpose:** Summarize the accepted Pafio product boundary and its current delivery state.

**Last updated:** 2026-12-14

Pafio is the Styio ecosystem's package manager and terminal project workflow
entry. Its trusted dependency kernel supports manifest v1, deterministic lock
and resolution state, content-addressed storage, offline/frozen sync, and
vendoring. The product surface adds project creation, metadata v1,
check/build/run/test orchestration, tree, pack, and publish.

Compiler workflows require an installed Styio executable. Pafio produces
compile plans and handles the process result. The Pafio CLI, native tests,
documentation and delivery checks establish the status of this revision.
