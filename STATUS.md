# Verified source snapshot - 13 December 2026

The experimental virtual-board run reached **6,750,000,004 estimated continuation instructions** and stopped at the requested target. The **735,924 assisted repair instructions are excluded** from that milestone; the native counter is 6,750,735,928. Execution estimates do not establish full boot. Lumia 800 hardware compatibility remains unverified and this source is not a flashable ROM.

The earlier PMIC crash was reproduced in a historical checkpoint. Investigation found that donor SSBI windows overlapped RAM advertised by the prototype. The new explicit virtual PMIC model uses separate physical windows, and the original guest driver performed teardown and initialization after an assisted resource rebind and retry. This is a host-assisted virtual-board experiment; a physical driver port and uninterrupted natural cold boot have not been demonstrated.

A second overlap involved the APCS IPC page and the kernel zero-page worker. The guest memory-removal API excluded that page from its RAM runs; the cold-start EFI reservation now also excludes it before allocation. The diagnostic request limit for an unavailable power service was extended while preserving its unsupported result. Existing bugcheck stops remain active.

The final checkpoint and matching source archive were restored in a fresh process. CPU/MMU/VFP, RAM, clock and device fingerprints passed the loader checks without guest execution; no active guest bugcheck was found. The original kernel hash and original backup lengths were unchanged. Private checkpoints and firmware remain local.

New source includes the virtual SSBI model, checkpoint RAM reader, diagnostic/replay tools, resource-rebind experiment, native memory ownership correction, continuation controller, target verifier and focused model tests. Some scripts require this exact donor build and historical checkpoint sources; they are research tools requiring private local inputs.

## Latest continuation

The run resumed the verified 6.5B checkpoint. At 6,514,308,093 continuation instructions, Unicorn stopped at Thumb `UDF #0xFA` (Windows `__rdpmccntr64`). A host adapter now delivers this instruction to the native UND vector with the architectural saved state and return address. It supplies no performance-counter result and leaves guest code unchanged. Focused Unicorn tests cover banked state, vector selection, native exception return, unchanged result registers and rejection of other trap opcodes. The guest continued to the requested target.

The new continuation controllers and target verifiers cover the 5.5B through 6.75B milestones. Each requires private checkpoint inputs and the exact source archive. The latest local checkpoint was verified in a fresh process without further guest execution.

Reference: [Microsoft ARM instruction discussion](https://devblogs.microsoft.com/oldnewthing/20210618-00/?p=105324).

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
