#include "pe32_arm.h"

static uint16_t r16(const uint8_t *p) { return (uint16_t)(p[0]|((uint16_t)p[1]<<8)); }
static uint32_t r32(const uint8_t *p) { return (uint32_t)r16(p)|((uint32_t)r16(p+2)<<16); }
static void w16(uint8_t *p,uint16_t v) { p[0]=(uint8_t)v; p[1]=(uint8_t)(v>>8); }
static void w32(uint8_t *p,uint32_t v) { w16(p,(uint16_t)v); w16(p+2,(uint16_t)(v>>16)); }
static int fits(size_t start,size_t length,size_t total) { return start<=total && length<=total-start; }
static int overlaps(size_t a,size_t n,size_t b,size_t m) { return n && m && (a<=b ? b-a<n : a-b<m); }
static void copy(uint8_t *d,const uint8_t *s,size_t n) { while(n--) *d++=*s++; }
static uint16_t mov_imm(const uint8_t *p) {
    uint16_t a=r16(p), b=r16(p+2);
    return (uint16_t)(((a&15)<<12)|((a&0x400)<<1)|((b&0x7000)>>4)|(b&255));
}
static void mov_set(uint8_t *p,uint16_t v) {
    w16(p,(uint16_t)((r16(p)&~0x040f)|((v>>12)&15)|((v>>1)&0x400)));
    w16(p+2,(uint16_t)((r16(p+2)&~0x70ff)|((v<<4)&0x7000)|(v&255)));
}

