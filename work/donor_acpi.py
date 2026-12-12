"""Offline installation image for donor ACPI; not a Lumia 800 hardware description."""
from pathlib import Path
import struct,hashlib

def checksum(table):
 table=bytearray(table);table[9]=0;table[9]=(-sum(table))&255;return bytes(table)
def header(signature,body,revision=1):
 table=bytearray(struct.pack('<4sIBB6s8sI4sI',signature,36+len(body),revision,0,b'CODEX ',b'OFFLINE ',1,b'CDX ',1)+body)
 return checksum(table)
def single_cpu_madt(raw):
 if raw[:4]!=b'APIC' or len(raw)<44 or struct.unpack_from('<I',raw,4)[0]!=len(raw):raise ValueError('Invalid MADT')
 kept=[];processors=[];offset=44
 while offset<len(raw):
  if offset+2>len(raw):raise ValueError('Truncated MADT record')
  kind,length=raw[offset:offset+2]
  if length<2 or offset+length>len(raw):raise ValueError('Invalid MADT record length')
  record=raw[offset:offset+length]
  if kind==11:
   if length<40:raise ValueError('Truncated ARM GICC record')
   interface,uid,flags,parking,irq=struct.unpack_from('<IIIII',record,4)
   parked=struct.unpack_from('<Q',record,24)[0]
   processors.append(dict(interface=interface,uid=uid,enabled=bool(flags&1),parking_version=parking,parked_address=hex(parked)))
   if interface==0 and uid==0 and flags&1:kept.append(record)
  else:kept.append(record)
  offset+=length
 if sum(p['interface']==0 and p['uid']==0 and p['enabled'] for p in processors)!=1:raise ValueError('Expected one enabled donor boot CPU')
 result=bytearray(raw[:44]+b''.join(kept));struct.pack_into('<I',result,4,len(result))
 return checksum(result),dict(scope='Single emulated boot CPU; donor peripheral descriptions retained, not final Lumia 800 ACPI',source_processors=processors,installed_interfaces=[0],removed_interfaces=[p['interface'] for p in processors if p['interface']!=0 or p['uid']!=0 or not p['enabled']])

def build_donor_acpi(folder,base=0x03200000,nvs=0x03220000,single_cpu=False):
 folder=Path(folder);data=bytearray(0x20000);cursor=0x1000;records=[];addresses={};contents={}
 topology=None
 # Retain hardware/AML bytes. Only firmware-installed pointers/checksums are finalized.
 names=['dsdt.aml','ssdt.aml','facp.acp','madt.acp','csrt.acp','dbg2.acp']
 for name in names:
  source=(folder/name).read_bytes();raw=source;assert len(raw)>=36 and struct.unpack_from('<I',raw,4)[0]==len(raw)
  if single_cpu and name=='madt.acp':raw,topology=single_cpu_madt(raw)
  cursor=(cursor+15)&~15;assert cursor+len(raw)<=len(data)
  addresses[name]=base+cursor;contents[name]=bytearray(raw);records.append(dict(file=name,address=hex(base+cursor),length=len(raw),source_sha256=hashlib.sha256(source).hexdigest(),source_checksum_ok=sum(source)%256==0));cursor+=len(raw)
 facs=(folder/'facs.acp').read_bytes();assert facs[:4]==b'FACS' and len(facs)==64
 fadt=contents['facp.acp'];assert len(fadt)>=148
 struct.pack_into('<II',fadt,36,nvs,addresses['dsdt.aml']);struct.pack_into('<QQ',fadt,132,nvs,addresses['dsdt.aml'])
 for name,raw in contents.items():
  table=checksum(raw);at=addresses[name]-base;data[at:at+len(table)]=table
 entries=[addresses[n] for n in names if n!='dsdt.aml']
 rsdt=header(b'RSDT',struct.pack('<%dI'%len(entries),*entries));xsdt=header(b'XSDT',struct.pack('<%dQ'%len(entries),*entries))
 data[0x100:0x100+len(rsdt)]=rsdt;data[0x200:0x200+len(xsdt)]=xsdt
 rsdp=bytearray(struct.pack('<8sB6sBI',b'RSD PTR ',0,b'CODEX ',2,base+0x100)+struct.pack('<IQB3s',36,base+0x200,0,b'\0'*3))
 rsdp[8]=(-sum(rsdp[:20]))&255;rsdp[32]=(-sum(rsdp))&255;data[:36]=rsdp
 used=(cursor+4095)&~4095
 report=dict(scope='Donor Lumia 520 ACPI tables for offline firmware-handoff control; not Lumia 800 hardware compatibility',rsdp=hex(base),rsdt=hex(base+0x100),xsdt=hex(base+0x200),bytes=used,facs_nvs=hex(nvs),tables=records,omitted_optional_tables=['BGRT','FPDT','TPM2','WDAT'],advertised_cpus='Original donor MADT retained; not a measured emulator/phone topology')
 if single_cpu:report.update(advertised_cpus='One boot CPU, matching the single-vCPU control',cpu_topology=topology)
 return bytes(data[:used]),facs,report
