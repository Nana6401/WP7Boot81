"""Back only the installed donor boot CPU's reserved parking/context page."""
import json,struct
from pathlib import Path
PLAN=Path(__file__).with_name('live-parking-page-4500m.json')

def backing(u,raw):
 if raw[:4]!=b'APIC' or len(raw)!=108 or sum(raw)%256 or struct.unpack_from('<I',raw,4)[0]!=len(raw):raise ValueError('Unverified single-CPU MADT')
 if raw[44:46]!=bytes([11,40]):raise ValueError('Missing boot GICC')
 interface,uid,flags,version=struct.unpack_from('<IIII',raw,48)
 address=struct.unpack_from('<Q',raw,68)[0]
 if (interface,uid,flags,version,address)!=(0,0,1,1,0x80301000):raise ValueError('Unexpected parking-page declaration')
 if any(a<address+4096 and address<=b for a,b,p in u.mem_regions()):raise ValueError('Parking page overlaps mapped storage')
 u.mem_map(address,4096)
 return address

def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text())
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3
 from checkpoint_codec import architectural_state,device_fingerprints
 from arm_fault_diagnostics import describe_mapping
 u=g['u'];count=g['kernel_instruction_estimate']
 if p!={'count':4252971005} or count!=p['count'] or u.reg_read(UC_ARM_REG_PC)!=0x8114ff9c or u.reg_read(UC_ARM_REG_R3)!=0xffc1a018 or g.get('kernel_debug_events'):raise ValueError('Parking-page boundary mismatch')
 mapping=describe_mapping(u,0xffc1a018,True,8)
 if mapping.get('kind')!='physical_unbacked' or mapping.get('physical_address')!='0x80301018':raise ValueError('Parking mapping mismatch')
 table=next(t for t in g['out']['donor_acpi']['tables'] if t['file']=='madt.acp')
 raw=bytes(u.mem_read(int(table['address'],16),table['length']))
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),count)
 address=backing(u,raw)
 assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 g['out']['boot_cpu_parking_page']=dict(address=hex(address),bytes=4096,checkpoint=count,scope='Zero-initialized reserved firmware RAM for the installed boot GICC only; guest saves context natively. No extra CPU, power transition, wake result, or general RAM extension.')
 PLAN.rename(PLAN.with_suffix('.applied.json'))
