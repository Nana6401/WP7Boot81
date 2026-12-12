import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia800-imgfs-native/fs/Windows/qualcomm_uart.dll');base=p.OPTIONAL_HEADER.ImageBase
cfg=json.loads(Path('outputs/driver-port/uart/legacy-init-cfg.json').read_text())
for c in cfg['calls']:
 address=int(c['caller_rva'],16)
 if 0x5a78<=address<=0x5db6:print(c)
for x in cfg['literals']:
 address=int(x['instruction_rva'],16)
 if 0x5a78<=address<=0x5db6:print(x)
