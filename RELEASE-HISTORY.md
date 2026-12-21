# Detailed release history / Historial de versiones / Histórico de versões

Historical notes from the three README files. Descriptions reflect the status at each release; consult current documentation for compatibility and safety.

## English

### What's new in 4.7 — Keyboard sounds

- **Keyboard → Keyboard sounds**: eight original built-in sounds, including a cartoon fart, mechanical click, pop, bell, retro beep, bubble, laser and soft key.
- Import a local audio file, preview it, adjust volume and explicitly enable sound for physical TS61 key presses. Stop it from the same dialog; sounds stop on exit or disconnect. No sound is enabled by default and no new keyboard event permission is installed automatically.
- Audio import: WAV, MP3, OGG, Opus, FLAC, AIFF and other formats supported by SoundFile; optional FFmpeg expands support to M4A, AAC, WMA, WebM, CAF and more. Actual formats depend on the installed decoder. Clips are limited to three seconds in memory; no song, key or clip history is saved.
- Linux sound output requires pygame. For Arch/CachyOS install optional dependencies with `sudo pacman -S --needed python-pygame python-soundfile ffmpeg`. Windows source installation includes pygame and SoundFile; FFmpeg is optional on PATH. Windows hardware and portable audio output remain untested.
- Sounds are independent of RGB firmware and work with stock firmware when model-specific key input is available. Updated risk consent is required once in English, Spanish or Brazilian Portuguese.

### What's new in 4.6 — Review and privacy

- Extended [static audit](firmware/AUDIT.md): indirect deferred saving, addresses and unknown aliases. The earlier installer compared a complete device readback to the expected image before printing its target hash; this update has no new physical readback. No flash-backed profiles are implemented.
- Diagnostic window opens **only** from the Console button or Advanced menu. `--advanced` enables terminal output only in a console-capable source launch. Legacy startup preference has no effect. Counters display total and last-second separately. The native-mode action queues an exit after an in-progress frame.
- 30 FPS default, 60 recommended, 120 advanced; actual acknowledged changed frames per second are reported. USB reconnect resumes Music; hardware testing remains pending.
- Advanced controls allow reading the current track and RAM artwork cache independently. Turning either artwork or metadata off stops new artwork requests; clearing discards current cache and refreshes if enabled. No on-disk artwork history. Covers exclude low-saturation/dark colors, blend over time, and fall back to the configured manual palette when absent. Audio spectrum mode remains separate.
- FNF audio RGB delay is a saved manual 0–250 ms adjustment of the visual envelope only. It does not measure physical latency or change audio or actual keypresses.
- Advanced → Start music service closes the GUI and requests a transient user-systemd service. Stop music service stops it. No login autostart; reopening UNO takes ownership back. Physical/systemd session testing is pending.
- Optional 5-second Linux evdev event counter requires Gaming consent and stopped Gaming. It is **not USB polling rate**. Compatibility reports contain numeric USB descriptor fields, expected hashes (not a current readback) and current DFU presence; no serials or user paths. JSON import is bounded and validated; imported profiles cannot certify calibration or enable new media access.
- Windows portable workflow builds a windowed app; use source Python for CLI stdout. Windows remains experimental and physically untested.



### What's new in 4.5 — Safety and stability

- Read the [Stage 2 Hotfix audit](firmware/AUDIT.md): exact image hash, modified addresses, replacement-only diff, block bounds, and reviewed RAM/peripheral call paths. No complete proprietary firmware image is distributed. Independent physical bootloader recovery remains **unverified**; do not flash this update.
- Runtime HID commands are checked against an exact allowlist, including packet length and block range. Diagnostic console counts command attempts by type and per last second; forbidden commands are blocked before USB and raise a visible alert. The trace is local to the active process. The renderer never automatically turns native lighting on; if off, turn it on from the keyboard first.
- Closing UNO, stopping background playback or transferring ownership returns the keyboard to native mode when communication is possible. If explicitly continuing background playback, the worker re-enables custom mode; there may be a brief transition. A process crash or unplug cannot guarantee an exit acknowledgment. Firmware contains no new watchdog.
- Default LED matrix is the stock 5×14 table at 0x5554, excluding holes; unchanged mapping from prior releases. New profiles target 30 FPS. 120 FPS is an advanced option with a confirmation warning. Existing profiles retain their selections.
- GUI checks on reinsertion; an active music session can resume after a confirmed USB unplug, rechecking the protocol and sending a whole frame. Gamer is not automatically restarted after input disconnect. An optional user-systemd transient music service is documented below; no service is automatically installed or enabled.
- Windows is experimental, **not tested with physical hardware**. This update has offline tests; a real hardware or systemd session is not yet verified.

