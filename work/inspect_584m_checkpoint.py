"""Read-only frame-chain evidence from the retained, stopped checkpoint."""
import json,struct,subprocess,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
state=json.loads((root/'outputs/verification/current-storage-guard.json').read_text())
control=Path(state['live_control_directory']);status=json.loads((control/'status.json').read_text())
assert status['state']=='idle' and status['estimated_kernel_instructions']==584395136
report=root/'outputs/bootloader/analysis'/status['last_report'];d=json.loads(report.read_text())
symbols=json.loads((root/'outputs/driver-port/cpu-experiments/ntos-public-symbols.json').read_text())
base=int(d['kernel_entry']['image_base'],16)
def preview(address,size=8):
 raw=subprocess.run([sys.executable,str(root/'work/live_probe_command.py'),'inspect','--address',hex(address),'--size',str(size),'--wait','5'],cwd=root,capture_output=True,text=True,check=True)
 result=json.loads(raw.stdout);assert result['ok'] and result['result'].get('preview_bytes')==size
 return result['result']
def nearest(address):
 hits=[s for s in symbols if s['rva']<=(address&~1)-base]
 if not hits:return None
 s=max(hits,key=lambda s:s['rva'])
 return dict(name=s['name'],offset=hex((address&~1)-base-s['rva']),scope='Nearest public symbol; not a substitute for unwind/function-boundary validation')
fp=int(d['kernel_stop_state']['registers']['r11'],16);initial=fp;frames=[]
for _ in range(16):
 if fp&3 or not initial<=fp<initial+0x4000:break
 mapping=preview(fp);next_fp,ret=struct.unpack('<II',bytes.fromhex(mapping['preview_hex']))
 frames.append(dict(frame_pointer=hex(fp),next_frame=hex(next_fp),return_address=hex(ret),nearest_public=nearest(ret),mapping=mapping))
 if next_fp<=fp:break
 fp=next_fp
assert json.loads((control/'status.json').read_text())==status
events=d['translation_abort_delivery']['events']
kernel=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'
digest=hashlib.sha256(kernel.read_bytes()).hexdigest()
assert digest=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
proof=dict(instructions=d['kernel_instruction_estimate'],stop_reason=d['stop_reason'],pc=d['kernel_stop_state']['registers']['pc'],lr=d['kernel_stop_state']['registers']['lr'],lr_nearest_public=nearest(int(d['kernel_stop_state']['registers']['lr'],16)),frames=frames,initialization_phase_preview=preview(base+0x1df20c,4),tick_count_preview=preview(base+0x234d00),native_fault_events=len(events),retired_retry_observers=sum(bool(e.get('native_retry',{}).get('observer_retired')) for e in events),guest_debug_events=d['kernel_debug_events'],host_memory_faults=d['faults'],source_kernel_sha256=digest,report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),scope='Read-only ARM frame-chain evidence, not a full unwind or full boot claim')
target=root/'outputs/verification/584m-checkpoint-20261119.json';target.write_text(json.dumps(proof,indent=2))
print(json.dumps({k:v for k,v in proof.items() if k not in ['frames','initialization_phase_preview','tick_count_preview']},indent=2))
for f in frames:print(f['frame_pointer'],f['return_address'],f['nearest_public'])
