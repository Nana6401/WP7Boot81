import tempfile,json,copy
from pathlib import Path
from types import SimpleNamespace
from live_irq_budget import apply_plan,digest
def fixture():
 events=[dict(irq=51)]*1124+[dict(irq=18)]*(4096-1124)
 g=dict(kernel_instruction_estimate=1234,kernel_debug_events=[],timer_irq_events=events,options=SimpleNamespace(max_timer_irqs=4096),out=dict(stop_reason='Bounded timer IRQ delivery limit reached',faults=[dict(historical='preserved')]),gic_model=SimpleNamespace(acknowledgements=[e['irq'] for e in events],eois=[e['irq'] for e in events],next_irq=lambda:18),rpm_model=SimpleNamespace(ctrl=[0]*31))
 p=dict(expected_estimate=1234,old_limit=4096,new_limit=8192,reviewed_host_fault_history_sha256=digest(g['out']['faults']),reviewed_rpm_irq_count=1124)
 return g,p
for case in range(9):
 g,p=fixture()
 if case==1:p['expected_estimate']=0
 if case==2:p['new_limit']=20000
 if case==3:p['reviewed_host_fault_history_sha256']='changed'
 if case==4:g['kernel_debug_events']=[dict(stop=True)]
 if case==5:g['timer_irq_events'][-1]=dict(irq=51)
 if case==6:g['rpm_model'].ctrl[15]=1
 if case==7:g['gic_model'].next_irq=lambda:1023
 if case==8:g['out']['stop_reason']='Unmodeled peripheral'
 history=copy.deepcopy(g['timer_irq_events']);faults=copy.deepcopy(g['out']['faults']);ack=list(g['gic_model'].acknowledgements);eoi=list(g['gic_model'].eois)
 with tempfile.TemporaryDirectory() as directory:
  path=Path(directory)/'request.json';path.write_text(json.dumps(p))
  try:apply_plan(g,path);assert case==0
  except ValueError:assert case!=0
 assert history==g['timer_irq_events'] and faults==g['out']['faults'] and ack==g['gic_model'].acknowledgements and eoi==g['gic_model'].eois
 assert g['options'].max_timer_irqs==(8192 if case==0 else 4096)
print('IRQ allowance: reviewed monotonic extension and eight rejection controls; event/fault/ack/EOI histories preserved')
