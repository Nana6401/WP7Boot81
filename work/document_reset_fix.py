from pathlib import Path
p=Path('outputs/bootloader/analysis/MOBILE-RESET-FIX.md')
p.write_text('''# Mobile startup reset investigation — 2026-11-13

The offline probe now advances from donor Boot Manager to donor MainOS winload.efi. The earlier reset was traced and the missing services were implemented in the PC model. No phone firmware or drivers were changed.

## Evidence and changes

The bounded mobile-startup trace shows the missing EFI RNG protocol returning EFI_NOT_FOUND, translated to 0xc0000225, followed by the reset path. The before-change trace is preserved in mobile-reset-before-rng.json. Adding an explicit host-OS randomness backend advances mobile startup to SetVariable(DeviceID). RNG output comes from Python secrets/Windows OS entropy; it is not a Lumia hardware RNG driver and advertises a custom backend algorithm rather than an unsupported standards claim.

A separate PC-only variable store at work/emulated-nvram.json now supports bounded GetVariable/SetVariable operations, size negotiation, basic attributes, deletion, and repeated-run persistence. Authenticated and append writes remain unsupported. The guest generated DeviceID and CurrentPolicy records; these are synthetic probe state, not data from the physical phone. The emulator explicitly initializes OfflineMemoryDumpUseCapability to zero because it implements no offline crash-dump facility. It does not invent SecureBoot or SetupMode values.

The donor BCD was decoded read-only using python-registry after bcdedit could not open it without elevation. It selects the mobile startup sequence and a default Windows Loader entry. All populated donor GPT partitions are optionally exposed as read-only Block I/O devices, backed by the reconstructed donor disk. MainOS starts at disk byte 234881024. All writes remain rejected. ConnectController returns EFI_NOT_FOUND because no driver-binding instances are installed.

With those changes and existing synthetic variable state, the probe maps winload.efi at 0x00681000, entry RVA 0x28f5. SizeOfImage is 978944. Its actual faulting bytes match the original donor winload at RVA 0x10092. The instruction is `ldr r1, [r4, r5]`; its effective address is 0xc0300c00. The run makes MainOS reads and does not request a reset before this fault. This is loader execution, not a kernel handoff.

## New major boundary: ARM UEFI paging setup

The captured SCTLR is 0x40c50078 (MMU bit clear), TTBR0 is 0x00284000, TTBR1 and TTBCR are zero. The probe has entered firmware applications with MMU disabled. ARM UEFI requires MMU enabled and identity-mapped RAM; this probe initialization does not yet satisfy that contract. The existing physical EFI ownership map is not itself a CPU translation table.

The next implementation must reserve translation-table storage in the emulator ownership map, construct valid ARMv7 4 KiB mappings, configure TTBR0/TTBCR/DACR/SCTLR, and verify actual CPU translations across the Boot Manager / winload context switches. Firmware trap arguments and hooks must then be checked under those translations. Do not paper over the fault by allocating a zero-filled page at 0xc0300c00. The guest's TTBR0 table snapshot is saved as winload-fault-ttbr0.bin.

No physical Nokia MMU, interrupts, keypad, RNG, RTC, NVRAM persistence, storage controller, or NT kernel handoff has been validated. No NSS Pro image was produced.

## Verification

`python work/test_firmware_adapters.py` passes RNG size negotiation and entropy requests, variable round-trip/size/attribute/deletion behavior, rejection of unsupported authenticated writes, and Block I/O read ABI/media ID/size/write protection.

`python work/verify_winload_progress.py` verifies the loaded image metadata, original instruction bytes, MainOS reads, absence of reset in the final run, and captured MMU state. Evidence is in outputs/verification/firmware-adapters.json and winload-entry.json. Existing C components were unchanged in this phase.

Reproduce the final boundary from the project root with the configured Python runtime:

    python work/probe_efi_entry.py --phone-derived-map --console-input --donor-storage --host-rng --emulated-nvram --donor-disk --instruction-budget 800000000
    python work/verify_winload_progress.py

The --emulated-nvram option uses PC-only state from previous probe runs; without it the earlier missing-variable boundaries remain observable. The --trace-mobile option is a diagnostic for the prior fixed load base 0x005f9000 and is not a general image relocation tracer. The instruction budget was increased because persisted policy verification exceeds the old 200-million-instruction limit.

## Primary references

- [UEFI ARM execution environment](https://uefi.org/specs/UEFI/2.9_A/02_Overview.html): enabled MMU, identity-mapped RAM, 4 KiB pages and single translation base register.
- [EDK2 RNG protocol](https://github.com/tianocore/edk2/blob/master/MdePkg/Include/Protocol/Rng.h) and [interface](https://github.com/tianocore/edk2/blob/master/MdePkg/Include/Guid/Rng.h).
- [Unicorn MMU behavior](https://github.com/unicorn-engine/unicorn/blob/master/docs/FAQ.md): physical mapping API versus virtual emulation addresses.
''')
prior=Path('outputs/bootloader/analysis/DONOR-STORAGE-PROGRESS.md')
s=prior.read_text();s=s.replace('# Offline donor storage milestone','# Offline donor storage milestone\n\nHistorical milestone. See MOBILE-RESET-FIX.md for the later reset investigation and verified winload entry.')
prior.write_text(s)
