from pathlib import Path
import hashlib,json
root=Path.cwd();folder=root/'outputs/bootloader/emulator';folder.mkdir(exist_ok=True)
source=root/'work/armv7_mmu.py';(folder/'armv7_mmu.py').write_bytes(source.read_bytes())
(root/'outputs/bootloader/analysis/MMU-TRANSLATION-PROGRESS.md').write_text('''# ARM memory translation milestone — 2026-11-13

The offline probe now creates real ARMv7 short-descriptor translation tables, enables the MMU, passes the former winload page-table read fault, and completes winload memory initialization. The next observed return status is 0xc000000e (STATUS_NO_SUCH_DEVICE). Its cause has not been established. The NT kernel has not been reached.

## Implementation

`work/armv7_mmu.py` creates a 16 KiB first-level table and 512 coarse second-level tables containing 131072 small-page entries. These identity-map the two modeled 256 MiB RAM banks using 4 KiB pages. Addresses outside those banks have invalid descriptors. Mapping a RAM address does not allocate or fabricate its physical backing.

The 540672-byte (0x84000) table area starts at emulator address 0x03300000. The existing compiled C ownership-map helper reserves it as BootServicesData before the guest starts. Guest AllocatePages cannot claim that storage. This is an emulator reservation, not permission to use that location on the physical phone.

The setup configures short descriptors, TTBR0, TTBCR, domain-0 permission checking and SCTLR. Firmware mappings use normal write-back/write-allocate memory. MMU, instruction cache, data cache and extended-page-table settings are enabled. `--firmware-mmu` activates this profile. A source snapshot is saved at outputs/bootloader/emulator/armv7_mmu.py; the running harness imports the work copy.

## Verified donor behavior

The old failing instruction at winload RVA 0x10092 now completes. At the following instruction, the observed value is 0x00288132, read from virtual 0xc0300c00 through the guest's own table configuration. SCTLR.M is set and TTBR0 is 0x00284000.

With the original write-back-only memory capabilities, winload returns 0xc0000017. A bounded trace shows its region-selection routine checking required low-byte attribute 1 against supplied attribute 8 and rejecting candidate RAM.

The explicit `--ram-uncached` emulator profile adds uncached capability to usable RAM descriptors (UC | WB = 9). UEFI descriptor attributes describe supported configurations, not necessarily the active cache setting. A CPU test verifies access through both the write-back mapping and an uncached mapping. This does not measure the physical Lumia's cache behavior.

The controlled comparison shows:

- Original cache-capability profile: heap initialization result 0xc0000017.
- UC/WB profile: heap initialization result 0 and memory-initialization result 0.
- UC/WB profile: winload subsequently returns 0xc000000e, with no Unicorn invalid-memory faults.

The donor executables remain the original inputs; the changes are to the emulated firmware environment. Detailed evidence is in efi-mmu-probe.json, efi-mmu-uc-probe.json, and outputs/verification/mmu-progress.json.

## Checks

The tests independently inspect every identity entry and every unmapped gap, execute a nonidentity virtual-to-physical read on the Cortex-A8 CPU model, confirm a missing translation raises a CPU exception, and execute an uncached-page read. Ownership tests confirm the tables are excluded from conventional memory and that TTBR0 points to the reserved table. Reports: outputs/verification/arm-mmu.json, mmu-reservation.json, mmu-cache-capabilities.json, mmu-progress.json.

Test initializations now use --no-report to avoid replacing full donor-run reports. Detailed block tracing is opt-in (--trace-blocks), with repeated blocks compressed; targeted winload checkpoints are enough for the comparison above. Earlier verbose runs were restarted to reduce diagnostic overhead; final evidence comes from the completed targeted run.

## Reproduction

From the project root using the configured Python runtime:

    python work/test_arm_mmu.py
    python work/test_mmu_reservation.py
    python work/test_mmu_cache_capability.py
    python work/probe_efi_entry.py --phone-derived-map --console-input --donor-storage --host-rng --emulated-nvram --donor-disk --firmware-mmu --ram-uncached --trace-winload --instruction-budget 800000000
    python work/verify_mmu_progress.py

To reproduce the write-back-only control, omit --ram-uncached; its output is efi-mmu-probe.json. Preserve the same work/emulated-nvram.json state for comparisons. The targeted winload checkpoints currently assume this donor image loads at 0x00681000; they are diagnostic hooks, not a general relocation-aware tracer.

## Next boundary

Trace the first STATUS_NO_SUCH_DEVICE return after successful memory initialization, including the BCD-selected device and platform-description tables. This status alone does not prove which device or service is missing.

The final cleanup also attempts FreePages(0x00281000, 2), rejected by the probe's exact-allocation ownership check. Range/partial-free semantics remain a firmware-model limitation to investigate; this rejection is not established as the cause of the earlier device error. Physical hardware ownership, cache behavior, drivers, kernel handoff and NSS Pro packaging remain unverified.

## Primary references

- [UEFI ARM entry environment](https://uefi.org/specs/UEFI/2.9_A/02_Overview.html).
- [UEFI memory-descriptor attribute semantics](https://uefi.org/specs/UEFI/2.10_A/07_Services_Boot_Services.html).
- [Unicorn MMU and physical-address APIs](https://github.com/unicorn-engine/unicorn/blob/master/docs/FAQ.md).
''')
p=root/'outputs/bootloader/analysis/MOBILE-RESET-FIX.md';s=p.read_text();s=s.replace('# Mobile startup reset investigation — 2026-11-13','# Mobile startup reset investigation — 2026-11-13\n\nHistorical milestone. See MMU-TRANSLATION-PROGRESS.md for the implemented emulator MMU and later winload boundary.');p.write_text(s)
print('Saved MMU source snapshot and progress report. Source SHA256:',hashlib.sha256(source.read_bytes()).hexdigest())
