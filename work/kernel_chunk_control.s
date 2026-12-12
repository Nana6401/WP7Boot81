.syntax unified
.thumb
.text
.global chunk_control
.thumb_func
chunk_control:
 movs r0,#0
loop:
 cmp r0,#0
 ite eq
 moveq r2,#1
 movne r2,#2
 adds r0,#1
 cmp r0,#3
 blt loop
 bx lr
