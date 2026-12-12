import sys,importlib,tempfile,json,copy
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from gicv2_model import GicV2
import qcom_rpm_model as rpm
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('016000bf'))
m=rpm.RpmModel(GicV2(1));m.profile['supported_selectors'].remove(3)
bound=m.ipc_write;original_function=bound.__func__
u.mmio_map(rpm.IPC_BASE,4096,m.ipc_read,None,bound,None)
for offset,value in [(0x400,3),(0x648,4),(0x40c,1),(0x42c,8)]:m.write(u,offset,4,value,None)
u.reg_write(UC_ARM_REG_R0,rpm.IPC_BASE+8);u.reg_write(UC_ARM_REG_R1,4)
state=copy.deepcopy((m.ctrl,m.request,m.ack,m.backend.votes,m.initialized,m.gic.pending))
registers=[u.reg_read(r) for r in (UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_CPSR)]
memory=bytes(u.mem_read(0x10000,4096))
rpm=importlib.reload(rpm)
g=dict(rpm_model=m,kernel_instruction_estimate=1234,kernel_debug_events=[],out=dict(stop_reason='Kernel probe: Unsupported RPM resource selector 3'))
with tempfile.TemporaryDirectory() as directory:
 p=Path(directory)/'live-rpm-control-upgrade.json';p.write_text(json.dumps(dict(expected_estimate=1234)))
 rpm.apply_upgrade(g,p)
 assert not p.exists() and p.with_name('live-rpm-control-upgrade.applied.json').exists()
 assert state==(m.ctrl,m.request,m.ack,m.backend.votes,m.initialized,m.gic.pending)
 assert registers==[u.reg_read(r) for r in (UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_CPSR)]
 assert memory==bytes(u.mem_read(0x10000,4096))
 assert original_function is m.ipc_write.__func__
 u.emu_start(0x10001,0x10002,count=1)
 assert m.backend.votes['1']['rpm_control']==4 and m.ctrl[15]==1 and m.gic.levels[51]
 assert len(m.record['transactions'])==1 and m.record['transactions'][0]['backend']=='virtual_resource_votes'
 # Repair exactly the first implementation's already-consumed legacy fields.
 m.write(u,0x43c,4,0,None);m.write(u,0x45c,4,0,None)
 m.ctrl[3]=1;m.ctrl[11]=8;m.profile.pop('consumes_request',None)
 ack=list(m.ack);votes=copy.deepcopy(m.backend.votes);transactions=copy.deepcopy(m.record['transactions']);irq=copy.deepcopy((m.gic.pending,m.gic.active,m.gic.levels))
 p=Path(directory)/'consume.json';p.write_text(json.dumps(dict(expected_estimate=1234)))
 rpm.apply_consumption_upgrade(g,p)
 assert m.ctrl[3:15]==[0]*12 and ack==m.ack and votes==m.backend.votes and transactions==m.record['transactions']
 assert irq==(m.gic.pending,m.gic.active,m.gic.levels)
print('Retained bound MMIO callback, staged request, CPU, RAM and GIC state preserved; native retry commits one control request')
