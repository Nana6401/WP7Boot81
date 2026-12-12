import sys,copy
sys.path.insert(0,'work/analysis-deps')
from qcom_bam_control import BamControl
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);m=BamControl();before=copy.deepcopy((m.state,m.pipes,m.fifos))
for n in range(2100):assert m.read(u,0xf84,4,None)==0x113
assert len(m.record['accesses'])==2048 and m.record['access_count']==2100
assert before==(m.state,m.pipes,m.fifos)
print('PASS: BAM history stays bounded, total access counter retained, device/pipe/FIFO state unchanged')
