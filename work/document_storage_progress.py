from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();a=s.index('"""');b=s.index('"""',a+3)+3
s='"""Offline donor EFI probe with explicitly scoped synthetic firmware services.\nOptional donor storage is file-backed and read-only. Unimplemented services stop\nexecution; this is not a Lumia hardware emulator or flashable firmware.\n"""'+s[b:]
s=s.replace("out['stop_reason']='unimplemented firmware service request'", "out['stop_reason']='guest requested system reset (not executed)' if requests and requests[-1]['service']=='RuntimeServices.ResetSystem' else 'unimplemented firmware service request'")
p.write_text(s)
out=Path('outputs/bootloader/analysis')
(out/'DONOR-STORAGE-PROGRESS.md').write_text('''# Offline donor storage milestone

The real donor bootarm now reads the donor EFIESP through a read-only Block I/O adapter and reaches donor Windows/System32/Boot/mobilestartup.efi. This remains CPU emulation with a synthetic firmware environment, not a working Lumia 800 port.

Verified evidence:
- GPT partition 21 supplies the HD device path, unique partition signature, start LBA and size. No invented Lumia hardware controller path is claimed.
- Successful reads cover every byte of the original 28,672-byte BCD and 687,568-byte mobilestartup.efi, independently located in the FAT image.
- An allocated PE image at 0x005f9000 matches mobilestartup image size 897,024 and entry RVA 0x28f1. Its call at RVA 0x2bf0 invokes ResetSystem through the runtime table.
- 430 successful sector reads; 33 attempted writes all rejected with EFI_WRITE_PROTECTED. Donor files were opened read-only. No physical phone access.
- No Unicorn invalid-memory faults. The guest requests a cold reset; the emulator stops without executing a host or phone reset.
- Fresh ARM builds, host input tests, and actual ARM execution tests for memory helpers and the input queue pass.

The kernel was not reached. The reset cause is not established. The absent protocol f352021d-9593-4432-bf04-67b9f3b76008 has not been identified; do not fabricate its implementation. The model exposes EFIESP only, not the donor MainOS or complete disk. The empty firmware-variable store and read-only write failures may also affect mobile startup.

Next investigation: trace the mobile startup decision leading to the reset, decode the BCD-selected application/device, and determine required storage/protocol semantics before adding them. Do not bypass the reset or claim a kernel handoff.

Reproduce from the project root with the configured Python runtime:

    python work/verify_build.py
    python work/test_input_queue.py
    python work/test_arm_memory.py
    python work/probe_efi_entry.py --phone-derived-map --console-input --donor-storage --instruction-budget 200000000
    python work/verify_donor_reads.py

Detailed evidence: efi-donor-storage-probe.json and outputs/verification/donor-storage.json.
''')
