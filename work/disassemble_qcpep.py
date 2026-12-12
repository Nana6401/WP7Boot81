"""Bounded read-only donor instruction slices, independent of guest execution."""
import sys,argparse
sys.path.insert(0,'work/analysis-deps')
import pefile
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base',type=lambda x:int(x,0),default=0x85c3a000,help='Actual loaded base for this CPU; default is the historical run base')
parser.add_argument('slices',nargs='+',metavar='RVA:SIZE')
options=parser.parse_args()
if not 0<=options.base<=0x100000000-p.OPTIONAL_HEADER.SizeOfImage:parser.error('Image base exceeds ARM32')
for arg in options.slices:
 try:rva,size=(int(x,0) for x in arg.split(':'))
 except ValueError:parser.error('Each slice must be RVA:SIZE')
 if not 0<size<=4096 or rva<0 or rva+size>p.OPTIONAL_HEADER.SizeOfImage:parser.error('Slice exceeds bounded donor image range')
 print('RVA',hex(rva),'display base',hex(options.base))
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(rva,size),options.base+rva):print(hex(i.address),i.mnemonic,i.op_str)
