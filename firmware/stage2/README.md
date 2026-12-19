# FuryRGB Stage 2
EXPERIMENTAL. La etapa 1 se verificó físicamente en la sesión: el firmware
arrancó, respondió a la nueva cabecera HID y aceptó dos escrituras RGB.
No se observó cambio de color. Esta etapa intenta suspender el renderizador
nativo solo mientras el modo personalizado esté activo.

Se han ensayado el código Thumb en Unicorn y la instalación/restauración
en un dispositivo simulado. La rutina original de escritura RGB sí se ejecuta
en emulación; los periféricos y el despacho/renderizador nativos se interceptan.
No se ha confirmado el nuevo modo en hardware.

Esta versión reserva 8 bytes arriba de la pila de aplicación, cambia su puntero
inicial y añade un segundo hook. Existe riesgo nuevo de que no arranque.
No hay recuperación física confirmada; no instalar si no se acepta ese riesgo.

Con el teclado en DFU después de entrar usando la etapa 1:
    sudo python flash_stage2.py ~/RFG61-original.bin ~/RFG61-second.bin --install

La confirmación es INSTALAR ETAPA 2. Los cuatro bloques se verifican después de
cada borrado/programación. No se toca el bloque del bootloader ni los bloques
de configuración. No se solicita reinicio automáticamente.
Si hay error, mantener el teclado conectado y en DFU.

Con acceso a DFU, --restore vuelve a Stage 1 (no a firmware original).
El instalador de Stage 1 permite volver de Stage 1 al firmware original.

Tras éxito y reconexión con el ID normal 0603:0061:
    sudo python custom_rgb.py
    sudo python custom_rgb.py --test

Con iluminación normal encendida, el test limpia el búfer durante un segundo y
solicita un patrón alterno rojo/azul de 32/255 en las 116 posiciones internas.
Se desconoce la asignación física de posiciones y canales. No presupone que
existen 116 LEDs. No escribe perfiles en flash.
    sudo python custom_rgb.py --exit

La salida devuelve el control al modo original, y también se prevé salir si
cambia la primera palabra de la configuración de iluminación.
