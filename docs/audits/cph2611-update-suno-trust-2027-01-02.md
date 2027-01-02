# CPH2611 Android Update and Suno Trust-Boundary Audit

**Status:** Preliminary evidence record  
**Capture date:** 2027-01-02  
**Device:** OnePlus CPH2611  
**Scope:** Android storage / boot / update architecture and Suno application identity  
**Collection method:** ADB shell observations from a Chromebook Debian 13 host  
**Handling:** Read-only observations; no partition writes, firmware changes, resets, application reinstallations, or account changes performed during this collection.

> This report records observations supplied from the live device session. It is not an independent forensic image, firmware authenticity certification, or finding of compromise. Interpretations are deliberately separated from observations.

## Executive highlights

1. The device reports an **unlocked bootloader**: `ro.boot.flash.locked=0`, `ro.boot.vbmeta.device_state=unlocked`, and `ro.boot.verifiedbootstate=orange`.
2. The device exposes **real kernel block-device and device-mapper objects**. The absence of `/dev/block/by-name/system_a` and `system_b` does not mean no system storage exists: the logical device `/dev/block/mapper/system_b` is present and links to `/dev/block/dm-0`.
3. The mounted root filesystem is reported in `/proc/mounts` as `/dev/block/dm-25`, an EROFS read-only mount. The mapping relationship between `dm-25` and the lower logical device has not yet been independently reconstructed.
4. Verity-named device-mapper nodes and Virtual A/B COW nodes are present. Their presence is consistent with Android dynamic-partition / Virtual A/B architecture; it does not by itself prove a snapshot transaction is active, complete, or healthy.
5. Suno was observed as `com.suno.android`, version `1.101.0` (version code `513`), installed by Google Play (`com.android.vending`) under UID `10363`. Its base APK and both installed splits were pulled and passed v3/v3.1 signature verification with matching signer and Source Stamp identities. Publisher identity is not independently authenticated yet.
6. Suno runtime permission state reports camera, microphone, media-audio, and legacy external-storage grants as false; notifications are granted. AppOps reports camera and microphone as `ignore`. These are point-in-time permission-state observations, not a complete history of access.
6. No evidence in this collection establishes firmware tampering, malicious update behavior, Suno compromise, or unauthorized access.

## Device and build observations

| Field | Observed value |
|---|---|
| Model | `CPH2611` |
| Android release | `16` |
| SDK | `36` |
| Security patch property | `2026-11-01` |
| OxygenOS property | `CPH2611_16.0.5.1302(EX01)` |
| Build fingerprint | `OnePlus/CPH2611/OP5D35L1:16/TP1A.220905.001/U.R4T3.132585f_13b1dea_13b1de9:user/release-keys` |
| Active slot property | `_b` |
| Bootloader lock property | `0` |
| Verified boot state | `orange` |
| VBMeta device state | `unlocked` |
| Dynamic partitions property | `true` |
| Virtual A/B property | `true` |
| Userspace snapshots property | `true` |

The `release-keys` text is a build property and is not, by itself, proof that the currently installed partitions match an independently authenticated official image.

## Storage and boot map

The following is a **partial map of observed kernel-visible objects**, not a complete physical-to-logical device graph.

```text
OnePlus CPH2611
|
+-- UFS host controller property
|   +-- ro.boot.bootdevice = 1d84000.ufshc
|   +-- physical block-device symlinks observed under /dev/block/by-name
|       +-- boot_a / boot_b
|       +-- dtbo_a / dtbo_b
|       +-- init_boot_a / init_boot_b
|       +-- recovery_a / recovery_b
|       +-- vbmeta_a / vbmeta_b
|       +-- vbmeta_system_a / vbmeta_system_b
|       +-- vbmeta_vendor_a / vbmeta_vendor_b
|       +-- vendor_boot_a / vendor_boot_b
|
+-- Device Mapper logical devices
|   +-- /dev/block/mapper/system_b -> /dev/block/dm-0
|   +-- /dev/block/mapper/system_ext_b -> /dev/block/dm-1
|   +-- /dev/block/mapper/vendor_b -> /dev/block/dm-2
|   +-- /dev/block/mapper/product_b -> /dev/block/dm-3
|
+-- Verity-named mapper nodes
|   +-- system-verity -> dm-25
|   +-- system_ext-verity -> dm-26
|   +-- product-verity -> dm-27
|   +-- vendor-verity -> dm-28
|
+-- Observed mounted filesystems (/proc/mounts)
|   +-- /       <- dm-25, EROFS, read-only
|   +-- /system_ext <- dm-26, EROFS, read-only
|   +-- /product <- dm-27, EROFS, read-only
|   +-- /vendor  <- dm-28, EROFS, read-only
|
+-- Virtual A/B COW mapper nodes observed
    +-- system_b-cow -> dm-17
    +-- system_ext_b-cow -> dm-18
    +-- vendor_b-cow -> dm-19
    +-- product_b-cow -> dm-20
    +-- my_product_b-cow -> dm-21
    +-- odm_b-cow -> dm-22
    +-- my_engineering_b-cow -> dm-23
    +-- vendor_dlkm_b-cow -> dm-24
```

