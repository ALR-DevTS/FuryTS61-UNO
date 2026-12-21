# FuryTS61 UNO — Español

## ⚠️ Aviso de riesgo

**Este proyecto es EXPERIMENTAL y no oficial. No tiene relación con FuryCube.**

- No me hago responsable de ningún daño a tu teclado, incluido dejarlo inutilizable.
- No está garantizado que funcione en todos los FuryCube TS61. Compruébalo antes con `lsusb | grep 0603:0061`.
- Úsalo bajo tu propio riesgo. Con el firmware original solo funcionan los efectos nativos; el RGB por tecla requiere modificar el firmware.
- Haz un respaldo de tu firmware original antes de cualquier cambio y ten un teclado de repuesto a mano.

Recuperación física independiente NO VERIFICADA. Esta actualización no modifica el firmware. Windows es experimental, sin probar con hardware físico.

[English](README.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

![Centro de control — captura de la versión 4.6](docs/screenshots/home.png)

*Centro de control — captura de la versión 4.6*

## Seguridad y antivirus — Windows v4.7

El 21 de diciembre de 2026 se analizó en VirusTotal el archivo publicado `FuryTS61-UNO-Windows-x64.zip`.

**Resultado: 1/65 detecciones.** SentinelOne (Static ML) informó `Static AI - Suspicious Archive`; los otros 64 motores no marcaron el archivo.

**Posible falso positivo, no confirmado.** La aplicación usa HIDAPI para comunicarse con el teclado y PyInstaller para empaquetar la versión de Windows. Esto no demuestra que sean la causa de la detección. La alerta está bajo investigación.

No desactives el antivirus ni ignores sus advertencias. Este análisis no garantiza la ausencia de malware o vulnerabilidades ni verifica la seguridad del firmware. Windows sigue siendo experimental y su compatibilidad con hardware físico aún no está verificada.

[Informe completo de VirusTotal](https://www.virustotal.com/gui/file/50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d)

SHA-256 del ZIP analizado: `50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d`

<img src="docs/screenshots/virustotal-v4.7.webp" alt="Captura del informe de VirusTotal — 21 de diciembre de 2026" width="360">

## Novedades de 4.7 — Sonidos del teclado

- **Teclado → Sonidos del teclado**: ocho sonidos originales, incluidos pedo caricaturesco, clic mecánico, pop, campana, bip retro, burbuja, láser y tecla suave.
- Importa un archivo local, preescúchalo, ajusta el volumen y activa explícitamente el sonido al pulsar el TS61. Deténlo en el mismo diálogo; se apaga al cerrar o desconectar. No se activa automáticamente ni se instala un permiso nuevo de entrada sin consentimiento.
- Importación: WAV, MP3, OGG, Opus, FLAC, AIFF y otros compatibles con SoundFile; FFmpeg opcional amplía a M4A, AAC, WMA, WebM, CAF y más. Los formatos dependen del decodificador instalado. Clips de tres segundos como máximo en memoria, sin historial de teclas, canciones o clips.
- La salida de audio Linux requiere pygame. En Arch/CachyOS instala dependencias opcionales con `sudo pacman -S --needed python-pygame python-soundfile ffmpeg`. El instalador de código fuente de Windows incluye pygame y SoundFile; FFmpeg es opcional en PATH. Windows y el audio portátil siguen sin probarse físicamente.
- Los sonidos son independientes del firmware RGB y funcionan con firmware original si está disponible la entrada específica del TS61. El aviso de riesgo actualizado debe aceptarse una vez en inglés, español o portugués de Brasil.

## Novedades de 4.6 — Revisión y privacidad

- [Auditoría estática ampliada](firmware/AUDIT.md): guardado indirecto, direcciones y alias desconocidos. El instalador anterior comparó la lectura completa del dispositivo antes de imprimir el hash objetivo; no hay nueva lectura física. No se implementan perfiles persistentes en flash.
- La consola se abre **solo** desde el botón Consola o Avanzado. `--advanced` solo habilita salida en terminal al ejecutar el código fuente desde consola. Preferencia antigua ignorada. Contadores acumulados y del último segundo separados. Modo nativo encola la salida tras la trama en curso.
- 30 FPS por defecto, 60 recomendado, 120 avanzado; se muestran tramas modificadas confirmadas por segundo. Música reanuda al reconectar; falta prueba física.
- Avanzado: lectura de canción y portadas/caché RAM independientes, opción de limpiar caché. Desactivar cualquiera impide nuevas descargas de portadas; limpiar actualiza si sigue habilitada. Sin historial de disco. Se excluyen grises y oscuros, con transición gradual y paleta manual por defecto sin portada. El espectro de audio es independiente.
- Retardo visual FNF manual guardado de 0–250 ms: no mide latencia física ni cambia audio o pulsaciones reales.
- Activar servicio musical cierra la ventana y solicita un servicio systemd de usuario transitorio. Desactivar lo detiene; no hay arranque automático y al abrir UNO se recupera el control. Pendiente de prueba en sesión real.
- Medidor opcional de 5 s de eventos evdev Linux con consentimiento Gamer y Gamer detenido: **no es polling USB**. Informe de compatibilidad con campos numéricos, hashes esperados y presencia DFU actual, sin seriales ni rutas. JSON acotado y validado; importar no certifica calibración ni habilita lectura de música nueva.
- El workflow para Windows prepara binario sin ventana de consola; para CLI usa Python desde terminal. Windows experimental, sin pruebas físicas.

Controlador de iluminación RGB por tecla para FuryCube TS61/RFG61 en Linux. El proyecto fue desarrollado por su mantenedor con ayuda de ChatGPT y Claude; parte del código, investigación del firmware, documentación y pruebas fue generada o editada con IA. Es experimental y no oficial.

**Advertencia:** el software se proporciona sin garantía. Modificar el firmware puede dejar el teclado inutilizable; solo se ha probado en una unidad física. Esta actualización de la aplicación no requiere volver a flashear.

## Novedades de 4.5 — Seguridad y estabilidad

- [Auditoría del hotfix](firmware/AUDIT.md) (en inglés): hash exacto, direcciones, diff de sustituciones y límites. No incluye firmware propietario completo. La recuperación física independiente aún no está verificada.
- Validación de comandos y bloques antes de USB, contadores totales y por segundo, alerta para comandos rechazados. Sin registrar pulsaciones. No se enciende automáticamente el brillo nativo.
- Al cerrar, detener segundo plano o transferir el control, retorna al modo nativo si hay comunicación. Si se solicitó seguir en segundo plano, el proceso reanuda RGB. No garantiza salida ante fallo o desconexión y no añade un watchdog al firmware.
- Mapa original de 5×14 (0x5554) sin huecos 0xFF, 30 FPS por defecto y advertencia para 120 FPS. Perfiles existentes conservados.
- Reconexión y reanudación de Música tras desconectar. Gamer no reinicia la lectura de entrada automáticamente. Servicio transitorio opcional de systemd de usuario, sin inicio automático: consulta el [README en inglés](README.md).
- Windows experimental, sin pruebas con hardware físico. La sesión real de systemd también queda pendiente de validar.

Comprueba el modelo con `lsusb | grep 0603:0061`. El identificador no demuestra la revisión exacta del firmware.

## Novedades de 4.4 — Hardware y diagnóstico

- El asistente consulta primero el estado nativo y después el protocolo RGB individual. Confirma compatibilidad del protocolo, no el hash exacto del firmware. Sin confirmación del protocolo personalizado solo se habilitan los efectos nativos. No flashea.
- Permisos Linux separados: identificación USB e interfaz RGB 02; lectura de pulsaciones del TS61 opcional solo para Gamer, con consentimiento en la aplicación incluso en segundo plano. El asistente copia comandos autorizados, no ejecuta sudo. Windows no necesita udev.
- **Avanzado → Calibración guiada**: prueba un LED tenue a la vez; confirma las 61 teclas antes de guardar. Cancelar conserva el mapa anterior.
- **Avanzado → Consola de diagnóstico**: traza acotada en memoria del proceso actual con comandos instrumentados y cabeceras HID, sin registrar teclas, contraseñas, secuencias ni canciones. `python3 furyrgb.py --advanced` también muestra la traza en la terminal. No es un shell ni un registro completo del sistema o del trabajador separado.
- Los perfiles se conservan; el asistente actualizado aparece una vez y puede relanzarse desde Ayuda.

## Novedades de 4.3

- Asistente inicial: aviso de proyecto no oficial, desarrollo con IA y riesgo del firmware; se debe aceptar para entrar. Elige idioma, uno de los 11 temas y la ilustración blanca/naranja o negra/roja del teclado.
- Transición animada de bienvenida al guardar. No aparece de nuevo en cada arranque. **Reiniciar pantalla de inicio**, en Inicio o Ayuda, vuelve a mostrarlo sin borrar mapas, macros ni perfiles RGB.
- Inicio permite alternar entre las ilustraciones transparentes del teclado. Se basan en fotos proporcionadas y editadas con IA; no representan los colores RGB en tiempo real.
- Advertencia cuando no se detecta el teclado por USB. Usa Conectar para verificar el protocolo personalizado.
- Portada de la canción junto al título, si el reproductor la proporciona mediante MPRIS/playerctl (Linux) o WinRT (Windows). Solo se muestran imágenes suministradas por el reproductor, acotadas y guardadas temporalmente en memoria.
- Macros y RGB conservan ambos backends. Windows aún requiere pruebas con hardware y sesión multimedia real. No cambia el firmware.

## Novedades de 4.2

- Nuevo nombre **FuryTS61 UNO** (antes FuryRGB TS61); se mantienen la ruta del repositorio, el lanzador Linux y los perfiles para facilitar la actualización.
- Nueva pestaña **Macros y AFK**: secuencia editable (W, A, S, D o CTRL+S), tiempo pulsado, pausa y ejecución única o repetición hasta detener. Cuenta regresiva de tres segundos. Solo funciona mientras la app está abierta, nunca se inicia automáticamente. Volver a UNO o pulsar Detener la cancela.
- Los ajustes se conservan en el perfil. En demo no se envían teclas reales. Úsalo solo donde se permita automatizar la entrada.

### Permisos opcionales para macros en Linux

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

Estos permisos permiten a los procesos de tu usuario crear entradas virtuales mientras exista el dispositivo. No ejecutes UNO como root. Tras detener y cerrar la app, puedes retirar el permiso con `sudo setfacl -x "u:$USER" /dev/uinput`. RGB no necesita este permiso. Windows usa SendInput sin elevación; algunas aplicaciones pueden rechazar las entradas. No se intenta eludir restricciones. Cierra normalmente para liberar teclas; terminar el proceso por fuerza en Windows puede dejar una tecla simulada pulsada. Las pruebas con entrada real quedan pendientes.

## Novedades de 4.1

- **Fluidez RGB (0–100%)** en Música: suaviza los cambios de color según el tiempo transcurrido, independientemente de la velocidad y los FPS seleccionados.
- **Fluidez del desvanecimiento (0–100%)** en Gamer: respuesta inmediata al aumentar la intensidad de cada canal RGB y desvanecimiento suave al bajar, incluido FNF. Prueba 35–50%; 0% conserva el comportamiento anterior.
- **Escribe las teclas de los carriles FNF** directamente (p. ej. D, F, J, K), o usa la lista opcional. Los modificadores admiten Ctrl L/R, Shift L/R y Alt L/R. Se rechazan teclas inexistentes o repetidas.
- Los ajustes se guardan en los perfiles y funcionan también en segundo plano en Linux y Windows. Los perfiles antiguos empiezan en 0%. Los FPS reales siguen dependiendo del teclado y USB; los efectos nativos no cambian.
- No requiere otro flasheo si ya tienes el firmware personalizado compatible. El soporte Windows aún requiere pruebas físicas.

## Novedades de 4.0

- Fury Command: centro de control original oscuro con acentos cian, imagen del TS61 con transparencia, modo de la aplicación, FPS enviados y configurados, brillo y paleta activa.
- Inicio es la pantalla predeterminada. Iluminación conserva el editor ampliado, rueda de color y pincel. Música y Gamer siguen funcionando al cambiar de pestaña.
- Tektur Regular y Bold incluidos bajo [SIL OFL 1.1](assets/fonts/OFL.txt). Se registran de forma privada en Linux y Windows, con fuente del sistema de respaldo.
- Once temas en total; se conservan los diez anteriores. La imagen es una edición de IA de la referencia proporcionada, no una vista en vivo de los LEDs.
- El firmware y los perfiles no cambian. Windows 4.0 requiere pruebas físicas.

## Novedades de 3.9

- Rueda HSV compartida: valor, código HEX/RGB editable, vista del color anterior y nuevo y paleta rápida. Disponible en Iluminación, Música, Gamer y FNF.
- El editor abre con el teclado ampliado. **Más herramientas** muestra grupos, degradados, patrones y recientes; **Pintar en grande** vuelve al modo ampliado. Arrastra el pincel o borrador sin saltar teclas intermedias. Clic derecho en la paleta rápida selecciona el color B.
- Diez efectos reactivos nuevos inspirados en el video; 86 visualizadores en total. Funcionan con colores manuales o automáticos y en segundo plano.

No se modifica el firmware. Windows continúa en estado experimental hasta realizar pruebas físicas.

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

Reconecta el teclado e inicia `python3 furyrgb.py` sin sudo. Selecciona Español en Idioma. El firmware original de fábrica no proporciona el protocolo RGB individual requerido. La [guía experimental en inglés](firmware/README.md) incluye las comprobaciones obligatorias y el riesgo de dejar el teclado inutilizable. Windows 10/11 x64 tiene un port experimental desde 3.5, aún sin validar en hardware real.

Consulta el [README completo en inglés](README.md) para compatibilidad, usos, pruebas y solución de problemas.

El código fuente original se publica bajo la [licencia MIT](LICENSE). El firmware propietario no está incluido ni cubierto por esta licencia. El paquete de Arch está preparado; su publicación en AUR está pendiente.

## Música en segundo plano (3.4)

Activa Música → Seguir al cerrar la ventana (activado por defecto) e inicia el efecto. Al cerrar la ventana, un proceso separado conserva la iluminación y la captura de la salida de audio. Al reabrir FuryRGB se recupera el control; puede haber una breve pausa al transferir la conexión. Desactiva la opción para terminar el visualizador al cerrar.

Para consultar o detenerlo sin abrir la ventana: `python3 furyrgb.py music-status` / `python3 furyrgb.py music-stop`. Si usas el paquete de Arch, sustituye `python3 furyrgb.py` por `furyrgb-ts61`. No modifica el firmware ni se inicia automáticamente tras reiniciar.

## Windows (experimental)

En Windows 10/11 x64 instala Python 3.12 con Tcl/Tk y ejecuta desde PowerShell en el repositorio:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.\.venv\Scripts\python.exe furyrgb.py --demo
.\.venv\Scripts\python.exe furyrgb.py device-info
.\.venv\Scripts\python.exe furyrgb.py
```

También existe un flujo de GitHub Actions que prepara un ZIP portátil para Windows. No reemplaces los drivers HID ni flashees el teclado desde este port. Se requiere el firmware personalizado compatible ya instalado. La captura WASAPI utiliza únicamente la salida de audio. Se han probado los adaptadores con simulaciones; falta probar el ejecutable y el teclado físico en Windows.

## Gamer y colores automáticos (3.9)

La pestaña Gamer incluye 28 efectos reactivos y cinco variantes FNF. En **Personalizar FNF**, elige cuatro teclas físicas distintas (D/F/J/K, A/S/K/L, Z/X/N/M o tu propia combinación), los cuatro colores y el brillo en reposo. Guarda tus ajustes en perfiles. Los cambios afectan solo la iluminación, no las asignaciones del juego. FNF combo reacciona a pulsaciones cercanas entre sí, no a la puntuación del juego. FNF musical pulsa con el audio del sistema. Inicia y minimiza la ventana para jugar. Detener libera la entrada. Con **Seguir Gamer al cerrar** activo, un proceso de segundo plano conserva el efecto y las opciones FNF; al reabrir la app recupera el control. En demo, pulsa las teclas de la vista previa. Fn puede no generar eventos USB. En Linux actualiza la regla udev anterior y reconecta. No se registran ni transmiten pulsaciones.

Hay 86 visualizadores musicales. En Música o Gamer → Origen de los colores, elige Manual, Espectro automático, Portada del álbum o **Portada + ritmo**. El último combina los colores de la portada con las frecuencias del audio. La portada se obtiene del reproductor (MPRIS con playerctl/Pillow en Linux, WinRT en Windows). Si no hay portada, se emplean colores derivados del audio. Para FNF, la fuente automática sustituye temporalmente los cuatro colores de las teclas, sin borrar tu paleta manual. Funciona también en el visualizador musical en segundo plano. No se graba ni envía audio; solo se utilizan portadas HTTPS de servidores de arte permitidos o imágenes locales. Windows 3.9 aún requiere pruebas físicas.

## Fury Strike y reproducción actual

Fury Strike sigue disponible; Fury Command es el nuevo tema predeterminado. Los temas anteriores siguen disponibles. La barra superior muestra título, artista, reproductor y estado de la sesión local (requiere playerctl en Linux; WinRT en Windows). No identifica canciones por huella acústica, no guarda títulos ni transmite metadatos. Si el reproductor no expone una sesión, los efectos RGB funcionan igual.

Usa `python3 furyrgb.py playback-status` y `python3 furyrgb.py playback-stop` para consultar/detener Música o Gamer en segundo plano. Conserva la configuración y no necesita otro flasheo. Solo utiliza pulsaciones del TS61 para la animación mientras Gamer esté activo, incluso con la ventana cerrada.
