import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from armv7_mmu import build_identity,install_cpu
from unicorn import *
from unicorn.arm_const import *
rows=[]
for kind in ['none','native','cpr','adapter']:
 for op in ([0] if kind=='none' else [0,1,2,3]):
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x100000,0x3000);u.mem_map(0x4000000,0x10000)
  tables,_=build_identity([(0x100000,0x3000),(0x200000,4096),(0x4000000,0x10000)],0x4000000);t=bytearray(tables);coarse=struct.unpack_from('<I',t,8)[0]&~0x3ff;pte=coarse;struct.pack_into('<I',t,pte-0x4000000,0x101000|0x47e);u.mem_write(0x4000000,bytes(t))
  mcr=bytes([0x08,0xee,(0x17 if kind=='native' else 0x13)+0x20*op,0x3f]) if kind in ['native','adapter'] else bytes.fromhex('00bf00bf')
  u.mem_write(0x100000,bytes.fromhex('0868')+mcr+bytes.fromhex('0a687047'));u.mem_write(0x101000,struct.pack('<I',0x11111111));u.mem_write(0x102000,struct.pack('<I',0x22222222));install_cpu(u,0x4000000);u.reg_write(UC_ARM_REG_R1,0x200000);operand=0x200000 if op in [1,3] else 0;u.reg_write(UC_ARM_REG_R3,operand);u.reg_write(UC_ARM_REG_LR,0x100801)
  def remap(uc,address,size,user):
   uc.mem_write(pte,struct.pack('<I',0x102000|0x47e))
   if kind=='cpr':uc.cpr_write(15,0,8,7,op,0,False,operand)
  u.hook_add(UC_HOOK_CODE,remap,begin=0x100002,end=0x100002)
  if kind=='adapter':
   from local_tlbi_adapter import install_sites
   records=[];install_sites(u,0x100000,[dict(rva=2,original=mcr.hex(),opcode2=op,rt=3)],lambda uc,a,n:bytes(uc.mem_read(a,n)),records)
  u.emu_start(0x100001,0x100800,count=20)
  first=u.reg_read(UC_ARM_REG_R0);second=u.reg_read(UC_ARM_REG_R2);assert first==0x11111111
  rows.append(dict(control=kind,opcode2=op,first=hex(first),second=hex(second)))
print(json.dumps(rows,indent=2))
assert all(r['second']=='0x22222222' for r in rows if r['control']!='none')
Path('outputs/driver-port/cpu-experiments/local-tlbi-translation-tests.json').write_text(json.dumps(dict(passed=True,scope='Actual guest MMU translation before/after PTE remap; native instruction and CP15 API controls, no phone/SMP coherence validation',cases=rows),indent=2))
