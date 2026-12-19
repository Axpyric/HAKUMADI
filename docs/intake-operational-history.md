# Intake operational history and portable sidecars

## Status and boundaries

**IMPLEMENTED:** a source-neutral observation contract, local-file byte
observation, a separate local SQLite operational event store, replayable
event/ticker snapshots, and signed portable sidecars. These are library APIs;
there is no automatic integration into the existing ingest workflow, UI,
network service, asset creation, or custody protocol.

**BLOCKED:** verified custody remains dependent on an independently approved
snapshot provider, destination filesystem, durable custody journal, locking,
exclusive creation, atomic no-replace publication, path confinement,
file/directory fsync, and crash/failure testing. This database is not that
journal. It cannot mark custody accepted. The existing receipt and registry
behaviors are unchanged, including their previously identified failure windows.

An event records an observation or a caller's assertion, not an authoritative
fact. Byte identity, authorship, legal ownership, custody, licensing and
authorization are different claims. Neither a hash nor a valid signature
proves identity, authority, ownership or custody.

## Source contract and privacy

`SourceAdapter.describe()` returns a `SourceDescription`, and `observe()`
returns a `ByteObservation`. Source types include local files and folders,
external drives, phone uploads, email, messaging, cloud exports, ZIP archives,
direct uploads and other sources. `LocalFileAdapter` implements file reading;
adapters for folder enumeration, archives, devices, accounts and transfers are
**DEFERRED**. A caller can supply observations obtained by its own adapter.
The contract does not extract archives, make network requests, or infer missing
metadata. `None` represents unavailable references or byte observations.

`protect_reference` HMACs a source type and reference using a caller-managed
secret of at least 32 bytes. Keep this secret and raw source identifiers outside
the database; choose independent secrets for separate domains, including
delivery idempotency keys, if cross-domain linkability is unwanted. Stable
tokens reveal equality to anyone reading the database, and possession of the
secret permits guessing source references. Rotation changes tokens and breaks
correlation unless an explicit reviewed mapping is retained. The API cannot
prove that a 64-character token was actually protected. Do not put personal
information or secrets in node IDs, timestamp provenance, access limitations,
event notes, asset IDs or other free-text fields. Timestamps are reported
observations, not evidence of creation time.

The local adapter opens a file read-only, hashes its open descriptor and
compares descriptor metadata before and after the read. This detects some
concurrent changes but does not establish a consistent snapshot or prevent
undetected mutation, symlink redirection, path replacement, or atime changes.
The digest describes the bytes observed, not custody of the original path.
Original bytes are never deliberately modified.

## Store and event contract

Create a **new** database with `EventStore.create(path, node_id)`; creation is
exclusive and the file is owner-only on creation. `EventStore(path)` opens an
existing database in read/write mode and checks its schema and integrity
revision; it does not initialize a missing database or migrate an existing
registry. The original `assets` schema and records are unchanged. The new
schema has `metadata`
(schema, node ID and integrity revision), `events` (node-local sequence, unique
event ID, arrival ID, type, unique idempotency token, request and event JSON), and
`consumer_receipts` (consumer and event ID). Indexes support arrival replay;
triggers reject event updates, deletes, and insertions conflicting with an
existing sequence, event ID or idempotency token. New events with null
idempotency tokens are also rejected. Earlier triggers for updates
and deletes alone did not prevent SQLite `INSERT OR REPLACE` with recursive
triggers disabled. A BEFORE INSERT conflict guard now blocks those replacements
even on a separate connection with default settings. Application connections
also enable `recursive_triggers`. These safeguards require the intact schema:
unrestricted database-file or schema access can remove triggers and rewrite
history, and the store is not tamper-proof.

Each event carries schema version, node ID, event ID, arrival event ID, local
sequence, record time, previous local event ID, type and a ticker snapshot.
The arrival event ID is its event ID. The snapshot contains source category,
protected references and reported source times; observed and first-observed
times; optional asset ID, SHA-256 and length; evidence references; processing,
hash, certificate and manifest statuses; relationship references; separate
byte, relationship, review, custody, signature and rights dimensions; and
discrepancies. Sequences and previous-event references apply to one database,
not global time or order. The reference chain is not a cryptographic hash chain,
immutable ledger, or independently retained checkpoint.

