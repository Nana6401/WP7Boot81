from pathlib import Path
import json,hashlib,sys,shutil
sys.path.insert(0,'work/analysis-deps');import pefile
folder=Path('outputs/driver-port/cpu-experiments');source=Path('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');sha=hashlib.sha256(source.read_bytes()).hexdigest();assert sha=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
p=json.loads(Path('outputs/bootloader/analysis/efi-debug-disabled-experiment.json').read_text());old=json.loads(Path('outputs/bootloader/analysis/efi-local-tlbi-experiment.json').read_text());plan=json.loads((folder/'debug-disabled-plan.json').read_text());pe=pefile.PE(str(source))
assert old['kernel_debug_events'][-1]['registers']['r0']=='0x5d' and old['kernel_debug_events'][-1]['registers']['r1']=='0x7'
assert p['kernel_reached'] and p['firmware_exited'] and p['kernel_instruction_budget']==400000
assert p['stop_reason']=='Bounded kernel instruction probe completed' and not p['faults'] and not p['kernel_debug_events']
assert len(p['debug_disabled_experiment'])==2
for site in p['debug_disabled_experiment']:
 assert site['replacement']==plan['replacement'] and site['original']==pe.get_data(int(site['rva'],16),20).hex()
hits=p['debug_disabled_experiment'][0]['executions'];assert len(hits)==1 and int(hits[0]['per_cpu_base'],16)&4095==0
assert json.loads((folder/'debug-disabled-tests.json').read_text())['passed'] and json.loads((folder/'zero-debug-register-programming-test.json').read_text())['passed']
report=dict(passed=True,scope='Bounded offline initialization fallback only; hardware debug disabled, no complete boot or phone validation',previous_bugcheck_reason='5D/7',current_stop=p['stop_reason'],kernel_instruction_budget=400000,per_cpu_fallback_execution=hits[0],no_bugchecks_or_emulator_faults=True,donor_kernel_sha256=sha,full_report='outputs/bootloader/analysis/efi-debug-disabled-experiment.json')
(folder/'debug-initialization-verification.json').write_text(json.dumps(report,indent=2))
shutil.copy2('work/probe_efi_entry.py','outputs/bootloader/emulator/probe_efi_entry.py')
shutil.copytree('outputs/bootloader/analysis/kernel-driver-entry-evidence','outputs/bootloader/analysis/debug-disabled-entry-evidence',dirs_exist_ok=True)
pdoc=folder/'DEBUG-INITIALIZATION.md';s=pdoc.read_text().replace('The full donor-chain result is recorded separately after completion.','The full donor-chain run executed the fallback on per-CPU page 80e48000 and completed its 400,000-instruction kernel budget with no bugcheck or emulator fault. This is a bounded milestone, not a complete boot. See debug-initialization-verification.json and efi-debug-disabled-experiment.json.');pdoc.write_text(s)
print(json.dumps(report,indent=2))
