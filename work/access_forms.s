.syntax unified
.text
.thumb
.global str_imm
.type str_imm,%function
.thumb_func
str_imm:
 str.n r3,[r0,#4]
 bx lr
.size str_imm,.-str_imm
.global ldr_imm
.type ldr_imm,%function
.thumb_func
ldr_imm:
 ldr.n r3,[r0,#4]
 bx lr
.size ldr_imm,.-ldr_imm
.global strb_imm
.type strb_imm,%function
.thumb_func
strb_imm:
 strb.n r3,[r0,#4]
 bx lr
.size strb_imm,.-strb_imm
.global ldrb_imm
.type ldrb_imm,%function
.thumb_func
ldrb_imm:
 ldrb.n r3,[r0,#4]
 bx lr
.size ldrb_imm,.-ldrb_imm
.global strh_imm
.type strh_imm,%function
.thumb_func
strh_imm:
 strh.n r3,[r0,#4]
 bx lr
.size strh_imm,.-strh_imm
.global ldrh_imm
.type ldrh_imm,%function
.thumb_func
ldrh_imm:
 ldrh.n r3,[r0,#4]
 bx lr
.size ldrh_imm,.-ldrh_imm
.global str_reg
.type str_reg,%function
.thumb_func
str_reg:
 str.n r3,[r0,r2]
 bx lr
.size str_reg,.-str_reg
.global strh_reg
.type strh_reg,%function
.thumb_func
strh_reg:
 strh.n r3,[r0,r2]
 bx lr
.size strh_reg,.-strh_reg
.global strb_reg
.type strb_reg,%function
.thumb_func
strb_reg:
 strb.n r3,[r0,r2]
 bx lr
.size strb_reg,.-strb_reg
.global ldrsb_reg
.type ldrsb_reg,%function
.thumb_func
ldrsb_reg:
 ldrsb.n r3,[r0,r2]
 bx lr
.size ldrsb_reg,.-ldrsb_reg
.global ldr_reg
.type ldr_reg,%function
.thumb_func
ldr_reg:
 ldr.n r3,[r0,r2]
 bx lr
.size ldr_reg,.-ldr_reg
.global ldrh_reg
.type ldrh_reg,%function
.thumb_func
ldrh_reg:
 ldrh.n r3,[r0,r2]
 bx lr
.size ldrh_reg,.-ldrh_reg
.global ldrb_reg
.type ldrb_reg,%function
.thumb_func
ldrb_reg:
 ldrb.n r3,[r0,r2]
 bx lr
.size ldrb_reg,.-ldrb_reg
.global ldrsh_reg
.type ldrsh_reg,%function
.thumb_func
ldrsh_reg:
 ldrsh.n r3,[r0,r2]
 bx lr
.size ldrsh_reg,.-ldrsh_reg
.global str_wide
.type str_wide,%function
.thumb_func
str_wide:
 str.w r3,[r0,#4]
 bx lr
.size str_wide,.-str_wide
.global ldr_wide
.type ldr_wide,%function
.thumb_func
ldr_wide:
 ldr.w r3,[r0,#4]
 bx lr
.size ldr_wide,.-ldr_wide
.global strb_wide
.type strb_wide,%function
.thumb_func
strb_wide:
 strb.w r3,[r0,#4]
 bx lr
.size strb_wide,.-strb_wide
.global ldrb_wide
.type ldrb_wide,%function
.thumb_func
ldrb_wide:
 ldrb.w r3,[r0,#4]
 bx lr
.size ldrb_wide,.-ldrb_wide
.global strh_wide
.type strh_wide,%function
.thumb_func
strh_wide:
 strh.w r3,[r0,#4]
 bx lr
.size strh_wide,.-strh_wide
.global ldrh_wide
.type ldrh_wide,%function
.thumb_func
ldrh_wide:
 ldrh.w r3,[r0,#4]
 bx lr
.size ldrh_wide,.-ldrh_wide
.global ldrsb_wide
.type ldrsb_wide,%function
.thumb_func
ldrsb_wide:
 ldrsb.w r3,[r0,#4]
 bx lr
.size ldrsb_wide,.-ldrsb_wide
.global ldrsh_wide
.type ldrsh_wide,%function
.thumb_func
ldrsh_wide:
 ldrsh.w r3,[r0,#4]
 bx lr
.size ldrsh_wide,.-ldrsh_wide
.global str_wide_reg
.type str_wide_reg,%function
.thumb_func
str_wide_reg:
 str.w r3,[r0,r2,lsl #2]
 bx lr
.size str_wide_reg,.-str_wide_reg
.global ldr_wide_reg
.type ldr_wide_reg,%function
.thumb_func
ldr_wide_reg:
 ldr.w r3,[r0,r2,lsl #2]
 bx lr
.size ldr_wide_reg,.-ldr_wide_reg
.global strb_wide_reg
.type strb_wide_reg,%function
.thumb_func
strb_wide_reg:
 strb.w r3,[r0,r2,lsl #2]
 bx lr
.size strb_wide_reg,.-strb_wide_reg
.global ldrb_wide_reg
.type ldrb_wide_reg,%function
.thumb_func
ldrb_wide_reg:
 ldrb.w r3,[r0,r2,lsl #2]
 bx lr
.size ldrb_wide_reg,.-ldrb_wide_reg
.global strh_wide_reg
.type strh_wide_reg,%function
.thumb_func
strh_wide_reg:
 strh.w r3,[r0,r2,lsl #2]
 bx lr
.size strh_wide_reg,.-strh_wide_reg
.global ldrh_wide_reg
.type ldrh_wide_reg,%function
.thumb_func
ldrh_wide_reg:
 ldrh.w r3,[r0,r2,lsl #2]
 bx lr
.size ldrh_wide_reg,.-ldrh_wide_reg
.global ldrsb_wide_reg
.type ldrsb_wide_reg,%function
.thumb_func
ldrsb_wide_reg:
 ldrsb.w r3,[r0,r2,lsl #2]
 bx lr
.size ldrsb_wide_reg,.-ldrsb_wide_reg
.global ldrsh_wide_reg
.type ldrsh_wide_reg,%function
.thumb_func
ldrsh_wide_reg:
 ldrsh.w r3,[r0,r2,lsl #2]
 bx lr
.size ldrsh_wide_reg,.-ldrsh_wide_reg
.global str_observed
.type str_observed,%function
.thumb_func
str_observed:
 str.w r7,[r3,r5,lsl #3]
 bx lr
.size str_observed,.-str_observed
