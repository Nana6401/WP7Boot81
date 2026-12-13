# Verified source snapshot - 13 December 2026

The experimental virtual-board run reached **7,500,000,000 estimated continuation instructions** and stopped at the requested target. The **735,924 assisted repair instructions are excluded** from that milestone; the native counter is 7,500,735,924. Execution estimates do not establish full boot. Lumia 800 hardware compatibility remains unverified and this source is not a flashable ROM.

The earlier PMIC crash was reproduced in a historical checkpoint. Investigation found that donor SSBI windows overlapped RAM advertised by the prototype. The new explicit virtual PMIC model uses separate physical windows, and the original guest driver performed teardown and initialization after an assisted resource rebind and retry. This is a host-assisted virtual-board experiment; a physical driver port and uninterrupted natural cold boot have not been demonstrated.

A second overlap involved the APCS IPC page and the kernel zero-page worker. The guest memory-removal API excluded that page from its RAM runs; the cold-start EFI reservation now also excludes it before allocation. The diagnostic request limit for an unavailable power service was extended while preserving its unsupported result. Existing bugcheck stops remain active.

The final checkpoint and matching source archive were restored in a fresh process. CPU/MMU/VFP, RAM, clock and device fingerprints passed the loader checks without guest execution; no active guest bugcheck was found. The original kernel hash and original backup lengths were unchanged. Private checkpoints and firmware remain local.

New source includes the virtual SSBI model, checkpoint RAM reader, diagnostic/replay tools, resource-rebind experiment, native memory ownership correction, continuation controller, target verifier and focused model tests. Some scripts require this exact donor build and historical checkpoint sources; they are research tools requiring private local inputs.

## Latest continuation

The verified run resumed the 7.25B checkpoint and stopped at exactly 7,500,000,000 estimated continuation instructions. Fresh-process restore passed without further guest execution, with three completed native cross-page STMIA retries and one SLIMbus TX submission retained. The original kernel remained unchanged and no active guest bugcheck was reported.

At 7,334,365,777 continuation instructions, an exact Thumb `STMIA.W r3!, {r1,r12}` store crossed into a second page that required a guest page fault. The ordinary-RAM-only restart path now supports this form. Native guest exception handling repairs the translation or permission fault and retries the instruction; the host adapter does not write RAM or page tables. Tests cover partial stores, noncontiguous physical pages, guest return/retry, writeback and rejection guards.

At 7,356,571,822 continuation instructions, the SLIMbus model encountered a memory-to-device pipe submission. A bounded backend now records pending TX descriptors on the disconnected virtual bus. It does not advance consumer cursors, write data, report completion, raise transfer IRQs, deliver bus messages or invent peer responses. This is bookkeeping support, not working SLIMbus or audio hardware. Tests cover native MMIO posting, unchanged RAM and IRQ state, reset cancellation and pre-commit descriptor guards.

During the preceding 7.25B continuation, the finite host translation-abort diagnostic allowance reached 16,384 events. Review confirmed the last 64 faults completed native guest retries with no active bugcheck. The allowance was raised to 32,768 without changing CPU, RAM, guest page tables, devices, clocks or instruction count; the restored checkpoint verifies this setting.

The earlier counter-service fix remains: Thumb `UDF #0xFA` is delivered to the native UND vector with architectural saved state and return address. No counter result is supplied. [Microsoft encoding reference](https://devblogs.microsoft.com/oldnewthing/20210618-00/?p=105324).

Continuation controllers and target verifiers now cover milestones through 7.5B. Each requires private checkpoint inputs and the exact source archive. The latest source passed four focused scripts covering STMIA and NEON cross-page stores plus SLIMbus TX and RX posting. Firmware and private checkpoints remain local.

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
