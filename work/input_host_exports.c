#include "../outputs/bootloader/port-src/efi_input_queue.h"
int input_dll_entry(void *a,unsigned long b,void *c) {(void)a;(void)b;(void)c;return 1;}
__declspec(dllexport) uint32_t reset(struct efi_input_queue *q){return efi_input_reset(q);}
__declspec(dllexport) uint32_t push(struct efi_input_queue *q,const struct efi_key_data *k){return efi_input_push(q,k);}
__declspec(dllexport) uint32_t read_ex(struct efi_input_queue *q,struct efi_key_data *k){return efi_input_read_ex(q,k);}
__declspec(dllexport) uint32_t read_basic(struct efi_input_queue *q,struct efi_input_key *k){return efi_input_read_basic(q,k);}
__declspec(dllexport) uint32_t set_state(struct efi_input_queue *q,uint8_t s){return efi_input_set_state(q,s);}
