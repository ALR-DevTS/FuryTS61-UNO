.syntax unified
.thumb
push {r3,r4,r5,r6,r7,lr}
mov r4,r0
mov r5,r1
ldrb r2,[r4]
cmp r2,#0x86
beq candidate
cmp r2,#0x85
bne native
ldrb r2,[r4,#1]
cmp r2,#2
blo native
cmp r2,#6
bhi native
bl end_custom
native:
mov r0,r4
mov r1,r5
bl 0x08004ff4
pop {r3,r4,r5,r6,r7,pc}
candidate:
ldrb r2,[r4,#1]
cmp r2,#0x54
bne native
ldrb r2,[r4,#2]
cmp r2,#0x53
bne native
ldrb r2,[r4,#3]
cmp r2,#2
bne native
ldrb r2,[r4,#4]
cmp r2,#0
beq ok
cmp r2,#1
beq begin
cmp r2,#4
beq end
cmp r2,#2
beq check_active
cmp r2,#3
beq check_active
movs r6,#1
b reply
check_active:
ldr r0,flagptr
ldr r1,[r0]
ldr r3,magic
cmp r1,r3
bne inactive
ldr r1,[r0,#4]
ldr r3,cfgptr
ldr r3,[r3]
cmp r1,r3
bne changed
cmp r2,#3
beq commit
ldrb r6,[r4,#5]
ldrb r7,[r4,#6]
cmp r7,#1
blo bounds
cmp r7,#19
bhi bounds
adds r0,r6,r7
cmp r0,#116
bhi bounds
adds r4,#7
write_loop:
mov r0,r6
ldrb r1,[r4]
ldrb r2,[r4,#1]
ldrb r3,[r4,#2]
bl 0x08004a04
adds r6,#1
adds r4,#3
subs r7,#1
bne write_loop
b ok
begin:
ldr r0,cfgptr
ldr r1,[r0]
movs r2,#3
tst r1,r2
beq inactive
ldr r0,flagptr
str r1,[r0,#4]
ldr r1,magic
str r1,[r0]
movs r0,#0
movs r1,#0
movs r2,#0
bl 0x08004a18
b ok
commit:
bl 0x080052e8
b ok
end:
bl end_custom
b ok
changed:
bl end_custom
inactive:
movs r6,#2
b reply
bounds:
movs r6,#3
b reply
ok:
movs r6,#0
reply:
movs r0,#0x86
strb r0,[r5]
movs r0,#0x54
strb r0,[r5,#1]
movs r0,#0x53
strb r0,[r5,#2]
movs r0,#2
strb r0,[r5,#3]
strb r6,[r5,#4]
ldr r0,flagptr
ldr r1,[r0]
ldr r2,magic
movs r0,#0
cmp r1,r2
bne not_active
movs r0,#1
not_active:
strb r0,[r5,#5]
movs r0,#19
strb r0,[r5,#6]
movs r0,#116
strb r0,[r5,#7]
movs r0,#0
pop {r3,r4,r5,r6,r7,pc}
end_custom:
ldr r0,flagptr
ldr r1,[r0]
ldr r2,magic
cmp r1,r2
bne already_native
movs r1,#0
str r1,[r0]
ldr r0,phaseptr
strb r1,[r0]
already_native:
bx lr
.align 2
flagptr: .word 0x20000bb8
magic: .word 0x46524742
cfgptr: .word 0x20000118
phaseptr: .word 0x20000103
