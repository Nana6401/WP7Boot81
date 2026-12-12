#ifndef EFI_INPUT_QUEUE_H
#define EFI_INPUT_QUEUE_H
#include <stdint.h>
#define EFI_INPUT_QUEUE_CAPACITY 16
struct efi_input_key { uint16_t scan_code,unicode_char; };
struct efi_key_data {
    struct efi_input_key key;
    uint32_t shift_state;
    uint8_t toggle_state,pad[3];
};
struct efi_input_queue {
    uint32_t head,count,toggle_state;
    struct efi_key_data keys[EFI_INPUT_QUEUE_CAPACITY];
};
/* Backend-neutral queue, not a Lumia keypad driver. The firmware adapter must
 * supply real event handling and key translation before physical integration. */
uint32_t efi_input_reset(struct efi_input_queue *);
uint32_t efi_input_push(struct efi_input_queue *,const struct efi_key_data *);
uint32_t efi_input_read_ex(struct efi_input_queue *,struct efi_key_data *);
uint32_t efi_input_read_basic(struct efi_input_queue *,struct efi_input_key *);
uint32_t efi_input_set_state(struct efi_input_queue *,uint8_t toggle_state);
#endif
