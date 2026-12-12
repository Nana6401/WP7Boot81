#include "efi_memory_map.h"
#define SUCCESS 0u
#define INVALID 0x80000002u
#define SMALL 0x80000005u
#define UNSUPPORTED 0x80000003u
_Static_assert(sizeof(struct efi_memory_descriptor)==40,"EFI descriptor ABI mismatch");
uint32_t efi_map_init(struct efi_memory_map *m,const struct efi_memory_descriptor *d,uint32_t count) {
    if(!m||!d||!count||count>EFI_MEMORY_MAX_DESCRIPTORS) return INVALID;
    uint64_t end=0;
    for(uint32_t i=0;i<count;i++) {
        if(d[i].type>14||d[i].pad||d[i].virtual_start||!d[i].pages||
           (d[i].physical_start&4095)||d[i].pages>0x100000ULL||
           d[i].physical_start>=0x100000000ULL||d[i].physical_start<end||
           d[i].pages*4096>0x100000000ULL-d[i].physical_start) return INVALID;
        end=d[i].physical_start+d[i].pages*4096;
    }
    for(uint32_t i=0;i<count;i++) m->descriptors[i]=d[i];
    m->count=count;m->key=1;m->exited=0;
    return SUCCESS;
}
uint32_t efi_get_memory_map(const struct efi_memory_map *m,uint32_t *bytes,void *buffer,
                          uint32_t *key,uint32_t *descriptor_size,uint32_t *version) {
    if(!m||!bytes||!key||!descriptor_size||!version||!m->count||m->count>EFI_MEMORY_MAX_DESCRIPTORS) return INVALID;
    if(m->exited) return UNSUPPORTED;
    uint32_t required=m->count*40;
    *descriptor_size=40;*version=1;
    if(*bytes<required) { *bytes=required;return SMALL; }
    if(!buffer) return INVALID;
    uint8_t *out=(uint8_t *)buffer;
    const uint8_t *in=(const uint8_t *)m->descriptors;
    for(uint32_t i=0;i<required;i++) out[i]=in[i];
    *bytes=required;*key=m->key;
    return SUCCESS;
}
uint32_t efi_map_exit(struct efi_memory_map *m,uint32_t key) {
    if(!m||m->exited||!m->count||key!=m->key) return INVALID;
    m->exited=1;
    return SUCCESS;
}
uint32_t efi_map_allocate_pages(struct efi_memory_map *m,uint32_t mode,uint32_t type,
                                uint32_t pages,uint64_t *address) {
    if(!m||!address||!pages||pages>0x100000||mode>2||!m->count||m->count>128) return INVALID;
    if(m->exited) return UNSUPPORTED;
    if((type<1||type>6)&&type!=9&&type!=10) return UNSUPPORTED;
    if(mode==2&&(*address&4095)) return INVALID;
    uint64_t bytes=(uint64_t)pages*4096,start=0;
    uint32_t selected=128;
    for(uint32_t i=0;i<m->count;i++) {
        const struct efi_memory_descriptor *d=&m->descriptors[i];
        if(d->type!=7||d->pages<pages) continue;
        uint64_t end=d->physical_start+d->pages*4096,candidate;
        if(mode==2) {
            candidate=*address;
            if((candidate&4095)||candidate<d->physical_start||candidate>end||bytes>end-candidate) continue;
        } else if(mode==1) {
            uint64_t limit=*address>=0xffffffffULL?0x100000000ULL:*address+1;
            if(end>limit) end=limit;
            if(end<bytes) continue;
            candidate=(end-bytes)&~4095ULL;
            if(candidate<d->physical_start) continue;
        } else candidate=d->physical_start;
        if(selected==128||mode==1) { selected=i;start=candidate; }
        if(mode!=1) break;
    }
    if(selected==128) return mode==2?0x8000000eu:0x80000009u;
    struct efi_memory_descriptor old=m->descriptors[selected];
    uint64_t old_end=old.physical_start+old.pages*4096;
    uint32_t before=start>old.physical_start,after=start+bytes<old_end,extra=before+after;
    if(m->count+extra>128) return 0x80000009u;
    for(uint32_t j=m->count;j>selected+1;j--) m->descriptors[j+extra-1]=m->descriptors[j-1];
    uint32_t index=selected;
    if(before) { m->descriptors[index]=old;m->descriptors[index++].pages=(start-old.physical_start)/4096; }
    m->descriptors[index]=old;
    m->descriptors[index].type=type;m->descriptors[index].physical_start=start;
    m->descriptors[index].pages=pages;
    if(type==5||type==6) m->descriptors[index].attributes|=0x8000000000000000ULL;
    index++;
    if(after) { m->descriptors[index]=old;m->descriptors[index].physical_start=start+bytes;m->descriptors[index].pages=(old_end-start-bytes)/4096; }
    m->count+=extra;
    m->key++;if(!m->key) m->key=1;
    *address=start;
    return SUCCESS;
}
uint32_t efi_map_release_pages(struct efi_memory_map *m,uint64_t start,uint32_t pages) {
    if(!m||!m->count||m->count>128||!pages||(start&4095)||pages>0x100000) return INVALID;
    if(m->exited) return UNSUPPORTED;
    uint64_t bytes=(uint64_t)pages*4096;
    if(start>=0x100000000ULL||bytes>0x100000000ULL-start) return INVALID;
    uint32_t selected=128;
    for(uint32_t i=0;i<m->count;i++) {
        const struct efi_memory_descriptor *d=&m->descriptors[i];
        uint64_t end=d->physical_start+d->pages*4096;
        if(((d->type>=1&&d->type<=6)||d->type==9||d->type==10)&&start>=d->physical_start&&start<end&&bytes<=end-start) {selected=i;break;}
    }
    if(selected==128) return 0x8000000eu;
    struct efi_memory_descriptor old=m->descriptors[selected];
    uint64_t end=old.physical_start+old.pages*4096;
    uint32_t before=start>old.physical_start,after=start+bytes<end,extra=before+after;
    if(m->count+extra>128) return 0x80000009u;
    for(uint32_t j=m->count;j>selected+1;j--) m->descriptors[j+extra-1]=m->descriptors[j-1];
    uint32_t index=selected;
    if(before) {m->descriptors[index]=old;m->descriptors[index++].pages=(start-old.physical_start)/4096;}
    m->descriptors[index]=old;m->descriptors[index].type=7;
    m->descriptors[index].physical_start=start;m->descriptors[index].pages=pages;
    m->descriptors[index++].attributes&=~0x8000000000000000ULL;
    if(after) {m->descriptors[index]=old;m->descriptors[index].physical_start=start+bytes;m->descriptors[index].pages=(end-start-bytes)/4096;}
    m->count+=extra;
    for(uint32_t i=0;i+1<m->count;) {
        struct efi_memory_descriptor *a=&m->descriptors[i],*b=&m->descriptors[i+1];
        if(a->type==7&&b->type==7&&a->attributes==b->attributes&&a->physical_start+a->pages*4096==b->physical_start) {
            a->pages+=b->pages;
            for(uint32_t j=i+1;j+1<m->count;j++) m->descriptors[j]=m->descriptors[j+1];
            m->count--;
        } else i++;
    }
    m->key++;if(!m->key)m->key=1;
    return SUCCESS;
}
