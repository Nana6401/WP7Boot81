"""Terminal-state restore must preserve the bugcheck and refuse execution."""
import sys,json,copy
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from checkpoint_codec import load_checkpoint,architectural_state,device_fingerprints
from live_kernel_runtime import resume_kernel
latest=json.loads(Path('outputs/checkpoints/latest.json').read_text());g=load_checkpoint(latest['path'])
assert g['kernel_debug_events'] and g['out']['stop_reason']=='Kernel debug stop: KeBugCheckEx'
before=(architectural_state(g['u']),g['kernel_instruction_estimate'],g['instruction_clock'].now(),copy.deepcopy(g['kernel_debug_events']),device_fingerprints(g))
try:resume_kernel(g,1)
except ValueError as e:assert 'bugcheck/debug stop' in str(e)
else:raise AssertionError('Terminal guest was resumed')
assert before==(architectural_state(g['u']),g['kernel_instruction_estimate'],g['instruction_clock'].now(),g['kernel_debug_events'],device_fingerprints(g))
Path('outputs/verification/terminal-checkpoint-restore-20261210.json').write_text(json.dumps(dict(passed=True,checkpoint=latest,debug_events_preserved=True,resume_refused=True,cpu_clock_count_devices_unchanged=True,guest_execution=False),indent=2));print('PASS: terminal bugcheck restored intact; resume rejected without CPU/clock/count/device changes')
