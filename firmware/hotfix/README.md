# FuryRGB Stage 2 Hotfix
La etapa 2 inicial reinició al activar el modo personalizado. Se encontró que
el inicializador de ejecución en 0x08000618 restablece la pila usando un
literal original en 0x08000394; se demostró en Unicorn que la pila efectiva
era 0x20000bc0, no la reserva esperada de 0x20000bb8. El hotfix corrige la
segunda referencia y recalcula el CRC. Se ejecutó la rutina de inicio en
emulación y ahora deja SP en 0x20000bb8.
El arreglo modifica solo la página 0x08000200. CRC 09d78929.

Con la etapa 2 original en DFU y ambos respaldos originales:
    sudo python flash_fix.py ~/RFG61-original.bin ~/RFG61-second.bin --install

Confirmación: APLICAR CORRECCION. La escritura y restauración se simularon.
Si hay error no reiniciar; si verifica toda la memoria, reconectar y comprobar
que se enumera 0603:0061, luego:
    sudo python custom_rgb.py --test

El arreglo no ha sido probado aún en hardware. Sigue habiendo riesgo de que
no arranque y no hay método de recuperación física confirmado. El modo
--restore vuelve a la etapa 2 anterior mientras haya acceso DFU.
