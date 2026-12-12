import sys
sys.path.insert(0,'work/analysis-deps');import pefile
for name in ['DALSYSDRIVERS.dll','DALBUSES.dll','DAL0DRIVER.dll','DALConfig.dll','DALSys.dll']:
 p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/'+name)
 print(name,'entry',hex(p.OPTIONAL_HEADER.AddressOfEntryPoint),'exports',[(e.name.decode() if e.name else '#'+str(e.ordinal),hex(e.address)) for e in getattr(p.DIRECTORY_ENTRY_EXPORT,'symbols',[])])
