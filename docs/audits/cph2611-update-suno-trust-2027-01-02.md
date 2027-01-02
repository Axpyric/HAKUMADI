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
5. Suno was observed running as `com.suno.android` under Android UID `u0_a363`. Its signing certificate, installer, granted permissions, exported components, storage access, and network behavior have **not yet** been collected.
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

The process list showed:

- Process: `com.suno.android`
- Android UID: `u0_a363`
- Resident memory at sample: approximately 223 MB
- CPU at sample: approximately 10.3%

This establishes only that the package process was running at the time of sampling. It does not establish application integrity, malicious behavior, data exfiltration, or account access.

### Suno evidence still required

- Installed APK path(s), version name, and version code.
- Signing certificate digest and signer lineage where available.
- Recorded installer package and install/update timestamps.
- Requested versus granted permissions.
- AppOps state and permission usage evidence.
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
| Suno application was compromised | **Not established** | Process observation only; app identity and behavior audit pending |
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
4. Collect Suno package metadata, signing certificate, permissions, AppOps, and component exposure.
5. Compare the installed Suno signer and version with a trusted release.
6. Collect network observations only with a clearly defined scope and without exposing credentials or session tokens.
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

This is a preliminary baseline. The next useful evidence is the lower-level mapping metadata and the Suno package identity/signature/permission inventory.
