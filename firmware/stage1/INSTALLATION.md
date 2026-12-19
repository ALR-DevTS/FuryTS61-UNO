# Stage 1 experimental installer

The installer supports only the exact reference MCU and memory image documented in the [main firmware guide](../README.md). It validates both identical stock backups and the exact expected SHA-256. It does not erase the entire chip or automatically reboot. It checks the complete flash after each page operation.

The read-only plan is available by running `flash_stage1.py` with the two backup paths and no write options. The experimental installer uses `--install` and requires the literal confirmation `INSTALAR ETAPA 1`. To restore from Stage 1 while DFU is still accessible, use `--restore` with the same original backups. Do not assume restoration will be possible if DFU is lost.

Use the full [firmware procedure](../README.md), not this summary alone. Never disconnect during writes or reboot after a failed verification.
