# CLI and MCP interface design

## Goal

Provide one application facade for human operators, scripts, and MCP-compatible agents. The adapters must not duplicate provenance, hashing, signing, or registry logic.

## Components

- `core.application.service.HAKUMADIService`: shared application facade.
- `apps.command_center.cli`: command-line adapter.
- `apps.mcp.server`: optional MCP stdio adapter using the official Python MCP SDK.

## Tool contract

| MCP tool | Operation | Effect |
|---|---|---|
| `hakumadi_status` | Report runtime presence | Read |
| `hakumadi_inspect` | Extract conservative metadata | Read |
| `hakumadi_fingerprint` | SHA-256 and byte length | Read |
| `hakumadi_ingest` | Preserve, register, and sign receipt | Write |
| `hakumadi_verify_receipt` | Verify receipt signature | Read |
| `hakumadi_verify_asset` | Verify signature and compare bytes | Read |

The same underlying methods are available to the CLI and Python callers.

## Filesystem boundary

MCP paths must be within roots configured by `HAKUMADI_ALLOWED_ROOTS`. The variable is a platform path-separator-delimited list. If omitted, the server allows only paths under `HAKUMADI_HOME`. Paths are resolved before containment checks. This is defense in depth, not a sandbox: run the process under an OS account that has access only to the intended data.

## Authority boundary

Inspection, fingerprinting, and verification are read operations. Ingestion writes an original copy, registry record, and receipt. MCP clients should expose ingestion only to trusted users/agents and obtain human approval where their orchestration policy requires it. The adapter never exports private signing keys or exposes arbitrary shell execution.

## Explicit non-goals

This upgrade does not claim to solve custody durability, crash-safe publication, cross-device source adapters, identity proofing, legal ownership, watermark detection, or tamper-proof storage. Existing event-store and sidecar APIs remain separate and are not silently presented as integrated into the ingest workflow.
