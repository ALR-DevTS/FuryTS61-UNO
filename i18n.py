"""Display-only localization. Spanish internal identifiers remain stable for profiles."""
import os
import json

LANGUAGES = {"en": "English", "es": "Español", "pt_BR": "Português (Brasil)"}
LANG = "en"

# Canonical Spanish string | English | Brazilian Portuguese.
# Keep the source keys stable, including when adding new translations.
_ROWS = """
Fury Command|Fury Command|Fury Command
Inicio|Home|Início
Centro de control|Control center|Central de controle
CONTROL CENTER|CONTROL CENTER|CENTRAL DE CONTROLE
Editar iluminación|Edit lighting|Editar iluminação
Calibrar teclado|Calibrate keyboard|Calibrar teclado
Estado del teclado|Keyboard status|Status do teclado
Modo de la app|App mode|Modo do aplicativo
Paleta activa|Active palette|Paleta ativa
61 teclas · RGB individual|61 keys · Per-key RGB|61 teclas · RGB individual
{n} visualizadores|{n} visualizers|{n} visualizadores
{n} efectos reactivos|{n} reactive effects|{n} efeitos reativos
Abrir editor|Open editor|Abrir editor
Abrir visualizador|Open visualizer|Abrir visualizador
Abrir Gamer|Open Gaming|Abrir Gamer
Efecto: {name}|Effect: {name}|Efeito: {name}
Perfil del editor|Editor profile|Perfil do editor
Enviados: {n:.0f} FPS|Sent: {n:.0f} FPS|Enviados: {n:.0f} FPS
Sin animación en curso|No animation running|Sem animação ativa
Midiendo FPS…|Measuring FPS…|Medindo FPS…
Espectro vertical suave|Soft vertical spectrum|Espectro vertical suave
Estallido central rock|Rock center burst|Explosão central rock
Nubes y copos|Clouds and flakes|Nuvens e flocos
Campo de voz|Voice field|Campo vocal
Corriente líquida|Liquid stream|Corrente líquida
Floración radial|Radial bloom|Floração radial
Pétalos en cascada|Cascading petals|Pétalas em cascata
Luna entre nubes|Moonlit clouds|Lua entre nuvens
Montañas sonoras|Sound mountains|Montanhas sonoras
Lluvia de seda|Silk rain|Chuva de seda
Rueda de color|Color wheel|Roda de cores
Anterior|Previous|Anterior
Nuevo|New|Novo
Código HEX|HEX code|Código HEX
Más herramientas|More tools|Mais ferramentas
Pintar en grande|Expand editor|Expandir editor
Fury Strike|Fury Strike|Fury Strike
Sin reproducción detectada|No media detected|Nenhuma reprodução detectada
Metadatos del reproductor|Player metadata|Metadados do reprodutor
Reproduciendo|Playing|Reproduzindo
En pausa|Paused|Em pausa
Seguir Gamer al cerrar|Keep Gaming on window close|Continuar Gamer ao fechar
Detén Gamer para dejar de escuchar el TS61.|Stop Gaming to release TS61 input.|Pare Gamer para liberar a entrada do TS61.
Gamer en segundo plano: {effect} · {fps} FPS|Background Gaming: {effect} · {fps} FPS|Gamer em segundo plano: {effect} · {fps} FPS
Explosión de tecla|Key burst|Explosão da tecla
Ondas cuadradas|Square ripples|Ondas quadradas
Lluvia de tecla|Key rain|Chuva da tecla
Rayos diagonales|Diagonal rays|Raios diagonais
Barrido vertical|Vertical sweep|Varredura vertical
Pulso global|Global pulse|Pulso global
Vecinos|Neighbors|Vizinhos
Eco doble|Double echo|Eco duplo
Estela cromática|Chromatic trail|Rastro cromático
Cometa horizontal|Horizontal comet|Cometa horizontal
Anillos dobles|Twin rings|Anéis duplos
Constelación|Constellation|Constelação
FNF ondas|FNF ripples|Ondas FNF
FNF columnas|FNF columns|Colunas FNF
FNF combo|FNF chord glow|Brilho de acordes FNF
FNF musical|FNF music pulse|Pulso musical FNF
Torres de frecuencia|Frequency towers|Torres de frequência
Horizonte sonoro|Sound horizon|Horizonte sonoro
Tricolor dinámico|Dynamic tricolor|Tricolor dinâmico
Marea cruzada|Cross tide|Maré cruzada
Surco musical|Music groove|Sulco musical
Cometas gemelos|Twin comets|Cometas gêmeos
Halo grave|Bass halo|Halo grave
Constelación orbital|Orbital constellation|Constelação orbital
Polvo cósmico|Cosmic dust|Poeira cósmica
Lluvia de colores|Color rain|Chuva de cores
Cristal sonoro|Sound crystal|Cristal sonoro
Portada viva|Living artwork|Capa viva
Portada + ritmo|Artwork + rhythm|Capa + ritmo
Personalizar FNF|Customize FNF|Personalizar FNF
Cuatro carriles FNF|Four FNF lanes|Quatro pistas FNF
Elige las teclas físicas que usas en el juego. No cambia tus controles del juego.|Choose the physical keys you play with. This does not change your in-game controls.|Escolha as teclas físicas que usa no jogo. Isso não altera seus controles no jogo.
Color del carril|Lane color|Cor da pista
Brillo en reposo FNF|FNF idle brightness|Brilho FNF em repouso
En color automático se usa la paleta musical; los colores manuales se conservan.|Automatic color modes use the song palette; manual colors are preserved.|Os modos automáticos usam a paleta musical; as cores manuais são preservadas.
Elige cuatro teclas FNF distintas.|Choose four different FNF keys.|Escolha quatro teclas FNF diferentes.
Audio no disponible; reacción a teclas activa.|Audio unavailable; key reactions still active.|Áudio indisponível; reação às teclas ativa.
Restablecer|Reset|Redefinir
Guardar|Save|Salvar
Gamer|Gaming|Gamer
Destello|Key flash|Flash da tecla
Onda expansiva|Ripple|Onda expansiva
Onda lateral|Side wave|Onda lateral
Fila reactiva|Reactive row|Linha reativa
Columna reactiva|Reactive column|Coluna reativa
Cruz reactiva|Reactive cross|Cruz reativa
Estela|Trail|Rastro
Doble pulso|Double pulse|Pulso duplo
Arcoíris reactivo|Reactive rainbow|Arco-íris reativo
WASD gamer|Gaming WASD|WASD gamer
FNF gamer|FNF lanes|Pistas FNF
Rebote|Bounce|Rebote
Manual|Manual|Manual
Espectro automático|Audio-driven colors|Cores pelo áudio
Portada del álbum|Album artwork|Capa do álbum
Origen de los colores|Color source|Fonte das cores
Paleta activa: |Active palette: |Paleta ativa: 
Efectos reactivos|Reactive effects|Efeitos reativos
Duración del efecto|Effect duration|Duração do efeito
Fondo del editor|Editor background|Fundo do editor
Colores reactivos|Reactive colors|Cores reativas
Color A|Color A|Cor A
Gamer activo|Gaming mode active|Modo gamer ativo
Gamer activo · {real:.0f}/{target} FPS enviados|Gaming active · {real:.0f}/{target} FPS sent|Gamer ativo · {real:.0f}/{target} FPS enviados
Minimiza la ventana para jugar. Detén Gamer para dejar de escuchar el TS61.|Minimize the window to play. Stop Gaming to stop receiving TS61 key events.|Minimize a janela para jogar. Pare o modo Gamer para parar de receber eventos do TS61.
Solo se usan pulsaciones del TS61 para iluminar. No se guardan ni se transmiten.|Only TS61 key events are used for lighting. Nothing is saved or transmitted.|Apenas eventos de teclas do TS61 são usados para iluminação. Nada é salvo ou transmitido.
Demo: haz clic en las teclas de la vista previa.|Demo: click keys on the preview.|Demo: clique nas teclas na prévia.
No se encontró la entrada del TS61.|TS61 keyboard input not found.|Entrada do TS61 não encontrada.
Permiso de entrada TS61: actualiza la regla udev y reconecta.|TS61 input permission: update the udev rule and reconnect.|Permissão de entrada TS61: atualize a regra udev e reconecte.
Se desconectó la entrada del TS61.|TS61 keyboard input disconnected.|Entrada do TS61 desconectada.
No se pudo iniciar la entrada del TS61.|Could not start TS61 keyboard input.|Não foi possível iniciar a entrada do TS61.
Ajustes de iluminación inválidos|Invalid lighting settings|Configurações de iluminação inválidas
Falta hidapi. Instala requirements-windows.txt.|hidapi is missing. Install requirements-windows.txt.|hidapi ausente. Instale requirements-windows.txt.
Falta PyAudioWPatch. Instala requirements-windows.txt.|PyAudioWPatch is missing. Install requirements-windows.txt.|PyAudioWPatch ausente. Instale requirements-windows.txt.
No se pudo configurar HID.|Could not configure HID.|Não foi possível configurar HID.
HID no conectado.|HID not connected.|HID não conectado.
Formato de audio no compatible.|Unsupported audio format.|Formato de áudio não compatível.
Falta tkinter. Instala Python con Tcl/Tk.|Tkinter is missing. Install Python with Tcl/Tk.|Tkinter ausente. Instale o Python com Tcl/Tk.
Seguir al cerrar la ventana|Keep playing when window closes|Continuar ao fechar a janela
El directorio de reproducción no es privado.|The playback directory is not private.|O diretório de reprodução não é privado.
No ejecutes FuryRGB como root.|Do not run FuryRGB as root.|Não execute o FuryRGB como root.
El visualizador en segundo plano terminó.|The background visualizer exited.|O visualizador em segundo plano foi encerrado.
El visualizador en segundo plano no respondió.|The background visualizer did not respond.|O visualizador em segundo plano não respondeu.
FuryRGB ya está abierto.|FuryRGB is already open.|O FuryRGB já está aberto.
Error en segundo plano: |Background error: |Erro em segundo plano: 
No hay visualizador en segundo plano.|No background visualizer is running.|Não há visualizador em segundo plano.
FuryRGB está abierto; utiliza el botón Detener.|FuryRGB is open; use the Stop button.|O FuryRGB está aberto; use o botão Parar.
Visualizador en segundo plano: {effect} · {fps} FPS|Background visualizer: {effect} · {fps} FPS|Visualizador em segundo plano: {effect} · {fps} FPS
Visualizador en segundo plano detenido.|Background visualizer stopped.|Visualizador em segundo plano parado.
Iluminación|Lighting|Iluminação
Música|Music|Música
Efectos nativos|Native effects|Efeitos nativos
Calibración|Calibration|Calibração
Pincel|Brush|Pincel
Borrador|Eraser|Borracha
Cuentagotas|Eyedropper|Conta-gotas
Relleno|Fill|Preenchimento
Selección|Selection|Seleção
Degradado|Gradient|Gradiente
Violeta|Violet|Violeta
Fury Rojo|Fury Red|Fury Vermelho
Cian|Cyan|Ciano
Verde|Green|Verde
Azul medianoche|Midnight Blue|Azul Meia-noite
Rosa neón|Neon Pink|Rosa Neon
Claro|Light|Claro
Archivo|File|Arquivo
Exportar perfil…|Export profile…|Exportar perfil…
Cargar perfil…|Load profile…|Carregar perfil…
Salir|Exit|Sair
Edición|Edit|Editar
Deshacer  (Ctrl+Z)|Undo  (Ctrl+Z)|Desfazer  (Ctrl+Z)
Rehacer  (Ctrl+Y)|Redo  (Ctrl+Y)|Refazer  (Ctrl+Y)
Seleccionar todo  (Ctrl+A)|Select all  (Ctrl+A)|Selecionar tudo  (Ctrl+A)
Teclado|Keyboard|Teclado
Conectar|Connect|Conectar
Aplicar al teclado  (Ctrl+Enter)|Apply to keyboard  (Ctrl+Enter)|Aplicar ao teclado  (Ctrl+Enter)
Restaurar modo nativo|Restore native mode|Restaurar modo nativo
Restablecer mapa de LEDs|Reset LED map|Redefinir mapa de LEDs
Tema|Theme|Tema
Elegir tema…|Choose theme…|Escolher tema…
Ayuda|Help|Ajuda
Atajos de teclado|Keyboard shortcuts|Atalhos de teclado
Idioma|Language|Idioma
Modo demostración|Demo mode|Modo de demonstração
Listo para conectar|Ready to connect|Pronto para conectar
Editor|Editor|Editor
○  Sin conexión|○  Disconnected|○  Desconectado
●  RFG61 conectado|●  RFG61 connected|●  RFG61 conectado
APLICAR AL TECLADO|APPLY TO KEYBOARD|APLICAR AO TECLADO
Modo nativo|Native mode|Modo nativo
Aplicar en vivo|Live apply|Aplicar em tempo real
Brillo|Brightness|Brilho
Mostrar índices|Show indices|Mostrar índices
Herramientas|Tools|Ferramentas
↶ Deshacer|↶ Undo|↶ Desfazer
↷ Rehacer|↷ Redo|↷ Refazer
Color|Color|Cor
Color B|Color B|Cor B
(degradado / ajedrez)|(gradient / checkerboard)|(gradiente / xadrez)
Tono|Hue|Matiz
Saturación|Saturation|Saturação
Valor|Value|Valor
Recientes|Recent|Recentes
Paleta|Palette|Paleta
Todas|All|Todas
Ninguna|None|Nenhuma
Invertir|Invert|Inverter
Fila|Row|Linha
Columna|Column|Coluna
Letras|Letters|Letras
Números|Numbers|Números
Modificadores|Modifiers|Modificadores
Pintar selección|Paint selection|Pintar seleção
Ctrl o Shift suma teclas · arrastra con Selección para marcar varias|Ctrl or Shift adds keys · drag with Selection to select multiple keys|Ctrl ou Shift adiciona teclas · arraste com Seleção para marcar várias
Patrones y degradados|Patterns and gradients|Padrões e gradientes
Color A → B|Color A → B|Cor A → B
Aplicar degradado|Apply gradient|Aplicar gradiente
Patrones|Patterns|Padrões
Ajedrez A/B|Checkerboard A/B|Xadrez A/B
Uniforme|Solid|Uniforme
Aleatorio|Random|Aleatório
Apagar|Off|Desligar
Con 2 o más teclas marcadas solo se cambian esas; si no, todo el teclado.|With 2 or more selected keys, only those change; otherwise, the whole keyboard.|Com 2 ou mais teclas selecionadas, apenas elas mudam; caso contrário, todo o teclado.
Efectos|Effects|Efeitos
Reproducción|Playback|Reprodução
▶  Iniciar|▶  Start|▶  Iniciar
■  Detener|■  Stop|■  Parar
FPS máximos|Max FPS|FPS máximos
Sensibilidad|Sensitivity|Sensibilidade
Velocidad|Speed|Velocidade
Cambiar de efecto automáticamente|Automatically cycle effects|Alternar efeitos automaticamente
Cambiar cada|Change every|Mudar a cada
Colores del audio|Audio colors|Cores do áudio
Paletas|Palettes|Paletas
Efectos integrados del teclado|Built-in keyboard effects|Efeitos integrados do teclado
Son efectos del propio teclado. Elegir uno sale del modo personalizado de la app.|These are built-in keyboard effects. Choosing one exits the custom mode.|São efeitos do próprio teclado. Escolher um sai do modo personalizado.
Calibrar orden físico|Calibrate physical order|Calibrar ordem física
Índice LED|LED index|Índice do LED
Probar índice|Test index|Testar índice
Asignar a tecla|Assign to key|Atribuir à tecla
◀ Tecla anterior|◀ Previous key|◀ Tecla anterior
Tecla siguiente ▶|Next key ▶|Próxima tecla ▶
Restablecer mapa|Reset map|Redefinir mapa
El mapa inicial es de referencia: confirma cada tecla con la prueba.|The initial map is a reference: verify each key using the test.|O mapa inicial é uma referência: confirme cada tecla usando o teste.
Cómo calibrar|How to calibrate|Como calibrar
Atajos|Shortcuts|Atalhos
Índice entre 0 y 115|Index must be between 0 and 115|Índice entre 0 e 115
Índice asignado|Index assigned|Índice atribuído
Mapa de referencia restaurado|Reference map restored|Mapa de referência restaurado
Enviando…|Sending…|Enviando…
Ocupado; espera un momento y vuelve a intentar.|Busy; wait a moment and try again.|Ocupado; aguarde um momento e tente novamente.
Enviando iluminación…|Sending lighting…|Enviando iluminação…
Conectado · protocolo individual confirmado|Connected · per-key protocol confirmed|Conectado · protocolo por tecla confirmado
Buscando teclado…|Searching for keyboard…|Procurando teclado…
Modo nativo restaurado|Native mode restored|Modo nativo restaurado
Iluminación aplicada|Lighting applied|Iluminação aplicada
Simulación|Simulation|Simulação
Perfil inválido|Invalid profile|Perfil inválido
Ajustes de audio inválidos|Invalid audio settings|Configurações de áudio inválidas
Perfil JSON|JSON profile|Perfil JSON
Perfil exportado|Profile exported|Perfil exportado
Perfil cargado|Profile loaded|Perfil carregado
FuryRGB TS61 · Apariencia|FuryRGB TS61 · Appearance|FuryRGB TS61 · Aparência
Elige tu tema|Choose your theme|Escolha seu tema
La apariencia no cambia los colores físicos del teclado.|Appearance does not change the keyboard's physical colors.|A aparência não altera as cores físicas do teclado.
Aplicar tema|Apply theme|Aplicar tema
Cancelar|Cancel|Cancelar
Cambiar tema|Change theme|Alterar tema
Se detendrá el visualizador musical. ¿Continuar?|The music visualizer will stop. Continue?|O visualizador musical será interrompido. Continuar?
Se detendrá el visualizador musical para cambiar el tema. ¿Continuar?|The music visualizer will stop to change the theme. Continue?|O visualizador musical será interrompido para alterar o tema. Continuar?
Cambiar idioma|Change language|Alterar idioma
Se detendrá el visualizador musical para cambiar el idioma. ¿Continuar?|The music visualizer will stop to change the language. Continue?|O visualizador musical será interrompido para alterar o idioma. Continuar?
Conecta exactamente un FuryCube RFG61 en modo normal.|Connect exactly one FuryCube RFG61 in normal mode.|Conecte exatamente um FuryCube RFG61 no modo normal.
Color inválido|Invalid color|Cor inválida
Mapa inválido|Invalid map|Mapa inválido
Frame incorrecto|Invalid frame|Quadro inválido
Envío HID incompleto|Incomplete HID write|Envio HID incompleto
Sin respuesta del teclado|No response from the keyboard|Sem resposta do teclado
Operación no autorizada|Unauthorized operation|Operação não autorizada
Operación nativa no autorizada|Unauthorized native operation|Operação nativa não autorizada
No se confirmó el frame|Frame not acknowledged|Quadro não confirmado
Faltan pactl/parec (instala libpulse).|pactl/parec are missing (install libpulse).|pactl/parec ausentes (instale libpulse).
No se encontró el monitor de la salida de audio.|Audio output monitor not found.|Monitor da saída de áudio não encontrado.
La captura de audio terminó.|Audio capture ended.|A captura de áudio terminou.
No se activó el modo personalizado|Custom mode did not activate|O modo personalizado não foi ativado
El teclado salió del modo personalizado|The keyboard exited custom mode|O teclado saiu do modo personalizado
Respuesta HID inesperada: |Unexpected HID response: |Resposta HID inesperada: 
Modo personalizado rechazado: |Custom mode rejected: |Modo personalizado rejeitado: 
Perfil inválido: |Invalid profile: |Perfil inválido: 
Error: |Error: |Erro: 
Actual: |Current: |Atual: 
Seleccionado: |Selected: |Selecionado: 
  (actual)|  (current)|  (atual)
{key}  ·  índice {index}  ·  {count} seleccionada(s)|{key}  ·  index {index}  ·  {count} selected|{key}  ·  índice {index}  ·  {count} selecionada(s)
Probando índice {n}…|Testing index {n}…|Testando índice {n}…
Efecto {n}|Effect {n}|Efeito {n}
Efecto nativo {n:02d}|Native effect {n:02d}|Efeito nativo {n:02d}
Música activa · {real:.0f}/{target} FPS enviados|Music active · {real:.0f}/{target} FPS sent|Música ativa · {real:.0f}/{target} FPS enviados
FuryRGB TS61: iluminación del FuryCube RFG61|FuryRGB TS61: lighting for the FuryCube RFG61|FuryRGB TS61: iluminação do FuryCube RFG61
Simula el teclado (para probar la interfaz sin hardware)|Simulate the keyboard (test the interface without hardware)|Simula o teclado (teste a interface sem hardware)
Falta tkinter (en Arch/CachyOS: sudo pacman -S tk)|Tkinter is missing (Arch/CachyOS: sudo pacman -S tk)|Tkinter ausente (Arch/CachyOS: sudo pacman -S tk)
Espectro|Spectrum|Espectro
Ondas|Waves|Ondas
Radiales|Radial|Radiais
Partículas|Particles|Partículas
Ambiente|Ambient|Ambiente
Ecualizador|Equalizer|Equalizador
Picos|Peaks|Picos
Espectro arcoíris|Rainbow spectrum|Espectro arco-íris
Barras horizontales|Horizontal bars|Barras horizontais
Barras dobles|Double bars|Barras duplas
Cortina|Curtain|Cortina
Espejo|Mirror|Espelho
Columnas espejo|Mirrored columns|Colunas espelhadas
Filas espejo|Mirrored rows|Linhas espelhadas
Dos tonos|Two tones|Dois tons
Graves|Bass|Graves
Medios|Midrange|Médios
Agudos|Treble|Agudos
Pulso|Pulse|Pulso
Onda|Wave|Onda
Onda inversa|Reverse wave|Onda reversa
Doble onda|Double wave|Onda dupla
Diagonal inversa|Reverse diagonal|Diagonal inversa
Serpiente|Snake|Serpente
Océano|Ocean|Oceano
Prisma|Prism|Prisma
Marea|Tide|Maré
Diamante|Diamond|Diamante
Anillos|Rings|Anéis
Explosión|Explosion|Explosão
Túnel|Tunnel|Túnel
Corazón|Heart|Coração
Latido|Heartbeat|Batimento
Ondas de choque|Shockwaves|Ondas de choque
Espiral|Spiral|Espiral
Vórtice|Vortex|Vórtice
Caleidoscopio|Kaleidoscope|Caleidoscópio
Órbita|Orbit|Órbita
Centro|Center|Centro
Borde|Border|Borda
Esquinas|Corners|Cantos
Cruce|Cross|Cruz
Lluvia|Rain|Chuva
Cascada inversa|Reverse waterfall|Cascata inversa
Nieve|Snow|Neve
Estrellas|Stars|Estrelas
Chispas|Sparks|Faíscas
Luciérnagas|Fireflies|Vaga-lumes
Píxeles|Pixels|Pixels
Fuegos artificiales|Fireworks|Fogos de artifício
Relámpago|Lightning|Relâmpago
Cometa|Comet|Cometa
Fuego|Fire|Fogo
Arcoíris|Rainbow|Arco-íris
Degradado vivo|Live gradient|Gradiente vivo
Nebulosa|Nebula|Nebulosa
Respiración|Breathing|Respiração
Ajedrez|Checkerboard|Xadrez
Mosaico|Mosaic|Mosaico
Neón|Neon|Neon
Atardecer|Sunset|Pôr do sol
Bosque|Forest|Floresta
Hielo|Ice|Gelo
VU Meter|VU Meter|Medidor VU
Diagonal|Diagonal|Diagonal
Zigzag|Zigzag|Zigue-zague
Radial|Radial|Radial
Radar|Radar|Radar
Matrix|Matrix|Matrix
Aurora|Aurora|Aurora
Lava|Lava|Lava
Plasma|Plasma|Plasma
OLED|OLED|OLED
Retro Blocks|Retro Blocks|Retro Blocks
Original|Original|Original
Sakura|Sakura|Sakura
Horizontal|Horizontal|Horizontal
Vertical|Vertical|Vertical
"""
TRANSLATIONS = {"en": {}, "pt_BR": {}}
for _row in _ROWS.strip("\n").splitlines():
    _es, _en, _pt = _row.split("|")
    TRANSLATIONS["en"][_es] = _en
    TRANSLATIONS["pt_BR"][_es] = _pt

