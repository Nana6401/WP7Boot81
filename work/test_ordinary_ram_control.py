import sys
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
from ordinary_ram_control import install
from checkpoint_engine import enable_tracking
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
enable_tracking();u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.mem_map(0x10000,4096);u.mem_write(0x10000,b'KEEP')
u.mmio_map(0x12000,4096,lambda *a:0,None,lambda *a:None,None)
g=dict(u=u,demand_ram=SimpleNamespace(ranges=((0x10000,0x16000),)),out={},cold_platform_record=dict(peripheral_windows=[dict(base='0x14000',bytes=4096)]))
before=(u.context_save().__getstate__(),bytes(u.mem_read(0x10000,4)),tuple(u.mem_regions()))
install(g);assert u._native_restartable_ram_ranges==((0x10000,0x12000),(0x13000,0x14000),(0x15000,0x16000))
assert before==(u.context_save().__getstate__(),bytes(u.mem_read(0x10000,4)),tuple(u.mem_regions()))
print('PASS: advertised RAM declaration excludes tracked and profile MMIO; CPU/RAM/map unchanged')
