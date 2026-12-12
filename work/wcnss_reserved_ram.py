"""Reserved WCNSS ELF load storage only; no remote CPU/firmware execution."""
import struct,hashlib,json
from pathlib import Path
IMAGE=Path(__file__).resolve().parents[1]/'outputs/extracted/lumia520-mainos/Windows/system32/qcwcnss8930.mbn'
SHA='2905c80be22b06b12784d66ae4a3a4ab08254b7703de69cf7ee075a7c681cfd0'
PLAN=Path(__file__).with_name('live-wcnss-reserved-5000m.json')

def ranges(data):
 if hashlib.sha256(data).hexdigest()!=SHA:raise ValueError('Unverified WCNSS image')
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',data)
 if h[0][:7]!=b'\x7fELF\x01\x01\x01' or h[1:4]!=(2,40,1) or h[8:11]!=(52,32,6):raise ValueError('Unsupported WCNSS ELF header')
 rows=[]
 for i in range(h[10]):
  kind,off,va,pa,filesz,memsz,flags,align=struct.unpack_from('<8I',data,h[5]+i*h[9])
  if kind!=1 or (flags>>24)&7==2:continue # Authentication hash segment is not loaded remote RAM.
  if not 0<=off<=off+filesz<=len(data) or filesz>memsz or va!=pa or not 0x8f000000<=pa<pa+memsz<=0x8f700000:raise ValueError('WCNSS segment exceeds reserved aperture')
  rows.append((pa&~4095,(pa+memsz+4095)&~4095))
 merged=[]
 for a,b in sorted(rows):
  if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
  else:merged.append((a,b))
 if merged!=[(0x8f000000,0x8f003000),(0x8f010000,0x8f441000)]:raise ValueError('Unexpected WCNSS segment footprint')
 return merged

def back(u,data):
 from unicorn import UC_PROT_READ,UC_PROT_WRITE
 spans=ranges(data)
 if any(a<=hi and lo<b for a,b in spans for lo,hi,p in u.mem_regions()):raise ValueError('WCNSS reserved RAM overlap')
 for a,b in spans:u.mem_map(a,b-a,UC_PROT_READ|UC_PROT_WRITE)
 return spans

def apply_plan(g):
 if not PLAN.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1,UC_ARM_REG_R3
 from arm_fault_diagnostics import describe_mapping
 from armv7_mmu import debug_read
 from checkpoint_codec import architectural_state,device_fingerprints
 u=g['u']
 if json.loads(PLAN.read_text())!={'count':4855559419} or g['kernel_instruction_estimate']!=4855559419 or u.reg_read(UC_ARM_REG_PC)!=0x80c369dc or u.reg_read(UC_ARM_REG_R3)!=0x898c9000 or g.get('kernel_debug_events'):raise ValueError('WCNSS load boundary mismatch')
 mapping=describe_mapping(u,u.reg_read(UC_ARM_REG_R3),True,8)
 if mapping.get('kind')!='physical_unbacked' or mapping.get('physical_address')!='0x8f000000':raise ValueError('WCNSS load mapping mismatch')
 data=IMAGE.read_bytes();ranges(data)
 if debug_read(u,u.reg_read(UC_ARM_REG_R1)-32,32)!=data[0x4000:0x4020]:raise ValueError('Guest cache does not contain expected WCNSS first segment')
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 spans=back(u,data)
 assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 g['out']['wcnss_reserved_ram']=dict(image=str(IMAGE),sha256=SHA,ranges=[[hex(a),hex(b)] for a,b in spans],bytes=sum(b-a for a,b in spans),checkpoint=g['kernel_instruction_estimate'],scope='Zero-initialized, non-executable reserved WCNSS ELF segment storage; guest NtReadFile copies image bytes natively. Hash segment and gaps unbacked. No remote execution, authentication result, IRQ, peer-ready or general RAM extension.')
 PLAN.rename(PLAN.with_suffix('.applied.json'))