_CALIB = ("1. Marca una tecla en el teclado de arriba.\n2. Pulsa «Probar índice»: se enciende un LED tenue.\n"
          "3. Si no es la tecla correcta, cambia el índice con ◀ ▶ hasta acertar.\n4. Pulsa «Asignar a tecla» y repite con las demás.\n\n"
          "Los cambios se guardan solos en tu perfil.")
_HELP = ("B Pincel · E Borrador · I Cuentagotas · G Relleno · S Selección · D Degradado\n\n"
         "Clic derecho en una tecla: cuentagotas\nCtrl+Z / Ctrl+Y: deshacer / rehacer\nCtrl+A: seleccionar todo\n"
         "Ctrl+Enter: aplicar al teclado\nEsc: quitar selección múltiple\n\nCon la herramienta Degradado arrastra sobre el teclado "
         "para pintar de color A a color B en esa dirección.")
TRANSLATIONS["en"].update({
    _CALIB: "1. Select a key on the keyboard above.\n2. Click Test index: a dim LED lights up.\n3. If it is the wrong key, change the index using ◀ ▶ until it matches.\n4. Click Assign to key and repeat.\n\nChanges are saved to your profile automatically.",
    _HELP: "B Brush · E Eraser · I Eyedropper · G Fill · S Selection · D Gradient\n\nRight-click a key: eyedropper\nCtrl+Z / Ctrl+Y: undo / redo\nCtrl+A: select all\nCtrl+Enter: apply to keyboard\nEsc: clear multiple selection\n\nWith the Gradient tool, drag across the keyboard to paint from color A to color B in that direction.",
})
TRANSLATIONS["pt_BR"].update({
    _CALIB: "1. Selecione uma tecla no teclado acima.\n2. Clique em Testar índice: um LED acenderá com brilho baixo.\n3. Se for a tecla errada, altere o índice usando ◀ ▶ até encontrar a correta.\n4. Clique em Atribuir à tecla e repita.\n\nAs alterações são salvas automaticamente no perfil.",
    _HELP: "B Pincel · E Borracha · I Conta-gotas · G Preenchimento · S Seleção · D Gradiente\n\nBotão direito em uma tecla: conta-gotas\nCtrl+Z / Ctrl+Y: desfazer / refazer\nCtrl+A: selecionar tudo\nCtrl+Enter: aplicar ao teclado\nEsc: limpar seleção múltipla\n\nCom a ferramenta Gradiente, arraste pelo teclado para pintar da cor A à cor B nessa direção.",
})

def set_language(code):
    global LANG
    LANG = code if code in LANGUAGES else "en"

def saved_language(config):
    try:
        value = json.loads(config.read_text()).get("language")
        if value in LANGUAGES:
            return value
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    locale = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").lower()
    return "es" if locale.startswith("es") else "pt_BR" if locale.startswith("pt") else "en"

def tr(text, **values):
    result = TRANSLATIONS.get(LANG, {}).get(text, text)
    return result.format(**values) if values else result

def tr_error(text):
    """Translate known application errors, preserving OS error details and HID hex."""
    text = str(text)
    table = TRANSLATIONS.get(LANG, {})
    if text in table:
        return table[text]
    for src, translated in table.items():
        if src.endswith(": ") and text.startswith(src):
            return translated + tr_error(text[len(src):])
    return text