Check the supported model: `lsusb | grep 0603:0061`. USB ID alone does not establish exact firmware or board revision.

#### Optional Linux systemd user session (music only)

First complete setup, save a valid music profile, exit UNO, and stop any existing background playback. From the cloned source directory, with the model connected or ready to reconnect, explicitly start a transient service:

```bash
systemd-run --user --unit=furyts61-uno-music --collect --working-directory="$PWD" /usr/bin/python3 "$PWD/furyrgb.py" music-session
```

For status and stop:
```bash
systemctl --user status furyts61-uno-music
systemctl --user stop furyts61-uno-music
```

No root, no permanent unit, no login autostart and no keyboard event access. The exclusive device lease prevents racing another UNO session. The worker uses your saved music settings and pauses while the keyboard is absent, subject to the local audio/session permissions. This mode needs real-session testing; use the established detached mode if your systemd audio environment is incompatible.

### What's new in 4.4 — Hardware setup and diagnostics

- Setup reads the native status first, then checks the custom RGB protocol using read-only HID requests. A valid response confirms protocol compatibility, **not** an exact firmware hash. If custom compatibility cannot be confirmed, only native effects are enabled. No firmware flashing, backup extraction or writes to flash are offered in setup.
- Linux permissions are separated: rule 1 identifies the USB HID device, rule 2 grants the active session access to its vendor RGB interface, and optional rule 3 grants access to TS61 keyboard events for Gaming. Setup explains and copies only explicitly approved commands; it never runs sudo. Windows uses its existing HID driver. Gaming additionally requires explicit consent within the app, including for background playback.
- Open **Advanced → Guided calibration** to test one dim LED at a time (0–115) and confirm its physical key. Confirm all 61 keys before saving; cancellation preserves the previous mapping. The calibrated status is based on user confirmation, not automatic physical detection. Never calibrate in demo expecting a real device.
- Open **Advanced → Diagnostic console**, or launch the source with `python3 furyrgb.py --advanced` to see the current process's diagnostic trace on stdout. It is a read-only, bounded in-memory trace of instrumented commands, HID headers and operation results, not a shell or complete system/worker log. No key values, passwords, macro contents or media metadata are recorded by the console.
- Existing profiles are preserved. Upgrading from 4.3 presents the revised setup once. Use Help → Restart initial setup to revisit it.

**Firmware changes remain separate.** For actual firmware maintenance, do not attempt firmware maintenance without a manufacturer-documented hardware-specific procedure and independently verified recovery. The setup never flashes.

### What's new in 4.3

- First-run setup: an explicit unofficial-project, AI assistance and firmware-risk notice, with a required acknowledgement before the main UI opens. Choose English, Spanish or Brazilian Portuguese, one of 11 themes, and white/orange or black/red keyboard artwork.
- The welcome screen shows a short eased animation after saving. Setup does not reappear on ordinary launches. Choose **Restart initial setup** on Home or in Help to repeat it without erasing RGB mappings, macros or profiles. Closing setup before accepting does not activate keyboard control.
- Home can change the static keyboard illustration without changing physical lighting. Both transparent device images are based on supplied photos (AI-assisted cutouts); they are not live RGB previews.
- USB presence is checked separately from protocol compatibility; disconnected devices display a warning. Attach a compatible keyboard and use Connect to verify the custom protocol.
- Player-provided album covers now display next to the current song. Linux uses MPRIS/playerctl, Windows uses WinRT thumbnails. Images are bounded, cached in memory, and never recorded or uploaded. Only local art or the existing supported artwork URLs are used; not every player exposes artwork.
- Macros and RGB remain available on both platform backends. Actual Windows keyboard and media sessions still need hardware testing; no firmware changes.

### What's new in 4.2

