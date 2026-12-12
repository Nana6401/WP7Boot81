"""Finalize this cold recovery milestone without executing guest code."""
import json,hashlib,shutil
from pathlib import Path
from process_health import process_alive
root=Path(__file__).resolve().parents[1]
guard=json.loads((root/'outputs/verification/current-storage-guard.json').read_text());control=Path(guard['live_control_directory']);status=json.loads((control/'status.json').read_text())
assert status['state']=='idle' and process_alive(guard['child_pid']) is True
snapshot=root/'outputs/bootloader/analysis'/status['last_report'];p=json.loads(snapshot.read_text())
assert p['kernel_instruction_estimate']==status['estimated_kernel_instructions']==388019462
assert p['stop_reason']=='Bounded kernel instruction probe completed' and not p['faults'] and not p['kernel_debug_events']
base=int(p['kernel_entry']['image_base'],16)
events=[e for e in p['debug_notification_delivery']['events'] if e.get('kind')=='architectural_undefined_entry']
assert len(events)==1 and int(events[0]['fault_pc'],16)==base+0x4cd304 and events[0]['instruction']=='f9de'
review=p['cold_profile_review'];assert review['checkpoint']==132001760 and not review['allocation_overlap']
proof=dict(scope='Fresh-CPU synthetic-platform recovery validation; not a phone boot or physical port',new_worker_pid=guard['child_pid'],cpu_retained_at_check=True,worker_state=status['state'],estimated_instructions=p['kernel_instruction_estimate'],historical_lost_cpu_instructions=1420088242,old_cpu_not_restored=True,pc=p['pc'],snapshot=str(snapshot),snapshot_sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest(),kernel_base=hex(base),native_undefined_event=events[0],native_fault_events=len(p['translation_abort_delivery']['events']),host_memory_fault_records=len(p['faults']),guest_debug_events=p['kernel_debug_events'],irq_entries=len(p['timer_irq_delivery']['events']),gcc_allocation_audit_checkpoint=review['checkpoint'],gcc_allocation_overlap=review['allocation_overlap'],target=p['instruction_target'],free_bytes=shutil.disk_usage(root).free,clock_ns=p['instruction_clock']['nanoseconds'])
assert proof['free_bytes']>=8*1024**3
target=root/'outputs/verification/cold-recovery-388019462-proof-20261120.json';assert not target.exists();target.write_text(json.dumps(proof,indent=2),encoding='utf-8')
text='''

## Final recovery checkpoint

The new CPU completed **388,019,462 estimated kernel instructions**, PC **0x8109f884**, with **zero host memory-fault records** and **no guest debug stops**. Worker PID **13916** remains alive and idle with its CPU/RAM retained at a normal bounded-batch boundary; no pause.request was added and the worker was not closed.

The original UDF instruction at relocated VA **0x810d5304** entered the native guest UND vector **0x80c28fc4**. Guest execution continued to the checkpoint. This validates the existing architectural exception adapter with the cold run's relocated kernel; no divide result or return address was fabricated.

Final snapshot: outputs/bootloader/analysis/efi-cold-recovery-final-20261120.json. Proof: outputs/verification/cold-recovery-388019462-proof-20261120.json. The actual EFI allocation audit remains explicitly tied to its earlier 132,001,760 checkpoint.

The 1.75 billion target has not been reached. This recovery count starts from zero and must not be added to the old lost CPU's 1.420 billion count. Further work must continue this live CPU or perform another clearly labeled fresh boot; source reports are not restorable RAM checkpoints. The remaining driver/clock/backend work is unfinished, and no full OS boot or flashable image is claimed.
'''
report=root/'outputs/verification/COLD-PLATFORM-RECOVERY-20261120.md'
with report.open('a',encoding='utf-8') as stream:stream.write(text)
handoff=root/'outputs/verification/CURRENT-HANDOFF-20261119.md'
with handoff.open('a',encoding='utf-8') as stream:stream.write(text)
print(json.dumps({k:proof[k] for k in ['estimated_instructions','native_fault_events','irq_entries','free_bytes','worker_state']}))
