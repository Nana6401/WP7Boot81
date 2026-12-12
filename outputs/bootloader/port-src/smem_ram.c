#include "smem_ram.h"
static uint32_t read32(const uint8_t *p) {
    return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static int bounds(size_t at,size_t length,size_t total) { return at<=total&&length<=total-at; }
int smem_ram_capture(const volatile void *window,size_t window_size,void *output,size_t capacity) {
    const size_t allocation_entry=0xd0u+402u*16u;
    const volatile uint32_t *words=(const volatile uint32_t *)window;
    uint32_t *dest=(uint32_t *)output;
    uint32_t allocated,offset,size;
    if(!window||!output||((uintptr_t)window&3)||((uintptr_t)output&3)||
       capacity<SMEM_RAM_TABLE_BYTES||!bounds(allocation_entry,16,window_size)) return SMEM_RAM_BOUNDS;
    /* The private output cannot overlap the source window. */
    uintptr_t a=(uintptr_t)window,b=(uintptr_t)output;
    if(a<=b ? b-a<window_size : a-b<SMEM_RAM_TABLE_BYTES) return SMEM_RAM_BOUNDS;
    size_t entry=allocation_entry/4;
    allocated=words[entry];offset=words[entry+1];size=words[entry+2];
    if(!allocated) return SMEM_RAM_UNAVAILABLE;
    if((offset&3)||size!=SMEM_RAM_TABLE_BYTES||!bounds(offset,size,window_size)) return SMEM_RAM_FORMAT;
    for(size_t i=0;i<SMEM_RAM_TABLE_BYTES/4;i++) dest[i]=words[offset/4+i];
    /* Detect changes without taking a lock or writing shared state. This is a
     * consistency check, not an atomic snapshot guarantee against concurrent writers. */
    for(size_t i=0;i<SMEM_RAM_TABLE_BYTES/4;i++)
        if(dest[i]!=words[offset/4+i]) return SMEM_RAM_UNSTABLE;
    if(words[entry]!=allocated||words[entry+1]!=offset||words[entry+2]!=size) return SMEM_RAM_UNSTABLE;
    if(dest[0]!=0x9da5e0a8u||dest[1]!=0xaf9ec4e2u) return SMEM_RAM_FORMAT;
    return SMEM_RAM_OK;
}
int smem_ram_parse(const void *table,size_t size,struct smem_ram_inventory *inventory) {
    const uint8_t *s=(const uint8_t *)table;
    if(!s||!inventory||size!=SMEM_RAM_TABLE_BYTES) return SMEM_RAM_BOUNDS;
    if(read32(s)!=0x9da5e0a8u||read32(s+4)!=0xaf9ec4e2u||read32(s+16)>32) return SMEM_RAM_FORMAT;
    inventory->version=read32(s+8);inventory->count=read32(s+16);
    for(uint32_t i=0;i<inventory->count;i++) {
        const uint8_t *p=s+20+i*56;
        struct smem_ram_region *r=&inventory->regions[i];
        for(unsigned j=0;j<16;j++) r->name[j]=(char)p[j];
        r->name[16]=0;
        r->start=read32(p+16);r->size=read32(p+20);
        r->attribute=read32(p+24);r->category=read32(p+28);
        r->domain=read32(p+32);r->type=read32(p+36);
        if(!r->size||(uint64_t)r->start+r->size>0x100000000ULL) return SMEM_RAM_FORMAT;
        /* Match the LK apps predicate; boot-region memory is not reclaimed.
         * Unknown categories are not candidates. Overlaps require later ownership resolution. */
        r->apps_candidate=(r->attribute==1&&r->domain==1&&r->type==5&&
                           (r->category<=4||(r->category>=6&&r->category<=9)||r->category==14));
    }
    return SMEM_RAM_OK;
}