### Important path distinction

The following exact paths returned `No such file or directory` during a later check:

- `/dev/block/by-name/system_a`
- `/dev/block/by-name/system_b`

At the same time, `/dev/block/mapper/system_b` existed and linked to `/dev/block/dm-0`. This is consistent with dynamic logical partitions being exposed through Device Mapper rather than as same-named physical `by-name` entries. It is not evidence that the system partition is imaginary or absent.

The earlier listing of `/dev/block/by-name` showed physical partition symlinks such as `boot_a`, `boot_b`, `vbmeta_a`, and `vbmeta_b`. The full GPT and super-partition layout has not yet been independently reconstructed.

### Mount-source limitation

A `findmnt /` invocation returned no output in the supplied shell session. The earlier `/proc/mounts` output did identify `/dev/block/dm-25` as the root mount source. The reason for the empty `findmnt` result is unresolved; it does not override the kernel mount table observation.

## Update and verified-boot observations

Observed properties:

- `ro.boot.verifiedbootstate=orange`
- `ro.boot.flash.locked=0`
- `ro.boot.vbmeta.device_state=unlocked`
- `ro.boot.slot_suffix=_b`
- `ro.boot.avb_version=1.2`
- `ro.boot.veritymode=eio`
- `ro.virtual_ab.enabled=true`
- `ro.virtual_ab.userspace.snapshots.enabled=true`
- `init.svc.update_engine=running`

Additional observations from the earlier collection:

- `oplus.opex.merge=true`
- `oplus.opex.modulemerge=true`
- `oplus.ota_opex.done=1`
- `persist.vendor.oplus.update_status=None`
- `persist.oplus.mainlineupdate.status=false`
- `dumpsys update_engine` reported that the service could not be found under that service name, while Android service listing exposed UpdateEngineService and UpdateEngineStableService.
- `update_engine_client --status` was rejected as an unknown flag.
- The client help exposed mutating or waiting operations including `--cancel`, `--reset_status`, `--update`, `--resume`, `--suspend`, `--switch_slot`, `--oplus_switch_slot`, `--trigger_postinstall`, `--allocate`, `--merge`, `--follow`, and `--verify`. These were not run.

**Interpretation:** a running update-engine service is not proof that an OTA is in progress. COW devices and vendor merge properties do not independently establish whether snapshot merging is active or complete. No update-engine mutating operation was performed.

## Runtime baseline

One process / memory sample reported:

| Metric | Observed |
|---|---:|
| Logical processors | 8 |
| `MemTotal` | 15,498,724 kB |
| `MemAvailable` | 8,773,628 kB |
| `SwapTotal` | 9,961,468 kB |
| `SwapFree` | 9,007,356 kB |
| Tasks | 944 |
| Running | 4 |
| Sleeping | 939 |
| Zombie | 1 |
| Aggregate CPU idle | 738% of 800% |

The pressure files `/proc/pressure/memory` and `/proc/pressure/cpu` produced no output. This is a single runtime sample, not a performance diagnosis.

## Suno application observations

### Package metadata

| Field | Observed value |
|---|---|
| Package | `com.suno.android` |
| Version | `1.101.0` |
| Version code | `513` |
| Target SDK | `36` |
| Installer | `com.android.vending` (Google Play recorded installer) |
| First install / last update | `2026-12-27 07:01:53` |
| Android UID | `10363` (`u0_a363`) |
| APK splits | `base.apk`, `split_config.arm64_v8a.apk`, `split_config.xxxhdpi.apk` |

### APK acquisition, hashes, and signature verification

