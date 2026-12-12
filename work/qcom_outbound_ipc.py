"""APCS IPC outbound SMD/SMSM notification routing, devices-8960.c.
Bits3/4 modem,15/14 ADSP,25/23 WCNSS. Explicit absent external peers:
posted notifications stay pending; no GIC IRQ, shared-memory response,
resource vote, inbound acknowledgement or transaction completion is generated.
"""
class OutboundIpc:
 routes={3:'modem_smd',4:'modem_smsm',15:'adsp_smd',14:'adsp_smsm',25:'wcnss_smd',23:'wcnss_smsm'}
 mask=sum(1<<b for b in routes)
 def __init__(self,clock):self.clock=clock;self.pending=0;self.record=dict(scope=__doc__,peer_present=False,pending_mask=0,posts=0,events=[])
 def post(self,value):
  if type(value) is not int or value<=0 or value&~self.mask:raise RuntimeError('Unsupported outbound APCS notification bits')
  self.pending|=value;self.record.update(pending_mask=self.pending,posts=self.record['posts']+1);self.record['events'].append(dict(virtual_ns=self.clock(),value=value,routes=[name for bit,name in self.routes.items() if value&(1<<bit)]));del self.record['events'][:-128]
