# Instalador experimental de Stage 1
Revisión exacta: MCU 0x300029b5, DFU 0.4, flash 32768. Solo funciona con las dos
copias originales idénticas y el SHA256 esperado. La instalación de tres bloques
se simuló con un dispositivo ficticio. El protocolo de escritura se reconstruyó
del actualizador inspeccionado, pero no se ha probado con hardware real.
No hay recuperación física confirmada. Si la aplicación no arranca con un CRC
válido, puede no ser posible recuperar el teclado. No asumir que es reversible.

## Ver el plan sin USB
    python flash_stage1.py ~/RFG61-original.bin ~/RFG61-second.bin

## Instalación (acción destructiva con confirmación explícita)
El teclado debe estar en DFU. Con conexión estable a USB y otro teclado
disponible para escribir en la terminal:
    sudo python flash_stage1.py ~/RFG61-original.bin ~/RFG61-second.bin --install

La herramienta exige escribir INSTALAR ETAPA 1. No hace borrado de chip, no
escribe el bloque del bootloader ni configuración y no reinicia. Después de cada
borrado y programación vuelve a leer toda la flash; cancela si encuentra una
diferencia ajena al bloque. Si hay un error no reinicies, conserva DFU.

## Restauración (solo si el teclado sigue accesible en DFU)
    sudo python flash_stage1.py ~/RFG61-original.bin ~/RFG61-second.bin --restore

No garantiza recuperación cuando DFU no está disponible. Si la memoria difiere
fuera de los tres bloques esperados, se detiene sin intentar otras escrituras.

## Prueba de sonda
La etapa 1 no activa RGB personalizado permanente; conserva el renderizador
original. El soporte HID experimental solo puede probarse una vez que el
teclado haya vuelto a modo normal y haya sido detectado correctamente.
