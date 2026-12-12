from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();s=s.replace("out['instruction_budget']=", """out['mapped_pe_images']=[]
for allocation,pages in page_allocations.items():
    head=bytes(u.mem_read(allocation,min(pages*4096,4096)))
    if head[:2]==b'MZ':
        pe_offset=struct.unpack_from('<I',head,60)[0]
        if pe_offset+96<=len(head) and head[pe_offset:pe_offset+4]==b'PE\\0\\0':
            out['mapped_pe_images'].append(dict(base=hex(allocation),entry_rva=hex(struct.unpack_from('<I',head,pe_offset+40)[0]),preferred_base=hex(struct.unpack_from('<I',head,pe_offset+52)[0]),image_size=struct.unpack_from('<I',head,pe_offset+80)[0]))
out['instruction_budget']=""")
p.write_text(s)
