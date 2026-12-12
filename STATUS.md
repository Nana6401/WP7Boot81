# Verified source snapshot â€” 12 December 2026

This repository contains experimental offline emulation, image-loading and driver prototypes for the Lumia 800 / Windows Phone 8.1 research project.

The 5-billion-instruction target was **not reached**. The saved CPU is paused at **4,975,266,224 estimated instructions**, after a real guest bugcheck **0x7E** (`0xC0000005`, access violation) following a null callback in `qcpmic8930.sys`. Instructions after the null fault at 4,948,953,243 are crash handling, not further boot progress. Full boot and Lumia hardware compatibility have not been demonstrated; this source snapshot is not a flashable ROM.

The callback comes from the PMIC dispatch table (RVA `0x3bfe0`, stride `0xf4`, callback offset `0xc`). Both observed callback slots were zero. Next work is to trace table initialization and the missing PMIC interface/backend, then replay a pre-failure checkpoint. The internal KeBugCheck2 observer and active-bugcheck resume guard prevent continuing through a known fatal state.

The private checkpoint was restored in a fresh paused worker with CPU/MMU/VFP, RAM, clock and device fingerprints verified, without guest execution. Original firmware and device backups remain local. Those files are not included here.

## Source layout

- `work/`: current emulator, hardware models, checkpoint machinery, extraction/analysis tools, native observer C source, assembly fixtures and tests.
- `outputs/bootloader/port-src/`: original PE32/EFI-memory/input/SMEM bridge prototypes.
- `outputs/driver-port/`: UART and NT UART prototypes and CPU experiments. These are experimental components, not completed driver ports.
- `SOURCE_MANIFEST.json`: byte lengths and SHA-256/Git blob hashes for copied source files.

This upload excludes firmware and extracted OS files, disk backups, RAM checkpoints, executable build outputs, third-party checkouts, downloaded SDK/toolchain files, device captures and historical emulator snapshots. Existing third-party notices in the UART component are retained. External code and SDK dependencies must be obtained separately under their own licenses; no new blanket license is assigned by this snapshot.

## Working with the source

Use Python 3.12 for the checkpoint-related code. `requirements.txt` lists the main analysis dependencies. Some scripts also require a C/ARM toolchain, locally built observer/fixture objects, Windows APIs, separately acquired firmware or locally generated metadata. Paths under `outputs/extracted`, private checkpoint manifests and absolute workspace paths are local inputs: a source checkout alone cannot recreate the private saved CPU.

Examples of model tests that do not need a phone or firmware image:

```powershell
New-Item -ItemType Directory -Force outputs/verification | Out-Null
python work/test_sdc_apps.py
python work/test_qup_controller.py
python work/test_slimbus_clock.py
```

Tests which use donor PE images, generated object files, symbol metadata or saved checkpoints require those local inputs. Do not start a second CPU against an existing live worker. Historical checkpoints require their exact archived source dependencies; a known fatal checkpoint is for inspection and must be replaced with a pre-failure replay for further boot work.
