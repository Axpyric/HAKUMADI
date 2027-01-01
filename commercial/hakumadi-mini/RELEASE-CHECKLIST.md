# HAKUMADI Mini — Release Checklist

## Package readiness
- [x] Narrow commercial scope defined.
- [x] Standalone skill instructions drafted.
- [x] No database, signing key, network service, or external dependency required by the skill.
- [x] Known-answer SHA-256 test vectors documented.
- [x] File mutation and network transmission prohibited by the skill.
- [x] Source package includes `SKILL.md`, reference utility, tests, README, listing draft, license, ownership declaration, requirements file, and this checklist.

## Agensi submission requirements (reported by Joeri; reconfirm against current creator guidance before upload)
- [ ] Build a ZIP archive for submission.
- [ ] Ensure `SKILL.md` is present at the archive root in the format Agensi expects.
- [ ] Keep the ZIP below the 50 MB upload limit.
- [ ] Inspect archive contents and confirm no secrets, unrelated files, caches, or local test artifacts are included.
- [ ] Record the final ZIP filename, byte size, and SHA-256 digest before upload.
- [ ] Upload the ZIP through Agensi's submission flow.
- [ ] Inspect the post-upload preview/review result; confirm the skill and supporting files were parsed as intended.
- [ ] Complete Agensi's post-upload review process and address any requested changes.
- [ ] Do not describe the skill as approved or live until Agensi confirms approval/publication.

## Technical validation
- [ ] Run automated package/security checks.
- [ ] Validate execution against a real user-selected file in an Agensi-compatible agent.
- [ ] Validate expected-digest MATCH and MISMATCH cases.
- [ ] Confirm the agent can access the selected local file and execute the documented local hashing workflow; otherwise confirm it gives the required capability limitation instead of fabricating a result.

## Commercial release controls
- [ ] Confirm listing metadata and pricing.
- [ ] Obtain explicit creator approval before submitting for marketplace review.
- [ ] Confirm Agensi approval before claiming the listing is live.

## Current status
Release candidate only. The prior local six-test and Termux checks are recorded in the release discussion, but Agensi runtime compatibility, ZIP upload, post-upload review, and marketplace approval remain pending until evidenced.
