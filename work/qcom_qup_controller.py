"""Virtual QUP reset/state control, i2c-qup.c register layout.
SW_RESETc, STATE4 validbit2 and reset/run/pause states. Explicit2us reset,
1us state transition, existing bus/core clock dependencies. No FIFO, DMA,
I2C peer data, NACK/success or transfer-completion response is implemented.
"""
class QupController:
 def __init__(self,index,clock,hclk,apps):
  self.index=index;self.clock=clock;self.hclk=hclk;self.apps=apps;self.state=0;self.target=0;self.deadline=clock();self.pending=False;self.initialized=False;self.record=dict(scope=__doc__,index=index,resets=0,state=0,valid=False)
 def settle(self):
  self.hclk.settle();self.apps.settle();off=0x29cc+0x20*(self.index-1);available=self.hclk.running and self.apps.running[off]
  if available and self.pending and self.clock()>=self.deadline:self.state=self.target;self.pending=False
  valid=bool(available and self.initialized and not self.pending);self.record.update(state=self.state,valid=valid);return valid
 def read(self,u,offset,size,data):
  backend=getattr(self,'config_backend',None)
  if size==4 and backend is not None and offset in backend.OFFSETS:return backend.read(offset)
  if size!=4 or offset!=4:raise RuntimeError('Unmodeled QUP register/status read '+hex(offset))
  valid=self.settle();return self.state|(4 if valid else 0)|((backend.state_flags() if backend is not None else 0) if valid else 0)
 def write(self,u,offset,size,value,data):
  if size!=4:raise RuntimeError('Unsupported QUP width')
  self.hclk.settle()
  if not self.hclk.running:raise RuntimeError('QUP configuration requires AHB clock')
  backend=getattr(self,'config_backend',None)
  if backend is not None and offset in backend.OFFSETS:
   backend.write(offset,value);return
  if offset==0xc and value==1:
   if backend is not None:backend.reset()
   self.target=0;self.initialized=True;self.pending=True;self.deadline=self.clock()+2000;self.record['resets']+=1
  elif offset==4 and value in (0,1,3):
   if not self.settle():raise RuntimeError('QUP transition while state invalid')
   if value==3 and self.state!=1:raise RuntimeError('QUP pause requires running state')
   self.target=value;self.pending=True;self.deadline=self.clock()+1000
  else:raise RuntimeError('QUP configuration/transfer command requires a controller backend '+hex(offset))
