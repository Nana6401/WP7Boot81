/* Host-only faithful block accounting. No guest register/memory writes. */
#include <stdint.h>
#include <stdlib.h>
#define API __declspec(dllexport)
#define CAP (1u<<20)
typedef int (*reg_fn)(void *,int,void *);
typedef int (*ctl_fn)(void *,uint32_t,...);
typedef int (*stop_fn)(void *);
typedef int (*poll_fn)(void *);
typedef struct {uint64_t pc;uint16_t count,size;} Tb;
typedef struct {uint64_t pc;uint32_t size,count;uint8_t thumb,used;} Entry;
typedef struct {
 uint64_t estimate,target,poll_blocks,ns,fraction,instructions,wait_advances,hz;
 uint64_t ring_pos,ring_count,ring[64],entries;
 uint32_t error,error_detail;
} Header;
typedef struct {
 Header h;reg_fn reg;ctl_fn ctl;stop_fn stop;poll_fn poll;
 int cpsr_id;uint32_t ctl_code;Entry *cache;
} Observer;
API Observer *block_new(reg_fn r,ctl_fn c,stop_fn s,poll_fn p,int cpsr,uint32_t ctl) {
 Observer *o=calloc(1,sizeof(*o));if(!o)return NULL;
 o->cache=calloc(CAP,sizeof(Entry));if(!o->cache){free(o);return NULL;}
 o->reg=r;o->ctl=c;o->stop=s;o->poll=p;o->cpsr_id=cpsr;o->ctl_code=ctl;return o;
}
API void block_free(Observer *o){if(o){free(o->cache);free(o);}}
static Entry *slot(Observer *o,uint64_t pc,uint32_t size,uint8_t thumb){
 uint64_t h=((pc>>1)*11400714819323198485ull)^((uint64_t)size<<17)^thumb;
 for(uint32_t n=0;n<CAP;n++){
  Entry *e=&o->cache[(h+n)&(CAP-1)];
  if(!e->used || (e->pc==pc && e->size==size && e->thumb==thumb))return e;
 }return NULL;
}
API int block_seed(Observer *o,uint64_t pc,uint32_t size,int thumb,uint32_t count){
 Entry *e=slot(o,pc,size,!!thumb);if(!e)return 1;
 if(!e->used)o->h.entries++;
 *e=(Entry){.pc=pc,.size=size,.count=count,.thumb=!!thumb,.used=1};return 0;
}
API void block_callback(void *uc,uint64_t pc,uint32_t size,void *data){
 Observer *o=data;Header *h=&o->h;
 if(h->error){o->stop(uc);return;}
 if(h->estimate>=h->target){h->error=1;o->stop(uc);return;}
 h->ring[h->ring_pos++%64]=pc;if(h->ring_count<64)h->ring_count++;
 h->poll_blocks++;
 if(h->poll_blocks%32==0 && o->poll(data))return;
 uint32_t cpsr=0;int err=o->reg(uc,o->cpsr_id,&cpsr);
 if(err){h->error=2;h->error_detail=err;o->stop(uc);return;}
 uint8_t thumb=!!(cpsr&32);Entry *e=slot(o,pc,size,thumb);
 if(!e){h->error=3;o->stop(uc);return;}
 if(!e->used){
  Tb tb={0};err=o->ctl(uc,o->ctl_code,pc,&tb);
  if(err){h->error=4;h->error_detail=err;o->stop(uc);return;}
  uint32_t count=(tb.pc==pc && tb.size==size)?tb.count:(thumb?(size+1)/2:(size+3)/4);
  if(tb.pc!=pc || tb.size!=size){if(!count)count=1;}
  *e=(Entry){.pc=pc,.size=size,.count=count,.thumb=thumb,.used=1};h->entries++;
 }
 h->estimate+=e->count;
 uint64_t numerator=(uint64_t)e->count*1000000000ull+h->fraction;
 h->ns+=numerator/h->hz;h->fraction=numerator%h->hz;h->instructions+=e->count;
}
