# HAKUMADI Local Browser Command Center

The browser command center is a local-only interface over the existing application service. It does not replace the registry, provenance workflow, or receipt implementation.

## Start

Install the project and test dependency:

    python -m venv .venv
    . .venv/bin/activate
    pip install -e '.[test]'
    pytest

Start the browser interface:

    hakumadi-web --home ./var --host 127.0.0.1 --port 8765

Open http://127.0.0.1:8765 in the same device's browser. Stop with Ctrl+C.

## Functions

- Intake: upload a file, preserve a byte-for-byte copy, calculate SHA-256, register the asset, and create a signed JSON receipt.
- Receipt download: download the signed receipt by its generated receipt identifier.
- Verification: upload an asset and receipt to check the Ed25519 signature and compare the asset's exact bytes to the signed digest.
- Runtime status: report whether local registry, key, originals, and receipts exist without exposing private key material.

## Security boundaries

- The server binds only to loopback; it rejects non-loopback bind addresses.
- Requests are restricted to localhost host/origin values.
- Upload size is limited to 25 MiB per request.
- Uploaded names are never used as filesystem paths; the server generates temporary names.
- Temporary upload copies are removed after each operation. The preserved original, registry, signing key, and receipt remain under the configured runtime directory.
- The browser interface does not display or transmit the signing private key.
- This is a local single-user utility, not an internet-facing multi-user service. Do not reverse-proxy or expose the port publicly.
- The allowlist and loopback binding reduce exposure; they are not an operating-system sandbox.

## Evidence semantics

SHA-256 identifies exact bytes. Ed25519 verifies a signature under the public key embedded in the receipt. These mechanisms do not establish legal authorship, ownership, identity, or chain of custody. Metadata extraction in this release is limited to filename and filesystem-derived information; it does not inspect embedded media metadata.
