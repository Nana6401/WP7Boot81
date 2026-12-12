from sdcc_dml import Dml
m=Dml();assert m.access(4)==0x10001
for o,v in ((0,0x10031),(0x14,4096),(0x18,4096),(0x1c,0x10000),(0x24,512),(0x28,512)):
 m.access(o,True,v);assert m.access(o)==v
before=dict(m.regs)
for o,v in ((0,0x20000),(0,0x40000),(0x14,65540),(0x24,513),(12,1),(16,1),(4,0)):
 try:m.access(o,True,v)
 except RuntimeError:pass
 else:raise AssertionError('unsupported mode/size/start/status accepted')
 assert before==m.regs
m.access(8,True,1);assert not any(m.regs.values()) and m.access(4)==0x10001 and m.access(8)==0
print('PASS: bounded DML reset/configuration, idle only when no active transfer, transfer/mode/status guards')
