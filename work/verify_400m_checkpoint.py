"""Summarize immutable checkpoint evidence; never infer full boot from counts."""
import json,hashlib,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1]
report=root/'outputs/bootloader/analysis/efi-400m-target-20261119.json'
d=json.loads(report.read_text())
assert d['kernel_instruction_estimate']>=400_000_000
assert d['stop_reason']=='Bounded kernel instruction probe completed'
assert not d['kernel_debug_events'] and not d['faults']
events=[e for e in d['debug_notification_delivery']['events'] if e.get('kind')=='architectural_undefined_entry']
assert events and events[0]['fault_pc']=='0x81122304' and events[0]['undefined_lr']=='0x81122306'
kernel=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'
digest=hashlib.sha256(kernel.read_bytes()).hexdigest()
assert digest=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
archive=root/'outputs/bootloader/emulator/undefined-entry-20261119';archive.mkdir(parents=True,exist_ok=True)
hashes={}
for name in ['arm_undefined_entry.py','debug_notifications.py','test_arm_undefined_entry.py','test_debug_notifications.py','verify_400m_checkpoint.py']:
 source=root/'work'/name;shutil.copy2(source,archive/name);hashes[name]=hashlib.sha256(source.read_bytes()).hexdigest()
proof=dict(target_reached=True,estimated_kernel_instructions=d['kernel_instruction_estimate'],stop_reason=d['stop_reason'],pc=d['kernel_stop_state']['registers']['pc'],native_fault_events=len(d['translation_abort_delivery']['events']),undefined_entries=events,kernel_sha256=digest,guest_debug_events=d['kernel_debug_events'],host_memory_faults=d['faults'],source_sha256=hashes,report=str(report),report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),scope='Offline bounded emulator checkpoint only; not full boot or physical port')
target=root/'outputs/verification/400m-checkpoint-20261119.json';target.write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
