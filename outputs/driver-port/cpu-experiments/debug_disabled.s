.syntax unified
.thumb
.text
.global l800_debug_disabled
.thumb_func
l800_debug_disabled:
 mrc p15,0,r0,c13,c0,4
 bfc r0,#0,#12
 movs r1,#0
 str.w r1,[r0,#0xa90]
 str.w r1,[r0,#0xa94]
 bx lr
