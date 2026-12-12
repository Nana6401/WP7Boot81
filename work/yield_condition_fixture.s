.syntax unified
.text
.thumb
.thumb_func
entry:
 subs r0,#1
 yield
 bne entry
 movs r1,#0x33
 bx lr
