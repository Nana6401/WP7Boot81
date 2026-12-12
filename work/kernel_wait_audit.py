"""Bounded read-only process/thread/wait audit using the exact donor PDB fields."""
import json,struct,hashlib
from pathlib import Path
from armv7_mmu import debug_read
PLAN=Path(__file__).resolve().parent/'live-kernel-wait-audit.json'
def apply_plan(g):
 if not PLAN.exists():return
 plan=json.loads(PLAN.read_text())
 if g['kernel_instruction_estimate']!=plan['expected_estimate']:raise ValueError('Wait audit checkpoint mismatch')
 root=Path(__file__).resolve().parents[1];types_path=root/'outputs/verification/kernel-thread-types-20261119.json';metadata=json.loads(types_path.read_text());types=metadata['types']
 if metadata['source_pdb_sha256']!='f539f683b0028f2404258216799da6c57e03814b197e2529a568470bdfe973cf':raise ValueError('Unverified kernel type source')
 offsets={n:{f['name']:f['offset'] for f in t['fields']} for n,t in types.items()}
 u=g['u'];base=int(g['kernel_entry']['image_base'],16);symbols=json.loads((root/'outputs/driver-port/cpu-experiments/ntos-public-symbols.json').read_text());by_name={s['name']:s['rva'] for s in symbols};budget=[0]
 def read(a,n):
  if not 0<a<1<<32 or not 0<n<=4096 or a+n>1<<32:raise ValueError('Invalid audit read')
  budget[0]+=n
  if budget[0]>1024*1024:raise ValueError('Wait audit read budget exceeded')
  return debug_read(u,a,n)
 def word(a):return int.from_bytes(read(a,4),'little')
 def links(head,limit):
  current,tail=struct.unpack('<II',read(head,8));previous=head;result=[]
  while current!=head:
   if len(result)>=limit or current&3 or current in result:raise ValueError('Invalid or over-limit kernel list')
   nxt,back=struct.unpack('<II',read(current,8))
   if back!=previous:raise ValueError('Kernel list backlink mismatch')
   result.append(current);previous=current;current=nxt
  if previous!=tail:raise ValueError('Kernel list tail mismatch')
  return result
 modules=[]
 for link in links(base+by_name['PsLoadedModuleList'],128):
  image,entry,size=struct.unpack('<III',read(link+0x18,12));length,maximum,buffer=struct.unpack('<HHI',read(link+0x2c,8))
  if length>maximum or length>256 or length&1 or not 0<size<0x10000000:raise ValueError('Invalid module record')
  modules.append(dict(name=read(buffer,length).decode('utf-16-le') if length else '',base=image,size=size))
 def label(ip):
  address=ip&~1
  for module in modules:
   if module['base']<=address<module['base']+module['size']:
    result=dict(module=module['name'],rva=hex(address-module['base']))
    if module['base']==base:
     matches=[s for s in symbols if s['rva']<=address-base]
     if matches:
      s=max(matches,key=lambda s:s['rva']);result.update(nearest_public=s['name'],offset=hex(address-base-s['rva']))
    return result
  return None
 # Exact kernel stores SP at KTHREAD.KernelStack and restores saved FP at SP+8.
 if read(base+0x1ef32,12)!=bytes.fromhex('c4f840d0d5f840d0ddf808b0'):raise ValueError('Kernel switch-frame signature changed')
 prcb=(u.cpr_read(15,0,13,0,4,0,False)&~4095)+offsets['_KPCR']['Prcb'];current_thread=word(prcb+offsets['_KPRCB']['CurrentThread'])
 processes=[];thread_total=0
 po=offsets['_EPROCESS'];eo=offsets['_ETHREAD'];ko=offsets['_KTHREAD'];wo=offsets['_KWAIT_BLOCK'];ho=offsets['_DISPATCHER_HEADER']
 for link in links(base+by_name['PsActiveProcessHead'],16):
  process=link-po['ActiveProcessLinks'];raw=read(process,types['_EPROCESS']['size']);pid=struct.unpack_from('<I',raw,po['UniqueProcessId'])[0];image=raw[po['ImageFileName']:po['ImageFileName']+15].split(b'\0')[0].decode(errors='replace');active=struct.unpack_from('<I',raw,po['ActiveThreads'])[0];threads=[]
  for entry in links(process+po['ThreadListHead'],128):
   thread_total+=1
   if thread_total>128:raise ValueError('Total thread audit bound reached')
   thread=entry-eo['ThreadListEntry'];data=read(thread,types['_ETHREAD']['size'])
   def tw(name):return struct.unpack_from('<I',data,ko[name])[0]
   state=data[ko['State']];reason=data[ko['WaitReason']];kernel_sp=tw('KernelStack');low=tw('StackLimit');high=tw('StackBase')
   item=dict(address=hex(thread),state=state,wait_reason=reason,wait_status=hex(tw('WaitStatus')),stack_limit=hex(low),stack_base=hex(high),saved_kernel_sp=hex(kernel_sp),current=thread==current_thread,start=label(struct.unpack_from('<I',data,eo['StartAddress'])[0]),frames=[])
   if thread!=current_thread and low<=kernel_sp+8<high-8:
    fp=kernel_sp+8
    try:
     for _ in range(24):
      if fp&3 or not low<=fp<high-8:break
      nxt,ret=struct.unpack('<II',read(fp,8));item['frames'].append(dict(frame=hex(fp),return_address=hex(ret),code=label(ret)))
      if nxt<=fp:break
      fp=nxt
    except Exception as e:item['stack_read_error']=str(e)
   if state==5:
    wait=tw('WaitBlockList');item['wait_block_list']=hex(wait)
    try:
     block=read(wait,types['_KWAIT_BLOCK']['size']);owner=struct.unpack_from('<I',block,wo['Thread'])[0]
     if owner!=thread:raise ValueError('Wait block owner mismatch')
     obj=struct.unpack_from('<I',block,wo['Object'])[0];header=read(obj,types['_DISPATCHER_HEADER']['size']);item['wait_object']=dict(address=hex(obj),type=header[0],signal_state=struct.unpack_from('<i',header,ho['SignalState'])[0],wait_type=block[wo['WaitType']],code=label(obj))
    except Exception as e:item['wait_object_error']=str(e)
   threads.append(item)
  if len(threads)!=active:raise ValueError('Process thread count mismatch')
  processes.append(dict(address=hex(process),pid=pid,image=image,active_threads=active,threads=threads))
 g['out']['kernel_wait_audit']=dict(checkpoint=g['kernel_instruction_estimate'],current_thread=hex(current_thread),processes=processes,module_count=len(modules),read_bytes=budget[0],types_sha256=hashlib.sha256(types_path.read_bytes()).hexdigest(),scope='Read-only exact-PDB fields and source-verified saved frame chains; nearest symbols are not full unwind metadata')
 PLAN.rename(PLAN.with_name('live-kernel-wait-audit.applied.json'))
