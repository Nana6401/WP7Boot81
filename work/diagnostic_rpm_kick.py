"""One-shot recovery notification for the reviewed earlier RPM model omission.

An empty edge wakes the native DPC to revisit software work. No ACK, request,
event, private queue, guest instruction or CPU register is fabricated/changed.
This diagnostic recovery is not claimed to be normal physical RPM behavior.
"""
import json,struct
from pathlib import Path
from armv7_mmu import debug_read
PLAN=Path(__file__).resolve().parent/'live-rpm-diagnostic-kick.json'
def apply_plan(g,path=None):
 path=Path(path) if path is not None else PLAN
 if not path.exists():return
 p=json.loads(path.read_text());m=g['rpm_model'];irq=g['gic_model'];u=g['u']
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or g['out'].get('diagnostic_rpm_kick') or g['out']['stop_reason']!='Bounded kernel instruction probe completed':raise ValueError('RPM diagnostic recovery checkpoint/repetition mismatch')
 if len(m.record['transactions'])!=1 or m.record['transactions'][0]['selectors']!=[3] or any(m.ctrl[3:]) or not m.profile.get('consumes_request'):raise ValueError('RPM transport is not the reviewed idle/completed state')
 if not m.record.get('consumption_repair') or m.record['accesses'][-1].get('offset')!='0x40c' or m.record['accesses'][-1].get('value')!=1:raise ValueError('Earlier late-consumption gate decision not evidenced')
 if irq.acknowledgements.count(51)!=1124 or irq.eois.count(51)!=1124 or irq.levels.get(51,False) or (irq.pending[1]|irq.active[1])&(1<<19) or not irq.edge_triggered(51):raise ValueError('RPM interrupt is not clear and edge configured')
 def word(a):return int.from_bytes(debug_read(u,a,4),'little')
 head,tail=struct.unpack('<II',debug_read(u,0x85d07138,8))
 if head!=0x826b1f54 or tail!=head or word(head+4)!=0 or word(head+0x14)!=3 or word(head+0x18)!=4:raise ValueError('Not the reviewed single unsent control request')
 event=word(head+0xc);payload=word(head+0x20)
 if event!=0x826134c8 or word(payload)!=0x14 or word(event+4)!=0 or debug_read(u,event,1)!=b'\x01':raise ValueError('Queued payload/event state changed')
 if word(0x826b18f0+0x14)!=event or word(0x85d08108)!=1 or word(0x85d0810c)!=0:raise ValueError('Queued request owner/count changed')
 if debug_read(u,0x85c67b84,6)!=bytes.fromhex('d1f80c345bbb'):raise ValueError('Donor queue-gate instruction context changed')
 # Edge pulse only. In the corrected GIC, falling input retains its pending edge.
 irq.set_line(51,True);irq.set_line(51,False)
 g['out']['diagnostic_rpm_kick']=dict(checkpoint=g['kernel_instruction_estimate'],irq=51,kind='one-shot empty diagnostic recovery edge',queued_request=hex(head),event=hex(event),selector=3,payload=0x14,ack_context=0,ack_select=[0,0,0,0],reason='Late model request-consumption repair missed the native queue-dispatch decision',scope='No guest RAM, private event, queue, ACK, backend vote or CPU register changed; validate any later completion through original donor code')
 path.rename(path.with_name('live-rpm-diagnostic-kick.applied.json'))
