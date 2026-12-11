# Pafio Product and Ecosystem Convergence Architecture

**Purpose:** Define the implementation composition and ownership handoffs for Pafio convergence.

**Last updated:** 2026-07-30

Pafio owns manifest, lock, resolution, sync, metadata, local project workflows,
vendor, pack, and publish client behavior. Styio owns compilation contracts.
Pafio does not implement a registry server.

The local workflow is sync → discover/validate Styio → emit compile plan with
`generated_by.tool = "pafio"` → invoke Styio → emit a stable workflow envelope.

Metadata is a canonical project snapshot. The dependency kernel retains sorted
O(V + E) resolution and verified content-addressed storage. Compiler selection is
stateless. Compiler and registry integrations use their published client interfaces.
