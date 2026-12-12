"""Read a stopped live CPU's saved ARM frame chain without changing the guest."""
import json,struct,subprocess,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
state=json.loads((root/'outputs/verification/current-storage-guard.json').read_text())
control=Path(state['live_control_directory']);status=json.loads((control/'status.json').read_text())
if status['state']!='idle':raise SystemExit('Checkpoint inspection requires a stopped idle worker')
report=root/'outputs/bootloader/analysis'/status['last_report'];d=json.loads(report.read_text())
if d['kernel_instruction_estimate']!=status['estimated_kernel_instructions']:raise SystemExit('Report does not match held CPU')
target=root/'outputs/verification'/f"live-stage-{status['estimated_kernel_instructions']}.json"
if target.exists():raise SystemExit('Refusing to overwrite stage evidence: '+str(target))
symbols=json.loads((root/'outputs/driver-port/cpu-experiments/ntos-public-symbols.json').read_text())
base=int(d['kernel_entry']['image_base'],16)
def preview(address,size=8):
 raw=subprocess.run([sys.executable,str(root/'work/live_probe_command.py'),'inspect','--address',hex(address),'--size',str(size),'--wait','5'],cwd=root,capture_output=True,text=True,check=True)
 result=json.loads(raw.stdout)
 if not result.get('ok'):raise RuntimeError(result)
 return result['result']
def nearest(address):
 if not base<=(address&~1)<base+d['kernel_entry']['image_size']:return None
 hits=[s for s in symbols if s['rva']<=(address&~1)-base]
 if not hits:return None
 s=max(hits,key=lambda s:s['rva'])
 return dict(name=s['name'],offset=hex((address&~1)-base-s['rva']),scope='Nearest public symbol, not a full metadata unwind')
fp=int(d['kernel_stop_state']['registers']['r11'],16);initial=fp;frames=[]
for _ in range(16):
 if fp&3 or not initial<=fp<initial+0x4000:break
 mapping=preview(fp)
 if mapping.get('preview_bytes')!=8:break
 next_fp,ret=struct.unpack('<II',bytes.fromhex(mapping['preview_hex']))
 frames.append(dict(frame_pointer=hex(fp),next_frame=hex(next_fp),return_address=hex(ret),nearest_public=nearest(ret),mapping=mapping))
 if next_fp<=fp:break
 fp=next_fp
events=d['translation_abort_delivery']['events']
proof=dict(instructions=d['kernel_instruction_estimate'],stop_reason=d['stop_reason'],registers=d['kernel_stop_state']['registers'],pc_nearest=nearest(int(d['kernel_stop_state']['registers']['pc'],16)),lr_nearest=nearest(int(d['kernel_stop_state']['registers']['lr'],16)),frames=frames,initialization_phase_preview=preview(base+0x1df20c,4),tick_count_preview=preview(base+0x234d00),native_fault_events=len(events),retired_retry_observers=sum(bool(e.get('native_retry',{}).get('observer_retired')) for e in events),guest_debug_events=d['kernel_debug_events'],host_memory_faults=d['faults'],source_report=str(report),report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),scope='Read-only frame-chain evidence; no full boot or driver success inferred')
if json.loads((control/'status.json').read_text())!=status:raise RuntimeError('CPU status changed during inspection')
target.write_text(json.dumps(proof,indent=2));print('Saved',target)
print('Instructions',proof['instructions'],'stop',proof['stop_reason'],'PC',proof['pc_nearest'],'LR',proof['lr_nearest'])
for f in frames:print(f['frame_pointer'],f['return_address'],f['nearest_public'])
