# HAKUMADI Mini — Commercial Release Candidate

A focused agent skill for calculating and independently verifying SHA-256 file fingerprints.

## Package contents

- `SKILL.md` — agent workflow, safety boundaries, reference implementation, and output contract.

## What it does

1. Calculates a SHA-256 digest for a user-selected file.
2. Reports the filename, byte size, algorithm, and full hexadecimal digest.
3. Compares a calculated digest with a user-supplied expected digest.

## What it does not do

It does not prove authorship, ownership, creation time, originality, or legal provenance. It does not create signed receipts, maintain a registry, upload files, or use a blockchain.

## Runtime requirement

The buyer's agent must have a safe local file-access capability and a Python execution tool or equivalent trusted local SHA-256 utility. The skill does not bundle executables, contact remote services, or require API credentials. If the agent cannot access and process the selected file locally, it must explain that limitation rather than claim success.

## Agensi packaging

This directory is the source package. ZIP the contents of this directory so that `SKILL.md` is at the ZIP root. Do not ZIP the parent directory.

## Release status

Release candidate. Agensi compatibility depends on the buyer-agent's available local file and code-execution tools; validate this in Agensi's preview/test flow before publishing.
