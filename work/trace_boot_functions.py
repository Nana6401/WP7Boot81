from pathlib import Path
import sys, struct, json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'work/analysis-deps'))
from capstone import *
from capstone.arm import ARM_OP_MEM, ARM_REG_PC
d=(root/'outputs/device-backup/image3/emmcboot.mbn').read_bytes()[80:]
out=root/'outputs/bootloader/analysis/functions'
out.mkdir(parents=True,exist_ok=True)

def desc(value):
    if not 0 <= value < len(d): return ''
    b=d[value:value+160]
    for encoding,sep in [('utf-16-le',b'\0\0'),('ascii',b'\0')]:
        try:
            s=b.decode(encoding).split('\0')[0]
            if len(s)>=5 and all(c.isprintable() or c in '\r\n\t' for c in s): return repr(s)
        except UnicodeError: pass
    return ''

def dump(start,end,mode=CS_MODE_THUMB):
    cs=Cs(CS_ARCH_ARM,mode); cs.detail=True
    lines=[]; calls=[]
    for i in cs.disasm(d[start:end],start):
        annotation=[]
        for op in i.operands:
            if op.type==ARM_OP_MEM and op.mem.base==ARM_REG_PC:
                pc=((i.address+4)&~3) if mode==CS_MODE_THUMB else i.address+8
                literal=pc+op.mem.disp
                if 0<=literal<=len(d)-4:
                    value=struct.unpack_from('<I',d,literal)[0]
                    annotation.append(f'literal[{literal:#x}]={value:#x} '+desc(value))
        if i.mnemonic in ('bl','blx'): calls.append(dict(address=hex(i.address),target=i.op_str))
        lines.append(f'{i.address:08x}: {i.mnemonic:10} {i.op_str:35} '+ '; '.join(annotation))
    (out/f'{start:08x}.txt').write_text('\n'.join(lines),encoding='utf-8')
    return calls

ranges=[(0x2d1a4,0x2d268),(0x2d280,0x2d5b0),(0x2d5c8,0x2d65c),(0xf22c,0xf32a),
        (0x2d6cc,0x2d7c0),(0xe8f8,0xebb0)]
calls={hex(a):dump(a,b) for a,b in ranges}
(out/'calls.json').write_text(json.dumps(calls,indent=2))
