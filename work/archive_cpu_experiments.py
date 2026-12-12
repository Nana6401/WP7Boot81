from pathlib import Path
import json,hashlib,shutil
root=Path('outputs/driver-port/cpu-experiments');root.mkdir(exist_ok=True)
files=['test_cpu_gate_experiment.py','test_local_tlbi_instructions.py','test_cp_access.py','test_legacy_clock_requests.py','test_legacy_clock_backends.py','recover_dal_uart_properties.py']
for name in files:shutil.copy2(Path('work')/name,root/name)
shutil.copy2('work/probe_efi_entry.py','outputs/bootloader/emulator/probe_efi_entry.py')
shutil.copy2('work/test_nt_uart_driver.py','outputs/driver-port/nt-uart/test_nt_uart_driver.py')
folder=Path('outputs/bootloader/analysis/kernel-driver-entry-evidence');shutil.copytree(folder,Path('outputs/bootloader/analysis/local-tlbi-entry-evidence'),dirs_exist_ok=True)
reports=[]
for name in ['efi-cpu-gate-experiment.json','efi-cpu-five-gate-experiment.json','efi-cpu-vfp-access-experiment.json','efi-local-tlbi-experiment.json']:
 p=Path('outputs/bootloader/analysis')/name;r=json.loads(p.read_text());event=r.get('kernel_debug_events',[])
 reports.append(dict(report=str(p),stop=r['stop_reason'],pc=r['pc'],kernel_base=r['kernel_entry']['image_base'],gate_bypasses=len(r['cpu_gate_experiment']['events']),bugcheck_registers=event[-1]['registers'] if event else None,local_tlbi=r.get('local_tlbi_experiment',[])))
source=Path('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');assert hashlib.sha256(source.read_bytes()).hexdigest()=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
manifest=dict(scope='Offline CPU experiments only. No disk kernel patch, firmware flash or hardware clock/pin configuration.',donor_kernel_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),reports=reports,source_snapshots={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob('*.py')},compiled_driver_checks=len(json.loads(Path('outputs/driver-port/nt-uart/compiled-driver-tests.json').read_text())['passed']))
(root/'results.json').write_text(json.dumps(manifest,indent=2));print('Saved experiment manifest; compiled driver checks:',manifest['compiled_driver_checks'])
p=Path('outputs/driver-port/nt-uart/README.md');s=p.read_text().replace('26 checks execute','39 checks execute');p.write_text(s)
