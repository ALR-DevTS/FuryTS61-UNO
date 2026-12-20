# FuryRGB TS61 — Español

![FuryRGB 4.0 - Fury Command](docs/screenshots/home.png)


Controlador de iluminación RGB por tecla para FuryCube TS61/RFG61 en Linux. El proyecto fue desarrollado por su mantenedor con ayuda de ChatGPT y Claude; parte del código, investigación del firmware, documentación y pruebas fue generada o editada con IA. Es experimental y no oficial.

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
python3 furyrgb.py udev-rule | sudo tee /etc/udev/rules.d/70-furyrgb.rules
sudo udevadm control --reload-rules
```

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