The three installed APK files were pulled from the device to the Chromebook. Local SHA-256 hashes:

| File | Bytes | SHA-256 |
|---|---:|---|
| `base.apk` | 53,708,892 | `851a89fe5a2671ebbb5f29ce2491172258d9ece3039e7f85cb995c6df4721cea` |
| `split_config.arm64_v8a.apk` | 6,362,160 | `d4239efc1427fdec5d9398cdddf3f7cb3a62f8dc3d7ba8bd36b819b84cfe434d` |
| `split_config.xxxhdpi.apk` | 300,678 | `755295a7c1a46711be013a8a3a27919682e8a8c80848f03d852b06420b1f9227` |

All three APKs report `Verifies`, with APK Signature Scheme v3 and v3.1 true, v1/v2/v4 false, Source Stamp verification true, and one signer. All three report the same signer certificate SHA-256:

`0bf1886062262f151120769d93e2eef09d44211248f3478e05579f122abfb5c8`

All three report the same Source Stamp certificate SHA-256:

`3257d599a49d2c961a471ca9843f59d341a405884583fc087df4237b733bbd6d`

The signer certificate DN is `CN=Android, OU=Android, O=Google Inc., L=Mountain View, ST=California, C=US`; the signer key is RSA 4096-bit. The output also reports a second certificate lineage entry for minSdk 24–32, distinct from the minSdk 33+ entry. The current device runs Android 16 (SDK 36), so the minSdk 33+ signer entry is the relevant reported signer for this platform.

**Interpretation boundary:** successful APK signature verification establishes that the APK contents validate against the embedded signing identity. It does not establish that the identity belongs to Suno. The certificate subject text and recorded Google Play installer are not sufficient on their own to authenticate the publisher. No independently trusted Suno certificate fingerprint or matching known-good release has yet been obtained. No conclusion of repackaging or compromise is supported.

### Runtime permission state and AppOps

`dumpsys package` reported:

| Permission | Runtime grant |
|---|---|
| `POST_NOTIFICATIONS` | `true` |
| `CAMERA` | `false` |
| `RECORD_AUDIO` | `false` |
| `READ_MEDIA_AUDIO` | `false` |
| `READ_EXTERNAL_STORAGE` | `false` |
| `WRITE_EXTERNAL_STORAGE` | `false` |

The AppOps snapshot reported `CAMERA: ignore`, `RECORD_AUDIO: ignore`, `READ_MEDIA_AUDIO: ignore`, `READ_EXTERNAL_STORAGE: ignore`, and `WRITE_EXTERNAL_STORAGE: ignore`. It also reported clipboard read/write as `allow`, `TAKE_AUDIO_FOCUS` as `foreground`, and `WAKE_LOCK` / `START_FOREGROUND` as `allow`.

Requested permissions are not equivalent to runtime grants. These values are point-in-time Android state, not a historical record of all app activity. Clipboard AppOps being allowed does not prove clipboard contents were accessed or transmitted. The WorkManager receiver/service entries observed in package metadata do not by themselves establish what scheduled work ran.

The process list showed:

- Process: `com.suno.android`
- Android UID: `u0_a363`
- Resident memory at sample: approximately 223 MB
- CPU at sample: approximately 10.3%

This establishes only that the package process was running at the time of sampling. It does not establish application integrity, malicious behavior, data exfiltration, or account access.

### Suno evidence still required

- Installed APK path(s), version name, and version code.
- Independent comparison of the signer and Source Stamp fingerprints against a trusted Suno publisher reference or known-good release.
- Historical permission-use evidence, beyond the current runtime grant and AppOps snapshot.
- Exported activities, services, receivers, and providers.
- UID-owned package relationships and shared UID status.
- App-specific storage inventory using permitted interfaces.
- Network destinations and traffic evidence, with collection scope and timestamps.
- Comparison against a known-good Suno release obtained from a trusted source.

No app data, credentials, session tokens, private databases, or account identifiers are included in this public report.

## Highlights and confidence register

