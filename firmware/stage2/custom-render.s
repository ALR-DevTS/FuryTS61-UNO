.syntax unified
.thumb
push {r4,lr}
ldr r0,flagptr
ldr r1,[r0]
ldr r2,magic
cmp r1,r2
bne native
ldr r1,[r0,#4]
ldr r2,cfgptr
ldr r2,[r2]
cmp r1,r2
beq done
movs r1,#0
str r1,[r0]
ldr r0,phaseptr
strb r1,[r0]
native:
bl 0x080046a0
done:
pop {r4,pc}
.align 2
flagptr: .word 0x20000bb8
magic: .word 0x46524742
cfgptr: .word 0x20000118
phaseptr: .word 0x20000103
