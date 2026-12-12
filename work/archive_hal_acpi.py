from pathlib import Path
import json,hashlib,shutil
folder=Path('outputs/driver-port/cpu-experiments')
for name in ['donor_acpi.py','test_donor_acpi.py','test_acpi_memory.py','test_kernel_chunks.py','kernel_chunk_control.s','test_yield_hint_emulation.py','read_hal_symbols.py','extract_donor_plat.py']:
 shutil.copy2(Path('work')/name,folder/name)
shutil.copy2('work/donor_acpi.py','outputs/bootloader/emulator/donor_acpi.py')
shutil.copy2('work/probe_efi_entry.py','outputs/bootloader/emulator/probe_efi_entry.py')
r=json.loads(Path('outputs/bootloader/analysis/efi-kernel-acpi-corrected-experiment.json').read_text());assert r['hal_acpi_state']['globals']['HalpNumaInitializationComplete']=='01000000';assert r['hal_acpi_state']['globals']['HalpInterruptMaxProcessors']=='02000000';assert not r['kernel_debug_events'];assert r['stop_reason']=='Kernel probe: Invalid instruction (UC_ERR_INSN_INVALID)'
source=Path('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');assert hashlib.sha256(source.read_bytes()).hexdigest()=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
report=dict(passed=True,scope='Donor ACPI handoff resolves earlier HAL processor-enumeration stop in offline control; not Lumia 800 hardware compatibility',hal_acpi_state=r['hal_acpi_state'],next_stop='Unicorn YIELD rejection at HAL KeStallExecutionProcessor, isolated reproduction confirms hint failure',completed_full_kernel_chunks=len(r['kernel_chunk_progress'])-1,donor_kernel_unchanged=True)
(folder/'hal-acpi-handoff-verification.json').write_text(json.dumps(report,indent=2))
p=folder/'HAL-PROCESSOR-ENUMERATION.md';s=p.read_text().replace('The corrected full-chain result is recorded separately after completion.','The corrected full-chain run passed the earlier 5C/8000/B stop. Captured HAL globals show HalpNumaInitializationComplete=1 and HalpInterruptMaxProcessors=2. Execution then reached a separate Unicorn YIELD rejection in KeStallExecutionProcessor. An isolated control reproduces that rejection and verifies the opt-in single-vCPU hint handler against a NOP control. See hal-acpi-handoff-verification.json.');p.write_text(s)