| Claim | Assessment | Basis |
|---|---|---|
| Bootloader currently reports unlocked | **High confidence / directly observed** | Three consistent boot properties |
| Device exposes real block-device objects | **High confidence / directly observed** | `/dev/block/by-name`, `/dev/block/mapper`, and `/sys/class/block` entries |
| A logical `system_b` device exists | **High confidence / directly observed** | Mapper symlink to `dm-0` |
| Root filesystem is mounted from `dm-25` | **High confidence / directly observed** | `/proc/mounts` |
| Device is configured for dynamic partitions and Virtual A/B | **High confidence / directly observed properties** | `ro.boot.dynamic_partitions`, `ro.virtual_ab.enabled`, snapshot property, mapper COW nodes |
| An OTA is currently active | **Unknown** | Service state is insufficient |
| Snapshot merge is complete | **Unknown** | No authoritative snapshot status collected |
| Installed system images match official firmware | **Unknown** | No trusted reference images or independent hashes |
| Firmware or update chain was tampered with | **Not established** | No demonstrated unauthorized transition or image mismatch |
| Suno package splits have matching valid signatures | **High confidence / directly observed** | All three pulled APKs pass v3/v3.1 verification and report identical signer and Source Stamp fingerprints |
| Suno APK signer is independently authenticated as Suno's publisher | **Unknown** | No independently trusted publisher fingerprint or known-good release comparison |
| Suno currently has camera/microphone runtime grants | **Contradicted by current snapshot** | Both runtime grants are false; both AppOps are `ignore` |
| Suno application was compromised | **Not established** | No malicious behavior, signer mismatch, or unauthorized access demonstrated |
| No partitions exist | **Contradicted by current observations** | Physical partition links and logical mapper devices exist |

## Probability, possibility, and uncertainty

This report uses qualitative confidence rather than unsupported numeric probabilities.

A numerical probability would require a defined event, a defensible prior/base rate, a likelihood model, and independent evidence. None is currently available for claims of malicious update behavior or Suno compromise. Assigning percentages now would create false precision.

| Hypothesis | Current evidence weight | What would materially change the assessment |
|---|---|---|
| Standard Android dynamic-partition / Virtual A/B architecture is present | Strongly supported | Independent block mapping and partition metadata |
| The missing `by-name/system_b` path indicates no system storage | Disfavored | Contradicted by `/dev/block/mapper/system_b` |
| OTA snapshot transaction is pending or incomplete | Indeterminate | Authoritative snapshot/update status and logs |
| A manually assembled firmware package was used | Unverified | The actual build/install script and package contents |
| Firmware contents differ from a trusted release | Indeterminate | Authenticated reference images and matching partition hashes |
| Suno has unexpected privilege or data access | Indeterminate | Package manifest, grants, AppOps, exported components, and observed traffic |
| Unauthorized access or compromise occurred | Not demonstrated | Reproducible evidence linking an unauthorized actor/action to an affected asset |

**Luck / chance note:** unexpected findings can occur during collection, but chance is not evidence. Record anomalies first, reproduce them, compare against a baseline, and only then update the hypothesis assessment.

## Next collection sequence

1. Preserve the exact command outputs and capture timestamps in a local evidence directory.
2. Reconstruct physical partition metadata and the Device Mapper dependency graph without writing to block devices.
3. Obtain authoritative Virtual A/B / snapshot state through a documented read-only interface.
4. Preserve the three pulled Suno APKs locally and retain their SHA-256 hashes and signer / Source Stamp fingerprints.
5. Obtain an independently trusted Suno publisher certificate reference or known-good Google Play release and compare signing identity.
6. Collect exported component metadata and narrowly scoped network observations without exposing credentials or session tokens.
7. Update this report only when new observations change a claim's status.

## Collection safety rules

- No bootloader lock/unlock operations.
- No flashing, erasing, formatting, wiping, or raw block writes.
- No OTA cancel, resume, suspend, reset, switch-slot, merge, or update operations during evidence collection.
- No Suno reinstall, app-data clearing, credential export, or account modification.
- No root escalation or permission changes.
- Preserve original outputs; annotate interpretations separately.
- Never label an anomaly as compromise without corroboration.

## Current conclusion

The evidence shows a conventional Android-style layered storage architecture with physical block-device links, Device Mapper logical devices, verity-named mappings, and Virtual A/B COW nodes. The unlocked bootloader is a confirmed reduction in the device's verified-boot assurance. The available evidence does **not** establish that partitions are fake, that an OTA is malfunctioning, or that Suno has been compromised.

This is a preliminary baseline. The next useful evidence is the lower-level mapping metadata, an independently trusted Suno signer reference, and narrowly scoped component / network observations.
