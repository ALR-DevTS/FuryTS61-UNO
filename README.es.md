# FuryRGB TS61 — Español

Controlador de iluminación RGB por tecla para FuryCube TS61/RFG61 en Linux. El proyecto fue desarrollado por su mantenedor con ayuda de ChatGPT y Claude; parte del código, investigación del firmware, documentación y pruebas fue generada o editada con IA. Es experimental y no oficial.

## Instalación

Descarga el ZIP de Releases o clona el repositorio. En CachyOS/Arch:

```bash
sudo pacman -S --needed python tk libpulse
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
