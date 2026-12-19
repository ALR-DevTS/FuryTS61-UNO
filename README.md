# FuryRGB TS61 3.2

Control de iluminación RGB por tecla para el teclado mecánico **FuryCube TS61 / RFG61**, en Linux. Proyecto independiente, no oficial ni afiliado a FuryCube, Westberry u OpenRGB.

FuryRGB se comunica directamente con la interfaz HID del teclado. La aplicación no escribe ni actualiza el firmware: usa el modo de iluminación personalizado del parche experimental Stage 2 Hotfix.

## Características

- Editor de 61 teclas: pincel, borrador, cuentagotas, relleno, degradados, selección múltiple y por grupos, deshacer y rehacer.
- Patrones de ajedrez, arcoíris, color uniforme y brillo ajustable.
- 64 visualizadores musicales categorizados, paletas personalizables, sensibilidad, velocidad y cambio automático.
- Nueve temas de interfaz con galería de vista previa, incluidos Violeta, Retro Blocks, OLED y Claro. El tema se guarda sin cambiar los colores físicos.
- Objetivo de actualización de 10 a 120 FPS (incluye 30 y 60). Vista previa de 10 FPS, independiente del envío al teclado. La frecuencia real depende del hardware; no se garantizan 60 ni 120 FPS.
- Perfiles JSON, calibración del mapa físico y regreso a efectos nativos.
- Captura local del audio de salida mediante PipeWire/PulseAudio; no graba audio ni usa el micrófono.

## Compatibilidad

| Componente | Requisito |
|---|---|
| Sistema | Linux (diseñado para CachyOS/Arch Linux) |
| Teclado | FuryCube TS61/RFG61 que enumera como `0603:0061` |
| Firmware | Stage 2 Hotfix compatible, protocolo HID `86 54 53 02` |
| Interfaz | Python 3 y Tkinter |
| Audio | `pactl` y `parec`, con monitor de salida activo |

**El firmware de fábrica no es compatible con el RGB individual de esta aplicación.** El mismo modelo puede tener revisiones de hardware diferentes. Si no tienes el hotfix instalado, prueba primero el modo de demostración. La [guía experimental de firmware](firmware/README.md) está separada de esta instalación; modificar el firmware puede dejar el dispositivo inutilizable.

## Instalación

### 1. Descargar

En GitHub, usa **Code → Download ZIP** y extrae los archivos, o clona el repositorio usando la URL que aparece en **Code → HTTPS**:

```bash
git clone URL_DEL_REPOSITORIO
cd FuryRGB-TS61
```

Sustituye `URL_DEL_REPOSITORIO` por la URL real.

### 2. Dependencias

CachyOS / Arch Linux:

```bash
sudo pacman -S --needed python tk libpulse
```

Debian / Ubuntu (equivalentes previstos, no probados en este proyecto):

```bash
sudo apt install python3 python3-tk pulseaudio-utils
```

### 3. Permiso de acceso al teclado

Solo es necesario en el modo de hardware. La regla se limita a la interfaz HID de fabricante 02 del dispositivo USB `0603:0061`.

```bash
python3 furyrgb.py udev-rule | sudo tee /etc/udev/rules.d/70-furyrgb.rules
sudo udevadm control --reload-rules
```

Desconecta y reconecta el teclado para aplicar la regla. Se necesita una sesión local activa para que `uaccess` conceda acceso. No ejecutes la aplicación gráfica con sudo; el audio pertenece a tu sesión de usuario.

### 4. Iniciar

```bash
python3 furyrgb.py
```

Sin teclado o sin firmware experimental:

```bash
python3 furyrgb.py --demo
```

## Uso

**Apariencia:** pulsa Tema en la cabecera (o Tema → Elegir tema…) para ver nueve vistas previas. Elige un estilo y pulsa Aplicar tema. La aplicación guarda el perfil y se reinicia; si el visualizador musical está activo, solicita confirmación antes de detenerlo. Retro Blocks utiliza una estética original de bloques y software de juegos clásico, con controles en relieve y esquinas cuadradas; no es un tema oficial de Roblox.

**Pintura:** elige un color y haz clic o arrastra sobre las teclas. Usa Ctrl/Shift para seleccionar varias; pulsa Pintar selección o Aplicar al teclado. Ctrl+Z y Ctrl+Y deshacen y rehacen cambios. El brillo personalizado se escala en el PC.

**Mapa:** el mapa inicial de 61 teclas es orientativo. En Calibración, selecciona una tecla, prueba un índice entre 0 y 115 y asígnalo únicamente cuando coincida con el LED físico. Los índices ya ocupados se intercambian. No implica que haya 116 LEDs físicos.

**Música:** selecciona un visualizador, colores, FPS, sensibilidad y velocidad; pulsa Iniciar. Los efectos usan estimaciones de graves, medios y agudos, no una FFT completa ni detección exacta del BPM. Si cambias de salida de audio, detén y vuelve a iniciar. Detener restaura el diseño personalizado.

Los perfiles se guardan en `~/.config/furyrgb/studio.json` (o `$XDG_CONFIG_HOME/furyrgb/studio.json`). Puedes exportarlos o importarlos. Los colores enviados son volátiles; el modo nativo se recupera al reiniciar el teclado. Usa Volver a modo nativo para salir sin reiniciar.

## Solución de problemas

- **No se detecta:** comprueba `lsusb -d 0603:0061`, conecta solo un RFG61 y vuelve a abrir la app.
- **Permiso denegado:** instala la regla udev, reconecta el teclado y usa una sesión local.
- **Modo personalizado rechazado:** verifica que el firmware sea realmente Stage 2 Hotfix. No envíes comandos desconocidos.
- **No funciona el audio:** comprueba `pactl get-default-sink` y `pactl list short sources`.
- **Colores en teclas distintas:** calibra el mapa. No flashees de nuevo para corregirlo.
- **FPS reales menores al objetivo:** la confirmación de paquetes USB limita el rendimiento. Prueba 30 FPS o un efecto menos complejo.

## Desarrollo y pruebas

```bash
python3 -m py_compile furyrgb.py
python3 test_studio.py
python3 test_themes.py
```

La primera prueba usa un dispositivo simulado y verifica el mapa, el escalado de brillo, los paquetes HID y el envío de tramas. El protocolo personalizado del hotfix funcionó en un teclado del proyecto; esta documentación no certifica otras unidades. La segunda prueba comprueba las paletas, la persistencia de temas, el logo y los 64 efectos. La interfaz y el teclado físico no se han verificado desde este entorno de desarrollo.

## Estructura

- `furyrgb.py`: aplicación gráfica y protocolo HID.
- `test_studio.py`: prueba sin hardware.
- `test_themes.py`: prueba de temas y migración.
- `assets/logo.png`: logo original proporcionado por el autor.
- `firmware/`: herramientas experimentales y documentación de mantenimiento, separadas de la app.

No se distribuyen imágenes del firmware propietario ni respaldos de dispositivos. Cada usuario debe conservar sus propias copias privadas. No se ha seleccionado una licencia de redistribución para el código del proyecto.
*VIBE CODED*  
