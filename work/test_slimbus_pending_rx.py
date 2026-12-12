import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from slimbus_bam_config import SlimbusBam,BASE
from slimbus_pending_rx import PendingRx

def fixture(address=0x40001000,flags=0x8000):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_map(0x40000000,8192);u.mem_write(0x40001000,b'\xcc'*4096);u._native_restartable_ram_ranges=((0x40000000,0x40002000),)
 m=SlimbusBam();m.state['ctrl']=2;m.pipes[0]['ctrl']=0x2a;m.fifos[0].update(desc_addr=0x40000000,desc_bytes=128);m.dma_backend=PendingRx(u,m);u.mmio_map(BASE,8192,m.read,None,m.write,None);u.mem_write(0x40000000,struct.pack('<IHH',address,40,flags));return u,m
u,m=fixture();before=bytes(u.mem_read(0x40000000,8192));u.mem_write(0x10000,bytes.fromhex('8b507047'));u.reg_write(UC_ARM_REG_R1,BASE);u.reg_write(UC_ARM_REG_R2,0x1018);u.reg_write(UC_ARM_REG_R3,8);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10001,0x10800,count=2)
assert m.fifos[0]['producer']==8 and m.fifos[0]['consumer']==0 and len(m.dma_backend.pending[0])==1 and not m.dma_backend.irq_sources() and bytes(u.mem_read(0x40000000,8192))==before
m.write(u,4,4,1,None);assert not m.dma_backend.pending and m.dma_backend.record['reset_cancellations']==1
for address,flags,cursor,tx in ((BASE,0x8000,8,False),(0x40000000,0x8000,8,False),(0x40001000,0x800,8,False),(0x40001000,0x8000,9,False),(0x40001000,0x8000,8,True)):
 u,m=fixture(address,flags);before=bytes(u.mem_read(0x40000000,8192))
 if tx:m.pipes[0]['ctrl']=0x22
 try:m.dma_backend.doorbell(0,cursor)
 except RuntimeError:pass
 else:raise AssertionError((address,flags,cursor,tx))
 assert not m.dma_backend.pending and not m.fifos[0].get('producer',0) and bytes(u.mem_read(0x40000000,8192))==before
Path('outputs/verification/slimbus-pending-rx-3750m-tests.json').write_text(json.dumps(dict(passed=True,native_doorbell=True,no_ram_writes_or_completion=True,reset_cancels=True,rejected=['MMIO','ring_overlap','command_DMA','unaligned_cursor','TX']),indent=2));print('PASS: native RX posting, validated ring/RAM, unchanged destination/consumer/IRQs, reset cancellation and pre-commit guards')
