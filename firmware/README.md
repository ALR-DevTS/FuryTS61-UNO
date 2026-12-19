# Firmware experimental — RFG61 (Stage 2 Hotfix)

**No es parte de la instalación normal.** Estas herramientas son para investigar una sola revisión de RFG61. El parche y la comunicación RGB individual se comprobaron en una unidad, pero no se ha confirmado un método de recuperación física. Si falla el arranque y DFU deja de estar accesible, el teclado podría quedar inutilizable. Una copia de seguridad no garantiza recuperación.

Si ya tienes el hotfix funcionando, **no repitas las etapas**. Usa la aplicación de la raíz.

## Revisión estudiada

- USB normal: `0603:0061`; bootloader: `342d:dfa3`.
- DFU 0.4, MCU ID `0x300029b5`, flash 32768 bytes, SRAM 4096 bytes.
- SHA-256 del respaldo original de referencia:
  `697efca7cdc85498ef52d165ecd172d906757434ec3eb13604ae5019ce33299a`.
- SHA-256 del resultado final (Hotfix 0.2):
  `9f3b3efc74b65c25e282426302422ac858699984f496a67c79a9eb5b9cca78ed`.

La coincidencia del VID/PID no es suficiente. Los instaladores requieren dos respaldos iguales con el SHA-256 original exacto, verifican la identidad DFU y comparan el contenido de flash previo. No modifiques estas comprobaciones para forzar una revisión diferente. Los scripts no incluyen el firmware original.

## Antes de modificar

- Lee toda la guía; no empieces si no puedes aceptar la pérdida del teclado.
- Usa otro teclado para escribir, una conexión USB estable y alimentación estable. No uses un hub dudoso.
- Guarda los respaldos fuera del repositorio, preferiblemente en otro medio de almacenamiento.
- No uses programas de actualización genéricos ni hagas borrados completos.

En CachyOS/Arch instala:

```bash
sudo pacman -S --needed python-pyusb libusb usbutils
```

Desde la raíz del repositorio (con el RFG61 en modo normal y seleccionado por la interfaz HID exacta):

```bash
sudo python3 firmware/enter_dfu.py
lsusb -d 342d:dfa3
```

La orden DFU fue comprobada en la unidad de referencia. Si no aparece el bootloader o el dispositivo no coincide, detente.

## Respaldos y validación de solo lectura

Con DFU activo y una sola unidad DFU conectada:

```bash
sudo python3 firmware/stage1/backup.py ~/RFG61-backup
sha256sum ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin
sudo python3 firmware/stage1/preflight.py ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin
```

El primer script realiza dos lecturas independientes sin modificar flash. La comprobación exige coincidencia exacta con la revisión de referencia. Si hay error o hashes distintos, **no continúes**. No publiques los archivos de respaldo.

## Instalación experimental por etapas

Las tres etapas se conservan tal como se usaron en el desarrollo. Cada instalador de escritura requiere confirmación manual, verifica cada página y toda la imagen final, y deja la unidad en DFU. No desconectes durante escritura ni reinicies después de un error.

1. Desde el firmware original validado y en DFU:
   ```bash
   sudo python3 firmware/stage1/flash_stage1.py ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin --install
   ```
   La confirmación es `INSTALAR ETAPA 1`. Solo después de ver VERIFICACION COMPLETA, reconecta y comprueba `lsusb -d 0603:0061`. Entra otra vez a DFU con el procedimiento anterior.

2. Desde Stage 1 y en DFU:
   ```bash
   sudo python3 firmware/stage2/flash_stage2.py ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin --install
   ```
   La confirmación es `INSTALAR ETAPA 2`. **No pruebes el RGB personalizado en Stage 2 sin el hotfix**: el modo personalizado provocaba un reinicio. Tras la verificación completa, permanece en DFU para aplicar la corrección siguiente.

3. Desde Stage 2 y en DFU:
   ```bash
   sudo python3 firmware/hotfix/flash_fix.py ~/RFG61-backup/RFG61-original.bin ~/RFG61-backup/RFG61-second.bin --install
   ```
   La confirmación es `APLICAR CORRECCION`. Verifica que el SHA-256 final coincida con el de arriba. Solo tras verificar completamente, reconecta y comprueba el modo normal `0603:0061`.

4. Instala los permisos udev desde el [README principal](../README.md). Comprueba primero el estado, sin cambiar colores:
   ```bash
   python3 firmware/hotfix/custom_rgb.py
   ```
   Luego abre FuryRGB Studio y prueba colores de baja intensidad.

Los comandos de cada etapa sin `--install` o `--restore` muestran un plan sin escribir. Si algo falla, no repitas comandos a ciegas; conserva DFU y revisa el error.

## Retorno al firmware original

Solo si DFU continúa accesible, los instaladores permiten restaurar las etapas en orden inverso: Hotfix → Stage 2 → Stage 1 → original. Usa los mismos dos archivos de respaldo, cada script desde la raíz del repositorio, con la opción `--restore` en lugar de `--install`. Verifica cada resultado antes de proceder; permanece en DFU durante la secuencia. No hay método de desbrick físico documentado para esta unidad.

## Pruebas sin hardware

Los scripts `test_flash.py` de cada etapa utilizan un dispositivo simulado. Requieren el respaldo original privado como argumento. Los `selftest.py` de Stage 1 y Stage 2 requieren Unicorn para la emulación ARM. No se incluyen imágenes generadas. Los README de las etapas son registros históricos; el hotfix final fue comprobado posteriormente por el usuario.
