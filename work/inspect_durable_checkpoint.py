"""Read-only module/stack audit in a separately restored offline CPU; no emulation."""
import sys,json,struct,bisect,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
from checkpoint_codec import load_checkpoint,sha_file,architectural_state
from armv7_mmu import debug_read
from control_files import atomic_json,read_json

def main():
 p=argparse.ArgumentParser();p.add_argument('--checkpoint');a=p.parse_args()
 path=Path(a.checkpoint or read_json(ROOT/'outputs/checkpoints/latest.json')['path']);g=load_checkpoint(path);u=g['u'];before=architectural_state(u)
 base=int(g['kernel_entry']['image_base'],16);size=g['kernel_entry']['image_size'];symbols=read_json(ROOT/'outputs/driver-port/cpu-experiments/ntos-public-symbols.json');byname={s['name']:s['rva'] for s in symbols};ordered=sorted(symbols,key=lambda s:s['rva']);rvas=[s['rva'] for s in ordered];modules=[];errors=[];budget=[0]
 def read(address,length):
  budget[0]+=length
  if budget[0]>1024*1024 or not 0<length<=4096 or not 0<=address<address+length<=1<<32:raise ValueError('Read-only audit budget/address exceeded')
  return debug_read(u,address,length)
 def word(address):return struct.unpack('<I',read(address,4))[0]
 try:
  head=base+byname['PsLoadedModuleList'];current=word(head);seen=set()
  while current!=head:
   if current in seen or current&3 or len(seen)>=256:raise ValueError('Invalid loaded-module list')
   seen.add(current);image,entry,length=struct.unpack('<III',read(current+0x18,12));n,maximum,buffer=struct.unpack('<HHI',read(current+0x2c,8))
   if n>maximum or n>256 or n&1 or not 0<length<0x10000000:raise ValueError('Invalid loaded module')
   modules.append(dict(name=read(buffer,n).decode('utf-16-le') if n else '',base=image,size=length,entry=entry));current=word(current)
 except Exception as error:errors.append('Module walk: '+str(error))
 def label(ip):
  address=ip&~1
  result=None
  for module in modules:
   if module['base']<=address<module['base']+module['size']:result=dict(module=module['name'],rva=hex(address-module['base']));break
  if base<=address<base+size:
   result=result or dict(module='ntoskrnl.exe',rva=hex(address-base));index=bisect.bisect_right(rvas,address-base)-1
   if index>=0:result.update(nearest_public=ordered[index]['name'],offset=hex(address-base-rvas[index]),scope='Nearest public symbol; bounded frame chain, not metadata unwind')
  return result
 frames=[];regs=before['registers'];fp=regs['R11'];seen=set()
 for _ in range(32):
  if fp in seen or fp&3 or fp<regs['SP'] or fp-regs['SP']>0x20000:break
  seen.add(fp)
  try:next_fp,ret=struct.unpack('<II',read(fp,8))
  except Exception as error:errors.append('Frame walk: '+str(error));break
  frames.append(dict(fp=hex(fp),return_address=hex(ret),label=label(ret)))
  if next_fp<=fp:break
  fp=next_fp
 events=g.get('translation_abort_events',[])
 cross=[e for e in events if e.get('cross_page_store')]
 result=dict(checkpoint=str(path),checkpoint_sha256=sha_file(path),instructions=g['kernel_instruction_estimate'],stop_reason=g['out']['stop_reason'],registers=regs,pc_label=label(regs['PC']),lr_label=label(regs['LR']),frames=frames,modules=modules,errors=errors,host_memory_faults=len(g.get('faults',[])),guest_debug_events=g.get('kernel_debug_events',[]),translation_abort_count=len(events),completed_native_retries=sum(bool(e.get('native_retry',{}).get('completed')) for e in events),cross_page_store_events=cross,ordinary_ram_control=g['out'].get('cross_page_store_control'),scope='Read-only restored checkpoint audit; loaded images and frames do not prove successful initialization or full boot')
 assert architectural_state(u)==before
 output=ROOT/'outputs/verification'/('durable-stage-'+str(result['instructions'])+'.json');atomic_json(output,result)
 print(json.dumps(dict(output=str(output),instructions=result['instructions'],pc=result['pc_label'],frames=result['frames'],module_count=len(modules),translation_aborts=len(events),cross_page_stores=len(cross),errors=errors),indent=2))
if __name__=='__main__':main()