Supply a protected idempotency token specific to a delivery, and reuse it with
the same normalized observation, timestamp, evidence and reconciliation
statuses when retrying. A matching retry returns the committed arrival; a
different request using that token raises an error. A later delivery must use a
different token even if its bytes are identical. The caller must persist the
delivery token and original request across restarts. Registry contents and the
registry path are not part of retry equality; the first committed classification
is preserved. A retry does not rerun reconciliation.

Every `append_event` call also requires a protected idempotency key. This is a
deliberate API change: callers of the earlier signature must provide a stable
key for each operation. Its normalized request binds the arrival ID, event
type, changes, evidence references, note, timestamp, processing state, hash and
reconciliation status, and relationship references. A matching retry returns
the original event and sequence, even if later events changed the snapshot;
using the key for any different operation, including an arrival, raises an
error. After an uncertain response, reopen the same store and retry the exact
request with its original key. A distinct intended operation needs a new key.
Persist the request and key outside the call until the outcome is known.

### Upgrading an existing operational database

The event schema identifier remains `hakumadi-operational-events/1`; the
upgrade adds only the `events_no_replace` trigger and the metadata entry
`integrity_revision=2`. It does not alter event rows, consumer receipts,
projection tables, asset registry records, or historical IDs. Legacy
non-arrival events may have no idempotency key; the upgrade does not invent
keys or retroactively make their original operations retryable.

Opening a legacy database does not silently migrate it: it fails with
instructions to call `EventStore.migrate_v1(path, backup_path=...)`. Stop all
old writers and first create and retain a separate, recoverable SQLite backup
using SQLite's online backup API, not a raw copy of a live database. Keep the
backup private and protect its retention independently. The caller supplies
that existing backup path; the migration never overwrites it.

Under `BEGIN IMMEDIATE`, migration verifies the legacy guards and compares the
backup's SQLite integrity, schema, and every table's rows, including events,
receipts, sequence state and any projection tables. A stale, different, or
invalid backup aborts the upgrade. The trigger and revision are then installed
in the same transaction. An interrupted or failed transaction leaves the
legacy schema intact, subject to SQLite and filesystem guarantees. A retry
after a successful commit recognizes the new revision. Store opening rejects
missing or incompatible guards rather than silently repairing them.

Use the updated application after migration: earlier code does not supply
idempotency keys for appended events, which the new guard rejects. Rolling back to a pre-upgrade backup
would lose events recorded afterward; there is no automatic rollback or merge.
Preserve both copies and reconcile explicitly before any restore. Database
administrators can bypass guards, and the backup comparison does not certify
storage durability or independent retention.

For an initial observation, optional registry lookup is read-only and matches
SHA-256 and byte length. Registry errors and conflicting lengths in the
registry or prior local observations fail the
transaction instead of classifying a file as new. Multiple IDs are preserved
and exposed, not merged. An exact match from earlier local arrivals is also
known; without a registry lookup or an earlier match the status is unknown,
not new. NEW means not found in the queried registry and earlier local history;
it never means newly created in the world. First observed time is the earliest
caller-supplied observation among matching local arrivals, not a global or
trusted first-seen date.

CHANGED is a candidate based on different reported digests under an identical
source token that the adapter explicitly marks stable for both observations.
It is not proof of modification, source authority, or identity. Filename and
similarity are not used; variant and review decisions remain explicit. Source
timestamps for a single arrival with conflicting values of the same kind are
flagged and retained, not reconciled.

`append_event` appends classification, verification, correction or review
events with a required note and idempotency key. It can update dimensions,
processing state, hash/reconciliation statuses, evidence and relationship references. Such
updates are **caller assertions**: the store does not itself verify signatures,
rights, certificates, source authority, or the claimed result. In particular,
`VALID`, `VERIFIED`, `MATCH`, and review `RESOLVED` are not independently
verified merely because they appear in a ticker. Supply evidence and verify it
outside the store. Positive signature, hash and reconciliation assertions
require protected evidence references, but their presence does not itself
validate those assertions. Rights remain UNVERIFIED; custody can only be PENDING,
FAILED or UNCERTAIN. Existing reconciliation can be run separately and its
per-link `checks` supplied to `record_arrival`; only the statuses are retained,
not raw paths or detailed evidence. Missing and mismatched evidence remain
distinct. The helper is optional and its known missing-path and concurrent-read
limitations are not fixed here.

