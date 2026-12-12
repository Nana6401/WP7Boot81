import sys,json
from pathlib import Path
sys.path.insert(0,'work');from gicv2_model import GicV2
x=GicV2();d=x.DIST;c=x.CPU
assert x.access(d+4,4)==0x28
x.access(d+0x100,4,True,0x10000);assert x.access(d+0x180,4)&0x10000
x.access(d+0x180,4,True,0xffffffff);assert x.access(d+0x100,4)==0xffff
x.access(d+0x204,4,True,0x80);assert x.access(d+0x284,4)==0x80;x.access(d+0x284,4,True,0x80);assert x.access(d+0x204,4)==0
x.access(d+0x401,1,True,0xa0);assert x.access(d+0x400,4)==0xa000
assert x.access(c+0xc,4)==1023 and x.access(d+0xfe8,4)>>4==2
Path('outputs/driver-port/cpu-experiments/gic-register-tests.json').write_text(json.dumps(dict(passed=True,scope='Declared GICv2 register control only; no CPU IRQ/SGI delivery',checks=['Declared line/CPU count','Write-one enable/disable aliases','SGI enable fixed bits','Pending set/clear aliases','Byte priority writes','Spurious acknowledgement and architecture ID']),indent=2));print('GIC register controls passed')
