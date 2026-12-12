import sys,tempfile,json,copy,struct
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from qcom_rpm_model import RpmModel
from gicv2_model import GicV2
from diagnostic_rpm_kick import apply_plan
import pefile
def fixture():
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 for a,n in [(0x85c67000,4096),(0x85d07000,8192),(0x826b1000,4096),(0x82613000,4096)]:u.mem_map(a,n)
 def word(a,v):u.mem_write(a,struct.pack('<I',v))
 word(0x85d07138,0x826b1f54);word(0x85d0713c,0x826b1f54);word(0x826b1f54+0x14,3);word(0x826b1f54+0x18,4)
 word(0x826b1f54+0xc,0x826134c8);word(0x826b1f54+0x20,0x85d08720);word(0x85d08720,0x14)
 u.mem_write(0x826134c8,b'\x01');word(0x826b18f0+0x14,0x826134c8);word(0x85d08108,1)
 u.mem_write(0x85c67b84,bytes.fromhex('d1f80c345bbb'))
 irq=GicV2(1);irq.access(irq.DIST+0xc0c,4,True,2<<6);irq.acknowledgements=[51]*1124;irq.eois=[51]*1124
 m=RpmModel(irq);m.record['transactions'].append(dict(selectors=[3]));m.record['consumption_repair']=dict(reviewed=True);m.record['accesses'].append(dict(offset='0x40c',value=1))
 return dict(u=u,rpm_model=m,gic_model=irq,kernel_instruction_estimate=1234,kernel_debug_events=[],out=dict(stop_reason='Bounded kernel instruction probe completed')),word
for case in range(9):
 g,word=fixture();u=g['u'];m=g['rpm_model'];irq=g['gic_model'];p=dict(expected_estimate=1234)
 if case==1:p['expected_estimate']=0
 if case==2:g['kernel_debug_events']=[dict(stop=True)]
 if case==3:word(0x826b1f58,1)
 if case==4:word(0x85d08720,5)
 if case==5:word(0x826134cc,1)
 if case==6:g['out']['diagnostic_rpm_kick']=dict(previous=True)
 if case==7:irq.access(irq.DIST+0xc0c,4,True,0)
 if case==8:m.ctrl[15]=1
 memory=[bytes(u.mem_read(a,b-a+1)) for a,b,_ in u.mem_regions()];regs=[u.reg_read(r) for r in (UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_R0,UC_ARM_REG_SP)]
 state=copy.deepcopy(m.record);ack=list(irq.acknowledgements);eoi=list(irq.eois)
 with tempfile.TemporaryDirectory() as directory:
  path=Path(directory)/'request.json';path.write_text(json.dumps(p))
  try:apply_plan(g,path);assert case==0
  except ValueError:assert case!=0
 assert memory==[bytes(u.mem_read(a,b-a+1)) for a,b,_ in u.mem_regions()] and regs==[u.reg_read(r) for r in (UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_R0,UC_ARM_REG_SP)]
 assert state==m.record and ack==irq.acknowledgements and eoi==irq.eois
 assert bool(irq.pending[1]&(1<<19))==(case==0) and not irq.levels.get(51,False)
donor=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
for state in (0,1):
 for mask in (0,8):
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,0x20000);u.mem_write(0x10000,donor.get_data(0x2e458,0x3c))
  u.mem_write(0x16010,struct.pack('<II',0x18000,0));u.mem_write(0x18000,struct.pack('<II',0,state));u.mem_write(0x18014,struct.pack('<I',3));u.mem_write(0x20010,struct.pack('<III',mask,0,0))
  u.reg_write(UC_ARM_REG_R0,0x16000);u.reg_write(UC_ARM_REG_SP,0x20000);u.emu_start(0x10001,0x1003c,count=100)
  actual=int.from_bytes(u.mem_read(0x18004,4),'little');assert actual==(2 if state==1 and mask==8 else state)
print('One empty diagnostic edge only; CPU/RAM/private event/transport unchanged; eight rejection controls and four original donor ACK-filter cases passed')