int pe32_arm_map(const void *file,size_t file_size,void *destination,
                size_t capacity,uint32_t load_address,struct pe32_arm_result *result) {
    const uint8_t *s=(const uint8_t *)file;
    uint8_t *d=(uint8_t *)destination;
    size_t pe,opt,section_table;
    uint32_t image_size,headers,preferred,entry,reloc,reloc_size,delta;
    uint16_t sections,opt_size,machine;
    uint32_t highlow=0,thumb=0;
    int executable_entry=0;
    if(!s||!d||!result||file_size<64) return PE32_BAD_HEADER;
    if(load_address&4095) return PE32_BOUNDS;
    if(overlaps((uintptr_t)s,file_size,(uintptr_t)d,capacity)) return PE32_BOUNDS;
    if(r16(s)!=0x5a4d) return PE32_BAD_HEADER;
    pe=r32(s+0x3c);
    if(!fits(pe,24,file_size)||r32(s+pe)!=0x4550) return PE32_BAD_HEADER;
    machine=r16(s+pe+4); sections=r16(s+pe+6); opt_size=r16(s+pe+20);
    opt=pe+24;
    if(opt_size<144||!fits(opt,opt_size,file_size)||r16(s+opt)!=0x10b) return PE32_BAD_HEADER;
    if((machine!=0x1c2&&machine!=0x1c4)||r16(s+opt+68)!=10) return PE32_UNSUPPORTED;
    if(r32(s+opt+92)<6) return PE32_BAD_HEADER;
    /* No imported-symbol resolver or TLS initialization is provided. */
    if(r32(s+opt+104)||r32(s+opt+108)) return PE32_UNSUPPORTED;
    if(r32(s+opt+92)>9) {
        if(opt_size<176) return PE32_BAD_HEADER;
        if(r32(s+opt+168)||r32(s+opt+172)) return PE32_UNSUPPORTED;
    }
    image_size=r32(s+opt+56); headers=r32(s+opt+60);
    entry=r32(s+opt+16); preferred=r32(s+opt+28);
    reloc=r32(s+opt+136); reloc_size=r32(s+opt+140);
    section_table=opt+opt_size;
    if(!sections||sections>96||!fits(section_table,(size_t)sections*40,file_size)) return PE32_BAD_HEADER;
    if(!image_size||image_size>capacity||!headers||headers>image_size||headers>file_size) return PE32_BOUNDS;
    if(section_table+(size_t)sections*40>headers) return PE32_BAD_HEADER;
    if(entry>=image_size||image_size-1>UINT32_MAX-load_address) return PE32_BOUNDS;
    if(!(entry&1)&&(entry&3)) return PE32_BAD_HEADER;
    if(!fits(reloc,reloc_size,image_size)) return PE32_BOUNDS;
    /* Validate section extents before touching the destination. */
    for(unsigned i=0;i<sections;i++) {
        const uint8_t *sec=s+section_table+i*40;
        uint32_t vs=r32(sec+8),va=r32(sec+12),raw=r32(sec+16),off=r32(sec+20);
        uint32_t extent=vs>raw?vs:raw;
        if(!fits(va,extent,image_size)||!fits(off,raw,file_size)||overlaps(va,extent,0,headers)) return PE32_BOUNDS;
        uint32_t instruction=entry&~1u;
        uint32_t instruction_bytes=(entry&1)?2u:4u;
        if((r32(sec+36)&0x20000000u)&&instruction>=va&&
           fits(instruction-va,instruction_bytes,raw)&&fits(instruction-va,instruction_bytes,extent)) executable_entry=1;
        for(unsigned j=0;j<i;j++) {
            const uint8_t *prev=s+section_table+j*40;
            uint32_t pv=r32(prev+8),pr=r32(prev+16),pn=pv>pr?pv:pr;
            if(overlaps(va,extent,r32(prev+12),pn)) return PE32_BAD_HEADER;
        }
    }
    if(!executable_entry) return PE32_BAD_HEADER;
    for(size_t i=0;i<image_size;i++) d[i]=0;
    copy(d,s,headers);
    for(unsigned i=0;i<sections;i++) {
        const uint8_t *sec=s+section_table+i*40;
        copy(d+r32(sec+12),s+r32(sec+20),r32(sec+16));
    }
    delta=load_address-preferred;
    if(delta&&!reloc_size) return PE32_BAD_RELOCATION;
    for(uint32_t consumed=0;consumed<reloc_size;) {
        uint32_t block,page;
        if(reloc_size-consumed<8) return PE32_BAD_RELOCATION;
        page=r32(d+reloc+consumed); block=r32(d+reloc+consumed+4);
        if(block<8||block>reloc_size-consumed||(block&1)) return PE32_BAD_RELOCATION;
        for(uint32_t j=8;j<block;j+=2) {
            uint16_t item=r16(d+reloc+consumed+j);
            unsigned type=item>>12;
            uint32_t offset=item&4095,target;
            if(!type) continue;
            if(page>UINT32_MAX-offset) return PE32_BAD_RELOCATION;
            target=page+offset;
            size_t width=type==3?4:type==7?8:0;
            if(!width) return PE32_UNSUPPORTED;
            if(!fits(target,width,image_size)||overlaps(target,width,reloc,reloc_size)) return PE32_BAD_RELOCATION;
            if(type==3) { w32(d+target,r32(d+target)+delta); highlow++; }
            else {
                uint8_t *p=d+target;
                if((r16(p)&0xfbf0)!=0xf240||(r16(p+4)&0xfbf0)!=0xf2c0||
                   (r16(p+2)&0x8000)||(r16(p+6)&0x8000)||
                   ((r16(p+2)^r16(p+6))&0x0f00)) return PE32_BAD_RELOCATION;
                uint32_t value=(uint32_t)mov_imm(p)|((uint32_t)mov_imm(p+4)<<16);
                value+=delta;
                mov_set(p,(uint16_t)value); mov_set(p+4,(uint16_t)(value>>16)); thumb++;
            }
        }
        consumed+=block;
    }
    result->image_size=image_size; result->preferred_base=preferred;
    result->entry_address=load_address+entry;
    result->highlow_count=highlow; result->thumb_mov32_count=thumb;
    return PE32_OK;
}
