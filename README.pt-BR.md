# FuryTS61 UNO — Português (Brasil)

## ⚠️ Aviso de risco

**Este projeto é EXPERIMENTAL e não oficial. Não tem relação com a FuryCube.**

- Não me responsabilizo por danos ao teclado, inclusive se ele ficar inutilizável.
- Não há garantia de funcionamento em todos os FuryCube TS61. Confira antes com `lsusb | grep 0603:0061`.
- Use por sua conta e risco. Com o firmware original, somente os efeitos nativos funcionam; o RGB por tecla exige modificar o firmware.
- Faça um backup do firmware original antes de qualquer alteração e tenha um teclado reserva à mão.

Recuperação física independente NÃO VERIFICADA. Esta atualização não modifica o firmware. Windows é experimental, sem testes em hardware físico.

[English](README.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

![Central de controle — captura da versão 4.6](docs/screenshots/home.png)

*Central de controle — captura da versão 4.6*

## Segurança e antivírus — Windows v4.7

Em 21 de dezembro de 2026, o arquivo publicado `FuryTS61-UNO-Windows-x64.zip` foi analisado no VirusTotal.

**Resultado: 1/65 detecções.** O SentinelOne (Static ML) informou `Static AI - Suspicious Archive`; os outros 64 mecanismos não sinalizaram o arquivo.

**Possível falso positivo, não confirmado.** O aplicativo usa HIDAPI para se comunicar com o teclado e PyInstaller para empacotar a versão do Windows. Isso não comprova a causa da detecção. O alerta está sob investigação.

Não desative o antivírus nem ignore os avisos de segurança. Esta análise não garante a ausência de malware ou vulnerabilidades nem verifica a segurança do firmware. O Windows continua experimental e a compatibilidade com hardware físico ainda não foi verificada.

[Relatório completo do VirusTotal](https://www.virustotal.com/gui/file/50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d)

SHA-256 do ZIP analisado: `50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d`

<img src="docs/screenshots/virustotal-v4.7.webp" alt="Captura do relatório do VirusTotal — 21 de dezembro de 2026" width="360">

## Novidades da versão 4.7 — Sons do teclado

- **Teclado → Sons do teclado**: oito sons originais, incluindo pum de desenho animado, clique mecânico, pop, sino, bipe retrô, bolha, laser e tecla suave.
- Importe um arquivo de áudio local, ouça uma prévia, ajuste o volume e ative explicitamente o som das teclas do TS61. Desative na mesma janela; os sons param ao sair ou desconectar. Não há ativação automática nem nova permissão de entrada sem consentimento.
- Importação: WAV, MP3, OGG, Opus, FLAC, AIFF e outros formatos do SoundFile; FFmpeg opcional amplia para M4A, AAC, WMA, WebM, CAF e mais. Os formatos dependem do decodificador instalado. Clipes de até três segundos na memória, sem histórico de teclas, músicas ou clipes.
- A saída de áudio no Linux requer pygame. No Arch/CachyOS instale as dependências opcionais com `sudo pacman -S --needed python-pygame python-soundfile ffmpeg`. A instalação a partir do código-fonte no Windows inclui pygame e SoundFile; FFmpeg é opcional no PATH. Windows e o áudio portátil ainda não foram testados fisicamente.
- Os sons independem do firmware RGB e funcionam com o firmware original se a entrada específica do TS61 estiver disponível. O aviso atualizado deve ser aceito uma vez em inglês, espanhol ou português do Brasil.

## Novidades da versão 4.6 — Revisão e privacidade

- [Auditoria estática ampliada](firmware/AUDIT.md): gravação indireta, endereços e aliases desconhecidos. O instalador anterior comparou a leitura completa antes de imprimir o hash alvo; não houve nova leitura física. Perfis persistentes em flash não foram implementados.
- O console abre **apenas** pelo botão Console ou menu Avançado. `--advanced` só habilita a saída no terminal ao executar o código-fonte pelo console. Preferência antiga ignorada. Contagem acumulada e do último segundo separadas. Modo nativo aguarda o quadro em curso.
- 30 FPS padrão, 60 recomendado, 120 avançado; mostra quadros modificados confirmados por segundo. Música retoma ao reconectar; falta teste físico.
- Avançado: leitura da música e capas/cache RAM independentes; limpeza do cache. Desativar qualquer opção impede novas solicitações de capas; limpar atualiza se estiver habilitado. Sem histórico em disco. Exclui cinza/escuro, transição gradual e paleta manual sem capa. Espectro de áudio é separado.
- Atraso visual FNF manual salvo de 0–250 ms: não mede latência física nem altera áudio ou teclas reais.
- Ativar serviço musical fecha a janela e solicita serviço systemd transitório do usuário. Desativar o encerra; sem início automático. Reabrir UNO retoma o controle. Teste real pendente.
- Medidor opcional de 5 s de eventos evdev Linux com consentimento Gamer e Gamer parado: **não é polling USB**. Relatório com campos numéricos USB, hashes esperados e presença DFU atual, sem números de série ou caminhos. JSON limitado e validado; importar não certifica calibração nem permite nova leitura de música.
- Workflow Windows prepara aplicativo sem console; use Python no terminal para CLI. Windows experimental, sem teste físico.

Controlador de iluminação RGB por tecla para FuryCube TS61/RFG61 no Linux. O projeto foi desenvolvido pelo mantenedor com assistência do ChatGPT e Claude; parte do código, pesquisa de firmware, documentação e testes foi gerada ou editada por IA. É experimental e não oficial.

**Aviso:** o software é fornecido sem garantia. Modificar o firmware pode inutilizar o teclado; apenas uma unidade física foi testada. Esta atualização do aplicativo não exige regravar o firmware.

## Novidades da versão 4.5 — Segurança e estabilidade

- [Auditoria do hotfix](firmware/AUDIT.md) em inglês: hash, endereços, diff de substituições e limites. Sem imagem proprietária completa. A recuperação física independente ainda não foi validada.
- Validação dos comandos e blocos antes do USB, contadores totais e por segundo, alerta para comandos rejeitados. Sem registrar teclas. Não liga a iluminação nativa automaticamente.
- Ao fechar, parar a reprodução em segundo plano ou transferir o controle, retorna ao modo nativo se houver comunicação. Quando solicitado, o trabalhador retoma RGB em segundo plano. Não garante a saída em falhas ou desconexão e não adiciona watchdog ao firmware.
- Matriz original 5×14 (0x5554), sem lacunas 0xFF, 30 FPS padrão e aviso para 120 FPS. Perfis preservados.
- Reconexão e retomada de Música após desconectar. Gamer não reinicia a leitura de entrada automaticamente. Serviço transitório opcional do systemd de usuário, sem início automático: consulte o [README em inglês](README.md).
- Windows experimental, sem teste com hardware físico. A sessão real do systemd também precisa de validação.

Confira o modelo com `lsusb | grep 0603:0061`. O identificador não comprova a revisão de firmware.

## Novidades da versão 4.4 — Hardware e diagnóstico

- O assistente consulta primeiro o estado nativo e depois o protocolo RGB individual. Confirma a compatibilidade do protocolo, não o hash exato do firmware. Sem confirmação do protocolo personalizado, apenas efeitos nativos são habilitados. Não grava firmware.
- Permissões Linux separadas: identificação USB e interface RGB 02; leitura opcional de eventos do TS61 apenas para Gamer, com consentimento no aplicativo inclusive em segundo plano. O assistente copia comandos autorizados, sem executar sudo. Windows não precisa de udev.
- **Avançado → Calibração guiada**: teste um LED com brilho baixo por vez; confirme todas as 61 teclas antes de salvar. Cancelar mantém o mapa anterior.
- **Avançado → Console de diagnóstico**: registro limitado em memória do processo atual com comandos instrumentados e cabeçalhos HID, sem registrar teclas, senhas, sequências ou músicas. `python3 furyrgb.py --advanced` também mostra o diagnóstico no terminal. Não é um shell nem um log completo do sistema ou de outro processo.
- Os perfis são preservados; o assistente atualizado aparece uma vez e pode ser reaberto em Ajuda.

## Novidades da versão 4.3

- Assistente inicial: aviso de projeto não oficial, desenvolvimento com IA e risco de firmware; é necessário aceitar para entrar. Escolha idioma, um dos 11 temas e a ilustração do teclado branco/laranja ou preto/vermelho.
- Animação de boas-vindas ao salvar. O assistente não aparece novamente em cada abertura. **Reiniciar configuração inicial**, em Início ou Ajuda, permite repetir sem apagar mapas, macros ou perfis RGB.
- Início permite alternar as ilustrações transparentes do teclado. São fotos fornecidas e editadas com IA, não uma visualização RGB em tempo real.
- Aviso quando o teclado não é detectado via USB. Use Conectar para verificar o protocolo personalizado.
- Capa da música junto ao título, se o reprodutor disponibilizar via MPRIS/playerctl (Linux) ou WinRT (Windows). Imagens fornecidas pelo reprodutor, limitadas e mantidas temporariamente em memória.
- Macros e RGB mantêm os dois backends. Windows ainda precisa de testes reais de hardware e mídia. Firmware inalterado.

## Novidades da versão 4.2

- Novo nome **FuryTS61 UNO** (antes FuryRGB TS61); URL do repositório, inicializador Linux e perfis permanecem compatíveis.
- Nova página **Macros e AFK**: sequência editável (W, A, S, D ou CTRL+S), duração, pausa e execução única ou repetição até parar. Contagem regressiva de três segundos. Voltar à janela, clicar em Parar ou fechar normalmente interrompe a macro. Nenhuma execução automática ou em segundo plano após fechar.
- As configurações são salvas no perfil. A demonstração não envia teclas reais. Use apenas onde a automação for permitida.

### Permissões opcionais de macros no Linux

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

Isso permite que processos do seu usuário enviem entradas virtuais enquanto o dispositivo existir. Não execute UNO como root. Após parar e fechar o aplicativo, remova a permissão com `sudo setfacl -x "u:$USER" /dev/uinput`. O RGB não precisa dessa permissão. Windows usa SendInput sem elevação; aplicativos protegidos podem rejeitar eventos. Nenhuma tentativa de contornar restrições. Feche normalmente para liberar as teclas; encerramento forçado no Windows pode deixar uma tecla simulada pressionada. Testes de entrada em sessões reais estão pendentes.

## Novidades da versão 4.1

- **Suavização RGB (0–100%)** em Música: interpola as transições de cor pelo tempo decorrido, sem alterar a velocidade ou o limite de FPS.
- **Suavização do desvanecimento (0–100%)** em Gamer: resposta imediata ao aumento de intensidade de cada canal RGB e redução suave, inclusive em FNF. Experimente 35–50%; 0% preserva o comportamento anterior.
- **Digite as teclas das faixas FNF** diretamente (ex.: D, F, J, K), ou use a lista opcional. Modificadores aceitam Ctrl L/R, Shift L/R e Alt L/R. Teclas inexistentes ou repetidas são rejeitadas.
- As configurações são salvas nos perfis e funcionam em segundo plano no Linux e Windows. Perfis antigos começam em 0%. Os FPS reais dependem do teclado e USB; efeitos nativos não mudam.
- Não é necessário regravar o firmware se já estiver usando o firmware personalizado compatível. Windows ainda precisa de testes físicos.

## Novidades da versão 4.0

- Fury Command: central de controle original escura com detalhes ciano, imagem transparente do TS61, modo do aplicativo, FPS enviados e configurados, brilho e paleta ativa.
- Início é a tela padrão. Iluminação mantém o editor ampliado, roda de cores e pincel. Música e Gamer continuam ativos ao mudar de aba.
- Tektur Regular e Bold incluídas sob [SIL OFL 1.1](assets/fonts/OFL.txt), registradas de forma privada no Linux e Windows, com fonte do sistema como alternativa.
- Onze temas, incluindo os dez anteriores. A imagem é uma edição por IA da referência fornecida, não uma visualização ao vivo dos LEDs.
- O firmware e os perfis não são alterados. Windows 4.0 ainda requer testes físicos.

## Novidades da versão 3.9

- Roda HSV compartilhada: valor, edição HEX/RGB, cor anterior e nova e paleta rápida. Disponível em Iluminação, Música, Gamer e FNF.
- O editor abre com o teclado ampliado. **Mais ferramentas** revela grupos, gradientes, padrões e cores recentes; **Expandir editor** restaura o teclado maior. Arraste o pincel ou a borracha sem pular teclas intermediárias. Clique com o botão direito na paleta rápida para selecionar a cor B.
- Dez novos efeitos reativos inspirados no vídeo: 86 visualizadores no total. Funcionam com cores manuais ou automáticas e em segundo plano.

O firmware não é modificado. O suporte ao Windows ainda é experimental até os testes físicos.

## Instalação

Baixe o ZIP de Releases ou clone o repositório. No CachyOS/Arch:

```bash
sudo pacman -S --needed python tk libpulse playerctl python-pillow
python3 furyrgb.py --demo
```

Para hardware com o hotfix Stage 2 compatível já instalado:

```bash
python3 furyrgb.py udev-rule | sudo tee /etc/udev/rules.d/70-furyts61-uno.rules
sudo udevadm control --reload-rules
```

Permissão Gamer opcional (ative também dentro do UNO):

```bash
python3 furyrgb.py udev-rule-gamer | sudo tee /etc/udev/rules.d/71-furyts61-uno-gamer.rules
sudo udevadm control --reload-rules
```

Ao atualizar, substitua regras antigas combinadas pelas de iluminação. Para revogar Gamer no sistema, remova a regra opcional, recarregue o udev e reconecte; revise regras antigas (incluindo 70-furyrgb.rules e 70-furyrgb-ts61.rules). Desativar Gamer no UNO não remove regras.

Reconecte o teclado e inicie `python3 furyrgb.py` sem sudo. Escolha Português (Brasil) no menu Idioma. O firmware original de fábrica não fornece o protocolo RGB individual necessário. O [guia experimental em inglês](firmware/README.md) descreve as verificações obrigatórias e o risco de inutilizar o teclado. Windows 10/11 x64 tem suporte experimental a partir da versão 3.5, ainda sem validação em hardware real.

Consulte o [README completo em inglês](README.md) para compatibilidade, uso, testes e solução de problemas.

O código-fonte original é publicado sob a [licença MIT](LICENSE). O firmware proprietário não está incluído nem coberto pela licença. O pacote para Arch está preparado; sua publicação no AUR está pendente.

## Música em segundo plano (3.4)

Ative Música → Continuar ao fechar a janela (ativado por padrão) e inicie o efeito. Ao fechar a janela, um processo separado mantém a iluminação e a captura da saída de áudio. Ao reabrir o FuryRGB, o controle é recuperado; pode haver uma breve pausa durante a transferência da conexão. Desative a opção para encerrar o visualizador ao fechar.

Para consultar ou parar sem abrir a janela: `python3 furyrgb.py music-status` / `python3 furyrgb.py music-stop`. Se usar o pacote Arch, substitua `python3 furyrgb.py` por `furyrgb-ts61`. Não modifica o firmware nem inicia automaticamente após reiniciar.

## Windows (experimental)

No Windows 10/11 x64, instale o Python 3.12 com Tcl/Tk e execute no PowerShell, na pasta do repositório:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.\.venv\Scripts\python.exe furyrgb.py --demo
.\.venv\Scripts\python.exe furyrgb.py device-info
.\.venv\Scripts\python.exe furyrgb.py
```

Há também um fluxo do GitHub Actions que prepara um ZIP portátil para Windows. Não substitua os drivers HID nem grave firmware por este port. É necessário ter o firmware personalizado compatível já instalado. O WASAPI captura apenas a saída de áudio. Os adaptadores passaram em testes simulados; o executável e o teclado em Windows ainda precisam de testes reais.

## Gamer e cores automáticas (3.9)

A aba Gamer inclui 28 efeitos reativos e cinco variantes FNF. Em **Personalizar FNF**, escolha quatro teclas físicas distintas (D/F/J/K, A/S/K/L, Z/X/N/M ou uma combinação personalizada), quatro cores e o brilho em repouso. Salve a configuração em perfis. As alterações afetam somente a iluminação, não as teclas configuradas no jogo. FNF combo reage a pressionamentos próximos, não à pontuação do jogo. FNF musical pulsa com o áudio do sistema. Inicie e minimize a janela para jogar. Parar libera a entrada. Com **Continuar Gamer ao fechar** ativo, o processo em segundo plano mantém o efeito e as opções FNF; ao reabrir, o controle retorna ao aplicativo. No modo demo, clique nas teclas da prévia. Fn pode não gerar eventos USB. No Linux, atualize a regra udev acima e reconecte. Nenhuma tecla é registrada ou transmitida.

Há 86 visualizadores musicais. Em Música ou Gamer → Fonte das cores, escolha Manual, Cores pelo áudio, Capa do álbum ou **Capa + ritmo**. A última opção combina as cores da capa com as frequências do áudio. A capa vem do reprodutor (MPRIS com playerctl/Pillow no Linux, WinRT no Windows). Se não houver capa, as cores são derivadas do áudio. No FNF, a fonte automática substitui temporariamente as quatro cores sem apagar a paleta manual. Também funciona no visualizador em segundo plano. Nenhum áudio é gravado ou enviado; apenas capas HTTPS de servidores permitidos ou imagens locais são usadas. O Windows 3.9 ainda precisa de testes físicos.

## Fury Strike e reprodução atual

Fury Strike continua disponível; Fury Command é o novo tema padrão. Os temas anteriores continuam disponíveis. A barra superior mostra título, artista, reprodutor e estado da sessão local (playerctl no Linux, WinRT no Windows). Não identifica músicas por impressão acústica, não salva títulos nem transmite metadados. Se não houver sessão compatível, os efeitos RGB continuam funcionando.

Use `python3 furyrgb.py playback-status` e `python3 furyrgb.py playback-stop` para consultar/parar Música ou Gamer em segundo plano. A atualização não altera o firmware. Apenas pressionamentos do TS61 são usados para animar a iluminação enquanto Gamer estiver ativo, inclusive com a janela fechada.
