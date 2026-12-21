# FuryTS61 UNO — Español

## ⚠️ Aviso de riesgo

**Este proyecto es EXPERIMENTAL y no oficial. No tiene relación con FuryCube.**

- No me hago responsable de ningún daño a tu teclado, incluido dejarlo inutilizable.
- No está garantizado que funcione en todos los FuryCube TS61. Compruébalo antes con `lsusb | grep 0603:0061`.
- Úsalo bajo tu propio riesgo. Con el firmware original solo funcionan los efectos nativos; el RGB por tecla requiere modificar el firmware.
- Haz un respaldo de tu firmware original antes de cualquier cambio y ten un teclado de repuesto a mano.

Recuperación física independiente NO VERIFICADA. Esta actualización no modifica el firmware. El soporte nativo de Windows 11 x64 ya fue probado por el mantenedor con una unidad física TS61/RFG61; Windows 10 y otras unidades siguen sin verificar.

[English](README.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

![Centro de control — captura de la versión 4.6](docs/screenshots/home.png)

*Centro de control — captura de la versión 4.6*

## Seguridad y antivirus — Windows v4.7

El 21 de diciembre de 2026 se analizó en VirusTotal el archivo publicado `FuryTS61-UNO-Windows-x64.zip`.

**Resultado: 1/65 detecciones.** SentinelOne (Static ML) informó `Static AI - Suspicious Archive`; los otros 64 motores no marcaron el archivo.

**Posible falso positivo, no confirmado.** La aplicación usa HIDAPI para comunicarse con el teclado y PyInstaller para empaquetar la versión de Windows. Esto no demuestra que sean la causa de la detección. La alerta está bajo investigación.

No desactives el antivirus ni ignores sus advertencias. Este análisis no garantiza la ausencia de malware o vulnerabilidades ni verifica la seguridad del firmware. El soporte nativo de Windows 11 x64 ya fue probado por el mantenedor con una unidad física TS61/RFG61; Windows 10 y otras unidades siguen sin verificar.

[Informe completo de VirusTotal](https://www.virustotal.com/gui/file/50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d)

SHA-256 del ZIP analizado: `50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d`

<img src="docs/screenshots/virustotal-v4.7.webp" alt="Captura del informe de VirusTotal — 21 de diciembre de 2026" width="360">

Controlador de iluminación RGB por tecla para FuryCube TS61/RFG61 en Linux y Windows 11 x64 (probado en una unidad; Windows 10 aún no verificado). El proyecto fue desarrollado por su mantenedor con ayuda de ChatGPT y Claude; parte del código, investigación del firmware, documentación y pruebas fue generada o editada con IA. Es experimental y no oficial.

**Advertencia:** el software se proporciona sin garantía. Modificar el firmware puede dejar el teclado inutilizable; solo se ha probado en una unidad física. Esta actualización de la aplicación no requiere volver a flashear.

Comprueba el modelo con `lsusb | grep 0603:0061`. El identificador no demuestra la revisión exacta del firmware.

## Soporte nativo de Windows — prueba física

21 de diciembre de 2026 — pruebas comunicadas por el mantenedor en una Dell Inspiron 14-3467 con Windows 11 y una unidad TS61/RFG61 con firmware compatible: arranque, asistente, interfaz, macros, visualizadores musicales, efectos Gamer, efectos nativos, pintado por tecla, sonidos y Música y Gamer en segundo plano (11/12 comprobaciones). Reconexión automática pendiente: al desconectar apareció `read error`. Windows 10, otras unidades, todos los efectos, FPS y recuperación independiente no están verificados. No se modificó el firmware para estas pruebas.

**Microsoft Defender SmartScreen:** la compilación portátil de terceros mostró «Windows protegió su PC» durante la prueba del mantenedor. Una reputación desconocida del archivo o editor puede causar el aviso; no demuestra que sea malicioso ni seguro. Consulta los detalles del editor, verifica el SHA-256 del ZIP con el valor publicado y analízalo con Defender. No omitas el aviso ni desactives el antivirus mientras la detección de VirusTotal siga sin aclararse. [Documentación de Microsoft](https://learn.microsoft.com/es-mx/windows/apps/package-and-deploy/smartscreen-reputation).

## Notas de versiones

[Todas las releases](https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO/releases) · [Historial detallado (EN/ES/PT-BR)](RELEASE-HISTORY.md)

- Ocho sonidos de teclado incluidos e importación de audio local opcional (consulta [las notas de 4.7](RELEASE-4.7.md)).

## Instalación

Descarga el ZIP de Releases o clona el repositorio. En CachyOS/Arch:

```bash
sudo pacman -S --needed python tk libpulse playerctl python-pillow
python3 furyrgb.py --demo
```

Para hardware con el hotfix Stage 2 compatible instalado:

```bash
python3 furyrgb.py udev-rule | sudo tee /etc/udev/rules.d/70-furyts61-uno.rules
sudo udevadm control --reload-rules
```

Permiso Gamer opcional (además, actívalo dentro de UNO):

```bash
python3 furyrgb.py udev-rule-gamer | sudo tee /etc/udev/rules.d/71-furyts61-uno-gamer.rules
sudo udevadm control --reload-rules
```

Al actualizar, sustituye reglas antiguas combinadas por las de iluminación. Para revocar acceso Gamer del sistema, elimina la regla opcional, recarga udev y reconecta; revisa reglas antiguas (incluidas 70-furyrgb.rules y 70-furyrgb-ts61.rules). Desactivar Gamer en UNO no elimina reglas.

Reconecta el teclado e inicia `python3 furyrgb.py` sin sudo. Selecciona Español en Idioma. El firmware original de fábrica no proporciona el protocolo RGB individual requerido. La [guía experimental en inglés](firmware/README.md) incluye las comprobaciones obligatorias y el riesgo de dejar el teclado inutilizable. El soporte nativo de Windows 11 x64 ya fue probado por el mantenedor con una unidad física TS61/RFG61; Windows 10 y otras unidades siguen sin verificar.

Consulta el [README completo en inglés](README.md) para compatibilidad, usos, pruebas y solución de problemas.

El código fuente original se publica bajo la [licencia MIT](LICENSE). El firmware propietario no está incluido ni cubierto por esta licencia. El paquete de Arch está preparado; su publicación en AUR está pendiente.

## Permisos opcionales para macros en Linux

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

Estos permisos permiten a los procesos de tu usuario crear entradas virtuales mientras exista el dispositivo. No ejecutes UNO como root. Tras detener y cerrar la app, puedes retirar el permiso con `sudo setfacl -x "u:$USER" /dev/uinput`. RGB no necesita este permiso. Windows usa SendInput sin elevación; algunas aplicaciones pueden rechazar las entradas. No se intenta eludir restricciones. Cierra normalmente para liberar teclas; terminar el proceso por fuerza en Windows puede dejar una tecla simulada pulsada. La prueba básica de macros en Windows 11 funcionó; quedan pendientes pruebas exhaustivas.

## Música en segundo plano (3.4)

Activa Música → Seguir al cerrar la ventana (activado por defecto) e inicia el efecto. Al cerrar la ventana, un proceso separado conserva la iluminación y la captura de la salida de audio. Al reabrir FuryRGB se recupera el control; puede haber una breve pausa al transferir la conexión. Desactiva la opción para terminar el visualizador al cerrar.

Para consultar o detenerlo sin abrir la ventana: `python3 furyrgb.py music-status` / `python3 furyrgb.py music-stop`. Si usas el paquete de Arch, sustituye `python3 furyrgb.py` por `furyrgb-ts61`. No modifica el firmware ni se inicia automáticamente tras reiniciar.

## Instalar en Windows

**Soporte nativo de Windows 11 x64, probado con un teclado físico.** Windows 10 x64 aún no se ha verificado.

1. Descarga el ZIP de Windows x64 desde [Releases](https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO/releases).
2. Extrae todo el ZIP y conserva la carpeta `_internal` junto al ejecutable.
3. Abre `FuryTS61-UNO.exe`. No necesitas comandos ni permisos de administrador para el uso normal.

Con firmware original solo se dispone de efectos RGB nativos; para RGB por tecla se necesita firmware personalizado compatible. No reemplaces los drivers HID.

### Firmware — Fury Assistent (versión en desarrollo)

Los comandos de PowerShell anteriores solo abrían la aplicación o consultaban el dispositivo; no flasheaban. Al terminar la configuración del código fuente, Fury Assistent se ofrece si solo se confirman efectos nativos. En Linux, cierra UNO y sus efectos en segundo plano y abre una terminal en la raíz del repositorio completo:

```bash
python3 fury_assistent.py
```

Lee primero la [guía de firmware con los comandos manuales](firmware/README.md). El asistente guía las etapas existentes y conserva las confirmaciones manuales, los dos respaldos y las verificaciones. La recuperación física no está verificada. En Windows solo muestra orientación: el flasheo no está implementado. El asistente nuevo no se ha probado en hardware y no está incluido en el ZIP v4.7 ya publicado.

### Ejecutar desde el código fuente

Instala Python 3.12 x64 con Tcl/Tk, abre PowerShell en el repositorio y ejecuta `install-windows.cmd` y después `launch-windows.cmd`.

## Gamer y colores automáticos (3.9)

La pestaña Gamer incluye 28 efectos reactivos y cinco variantes FNF. En **Personalizar FNF**, elige cuatro teclas físicas distintas (D/F/J/K, A/S/K/L, Z/X/N/M o tu propia combinación), los cuatro colores y el brillo en reposo. Guarda tus ajustes en perfiles. Los cambios afectan solo la iluminación, no las asignaciones del juego. FNF combo reacciona a pulsaciones cercanas entre sí, no a la puntuación del juego. FNF musical pulsa con el audio del sistema. Inicia y minimiza la ventana para jugar. Detener libera la entrada. Con **Seguir Gamer al cerrar** activo, un proceso de segundo plano conserva el efecto y las opciones FNF; al reabrir la app recupera el control. En demo, pulsa las teclas de la vista previa. Fn puede no generar eventos USB. En Linux actualiza la regla udev anterior y reconecta. No se registran ni transmiten pulsaciones.

Hay 86 visualizadores musicales. En Música o Gamer → Origen de los colores, elige Manual, Espectro automático, Portada del álbum o **Portada + ritmo**. El último combina los colores de la portada con las frecuencias del audio. La portada se obtiene del reproductor (MPRIS con playerctl/Pillow en Linux, WinRT en Windows). Si no hay portada, se emplean colores derivados del audio. Para FNF, la fuente automática sustituye temporalmente los cuatro colores de las teclas, sin borrar tu paleta manual. Funciona también en el visualizador musical en segundo plano. No se graba ni envía audio; solo se utilizan portadas HTTPS de servidores de arte permitidos o imágenes locales. La versión 4.7 fue probada en Windows 11; las portadas de álbum no se comprobaron por separado.

## Fury Strike y reproducción actual

Fury Strike sigue disponible; Fury Command es el nuevo tema predeterminado. Los temas anteriores siguen disponibles. La barra superior muestra título, artista, reproductor y estado de la sesión local (requiere playerctl en Linux; WinRT en Windows). No identifica canciones por huella acústica, no guarda títulos ni transmite metadatos. Si el reproductor no expone una sesión, los efectos RGB funcionan igual.

Usa `python3 furyrgb.py playback-status` y `python3 furyrgb.py playback-stop` para consultar/detener Música o Gamer en segundo plano. Conserva la configuración y no necesita otro flasheo. Solo utiliza pulsaciones del TS61 para la animación mientras Gamer esté activo, incluso con la ventana cerrada.