`page(after=sequence, limit=...)` returns committed event snapshots in sequence
order. Persist the last processed sequence together with the database/node
identity as the cursor. A cursor is meaningful only in that database; do not
compare or reuse it across independent nodes. `consume_once` commits a local
consumer receipt and handler's local SQLite writes in the same transaction.
Its trusted handler must not commit, roll back, change event/receipt tables,
or perform external side effects. External messages, files and services are
not exactly-once; use their own idempotency/outbox protocol. The API doesn't
enforce in-order consumption for a consumer.

## Signed sidecar

`build_sidecar` signs a strict `hakumadi-arrival-sidecar/1` payload using
Ed25519 over `HAKUMADI-ARRIVAL-SIDECAR/1\\0` followed by the repository's
compact, sorted UTF-8 canonical JSON profile
`hakumadi-arrival-sidecar-json/1`. It records the asset and arrival IDs,
original SHA-256 and length, optional manifest SHA-256, public key and key ID,
profile and signature scope. The key ID is SHA-256 of raw Ed25519 public key
bytes. `export_sidecar` returns portable JSON bytes; it does not publish,
overwrite or alter anything.

Offline verification requires no database: parse the exported JSON and call
`verify_sidecar` with a separately trusted key-ID-to-public-key map.
`VALID` means signature valid under the mapped key; `UNKNOWN_KEY` means the
signature is mathematically valid but the key is not trusted. `INVALID` and
`MALFORMED` are distinct. These results do **not** check supplied media or
manifest bytes. `verify_references` separately compares caller-supplied bytes
to the declared digest and length; it does not verify signature or trust. Both
checks are required when checking a signed sidecar against specific bytes.
This bytes-based helper loads supplied content in memory; scalable streaming
verification is deferred.

The sidecar is not an existing receipt or Horizon envelope: profiles, domain
separation, fields and trust semantics differ. No cross-profile signature
verification or automatic conversion is implied. A sidecar may reference an
asset ID supplied by a caller; neither this nor the signature proves the asset
exists in a registry or that the signer is authorized.

## Recovery and operational limits

SQLite writes use transactions, `synchronous=FULL`, and propagated errors.
This does not validate the filesystem's crash guarantees. On a transaction or
commit error the caller must treat the outcome as uncertain, reopen the same
database, and retry the exact operation with the same token; investigate
persistent failures. This applies to newly recorded arrivals and all new
appended event types, not legacy events without tokens.
Do not announce an event as recorded before the method returns successfully.
An interrupted multi-step intake is not automatically completed or repaired.
An incomplete database creation is not automatically removed or repaired.
If sidecar publication fails, retain the operational failure separately and
retry through a separately designed no-overwrite publisher; this module has no
publisher or atomic publication guarantee. Custody journal failures remain
governed by the separate custody contract, never this event store. Missing
references and conflicting timestamps remain explicit. Backup, recovery,
retention, independent checkpoint anchoring, and tamper-evident chaining are
future hardening, not established guarantees.

Operational history is local and can grow without bound. Initial duplicate and
stable-source comparisons currently scan prior arrivals, and each event stores
a ticker snapshot; large registries need measured indexing, paging and retention
work. Tokens, timestamps, relationships and evidence can still be sensitive.
Protect database access, backups, logs, signing keys and any exported sidecars.

## Validation and future work

Focused temporary-fixture tests cover local byte preservation, duplicate
deliveries and retries, registry outcomes, timestamps, relationship candidates,
caller-supplied reconciliation, event replay, consumer deduplication,
transaction failures, concurrent retries, trigger replacement attempts,
legacy-store migration and rollback, sidecar signatures and tampering,
unknown keys, and compatibility with existing receipt verification.
These tests do not establish crash durability, custody, real source adapters,
safe publication, production migration safety, independent retention or a
production filesystem's capabilities. Future work requires separately authorized,
evidence-backed adapters, lifecycle integration, review tools, indexed
projections, portable streaming verification, independent checkpoints,
privacy policies and custody validation.