- **FuryTS61 UNO** is the new display name of FuryRGB TS61. The repository URL, Linux launcher, and profile/runtime storage paths are unchanged for compatibility.
- **Macros & AFK** offers an explicitly started local key sequencer. Choose the WASD repeat preset or enter a sequence such as `CTRL+SHIFT+S, ENTER`. Set key hold time, interval, and one-shot or repeat. Press Stop or return to the UNO window to cancel; normal app closure also stops playback. No macro runs at startup or in the background after closing the app.
- All macro settings are saved in the profile. Demo mode never sends real keystrokes. Use only in applications where automation is allowed. No firmware changes.

#### Optional macro setup

RGB features do not require the optional macro dependency or virtual input permission. Linux uses [uinput](https://kernel.org/doc/html/latest/input/uinput.html) via python-evdev. On Arch/CachyOS, if you choose to enable this feature:

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

This grants **your user** access to the virtual input device for the current device lifetime; other processes running as your user can also use it. Do not execute UNO as root. Stop macros and close the app before revoking the temporary grant with `sudo setfacl -x "u:$USER" /dev/uinput`. The ACL may disappear on reboot or device recreation. On Windows the app uses the standard [SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput) API without elevation; protected applications may reject it. There is no bypass. Windows and genuine input on both platforms still require physical-session testing.

**Use:** Open Macros & AFK, choose WASD, press Start, confirm and switch to an allowed target within three seconds. To stop, return to UNO, click Stop, or close it normally. A forcibly terminated Windows process may not release a synthetic held key; use normal Stop/Close. Only RGB playback remains eligible for background worker mode.

### What's new in 4.1

- **RGB smoothing (0–100%)** in Music. Softens transitions using elapsed-time RGB interpolation rather than changing the animation speed or FPS target.
- **Fade smoothing (0–100%)** in Gaming. Rising RGB channels respond immediately; falling channels fade smoothly, including FNF. Start at 35–50% and adjust to taste. 0% preserves the original behavior.
- **FNF lane keys can be typed directly** in editable fields (e.g. `D`, `F`, `J`, `K`); dropdowns remain optional. Modifiers accept `Ctrl L/R`, `Shift L/R`, and `Alt L/R`; invalid or repeated physical keys are rejected.
- Both smoothing controls are saved in profiles and also used by background playback on Linux and Windows. Existing profiles default to 0%. Hardware updates are still limited by the selected FPS and actual USB throughput; native firmware effects are unchanged.
- No firmware update needed for users already running the required compatible custom firmware. Windows physical testing is still pending.

### What's new in 4.0

- Fury Command: original dark blue / cyan control center with a transparent TS61 product image, app mode, actual sent FPS during animation, target FPS, brightness and active palette.
- Home is the default view. Open Lighting for the large interactive keyboard, custom color wheel and brush tools. Music and Gaming keep running when changing pages.
- Bundled Tektur Regular and Bold, registered privately on Linux (Fontconfig) and Windows (GDI). If private registration fails, the system font is used. The Tektur files remain licensed under [SIL OFL 1.1](assets/fonts/OFL.txt), not MIT.
- The existing eleven themes remain available (eleven total). The new default is Fury Command; profiles and LED mapping are unchanged. The keyboard product cutout is AI-edited from the supplied reference and represents the device, not a live view of its LEDs.
- No firmware flash or protocol changes. Windows 4.0 requires physical testing.

### What's new in 3.9

- A shared HSV color wheel with brightness, editable HEX/RGB values, old/new preview and quick colors in Lighting, Music, Gaming and FNF.
- The Lighting editor opens in expanded painting mode. Click **More tools** to reveal selection groups, gradients, patterns and recent colors; **Expand editor** restores the larger keyboard. Drag a brush or eraser across multiple keys without skipping intermediate keys, and use the quick palette and undo/redo. Right-click a palette color to choose color B.
- Ten original audio-reactive interpretations of the reference effects: Soft vertical spectrum, Rock center burst, Clouds and flakes, Voice field, Liquid stream, Radial bloom, Cascading petals, Moonlit clouds, Sound mountains, and Silk rain. All work with manual or song-derived colors and the background worker.

This update does not modify firmware. The Windows backend remains experimental until tested on a physical TS61.


## Español

### Novedades de 4.7 — Sonidos del teclado

- **Teclado → Sonidos del teclado**: ocho sonidos originales, incluidos pedo caricaturesco, clic mecánico, pop, campana, bip retro, burbuja, láser y tecla suave.
- Importa un archivo local, preescúchalo, ajusta el volumen y activa explícitamente el sonido al pulsar el TS61. Deténlo en el mismo diálogo; se apaga al cerrar o desconectar. No se activa automáticamente ni se instala un permiso nuevo de entrada sin consentimiento.
- Importación: WAV, MP3, OGG, Opus, FLAC, AIFF y otros compatibles con SoundFile; FFmpeg opcional amplía a M4A, AAC, WMA, WebM, CAF y más. Los formatos dependen del decodificador instalado. Clips de tres segundos como máximo en memoria, sin historial de teclas, canciones o clips.
- La salida de audio Linux requiere pygame. En Arch/CachyOS instala dependencias opcionales con `sudo pacman -S --needed python-pygame python-soundfile ffmpeg`. El instalador de código fuente de Windows incluye pygame y SoundFile; FFmpeg es opcional en PATH. Windows y el audio portátil siguen sin probarse físicamente.
- Los sonidos son independientes del firmware RGB y funcionan con firmware original si está disponible la entrada específica del TS61. El aviso de riesgo actualizado debe aceptarse una vez en inglés, español o portugués de Brasil.

### Novedades de 4.6 — Revisión y privacidad

- [Auditoría estática ampliada](firmware/AUDIT.md): guardado indirecto, direcciones y alias desconocidos. El instalador anterior comparó la lectura completa del dispositivo antes de imprimir el hash objetivo; no hay nueva lectura física. No se implementan perfiles persistentes en flash.
- La consola se abre **solo** desde el botón Consola o Avanzado. `--advanced` solo habilita salida en terminal al ejecutar el código fuente desde consola. Preferencia antigua ignorada. Contadores acumulados y del último segundo separados. Modo nativo encola la salida tras la trama en curso.
- 30 FPS por defecto, 60 recomendado, 120 avanzado; se muestran tramas modificadas confirmadas por segundo. Música reanuda al reconectar; falta prueba física.
- Avanzado: lectura de canción y portadas/caché RAM independientes, opción de limpiar caché. Desactivar cualquiera impide nuevas descargas de portadas; limpiar actualiza si sigue habilitada. Sin historial de disco. Se excluyen grises y oscuros, con transición gradual y paleta manual por defecto sin portada. El espectro de audio es independiente.
- Retardo visual FNF manual guardado de 0–250 ms: no mide latencia física ni cambia audio o pulsaciones reales.
- Activar servicio musical cierra la ventana y solicita un servicio systemd de usuario transitorio. Desactivar lo detiene; no hay arranque automático y al abrir UNO se recupera el control. Pendiente de prueba en sesión real.
- Medidor opcional de 5 s de eventos evdev Linux con consentimiento Gamer y Gamer detenido: **no es polling USB**. Informe de compatibilidad con campos numéricos, hashes esperados y presencia DFU actual, sin seriales ni rutas. JSON acotado y validado; importar no certifica calibración ni habilita lectura de música nueva.
- El workflow para Windows prepara binario sin ventana de consola; para CLI usa Python desde terminal. Windows experimental, sin pruebas físicas.

### Novedades de 4.5 — Seguridad y estabilidad

- [Auditoría del hotfix](firmware/AUDIT.md) (en inglés): hash exacto, direcciones, diff de sustituciones y límites. No incluye firmware propietario completo. La recuperación física independiente aún no está verificada.
- Validación de comandos y bloques antes de USB, contadores totales y por segundo, alerta para comandos rechazados. Sin registrar pulsaciones. No se enciende automáticamente el brillo nativo.
- Al cerrar, detener segundo plano o transferir el control, retorna al modo nativo si hay comunicación. Si se solicitó seguir en segundo plano, el proceso reanuda RGB. No garantiza salida ante fallo o desconexión y no añade un watchdog al firmware.
- Mapa original de 5×14 (0x5554) sin huecos 0xFF, 30 FPS por defecto y advertencia para 120 FPS. Perfiles existentes conservados.
- Reconexión y reanudación de Música tras desconectar. Gamer no reinicia la lectura de entrada automáticamente. Servicio transitorio opcional de systemd de usuario, sin inicio automático: consulta el [README en inglés](README.md).
- Windows experimental, sin pruebas con hardware físico. La sesión real de systemd también queda pendiente de validar.

Comprueba el modelo con `lsusb | grep 0603:0061`. El identificador no demuestra la revisión exacta del firmware.

### Novedades de 4.4 — Hardware y diagnóstico

- El asistente consulta primero el estado nativo y después el protocolo RGB individual. Confirma compatibilidad del protocolo, no el hash exacto del firmware. Sin confirmación del protocolo personalizado solo se habilitan los efectos nativos. No flashea.
- Permisos Linux separados: identificación USB e interfaz RGB 02; lectura de pulsaciones del TS61 opcional solo para Gamer, con consentimiento en la aplicación incluso en segundo plano. El asistente copia comandos autorizados, no ejecuta sudo. Windows no necesita udev.
- **Avanzado → Calibración guiada**: prueba un LED tenue a la vez; confirma las 61 teclas antes de guardar. Cancelar conserva el mapa anterior.
- **Avanzado → Consola de diagnóstico**: traza acotada en memoria del proceso actual con comandos instrumentados y cabeceras HID, sin registrar teclas, contraseñas, secuencias ni canciones. `python3 furyrgb.py --advanced` también muestra la traza en la terminal. No es un shell ni un registro completo del sistema o del trabajador separado.
- Los perfiles se conservan; el asistente actualizado aparece una vez y puede relanzarse desde Ayuda.

### Novedades de 4.3

- Asistente inicial: aviso de proyecto no oficial, desarrollo con IA y riesgo del firmware; se debe aceptar para entrar. Elige idioma, uno de los 11 temas y la ilustración blanca/naranja o negra/roja del teclado.
- Transición animada de bienvenida al guardar. No aparece de nuevo en cada arranque. **Reiniciar pantalla de inicio**, en Inicio o Ayuda, vuelve a mostrarlo sin borrar mapas, macros ni perfiles RGB.
- Inicio permite alternar entre las ilustraciones transparentes del teclado. Se basan en fotos proporcionadas y editadas con IA; no representan los colores RGB en tiempo real.
- Advertencia cuando no se detecta el teclado por USB. Usa Conectar para verificar el protocolo personalizado.
- Portada de la canción junto al título, si el reproductor la proporciona mediante MPRIS/playerctl (Linux) o WinRT (Windows). Solo se muestran imágenes suministradas por el reproductor, acotadas y guardadas temporalmente en memoria.
- Macros y RGB conservan ambos backends. Windows aún requiere pruebas con hardware y sesión multimedia real. No cambia el firmware.

### Novedades de 4.2

- Nuevo nombre **FuryTS61 UNO** (antes FuryRGB TS61); se mantienen la ruta del repositorio, el lanzador Linux y los perfiles para facilitar la actualización.
- Nueva pestaña **Macros y AFK**: secuencia editable (W, A, S, D o CTRL+S), tiempo pulsado, pausa y ejecución única o repetición hasta detener. Cuenta regresiva de tres segundos. Solo funciona mientras la app está abierta, nunca se inicia automáticamente. Volver a UNO o pulsar Detener la cancela.
- Los ajustes se conservan en el perfil. En demo no se envían teclas reales. Úsalo solo donde se permita automatizar la entrada.

#### Permisos opcionales para macros en Linux

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

Estos permisos permiten a los procesos de tu usuario crear entradas virtuales mientras exista el dispositivo. No ejecutes UNO como root. Tras detener y cerrar la app, puedes retirar el permiso con `sudo setfacl -x "u:$USER" /dev/uinput`. RGB no necesita este permiso. Windows usa SendInput sin elevación; algunas aplicaciones pueden rechazar las entradas. No se intenta eludir restricciones. Cierra normalmente para liberar teclas; terminar el proceso por fuerza en Windows puede dejar una tecla simulada pulsada. Las pruebas con entrada real quedan pendientes.

### Novedades de 4.1

- **Fluidez RGB (0–100%)** en Música: suaviza los cambios de color según el tiempo transcurrido, independientemente de la velocidad y los FPS seleccionados.
- **Fluidez del desvanecimiento (0–100%)** en Gamer: respuesta inmediata al aumentar la intensidad de cada canal RGB y desvanecimiento suave al bajar, incluido FNF. Prueba 35–50%; 0% conserva el comportamiento anterior.
- **Escribe las teclas de los carriles FNF** directamente (p. ej. D, F, J, K), o usa la lista opcional. Los modificadores admiten Ctrl L/R, Shift L/R y Alt L/R. Se rechazan teclas inexistentes o repetidas.
- Los ajustes se guardan en los perfiles y funcionan también en segundo plano en Linux y Windows. Los perfiles antiguos empiezan en 0%. Los FPS reales siguen dependiendo del teclado y USB; los efectos nativos no cambian.
- No requiere otro flasheo si ya tienes el firmware personalizado compatible. El soporte Windows aún requiere pruebas físicas.

### Novedades de 4.0

- Fury Command: centro de control original oscuro con acentos cian, imagen del TS61 con transparencia, modo de la aplicación, FPS enviados y configurados, brillo y paleta activa.
- Inicio es la pantalla predeterminada. Iluminación conserva el editor ampliado, rueda de color y pincel. Música y Gamer siguen funcionando al cambiar de pestaña.
- Tektur Regular y Bold incluidos bajo [SIL OFL 1.1](assets/fonts/OFL.txt). Se registran de forma privada en Linux y Windows, con fuente del sistema de respaldo.
- Once temas en total; se conservan los diez anteriores. La imagen es una edición de IA de la referencia proporcionada, no una vista en vivo de los LEDs.
- El firmware y los perfiles no cambian. Windows 4.0 requiere pruebas físicas.

### Novedades de 3.9

- Rueda HSV compartida: valor, código HEX/RGB editable, vista del color anterior y nuevo y paleta rápida. Disponible en Iluminación, Música, Gamer y FNF.
- El editor abre con el teclado ampliado. **Más herramientas** muestra grupos, degradados, patrones y recientes; **Pintar en grande** vuelve al modo ampliado. Arrastra el pincel o borrador sin saltar teclas intermedias. Clic derecho en la paleta rápida selecciona el color B.
- Diez efectos reactivos nuevos inspirados en el video; 86 visualizadores en total. Funcionan con colores manuales o automáticos y en segundo plano.

No se modifica el firmware. Windows continúa en estado experimental hasta realizar pruebas físicas.


## Português (Brasil)

### Novidades da versão 4.7 — Sons do teclado

- **Teclado → Sons do teclado**: oito sons originais, incluindo pum de desenho animado, clique mecânico, pop, sino, bipe retrô, bolha, laser e tecla suave.
- Importe um arquivo de áudio local, ouça uma prévia, ajuste o volume e ative explicitamente o som das teclas do TS61. Desative na mesma janela; os sons param ao sair ou desconectar. Não há ativação automática nem nova permissão de entrada sem consentimento.
- Importação: WAV, MP3, OGG, Opus, FLAC, AIFF e outros formatos do SoundFile; FFmpeg opcional amplia para M4A, AAC, WMA, WebM, CAF e mais. Os formatos dependem do decodificador instalado. Clipes de até três segundos na memória, sem histórico de teclas, músicas ou clipes.
- A saída de áudio no Linux requer pygame. No Arch/CachyOS instale as dependências opcionais com `sudo pacman -S --needed python-pygame python-soundfile ffmpeg`. A instalação a partir do código-fonte no Windows inclui pygame e SoundFile; FFmpeg é opcional no PATH. Windows e o áudio portátil ainda não foram testados fisicamente.
- Os sons independem do firmware RGB e funcionam com o firmware original se a entrada específica do TS61 estiver disponível. O aviso atualizado deve ser aceito uma vez em inglês, espanhol ou português do Brasil.

### Novidades da versão 4.6 — Revisão e privacidade

- [Auditoria estática ampliada](firmware/AUDIT.md): gravação indireta, endereços e aliases desconhecidos. O instalador anterior comparou a leitura completa antes de imprimir o hash alvo; não houve nova leitura física. Perfis persistentes em flash não foram implementados.
- O console abre **apenas** pelo botão Console ou menu Avançado. `--advanced` só habilita a saída no terminal ao executar o código-fonte pelo console. Preferência antiga ignorada. Contagem acumulada e do último segundo separadas. Modo nativo aguarda o quadro em curso.
- 30 FPS padrão, 60 recomendado, 120 avançado; mostra quadros modificados confirmados por segundo. Música retoma ao reconectar; falta teste físico.
- Avançado: leitura da música e capas/cache RAM independentes; limpeza do cache. Desativar qualquer opção impede novas solicitações de capas; limpar atualiza se estiver habilitado. Sem histórico em disco. Exclui cinza/escuro, transição gradual e paleta manual sem capa. Espectro de áudio é separado.
- Atraso visual FNF manual salvo de 0–250 ms: não mede latência física nem altera áudio ou teclas reais.
- Ativar serviço musical fecha a janela e solicita serviço systemd transitório do usuário. Desativar o encerra; sem início automático. Reabrir UNO retoma o controle. Teste real pendente.
- Medidor opcional de 5 s de eventos evdev Linux com consentimento Gamer e Gamer parado: **não é polling USB**. Relatório com campos numéricos USB, hashes esperados e presença DFU atual, sem números de série ou caminhos. JSON limitado e validado; importar não certifica calibração nem permite nova leitura de música.
- Workflow Windows prepara aplicativo sem console; use Python no terminal para CLI. Windows experimental, sem teste físico.

### Novidades da versão 4.5 — Segurança e estabilidade

- [Auditoria do hotfix](firmware/AUDIT.md) em inglês: hash, endereços, diff de substituições e limites. Sem imagem proprietária completa. A recuperação física independente ainda não foi validada.
- Validação dos comandos e blocos antes do USB, contadores totais e por segundo, alerta para comandos rejeitados. Sem registrar teclas. Não liga a iluminação nativa automaticamente.
- Ao fechar, parar a reprodução em segundo plano ou transferir o controle, retorna ao modo nativo se houver comunicação. Quando solicitado, o trabalhador retoma RGB em segundo plano. Não garante a saída em falhas ou desconexão e não adiciona watchdog ao firmware.
- Matriz original 5×14 (0x5554), sem lacunas 0xFF, 30 FPS padrão e aviso para 120 FPS. Perfis preservados.
- Reconexão e retomada de Música após desconectar. Gamer não reinicia a leitura de entrada automaticamente. Serviço transitório opcional do systemd de usuário, sem início automático: consulte o [README em inglês](README.md).
- Windows experimental, sem teste com hardware físico. A sessão real do systemd também precisa de validação.

Confira o modelo com `lsusb | grep 0603:0061`. O identificador não comprova a revisão de firmware.

### Novidades da versão 4.4 — Hardware e diagnóstico

- O assistente consulta primeiro o estado nativo e depois o protocolo RGB individual. Confirma a compatibilidade do protocolo, não o hash exato do firmware. Sem confirmação do protocolo personalizado, apenas efeitos nativos são habilitados. Não grava firmware.
- Permissões Linux separadas: identificação USB e interface RGB 02; leitura opcional de eventos do TS61 apenas para Gamer, com consentimento no aplicativo inclusive em segundo plano. O assistente copia comandos autorizados, sem executar sudo. Windows não precisa de udev.
- **Avançado → Calibração guiada**: teste um LED com brilho baixo por vez; confirme todas as 61 teclas antes de salvar. Cancelar mantém o mapa anterior.
- **Avançado → Console de diagnóstico**: registro limitado em memória do processo atual com comandos instrumentados e cabeçalhos HID, sem registrar teclas, senhas, sequências ou músicas. `python3 furyrgb.py --advanced` também mostra o diagnóstico no terminal. Não é um shell nem um log completo do sistema ou de outro processo.
- Os perfis são preservados; o assistente atualizado aparece uma vez e pode ser reaberto em Ajuda.

### Novidades da versão 4.3

- Assistente inicial: aviso de projeto não oficial, desenvolvimento com IA e risco de firmware; é necessário aceitar para entrar. Escolha idioma, um dos 11 temas e a ilustração do teclado branco/laranja ou preto/vermelho.
- Animação de boas-vindas ao salvar. O assistente não aparece novamente em cada abertura. **Reiniciar configuração inicial**, em Início ou Ajuda, permite repetir sem apagar mapas, macros ou perfis RGB.
- Início permite alternar as ilustrações transparentes do teclado. São fotos fornecidas e editadas com IA, não uma visualização RGB em tempo real.
- Aviso quando o teclado não é detectado via USB. Use Conectar para verificar o protocolo personalizado.
- Capa da música junto ao título, se o reprodutor disponibilizar via MPRIS/playerctl (Linux) ou WinRT (Windows). Imagens fornecidas pelo reprodutor, limitadas e mantidas temporariamente em memória.
- Macros e RGB mantêm os dois backends. Windows ainda precisa de testes reais de hardware e mídia. Firmware inalterado.

### Novidades da versão 4.2

- Novo nome **FuryTS61 UNO** (antes FuryRGB TS61); URL do repositório, inicializador Linux e perfis permanecem compatíveis.
- Nova página **Macros e AFK**: sequência editável (W, A, S, D ou CTRL+S), duração, pausa e execução única ou repetição até parar. Contagem regressiva de três segundos. Voltar à janela, clicar em Parar ou fechar normalmente interrompe a macro. Nenhuma execução automática ou em segundo plano após fechar.
- As configurações são salvas no perfil. A demonstração não envia teclas reais. Use apenas onde a automação for permitida.

#### Permissões opcionais de macros no Linux

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

Isso permite que processos do seu usuário enviem entradas virtuais enquanto o dispositivo existir. Não execute UNO como root. Após parar e fechar o aplicativo, remova a permissão com `sudo setfacl -x "u:$USER" /dev/uinput`. O RGB não precisa dessa permissão. Windows usa SendInput sem elevação; aplicativos protegidos podem rejeitar eventos. Nenhuma tentativa de contornar restrições. Feche normalmente para liberar as teclas; encerramento forçado no Windows pode deixar uma tecla simulada pressionada. Testes de entrada em sessões reais estão pendentes.

### Novidades da versão 4.1

- **Suavização RGB (0–100%)** em Música: interpola as transições de cor pelo tempo decorrido, sem alterar a velocidade ou o limite de FPS.
- **Suavização do desvanecimento (0–100%)** em Gamer: resposta imediata ao aumento de intensidade de cada canal RGB e redução suave, inclusive em FNF. Experimente 35–50%; 0% preserva o comportamento anterior.
- **Digite as teclas das faixas FNF** diretamente (ex.: D, F, J, K), ou use a lista opcional. Modificadores aceitam Ctrl L/R, Shift L/R e Alt L/R. Teclas inexistentes ou repetidas são rejeitadas.
- As configurações são salvas nos perfis e funcionam em segundo plano no Linux e Windows. Perfis antigos começam em 0%. Os FPS reais dependem do teclado e USB; efeitos nativos não mudam.
- Não é necessário regravar o firmware se já estiver usando o firmware personalizado compatível. Windows ainda precisa de testes físicos.

### Novidades da versão 4.0

- Fury Command: central de controle original escura com detalhes ciano, imagem transparente do TS61, modo do aplicativo, FPS enviados e configurados, brilho e paleta ativa.
- Início é a tela padrão. Iluminação mantém o editor ampliado, roda de cores e pincel. Música e Gamer continuam ativos ao mudar de aba.
- Tektur Regular e Bold incluídas sob [SIL OFL 1.1](assets/fonts/OFL.txt), registradas de forma privada no Linux e Windows, com fonte do sistema como alternativa.
- Onze temas, incluindo os dez anteriores. A imagem é uma edição por IA da referência fornecida, não uma visualização ao vivo dos LEDs.
- O firmware e os perfis não são alterados. Windows 4.0 ainda requer testes físicos.

### Novidades da versão 3.9

- Roda HSV compartilhada: valor, edição HEX/RGB, cor anterior e nova e paleta rápida. Disponível em Iluminação, Música, Gamer e FNF.
- O editor abre com o teclado ampliado. **Mais ferramentas** revela grupos, gradientes, padrões e cores recentes; **Expandir editor** restaura o teclado maior. Arraste o pincel ou a borracha sem pular teclas intermediárias. Clique com o botão direito na paleta rápida para selecionar a cor B.
- Dez novos efeitos reativos inspirados no vídeo: 86 visualizadores no total. Funcionam com cores manuais ou automáticas e em segundo plano.

O firmware não é modificado. O suporte ao Windows ainda é experimental até os testes físicos.


