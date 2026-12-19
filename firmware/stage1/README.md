# FuryRGB Stage 1 — sonda experimental
La sonda mínima conserva la pila, el vector de inicio y la tarea de iluminación
originales. Solo añade un despacho HID para comprobar identificación y la escritura
de un índice RGB con niveles de hasta 32/255. No desactiva el renderizador nativo:
el color puede ser sobrescrito por los efectos originales. No es aún un modo
personalizado operacional.

Pruebas realizadas: Thumb en Unicorn; paso de comandos nativos con pila intacta;
escritura de los bytes RGB mediante la rutina original; límites y respuesta.
El despacho nativo y el periférico de transmisión fueron interceptados en la
emulación, no reproducidos completamente. No se ha flasheado ningún teclado.

## Comprobación offline
    python stage1.py ~/RFG61-original.bin ~/RFG61-second.bin

## Comprobación con el dispositivo en DFU
Con PyUSB instalado (ya utilizado para las lecturas anteriores):
    sudo python preflight.py ~/RFG61-original.bin ~/RFG61-second.bin

Consulta 0x01 y lee la memoria con 0x71. Comprueba la identidad y compara los 32768
bytes del teclado con ambos respaldos. No ejecuta borrados, escritura ni reinicio.
La imagen se genera solo en RAM; los tres bloques propuestos para una futura
instalación son 0x08006000, 0x08005200 y 0x08000200. La geometría de 512 bytes se
dedujo del actualizador analizado; aún no se ha probado una escritura física.

CRC de la imagen experimental: 179e2777.

## Emulación
    python selftest.py ~/RFG61-original.bin

Requiere Unicorn. La cabecera de la sonda es 86 54 53 03, operación 0 consulta;
operación 1 selecciona un índice 0–115 y tres valores (cada uno 0–32).
La sonda solo existe en una imagen parcheada, no en el firmware original.
No se incluyen bytes de firmware original ni herramienta de flasheo.
No hay una vía de recuperación física confirmada. No instalar aún.
