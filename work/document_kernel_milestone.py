from pathlib import Path
import json,hashlib
root=Path.cwd();destination=root/'outputs/bootloader/emulator';destination.mkdir(exist_ok=True)
files=['probe_efi_entry.py','armv7_mmu.py','arm32_runtime_map.py']
manifest=[]
for name in files:
 source=root/'work'/name;target=destination/name;target.write_bytes(source.read_bytes())
 manifest.append(dict(file=name,sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
(destination/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
(destination/'README.md').write_text('''# Offline firmware prototype source

These are snapshots of the working Python firmware emulator and ARM translation/runtime-map helpers. The driver-like storage adapter runs inside the PC probe; it is not a native Lumia storage-controller driver.

The primary working scripts remain under work/. These snapshots use the same project workspace inputs, extracted donor images, work/analysis-deps Python dependencies, and compiled C helper DLLs. They are reviewable source, not a standalone firmware image or os-new.nb.

See ../analysis/KERNEL-ENTRY-MILESTONE.md for the completed path, reproduction command, verification and remaining hardware work. source-manifest.json identifies the snapshots.
''')
evidence=json.loads((root/'outputs/verification/kernel-entry.json').read_text());entry=evidence['kernel_entry']
report='''# Donor kernel entry milestone — 2026-11-13

The offline boot chain now reaches the original Windows Phone 8.1 NT kernel entry. Execution stops before the first kernel instruction. This establishes a donor boot-manager / winload handoff under Cortex-A8 CPU emulation with synthetic firmware. It does not establish booting Windows Phone on a Lumia 800.

## Verified result

Final verified run:

- Kernel virtual entry: VIRTUAL_PC.
- Kernel physical entry: PHYSICAL_PC.
- Kernel virtual image base: IMAGE_BASE.
- Original entry RVA: 0x237001 (Thumb).
- Loader-block pointer R0: LOADER_BLOCK.
- The captured PE machine, timestamp, section count, entry RVA and image size match the original donor ntoskrnl.exe.
- All first 128 bytes at the entry match the donor file, not just the first instruction.
- ExitBootServices accepted the actual current map key. SetVirtualAddressMap accepted and converted every advertised runtime region. No invalid-memory fault or forbidden post-exit boot-service call was observed before the stop.

The kernel virtual address varies between runs; an earlier successful run reached 0x80e86000. The entry detector validates the loaded kernel's metadata and instruction bytes rather than assuming a fixed base.

Evidence is in efi-runtime-handoff-probe.json, kernel-entry-evidence/, and outputs/verification/kernel-entry.json. The kernel source SHA256 is KERNEL_HASH.

## Implemented code

1. **Read-only parent-disk adapter and consistent device paths.** The prior model exposed partitions without their parent disk. The donor BCD identifies MainOS by both partition and disk GUID; those values match the reconstructed donor GPT. The new --whole-donor-disk adapter exposes the actual donor disk contents and GPT, with LogicalPartition false, and parents the existing partition device paths under a synthetic vendor controller node. This node identifies a PC emulated controller; it does not impersonate a measured Lumia hardware controller. Reads are bounded; writes are rejected.

2. **Absent-protocol behavior.** When the new disk was enumerated, Boot Manager queried EFI_STORAGE_SECURITY_COMMAND_PROTOCOL. The model now returns EFI_UNSUPPORTED and a null interface for a valid handle that lacks a requested protocol. It does not fabricate a security-command implementation. Invalid handles remain rejected. The caller decides how to handle that absence.

3. **ExitBootServices lifecycle.** The existing compiled C memory helper validates the image handle / current map key and ends memory services. The model then clears boot/console fields in the system table, updates its CRC, and stops any later use of boot or console services. There are no registered event callbacks or active modeled watchdog to shut down. Firmware tables, trap code and translation storage are explicitly retained as runtime memory in this profile.

4. **Runtime virtual mapping.** SetVirtualAddressMap validates descriptor layout, coverage of all advertised runtime ranges, bounds, uniqueness and non-overlap. It converts runtime and system-table pointers, preserves the physical-only SetVirtualAddressMap / ConvertPointer entries, updates both table CRCs, and installs virtual aliases for the emulated runtime traps. A read-only ARM short-descriptor walker reads diagnostic buffers through the guest's actual mappings.

5. **Handoff instrumentation.** Bounded instruction chunks resume the same guest state rather than restarting at each budget limit. Targeted physical/virtual winload checkpoints avoid the cost of recording every instruction. The kernel-entry hook stops before executing the first original NT instruction and saves header, code and loader-block evidence.

No donor executable patch was necessary for this milestone. The changes are firmware-model and virtual-device code. The native Lumia bootloader, NT hardware drivers and phone firmware have not been modified by this phase.

## Validation

The following tests pass:

    python work/test_parent_disk_adapter.py
    python work/test_exit_boot_services.py
    python work/test_runtime_virtual_map.py
    python work/test_arm_mmu.py
    python work/verify_kernel_entry.py

The adapter tests cover GPT identity, disk/partition path consistency, out-of-range requests, write protection, invalid handles and absent protocols. Exit tests cover stale keys, runtime reservations, cleared pointers, CRC and post-exit guards. Runtime-map tests reject incomplete/invalid/repeated maps, check pointer conversion and CRCs, and preserve physical-only services. The kernel verifier independently compares saved guest bytes against the original donor file.

## Reproduce the milestone

From the project root, using the configured Python runtime and existing emulated NVRAM state:

    python work/probe_efi_entry.py --phone-derived-map --console-input --donor-storage --host-rng --emulated-nvram --donor-disk --whole-donor-disk --firmware-mmu --ram-uncached --exit-boot-services --trace-winload --trace-device --report-name efi-runtime-handoff-probe.json --instruction-budget 800000000 --instruction-chunks 4
    python work/verify_kernel_entry.py

The source snapshots in ../emulator/ are included for review, with hashes. The working harness and dependencies remain in work/.

## Remaining work and limits

The explicit stop at kernel entry closes the previously requested pre-kernel phase. The next task is controlled execution of the kernel with captured loader state, identifying its first concrete CPU/platform/device dependency and implementing the needed model or driver interface from evidence.

A native Lumia 800 storage controller, interrupt controller, timers, power/charging support, display, radio and other NT drivers remain unimplemented and untested. The CPU is a Cortex-A8 emulator, not a Scorpion SoC model. The firmware is implemented as host callbacks and trap stubs, not a native UEFI binary for the phone. Post-kernel runtime calls, ACPI/platform descriptions and actual device memory ownership still need validation. The earlier exact-allocation FreePages restriction remains a known cleanup limitation.

No physical phone test, kernel execution beyond its entry, flashable os-new.nb, or NSS Pro package is claimed. The physical phone and its drivers were untouched.

## Primary references

- [UEFI OpenProtocol behavior](https://uefi.org/specs/UEFI/2.10/07_Services_Boot_Services.html).
- [EDK2 Storage Security protocol identity](https://github.com/tianocore/edk2/blob/master/MdePkg/Include/Protocol/StorageSecurityCommand.h).
- [UEFI runtime virtual mapping and pointer conversion](https://uefi.org/specs/UEFI/2.9_A/08_Services_Runtime_Services.html).
'''
for key,value in [('VIRTUAL_PC',entry['virtual_pc']),('PHYSICAL_PC',entry['physical_pc']),('IMAGE_BASE',entry['image_base']),('LOADER_BLOCK',entry['loader_block_r0']),('KERNEL_HASH',evidence['kernel_source_sha256'])]:report=report.replace(key,value)
(root/'outputs/bootloader/analysis/KERNEL-ENTRY-MILESTONE.md').write_text(report)
p=root/'outputs/bootloader/analysis/MMU-TRANSLATION-PROGRESS.md';text=p.read_text();text=text.replace('# ARM memory translation milestone — 2026-11-13','# ARM memory translation milestone — 2026-11-13\n\nHistorical boundary. See KERNEL-ENTRY-MILESTONE.md for the later parent-disk adapter and verified NT kernel entry.');p.write_text(text)
p=root/'outputs/verification/REPORT.md';text=p.read_text();text+='\n\n## Later offline milestone — 2026-11-13\n\nThe donor NT kernel entry is now independently verified in CPU emulation, stopped before its first instruction. See kernel-entry.json and ../bootloader/analysis/KERNEL-ENTRY-MILESTONE.md. This updates the previous pre-kernel boundary without changing earlier integrity audit results or claiming physical phone compatibility.\n';p.write_text(text)
print('Saved kernel milestone report and reviewable emulator source snapshots.')
