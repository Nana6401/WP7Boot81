from pathlib import Path
import json,hashlib,shutil
folder=Path('outputs/driver-port/cpu-experiments')
for name in ['emulated_cycle_counter.py','test_emulated_cycle_counter.py','test_hal_counter_integration.py','test_yield_hint_emulation.py','generalize_hal_yield_hints.py']:
 shutil.copy2(Path('work')/name,folder/name)
for name in ['donor_acpi.py','emulated_cycle_counter.py','probe_efi_entry.py']:shutil.copy2(Path('work')/name,Path('outputs/bootloader/emulator')/name)
p=folder/'KERNEL-CONTINUATION.md';s=p.read_text().replace('A targeted opt-in single-vCPU hint handler matches a NOP control','An opt-in single-vCPU hint handler matches a NOP control').replace('at two verified read/write sites.','at two verified read/write sites. The counter-enabled run progressed past the first stall and exposed another HAL YIELD site, so the hint model now covers aligned donor HAL YIELD encodings only when actually executed as 2-byte Thumb instructions.');p.write_text(s)
