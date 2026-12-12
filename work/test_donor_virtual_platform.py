import sys,json,copy,ctypes
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from donor_virtual_platform import reserve_gcc,install,GCC
from instruction_clock import InstructionClock
from gicv2_model import GicV2
descriptors=json.load(open('outputs/bootloader/analysis/phone-derived-efi-map.json'))['descriptors'];before=copy.deepcopy(descriptors)
reserved=reserve_gcc(descriptors);assert descriptors==before
assert sum(d['pages'] for d in reserved)==sum(d['pages'] for d in descriptors)
assert all(not(d['type']==7 and d['physical_start']<GCC+0x4000 and GCC<d['physical_start']+d['pages']*4096) for d in reserved)
# Exercise the same compiled EFI allocation implementation used in the probe.
class Descriptor(ctypes.Structure):
 _fields_=[('type',ctypes.c_uint32),('pad',ctypes.c_uint32)]+[(n,ctypes.c_uint64) for n in ['physical_start','virtual_start','pages','attributes']]
class Map(ctypes.Structure):_fields_=[('descriptors',Descriptor*128),('count',ctypes.c_uint32),('key',ctypes.c_uint32),('exited',ctypes.c_uint32)]
lib=ctypes.CDLL('work/memory_host.dll');lib.map_init.argtypes=[ctypes.POINTER(Map),ctypes.POINTER(Descriptor),ctypes.c_uint32];lib.map_init.restype=ctypes.c_uint32
lib.allocate_pages.argtypes=[ctypes.POINTER(Map),ctypes.c_uint32,ctypes.c_uint32,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint64)];lib.allocate_pages.restype=ctypes.c_uint32
entries=(Descriptor*len(reserved))(*[Descriptor(d['type'],0,d['physical_start'],0,d['pages'],d['attributes']) for d in reserved]);state=Map();assert lib.map_init(ctypes.byref(state),entries,len(entries))==0
address=ctypes.c_uint64(0x800000);assert lib.allocate_pages(ctypes.byref(state),2,4,1024,ctypes.byref(address))!=0
address=ctypes.c_uint64(0);assert lib.allocate_pages(ctypes.byref(state),0,4,1024,ctypes.byref(address))==0
assert not(address.value<GCC+0x4000 and GCC<address.value+1024*4096)
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('026801607047'))
g=dict(u=u,instruction_clock=InstructionClock(),gic_model=GicV2(1));install(g)
# Original physical registers are MMIO from the outset; no accessor interception.
for pa,value in [(GCC+0x2190,15),(GCC+0x2820,0x40),(0x04000210,0)]:
 u.reg_write(UC_ARM_REG_R0,pa);u.reg_write(UC_ARM_REG_R1,value);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=3)
assert g['gcc_config_model'].values[0x2820]==0x40
assert not g['tsens_model'].enabled()
assert g['rpm_model'].record['transactions']==[] and not any(g['gic_model'].pending)
from process_health import process_alive
import os
assert process_alive(os.getpid()) is True and process_alive(0x7ffffffe) is False
print('PASS: cold EFI allocator excludes GCC collision; direct native MMIO; disabled synthetic sensor; no fabricated RPM transaction/IRQ; live/dead host process checks')
