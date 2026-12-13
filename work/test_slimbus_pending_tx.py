"""Native MMIO TX posting remains pending on a disconnected virtual bus."""
import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from slimbus_bam_config import SlimbusBam,BASE
from slimbus_pending_tx import PendingRxTx

def fixture(address=0x40001000,flags=0x8000):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_map(0x40000000,8192)
 u.mem_write(0x40001000,b'\xcc'*4096);u._native_restartable_ram_ranges=((0x40000000,0x40002000),)
 m=SlimbusBam();m.state['ctrl']=2;m.pipes[1]['ctrl']=0x22
 m.fifos[1].update(desc_addr=0x40000000,desc_bytes=128)
 m.dma_backend=PendingRxTx(u,m);m.dma_backend.enable_tx_posting()
 u.mmio_map(BASE,8192,m.read,None,m.write,None)
 u.mem_write(0x40000000,struct.pack('<IHH',address,40,flags));return u,m

u,m=fixture();before=bytes(u.mem_read(0x40000000,8192))
u.mem_write(0x10000,bytes.fromhex('8b507047'));u.reg_write(UC_ARM_REG_R1,BASE);u.reg_write(UC_ARM_REG_R2,0x1058);u.reg_write(UC_ARM_REG_R3,8);u.reg_write(UC_ARM_REG_LR,0x10801)
u.emu_start(0x10001,0x10800,count=2)
assert m.fifos[1]['producer']==8 and m.fifos[1]['consumer']==0
assert len(m.dma_backend.tx_pending[1])==1 and not m.dma_backend.irq_sources()
assert bytes(u.mem_read(0x40000000,8192))==before
# Repeated cursor does not duplicate posting. No consumption is invented.
m.dma_backend.doorbell(1,8);assert len(m.dma_backend.tx_pending[1])==1
m.write(u,0x84,4,1,None)
assert not m.dma_backend.tx_pending and m.dma_backend.record['tx_reset_cancellations']==1
guards=[]
for kind in ('mmio','ring_overlap','flags','cursor','disabled','reset','overrun','unbacked'):
 u,m=fixture(BASE if kind=='mmio' else 0x40000000 if kind=='ring_overlap' else 0x40003000 if kind=='unbacked' else 0x40001000,0x800 if kind=='flags' else 0x8000)
 if kind=='disabled':m.state['ctrl']=0
 if kind=='reset':m.pipes[1]['reset']=1
 if kind=='overrun':m.fifos[1]['producer']=120
 state=(bytes(u.mem_read(0x40000000,8192)),dict(m.fifos[1]))
 try:m.dma_backend.doorbell(1,9 if kind=='cursor' else 8)
 except RuntimeError:pass
 else:raise AssertionError(kind)
 assert state==(bytes(u.mem_read(0x40000000,8192)),dict(m.fifos[1]))
 assert not m.dma_backend.tx_pending and not m.dma_backend.record['tx_submissions'];guards.append(kind)
Path('outputs/verification/slimbus-pending-tx-7500m-tests.json').write_text(json.dumps({'passed':True,'native_mmio_posting':True,'no_ram_writes_or_completion':True,'reset_cancels':True,'rejected':guards},indent=2))
print('PASS: native TX posting stays pending, RAM/consumer/IRQs unchanged, reset cancellation and pre-commit guards')
