"""Read-only observation of an interrupted NEON load's native completion."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3,UC_ARM_REG_R1

def observe_vector_load(u,event,read):
 pc=int(event['fault_pc'],16);access=event['access'];status=dict(retried=False,completed=False)
 event['vector_load_observation']=status;handle=[]
 registers=[UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3]
 before=[u.reg_read(registers[index]) for index in access['vector_registers']]
 def observe(uc,address,size,data):
  if address==pc:status['retried']=True;return
  if not status['retried'] or address!=pc+4:return
  expected=read(uc,int(access['address'],16),access['size'])
  values=[uc.reg_read(registers[index]) for index in access['vector_registers']]
  if 'vector_lane' in access:
   shift=access['vector_lane']*8;mask=255<<shift
   actual=bytes((value>>shift)&255 for value in values)
   status['untouched_lane_bits_preserved']=all((a&~mask)==(b&~mask) for a,b in zip(values,before))
  else:actual=b''.join(value.to_bytes(8,'little') for value in values)
  status.update(completed=True,register_bytes=actual.hex(),memory_bytes=expected.hex(),registers_match_memory=actual==expected,base_after=hex(uc.reg_read(UC_ARM_REG_R1)))
  status['writeback_matches']=status['base_after']==access['expected_base_after']
  uc.hook_del(handle[0])
  if not status['registers_match_memory'] or not status['writeback_matches'] or not status.get('untouched_lane_bits_preserved',True):raise RuntimeError('Native NEON load/register or writeback mismatch after exception')
 handle.append(u.hook_add(UC_HOOK_CODE,observe,begin=pc,end=pc+4))
 # The faulting block can already be JIT-compiled without code callbacks.
 # Recompile only this unchanged code span so the read-only observer runs.
 u.ctl_remove_cache(pc,pc+7)
