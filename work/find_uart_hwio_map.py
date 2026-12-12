from pathlib import Path
import sys,re,struct,json
sys.path.insert(0,'work/analysis-deps');import pefile
path=Path('outputs/extracted/lumia800-xip/fs/Windows/DALSYSDRIVERS.dll');data=path.read_bytes();p=pefile.PE(data=data);base=p.OPTIONAL_HEADER.ImageBase;results=[]
for label in [b'UART1DM\0',b'UART2DM\0',b'UART1\0',b'UART2\0']:
 offset=data.find(label);rva=p.get_rva_from_offset(offset);pointer=base+rva;print(label,'strVA',hex(pointer))
 for m in re.finditer(re.escape(struct.pack('<I',pointer)),data):
  off=m.start();begin=max(0,off-16);raw=data[begin:off+48];words=[hex(x) for x in struct.unpack('<'+'I'*(len(raw)//4),raw[:len(raw)//4*4])]
  record=dict(name=label.decode().rstrip('\0'),string_rva=hex(rva),reference_file_offset=hex(off),reference_rva=hex(p.get_rva_from_offset(off)),words_from_minus16=words);results.append(record);print(record)
Path('outputs/driver-port/uart/dal-hwio-table-candidates.json').write_text(json.dumps(results,indent=2))
