from pathlib import Path
import json,hashlib,shutil
root=Path.cwd();folder=root/'outputs/driver-port/cpu-experiments';r=json.loads((root/'outputs/bootloader/analysis/efi-after-clock-backed-ram.json').read_text());assert r['stop_reason']=='Kernel-stage wall-time safety limit reached' and not r['faults'] and not r['kernel_debug_events'];assert r['demand_ram_backing']['pages']>0;assert any(s['rva']=='0x5a87c' and s['executions']>0 for s in r['local_tlbi_experiment'])
kernel=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';assert hashlib.sha256(kernel.read_bytes()).hexdigest()=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
summary=dict(scope='Offline single-vCPU continuation; no full boot/phone compatibility claim',tlbi_failure_passed=True,declared_ram_data_fault_passed=True,last_stop=r['stop_reason'],last_kernel_function='KeZeroPages',native_faults=[],bugchecks=[],ram_backing=r['demand_ram_backing'],irq_entries=len(r['timer_irq_delivery']['events']),input_kernel_unchanged=True,full_report='outputs/bootloader/analysis/efi-after-clock-backed-ram.json')
(folder/'after-clock-continuation-verification.json').write_text(json.dumps(summary,indent=2))
for name in ['probe_efi_entry.py','local_tlbi_adapter.py','demand_ram.py']:shutil.copy2(root/'work'/name,root/'outputs/bootloader/emulator'/name)
for name in ['local_tlbi_adapter.py','demand_ram.py','test_local_tlbi_translation.py','test_demand_ram.py','test_kernel_budget_accounting.py','read_nt_symbols.py']:shutil.copy2(root/'work'/name,folder/name)
shutil.copy2(root/'work/rebuild_donor_disk.py',root/'outputs/verification/rebuild_donor_disk.py')
print('Saved final verification and rebuild recipe')
