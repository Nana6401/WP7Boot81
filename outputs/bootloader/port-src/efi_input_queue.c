#include "efi_input_queue.h"
#define INVALID 0x80000002u
#define UNSUPPORTED 0x80000003u
#define NOT_READY 0x80000006u
#define FULL 0x80000009u
_Static_assert(sizeof(struct efi_key_data)==12,"EFI key-data ABI mismatch");
uint32_t efi_input_reset(struct efi_input_queue *q) {
    if(!q) return INVALID;
    q->head=0;q->count=0;q->toggle_state=0x80;
    return 0;
}
uint32_t efi_input_push(struct efi_input_queue *q,const struct efi_key_data *key) {
    if(!q||!key||q->head>=16||q->count>16) return INVALID;
    if(q->count==16) return FULL;
    uint32_t tail=(q->head+q->count)%16;
    q->keys[tail]=*key;
    q->keys[tail].pad[0]=q->keys[tail].pad[1]=q->keys[tail].pad[2]=0;
    q->count++;
    return 0;
}
uint32_t efi_input_read_ex(struct efi_input_queue *q,struct efi_key_data *key) {
    if(!q||!key||q->head>=16||q->count>16) return INVALID;
    if(!q->count) return NOT_READY;
    *key=q->keys[q->head];q->head=(q->head+1)%16;q->count--;
    return 0;
}
uint32_t efi_input_read_basic(struct efi_input_queue *q,struct efi_input_key *key) {
    if(!q||!key||q->head>=16||q->count>16) return INVALID;
    if(!q->count) return NOT_READY;
    *key=q->keys[q->head].key;q->head=(q->head+1)%16;q->count--;
    return 0;
}
uint32_t efi_input_set_state(struct efi_input_queue *q,uint8_t state) {
    if(!q) return INVALID;
    if(!(state&0x80)||(state&~0xc7u)) return UNSUPPORTED;
    q->toggle_state=state;
    return 0;
}
