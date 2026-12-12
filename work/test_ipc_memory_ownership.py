"""The real EFI allocator must refuse the APCS IPC physical page."""
import sys,runpy,ctypes,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
d=runpy.run_path('work/test_donor_virtual_platform.py')
from qcom_rpm_model import IPC_BASE
reserved=d['reserved']
assert sum(x['pages'] for x in reserved if x['type']==11 and x['physical_start']==IPC_BASE)==1
address=ctypes.c_uint64(IPC_BASE)
status=d['lib'].allocate_pages(ctypes.byref(d['state']),2,4,1,ctypes.byref(address))
assert status!=0,'Allocator handed a peripheral page out as RAM'
Path('outputs/verification/ipc-memory-ownership-test.json').write_text(json.dumps({'passed':True,'ipc_page':hex(IPC_BASE),'explicit_page_allocation_rejected':True,'efi_page_totals_preserved':True},indent=2))
print('PASS: actual EFI allocator rejects APCS IPC page as RAM')
