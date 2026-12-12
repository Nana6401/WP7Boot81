import sys
sys.path.insert(0,'work/analysis-deps')
from donor_gcc_config import GccConfig
from qcom_tsens import Tsens
from gcc_sdc_apps import NS
t=[0];m=GccConfig(Tsens(lambda:t[0],0,0xff00ff00,[114]*10))
for o,bit in NS.items():
 m.write(o,0x800);assert m.read(0x2fc8)&(1<<bit)
 m.write(o,0xa00);t[0]+=999;assert m.read(0x2fc8)&(1<<bit)
 t[0]+=1;assert not m.read(0x2fc8)&(1<<bit)
 assert m.sdc_apps.rates[o]==dict(numerator=27000000,denominator=1)
 try:m.write(o-4,0x100fe)
 except RuntimeError:pass
 else:raise AssertionError('active MND write accepted')
 m.write(o,0x800);t[0]+=1000;assert m.read(0x2fc8)&(1<<bit)
 m.write(o-4,(2<<16)|((~125)&255));m.write(o,((~(125-2)&255)<<16)|0x800|0x100|0x40|(2<<3))
 m.write(o,m.values[o]|0x200);t[0]+=1000;assert not m.read(0x2fc8)&(1<<bit)
 assert m.sdc_apps.rates[o]==dict(numerator=54000000,denominator=375)
 m.write(o,m.values[o]&~0x200);t[0]+=1000
 for value in (0x400,0x1000000,0x100|0x20):
  before=dict(m.values)
  try:m.write(o,value)
  except RuntimeError:pass
  else:raise AssertionError(('invalid fields accepted',hex(value)))
  assert before==m.values
 m.write(o,0xa03);t[0]+=1000;assert m.read(0x2fc8)&(1<<bit)
print('PASS: all five SDC APPS gates, exact fractional rate, timing, missing PLL source and active/invalid programming guards')
