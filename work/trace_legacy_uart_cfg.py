from pathlib import Path
import sys,json,struct,collections
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
from capstone.arm import *
p=pefile.PE('outputs/extracted/lumia800-imgfs-native/fs/Windows/qualcomm_uart.dll');base=p.OPTIONAL_HEADER.ImageBase
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB);cs.detail=True
imports={x.address:(i.dll.decode(),x.name.decode() if x.name else '#'+str(x.ordinal)) for i in p.DIRECTORY_ENTRY_IMPORT for x in i.imports}
seen=set();queue=collections.deque([e.address&~1 for e in p.DIRECTORY_ENTRY_EXPORT.symbols if e.name==b'COM_Init']);calls=[];literals=[]
while queue and len(seen)<6000:
 address=queue.popleft()
 if address in seen or not 0x1000<=address<0xf000:continue
 seen.add(address);items=list(cs.disasm(p.get_data(address,4),base+address,count=1))
 if not items:continue
 i=items[0];following=address+i.size
 for op in i.operands:
  if op.type==ARM_OP_MEM and op.mem.base==ARM_REG_PC:
   location=((i.address+4)&~3)+op.mem.disp
   try:
    value=struct.unpack('<I',p.get_data(location-base,4))[0]
    literals.append(dict(instruction_rva=hex(address),literal_rva=hex(location-base),value=hex(value),instruction=f'{i.mnemonic} {i.op_str}'))
   except struct.error:pass
 if i.group(CS_GRP_CALL):
  if i.operands and i.operands[-1].type==ARM_OP_IMM:
   target=(i.operands[-1].imm&0xffffffff)-base
   record=dict(caller_rva=hex(address),target_rva=hex(target),mnemonic=i.mnemonic)
   if i.mnemonic=='blx':
    acs=Cs(CS_ARCH_ARM,CS_MODE_ARM);acs.detail=True
    for ins in acs.disasm(p.get_data(target,4),base+target,count=1):
     if ins.mnemonic=='ldr' and len(ins.operands)>1 and ins.operands[1].type==ARM_OP_MEM and ins.operands[1].mem.base==ARM_REG_PC:
      literal=ins.address+8+ins.operands[1].mem.disp
      ptr=struct.unpack('<I',p.get_data(literal-base,4))[0]
      if ptr in imports:record['import']=imports[ptr]
   calls.append(record)
   # Follow private Thumb routines, but not ARM import thunks.
   if i.mnemonic=='bl' and 0x1000<=target<0xf000:queue.append(target&~1)
  queue.append(following);continue
 if i.mnemonic.startswith('pop') and ARM_REG_PC in [op.reg for op in i.operands if op.type==ARM_OP_REG]:continue
 if i.mnemonic=='bx' or (i.mnemonic.startswith('ldr') and i.operands and i.operands[0].type==ARM_OP_REG and i.operands[0].reg==ARM_REG_PC):continue
 if i.group(CS_GRP_JUMP):
  if i.operands and i.operands[-1].type==ARM_OP_IMM:queue.append((i.operands[-1].imm&0xffffffff)-base)
  if i.mnemonic not in ('b','b.w'):queue.append(following)
 else:queue.append(following)
result=dict(scope='Static Thumb CFG from COM_Init and directly reachable private calls; indirect calls unresolved',visited_instructions=len(seen),calls=calls,literals=literals)
Path('outputs/driver-port/uart/legacy-init-cfg.json').write_text(json.dumps(result,indent=2))
print('instructions',len(seen),'calls',len(calls));print('imports',sorted({str(c.get('import')) for c in calls if c.get('import')}));print('MMIO literals',[l for l in literals if 0xa0000000<=int(l['value'],16)<0xb0000000]);print('data pointers',sorted({l['value'] for l in literals if base+0xf000<=int(l['value'],16)<base+0x10000}))
