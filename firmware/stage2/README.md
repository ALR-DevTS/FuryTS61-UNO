# Stage 2 — experimental custom RGB

Historical development stage. Stage 1 booted and accepted probe commands on the reference keyboard, but no visible color change was observed. Stage 2 attempts to suspend the stock renderer while custom mode is active. It reserves eight bytes above the application stack and adds a second hook.

The Thumb code and install/restore procedure were tested in emulation and with a simulated device. Original RGB writes run in emulation; native renderer and peripherals were intercepted. **The initial Stage 2 custom mode reset the hardware; the hotfix is required.**

The installer writes four checked pages, preserves the bootloader and configuration blocks and does not automatically reboot. Its explicit install confirmation is `INSTALAR ETAPA 2`. Restoration returns to Stage 1, not directly to stock. Do not test custom mode until the final hotfix is verified.

Use the [main experimental firmware guide](../README.md). No confirmed physical recovery method is available.
