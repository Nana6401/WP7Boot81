import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu,NORMAL_WBWA
from qcom_iommu_context import IommuContext,BASE
from iommu_short_translation import ShortTranslation,TranslationFault
cases=[]
def fixture(translated=False):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u._native_restartable_ram_ranges=((0x10000,0x60000),);u._checkpoint_mmio={}
 m=IommuContext();m.translation_backend=ShortTranslation(u,m.registers);u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x91400000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,4096)],0x50000);u.mem_write(0x50000,tables);first=struct.unpack('<I',u.mem_read(0x50000+(va>>20)*4,4))[0];u.mem_write((first&~1023)+((va>>12)&255)*4,struct.pack('<I',BASE|0x97));install_cpu(u,0x50000)
 m.access(0x10,4,True,0x40002);m.access(0x14,4,True,0x48002)
 u.mem_write(0x42400,struct.pack('<I',0x45001));u.mem_write(0x45000,struct.pack('<I',0x30000|NORMAL_WBWA));u.mem_write(0x10000,bytes.fromhex('01607047'));u.reg_write(UC_ARM_REG_R0,va);u.reg_write(UC_ARM_REG_R1,1);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10001,0x10800,count=2)
 return u,m,m.translation_backend
for translated in (False,True):
 u,m,b=fixture(translated);before=bytes(u.mem_read(0x10000,0x50000));assert m.registers[0]==1 and b.translate(0x90000123,4,True)==0x30123;assert before==bytes(u.mem_read(0x10000,0x50000))
 u.mem_write(0x45000,struct.pack('<I',0x30000|0x62e));assert b.translate(0x90000010,2,False)==0x30010
 try:b.translate(0x90000010,2,True)
 except TranslationFault as e:assert e.kind=='permission'
 else:raise AssertionError('RO mapping writable')
 u.mem_write(0x45000,struct.pack('<I',0x31000|NORMAL_WBWA));assert b.translate(0x90000000)==0x31000
 try:b.translate(0x90100000)
 except TranslationFault as e:assert e.kind=='translation' and e.level==1
 else:raise AssertionError('Unmapped IOVA granted')
 try:m.access(0x10,4,True,0x48002)
 except RuntimeError:pass
 else:raise AssertionError('Active TTBR reconfiguration')
 m.access(0,4,True,0)
 try:b.translate(0x90000000)
 except RuntimeError:pass
 else:raise AssertionError('Disabled context identity fallback')
 m.access(0x18,4,True,1);u.mem_write(0x4a400,struct.pack('<I',0x45001));m.access(0,4,True,1);assert b.translate(0x90000080)==0x31080
 cases.append(dict(translated_context_mmio=translated,native_enable=True,small_page_translation=True,ttbr1_split=True,permission_enforced=True,no_table_or_data_writes=True,no_stale_cached_mapping=True,disabled_no_identity=True))
# Section and access-flag cases use the same permission-checked walker.
u,m,b=fixture();u.mem_map(0x200000,0x100000);u._native_restartable_ram_ranges+=((0x200000,0x300000),);u.mem_write(0x42404,struct.pack('<I',0x200000|0xc02));assert b.translate(0x90101234,4,True)==0x201234
m.access(0,4,True,0);m.access(0,4,True,5);u.mem_write(0x45000,struct.pack('<I',0x30000|0x62e))
try:b.translate(0x90000000)
except TranslationFault as e:assert e.kind=='access_flag'
else:raise AssertionError('Access flag ignored')
# Target/MMIO and table-root bounds remain enforced.
u,m,b=fixture();u._checkpoint_mmio[(0x30000,0x31000)]=None
try:b.translate(0x90000000)
except TranslationFault as e:assert e.kind=='mmio'
else:raise AssertionError('MMIO target granted')
u._checkpoint_mmio.pop((0x30000,0x31000));m.access(0,4,True,0);u._native_restartable_ram_ranges=()
try:m.access(0,4,True,1)
except TranslationFault:pass
else:raise AssertionError('Undeclared table storage accepted')
Path('outputs/verification/iommu-translation-4250m-tests.json').write_text(json.dumps(dict(passed=True,cases=cases,mmio_target_rejected=True,table_bounds_rejected=True,scope='Translation only; no device DMA or V2P completion fabricated'),indent=2));print('PASS: native direct/translated context enable, real page walks, TTBR split/permissions/bounds, no table writes or identity fallback')
