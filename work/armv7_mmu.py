"""ARMv7 short-descriptor 4 KiB identity tables for the offline prototype.
Not a hardware allocation plan. Callers must reserve and physically back storage.
"""
import struct
L1_BYTES=0x4000
PAGE=0x1000
# Small page, AP=RW/RW, TEX=001/C=B=1 (normal WBWA), shareable.
NORMAL_WBWA=0x47e

def build_identity(ranges,table_base):
    if table_base&0x3fff:raise ValueError('L1 base must be 16 KiB aligned')
    pages=set()
    for start,length in ranges:
        if start<0 or length<=0 or (start|length)&4095 or start+length>1<<32:
            raise ValueError('Invalid ARM32 page range')
        pages.update(range(start,start+length,PAGE))
    sections=sorted({address>>20 for address in pages})
    size=(L1_BYTES+len(sections)*1024+4095)&~4095
    if table_base+size>1<<32:raise ValueError('Translation storage exceeds ARM32')
    data=bytearray(size)
    for index,section in enumerate(sections):
        coarse=L1_BYTES+index*1024
        struct.pack_into('<I',data,section*4,table_base+coarse|1)
        for item in range(256):
            address=(section<<20)|(item<<12)
            if address in pages:struct.pack_into('<I',data,coarse+item*4,address|NORMAL_WBWA)
    return bytes(data),dict(table_base=table_base,storage_bytes=size,mapped_pages=len(pages),coarse_tables=len(sections),page_bytes=PAGE)

def install_cpu(u,table_base):
    u.cpr_write(15,0,2,0,2,0,False,0) # TTBCR.N=0, short descriptors, TTBR0 only
    u.cpr_write(15,0,2,0,0,0,False,table_base)
    u.cpr_write(15,0,2,0,1,0,False,0)
    u.cpr_write(15,0,3,0,0,0,False,1) # Domain 0 client, permissions enforced
    sctlr=u.cpr_read(15,0,1,0,0,0,False)
    sctlr=(sctlr|1|4|(1<<12)|(1<<23))&~((1<<28)|(1<<29)|(1<<25))
    u.cpr_write(15,0,1,0,0,0,False,sctlr)
    u.ctl_flush_tb()
    return sctlr



def debug_translate(u,address):
    """Read-only ARM32 short-descriptor walk for diagnostics, not a CPU bypass.
    Permission enforcement remains with Unicorn's CPU. Reject long descriptors.
    """
    if not 0<=address<1<<32:raise ValueError('Non-ARM32 virtual address')
    if not u.cpr_read(15,0,1,0,0,0,False)&1:return address
    control=u.cpr_read(15,0,2,0,2,0,False)
    if control&(1<<31):raise ValueError('Long descriptors unsupported by diagnostic walker')
    n=control&7
    upper=n and address>>(32-n)
    which=1 if upper else 0
    if control&(1<<(5 if which else 4)):raise ValueError('Translation walk disabled')
    alignment=14 if which else 14-n
    ttbr=u.cpr_read(15,0,2,0,which,0,False)&~((1<<alignment)-1)
    index=(address>>20)&((1<<(12 if which else 12-n))-1)
    first=struct.unpack('<I',u.mem_read(ttbr+index*4,4))[0]
    if first&3==2:
        mask=0xff000000 if first&(1<<18) else 0xfff00000
        return (first&mask)|(address&(~mask&0xffffffff))
    if first&3!=1:raise ValueError('Invalid first-level descriptor')
    second=struct.unpack('<I',u.mem_read((first&0xfffffc00)+((address>>12)&255)*4,4))[0]
    kind=second&3
    if kind==0:raise ValueError('Invalid second-level descriptor')
    mask=0xffff0000 if kind==1 else 0xfffff000
    return (second&mask)|(address&(~mask&0xffffffff))

def debug_read(u,address,size):
    if size<0 or size>0x100000:raise ValueError('Diagnostic read out of bounds')
    data=bytearray()
    while size:
        length=min(size,4096-(address&4095))
        data.extend(u.mem_read(debug_translate(u,address),length))
        address+=length;size-=length
    return bytes(data)
