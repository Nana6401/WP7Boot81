.syntax unified
.thumb
.text
.global conditional_tlbi
.thumb_func
conditional_tlbi:
 cmp r0,#0
 it eq
 mcreq p15,0,r3,c8,c3,3
 movs r4,#7
 bx lr
