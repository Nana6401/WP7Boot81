from pathlib import Path
import sys,json,hashlib
root=Path.cwd();sys.path.insert(0,'work/analysis-deps');import pefile
out=root/'outputs/driver-port';out.mkdir(exist_ok=True)
files=[('wp7-sdhc','lumia800-xip/fs/Windows/msm7x00_sdhc.dll'),('wp7-uart','lumia800-imgfs-native/fs/Windows/qualcomm_uart.dll'),('wp7-gpio','lumia800-xip/fs/Windows/gpio.dll'),('wp7-oal','lumia800-xip/fs/Windows/nk.exe'),('wp81-sdbus','lumia520-mainos/Windows/system32/DRIVERS/SDBUS.SYS'),('wp81-uart','lumia520-mainos/Windows/system32/DRIVERS/qcuart8930.sys'),('wp81-gpio','lumia520-mainos/Windows/system32/DRIVERS/qcgpio.sys'),('wp81-hal','lumia520-mainos/Windows/system32/hal.dll')]
records=[]
for label,relative in files:
 path=root/'outputs/extracted'/relative
 try:
  data=path.read_bytes();p=pefile.PE(data=data)
  record=dict(label=label,path=str(path.relative_to(root)),sha256=hashlib.sha256(data).hexdigest(),machine=hex(p.FILE_HEADER.Machine),subsystem=p.OPTIONAL_HEADER.Subsystem,preferred_base=hex(p.OPTIONAL_HEADER.ImageBase),entry_rva=hex(p.OPTIONAL_HEADER.AddressOfEntryPoint),imports=[dict(dll=i.dll.decode(errors='replace'),functions=[x.name.decode(errors='replace') if x.name else '#'+str(x.ordinal) for x in i.imports]) for i in getattr(p,'DIRECTORY_ENTRY_IMPORT',[])],exports=[dict(name=e.name.decode(errors='replace') if e.name else '#'+str(e.ordinal),rva=hex(e.address)) for e in getattr(getattr(p,'DIRECTORY_ENTRY_EXPORT',None),'symbols',[])])
  records.append(record)
  print(label,'subsystem',record['subsystem'],'exports',[e['name'] for e in record['exports']][:25],'imports',[(i['dll'],len(i['functions'])) for i in record['imports']])
 except (OSError,pefile.PEFormatError) as error:records.append(dict(label=label,error=str(error)));print(label,error)
(out/'driver-abi-inventory.json').write_text(json.dumps(records,indent=2))
