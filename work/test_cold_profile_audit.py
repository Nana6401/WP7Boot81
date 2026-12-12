import runpy,json,tempfile,sys
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
d=runpy.run_path('work/test_donor_virtual_platform.py');g=d['g'];g.update(kernel_instruction_estimate=0,kernel_debug_events=[],page_allocations={d['address'].value:1024},map_state=d['state'],out={'stop_reason':'Bounded kernel instruction probe completed'})
from cold_profile_audit import apply_plan
for off in [0x2840,0x2860,0x2880,0x28a0]:del g['gcc_config_model'].values[off]
with tempfile.TemporaryDirectory(dir='work',prefix='cold-review-test-') as directory:
 p=Path(directory)/'review.json';p.write_text(json.dumps({'expected_estimate':0}));apply_plan(g,p)
 assert g['out']['cold_profile_review']['gcc_coverage_bytes']==0x4000
 assert g['gcc_config_model'].values[0x2820]==0x40
 assert all(g['gcc_config_model'].values[off]==0 for off in [0x2840,0x2860,0x2880,0x28a0])
 g['page_allocations'][0x900000]=1;p=Path(directory)/'bad.json';p.write_text(json.dumps({'expected_estimate':0}))
 try:apply_plan(g,p)
 except ValueError as e:assert 'overlaps actual EFI' in str(e)
 else:raise AssertionError('Conflicting EFI allocation accepted')
 assert p.exists()
print('PASS: actual EFI descriptor/allocator audit, preserved existing device state, disabled SDC extensions, overlap rejection')
