# WPBoot: ARM image-loader component

This is the first implemented component of the WP8.1 bootloader port. **It is not a flashable bootloader or ROM. Do not flash the object file.**

`pe32_arm.c` maps an ARM PE32 EFI application into a caller-provided buffer. It validates file/section extents, zeroes image memory, copies headers and sections, applies HIGHLOW and THUMB_MOV32 relocations, and returns the relocated entry address. It rejects unsupported images, including Windows boot subsystem 16 images such as winload, which cannot be called as ordinary EFI applications.

Verification update: entry addresses must now be backed by an executable section, ARM entry alignment is checked, and the supplied load base must be page aligned. Current comprehensive results and remaining limits are in `../../verification/REPORT.md`.

It does not allocate physical RAM, implement EFI services, authenticate executable signatures, synchronize instruction caches, install a phone boot hook, or execute the mapped image. Callers must provide non-overlapping source/destination buffers and discard output on failure. The object is compiled for ARMv7-A Thumb using Cortex-A8 as a conservative compiler target; that is not a claim that Cortex-A8 emulates the Lumia's Scorpion platform.

## Validation completed

* Warnings-as-errors ARM compilation produced `pe32_arm.o`.
* Host execution at the preferred base matched pefile's independent section mapping.
* Relocation at 0x01000000 and 0x18000000 verified all 5,037 HIGHLOW entries and ten MOVW/MOVT pairs in the donor bootarm image. Capstone independently decoded the MOV instruction immediates and register preservation.
* Truncated input, insufficient destination capacity, subsystem 16, and out-of-range relocation targets were rejected.
* The actual linked ARM build ran under Unicorn and produced byte-identical output to the validated host implementation. This linked image is a test harness artifact, not a board bootloader.
* The relocated donor entry was reached separately with synthetic EFI tables. It requested Loaded Image Protocol metadata, then Device Path Protocol metadata, then GetMemoryMap. The probe deliberately stopped before supplying a fabricated full board memory map. No WP8.1 kernel was loaded or entered.

See `../analysis/pe32-mapper-validation.json`, `../analysis/arm-mapper-validation.json`, and `../analysis/efi-entry-probe.json`.

## Reproduction in this workspace

Installed tools reside under `work/` in the chat workspace. The scripts are:

* `work/trace_boot_functions.py`: annotated disassembly of selected original boot functions.
* `work/validate_ce_handoff.py`: original WP7 final copy/jump test with explicit OEM/log/memory mocks.
* `work/test_pe32_mapper.py`: host relocation and malformed-input checks.
* `work/test_arm_mapper.py`: executes the compiled ARM mapper and compares output.
* `work/probe_efi_entry.py`: instrumented donor EFI service probe, with synthetic image/device metadata and no claimed hardware emulation.

The ARM object was compiled with Zig's C frontend:

```text
zig cc -target arm-freestanding-eabi -mcpu=cortex_a8 -mthumb -ffreestanding -fno-builtin -Oz -Wall -Wextra -Werror -c pe32_arm.c -o pe32_arm.o
```

## Next implementation gate

Update: `smem_ram.c` supplies a bounded legacy-format capture/parser. `efi_memory_map.c` now supplies GetMemoryMap plus page allocation, descriptor splitting, release/coalescing and map-key updates. Both compile for ARM. Read-only DLOAD access captured live bank records, and a phone-derived emulation prototype advanced the donor boot manager through a successful GetMemoryMap call. A valid live SMEM ownership table and hardware allocation validation remain missing. See `../PC-MEMORY-MAP-RESULT.md` for current evidence and limits.

A real EFI memory-map provider requires defensible physical memory ownership, including modem/secure firmware/SMEM/bootloader allocations. The observed CE virtual-to-physical table covers a 60 MiB window and an additional 1 MiB alias; it is not a complete EFI memory map. Do not mark the remaining physical address space as free merely to move an emulator forward.

Before physical integration, recover the runtime RAM/reservation information through the existing Qualcomm/SMEM interfaces or a validated diagnostic payload, reconcile it with bootloader and kernel reservations, and define the firmware's allocation/ExitBootServices lifetime rules. Synthetic maps can support isolated tests but cannot validate that hardware contract.

## Format references

* https://learn.microsoft.com/en-us/windows/win32/debug/pe-format
* https://uefi.org/specs/UEFI/2.11/04_EFI_System_Table.html

The implementation is original project code; proprietary firmware remains in the separate local backup/extraction folders.
