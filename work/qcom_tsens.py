"""Legacy TSENS conversion model with explicit synthetic ADC inputs."""
SENSOR_OFFSETS=(0x3628,0x362c,0x3630,0x3634,0x3638,0x3664,0x3668,0x366c,0x3670,0x3674)
class Tsens:
 def __init__(self,clock,control,threshold,codes,conversion_ns=1000000,status_control=0):
  if len(codes)!=10 or any(type(v) is not int or not 0<=v<=255 for v in codes):raise ValueError('TSENS requires ten explicit 8-bit ADC inputs')
  if not 1<=conversion_ns<=1000000000:raise ValueError('TSENS conversion delay out of bounds')
  if status_control&~15:raise ValueError('Invalid TSENS status-control mask')
  self.clock=clock;self.control=control;self.threshold=threshold;self.status_control=status_control;self.config=0;self.codes=list(codes);self.delay=conversion_ns;self.ready_at=clock()+conversion_ns
  self.record=dict(control=control,threshold=threshold,status_control=status_control,profile=dict(sensors=10,adc_codes=self.codes,conversion_ns=conversion_ns,alarm_irq_supported=False,origin='Synthetic ADC environment, not measured phone temperatures'),reads=0,writes=0,events=[])
  self.record['config']=self.config
 def enabled(self):return bool(self.control&1) and not self.control&2 and bool(self.control&0x1ff8)
 def ready(self):return self.enabled() and self.clock()>=self.ready_at
 def alarms(self,threshold=None):
  if not self.ready():return 0
  t=self.threshold if threshold is None else threshold;lower=t&255;upper=(t>>8)&255;minimum=(t>>16)&255;maximum=t>>24;bits=0
  for i,code in enumerate(self.codes):
   if self.control&(1<<(i+3)):
    if code<=minimum:bits|=1
    if code<=lower:bits|=2
    if code>=upper:bits|=4
    if code>=maximum:bits|=8
  return bits
 def require_no_irq(self,threshold=None,mask=None):
  if self.alarms(threshold)&~(self.status_control if mask is None else mask):raise RuntimeError('Active TSENS threshold alarm requires a thermal IRQ backend')
 def event(self,op,off,value):
  self.record[op+'s']+=1;self.record['events'].append(dict(operation=op,offset=hex(off),value=value,virtual_ns=self.clock()))
  if len(self.record['events'])>128:del self.record['events'][:-128]
 def read(self,off,size=4):
  if size!=4 or off&3:raise RuntimeError('Unsupported TSENS read width/alignment')
  if off==0x3620:value=self.control
  elif off==0x3624:value=self.threshold
  elif off==0x3660:value=self.status_control
  elif off==0x3640:value=self.config
  elif off==0x363c:
   self.require_no_irq();value=0x80 if self.ready() else 0
  elif off in SENSOR_OFFSETS:
   sensor=SENSOR_OFFSETS.index(off)
   if not self.ready() or not self.control&(1<<(sensor+3)):raise RuntimeError('TSENS sample read before conversion or for disabled sensor')
   self.require_no_irq()
   value=self.codes[sensor]
  else:raise RuntimeError('Unmodeled GCC/TSENS read '+hex(off))
  self.event('read',off,value);return value
 def write(self,off,value,size=4):
  if size!=4 or off&3 or type(value) is not int or not 0<=value<=0xffffffff:raise RuntimeError('Unsupported TSENS write width/alignment/value')
  if off==0x3620:
   # Explicitly implement the observed control configuration and its disable/reset,
   # sensor-enable and threshold-mask fields. Unknown configuration bits stop.
   if value&~(0x04040000|0x1fff):raise RuntimeError('Unmodeled TSENS control bits')
   previous=self.control;self.control=value;self.record['control']=value
   if (value^previous)&0x1ffb or value&2:self.ready_at=self.clock()+self.delay
  elif off==0x3624:
   self.require_no_irq(threshold=value);self.threshold=value;self.record['threshold']=value
  elif off==0x3640:
   # Donor replaces bits 7:0 with 0x9b before enabling the sensor.
   # Zero is the declared initial virtual configuration, not a chip reset measurement.
   if value not in (0,0x9b):raise RuntimeError('Unsupported TSENS analog configuration')
   if self.enabled() and value!=self.config:raise RuntimeError('Active TSENS reconfiguration requires an analog conversion backend')
   self.config=value;self.record['config']=value
  elif off==0x3660:
   if value&~15:raise RuntimeError('Unsupported TSENS status-control bits')
   self.require_no_irq(mask=value);self.status_control=value;self.record['status_control']=value
  else:raise RuntimeError('TSENS status/sample register is read-only or unmodeled: '+hex(off))
  self.event('write',off,value)
