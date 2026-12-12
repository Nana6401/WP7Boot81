import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from qcom_sdcc_idle import SdccIdle,BASE
from gicv2_model import GicV2
t=[0];ic=GicV2(1);m=SdccIdle(lambda:t[0],ic)
ic.access(ic.DIST,4,True,1);ic.access(ic.CPU,4,True,1);ic.access(ic.DIST+0x110,4,True,1<<8);ic.access(ic.DIST+0x888,4,True,1)
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('01607047'));u.mmio_map(BASE,4096,m.read,None,m.write,None)
def wr(o,v):
 u.reg_write(UC_ARM_REG_R0,BASE+o);u.reg_write(UC_ARM_REG_R1,v);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=2)
wr(0,3);wr(4,0x9300);wr(0x3c,0x80);wr(12,0x400)
assert m.read(u,0x34,4,None)&0x800 and not ic.levels[136] and ic.next_irq()==1023
t[0]=9999;m.poll();assert m.pending_command is not None and not m.status_flags
t[0]=10000;m.poll();assert m.pending_command is None and m.status_flags==0x80 and ic.next_irq()==136
assert ic.acknowledge()==136;wr(0x38,0x80);assert not ic.levels[136] and not m.status_flags
ic.access(ic.CPU+0x10,4,True,136);assert ic.next_irq()==1023
wr(12,0x400);wr(12,0);t[0]+=10000;m.poll();assert not m.status_flags
wr(12,0x400);m.reset(True);t[0]+=10000;m.poll();assert not m.status_flags and not ic.levels[136]
m.reset(False)
for command in (0x401,0x449,0x441,0x4c2):
 try:wr(12,command)
 except RuntimeError:pass
 else:raise AssertionError('Unimplemented card response accepted')
wr(0,3);wr(4,0x9300);wr(0x3c,4);wr(8,0x1aa);wr(12,0x448)
started=t[0];t[0]=started+159999;m.poll();assert not m.status_flags and m.pending_command is not None
t[0]+=1;m.poll();assert m.status_flags==4 and ic.next_irq()==136 and not m.status_flags&0x40
wr(0x38,4);assert not ic.levels[136]
p=dict(sd_if_cond_timeout_boundaries=True,passed=True,native_cmd0_store=True,latency_boundaries=True,irq=136,gic_ack_clear_eoi=True,cancellation_and_reset=True,no_response_for_cmd0=True,unimplemented_card_commands_rejected=True)
Path('outputs/verification/sdcc-cmd0-tests-20261125.json').write_text(json.dumps(p,indent=2));print(json.dumps(p))
