# FuryTS61 UNO — Português (Brasil)

## ⚠️ Aviso de risco

**Este projeto é EXPERIMENTAL e não oficial. Não tem relação com a FuryCube.**

- Não me responsabilizo por danos ao teclado, inclusive se ele ficar inutilizável.
- Não há garantia de funcionamento em todos os FuryCube TS61. Confira antes com `lsusb | grep 0603:0061`.
- Use por sua conta e risco. Com o firmware original, somente os efeitos nativos funcionam; o RGB por tecla exige modificar o firmware.
- Faça um backup do firmware original antes de qualquer alteração e tenha um teclado reserva à mão.

Recuperação física independente NÃO VERIFICADA. Esta atualização não modifica o firmware. O suporte nativo ao Windows 11 x64 foi testado pelo mantenedor em uma unidade física TS61/RFG61; Windows 10 e outras unidades ainda não foram verificados.

[English](README.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

![Central de controle — captura da versão 4.6](docs/screenshots/home.png)

*Central de controle — captura da versão 4.6*

## Segurança e antivírus — Windows v4.7

Em 21 de dezembro de 2026, o arquivo publicado `FuryTS61-UNO-Windows-x64.zip` foi analisado no VirusTotal.

**Resultado: 1/65 detecções.** O SentinelOne (Static ML) informou `Static AI - Suspicious Archive`; os outros 64 mecanismos não sinalizaram o arquivo.

**Possível falso positivo, não confirmado.** O aplicativo usa HIDAPI para se comunicar com o teclado e PyInstaller para empacotar a versão do Windows. Isso não comprova a causa da detecção. O alerta está sob investigação.

Não desative o antivírus nem ignore os avisos de segurança. Esta análise não garante a ausência de malware ou vulnerabilidades nem verifica a segurança do firmware. O suporte nativo ao Windows 11 x64 foi testado pelo mantenedor em uma unidade física TS61/RFG61; Windows 10 e outras unidades ainda não foram verificados.

[Relatório completo do VirusTotal](https://www.virustotal.com/gui/file/50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d)

SHA-256 do ZIP analisado: `50bc3346e117e275a2e611faf7e1c6ce7137197fad673aad57f08d221f09056d`

<img src="docs/screenshots/virustotal-v4.7.webp" alt="Captura do relatório do VirusTotal — 21 de dezembro de 2026" width="360">

Controlador de iluminação RGB por tecla para FuryCube TS61/RFG61 no Linux e Windows 11 x64 (testado em uma unidade; Windows 10 ainda não verificado). O projeto foi desenvolvido pelo mantenedor com assistência do ChatGPT e Claude; parte do código, pesquisa de firmware, documentação e testes foi gerada ou editada por IA. É experimental e não oficial.

**Aviso:** o software é fornecido sem garantia. Modificar o firmware pode inutilizar o teclado; apenas uma unidade física foi testada. Esta atualização do aplicativo não exige regravar o firmware.

Confira o modelo com `lsusb | grep 0603:0061`. O identificador não comprova a revisão de firmware.

## Suporte nativo ao Windows — teste físico

21 de dezembro de 2026 — testes relatados pelo mantenedor em um Dell Inspiron 14-3467 com Windows 11 e uma unidade TS61/RFG61 com firmware compatível: inicialização, assistente, interface, macros, visualizadores musicais, efeitos Gamer, efeitos nativos, pintura por tecla, sons e Música e Gamer em segundo plano (11/12 verificações). Reconexão automática pendente: ao desconectar apareceu `read error`. Windows 10, outras unidades, todos os efeitos, FPS e recuperação independente não foram verificados. O firmware não foi modificado para estes testes.

**Microsoft Defender SmartScreen:** a versão portátil de terceiros mostrou o aviso de proteção do PC durante o teste do mantenedor. A reputação desconhecida do arquivo ou editor pode causar esse aviso; ele não comprova se o arquivo é malicioso ou seguro. Consulte os detalhes do editor, valide o SHA-256 do ZIP e analise com o Defender. Não ignore o aviso nem desative o antivírus enquanto a detecção do VirusTotal não for esclarecida. [Documentação da Microsoft](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).

## Notas de versões

[Todas as releases](https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO/releases) · [Histórico detalhado (EN/ES/PT-BR)](RELEASE-HISTORY.md)

- Oito sons de teclado incluídos e importação opcional de áudio local (consulte [as notas da 4.7](RELEASE-4.7.md)).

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

Reconecte o teclado e inicie `python3 furyrgb.py` sem sudo. Escolha Português (Brasil) no menu Idioma. O firmware original de fábrica não fornece o protocolo RGB individual necessário. O [guia experimental em inglês](firmware/README.md) descreve as verificações obrigatórias e o risco de inutilizar o teclado. O suporte nativo ao Windows 11 x64 foi testado pelo mantenedor em uma unidade física TS61/RFG61; Windows 10 e outras unidades ainda não foram verificados.

Consulte o [README completo em inglês](README.md) para compatibilidade, uso, testes e solução de problemas.

O código-fonte original é publicado sob a [licença MIT](LICENSE). O firmware proprietário não está incluído nem coberto pela licença. O pacote para Arch está preparado; sua publicação no AUR está pendente.

## Permissões opcionais de macros no Linux

```bash
sudo pacman -S --needed python-evdev acl
sudo modprobe uinput
sudo setfacl -m "u:$USER:rw" /dev/uinput
```

Isso permite que processos do seu usuário enviem entradas virtuais enquanto o dispositivo existir. Não execute UNO como root. Após parar e fechar o aplicativo, remova a permissão com `sudo setfacl -x "u:$USER" /dev/uinput`. O RGB não precisa dessa permissão. Windows usa SendInput sem elevação; aplicativos protegidos podem rejeitar eventos. Nenhuma tentativa de contornar restrições. Feche normalmente para liberar as teclas; encerramento forçado no Windows pode deixar uma tecla simulada pressionada. O teste básico de macros no Windows 11 funcionou; testes abrangentes continuam pendentes.

## Música em segundo plano (3.4)

Ative Música → Continuar ao fechar a janela (ativado por padrão) e inicie o efeito. Ao fechar a janela, um processo separado mantém a iluminação e a captura da saída de áudio. Ao reabrir o FuryRGB, o controle é recuperado; pode haver uma breve pausa durante a transferência da conexão. Desative a opção para encerrar o visualizador ao fechar.

Para consultar ou parar sem abrir a janela: `python3 furyrgb.py music-status` / `python3 furyrgb.py music-stop`. Se usar o pacote Arch, substitua `python3 furyrgb.py` por `furyrgb-ts61`. Não modifica o firmware nem inicia automaticamente após reiniciar.

## Instalar no Windows

**Suporte nativo ao Windows 11 x64, testado em um teclado físico.** Windows 10 x64 ainda não foi verificado.

1. Baixe o ZIP Windows x64 em [Releases](https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO/releases).
2. Extraia todo o ZIP e mantenha a pasta `_internal` ao lado do executável.
3. Abra `FuryTS61-UNO.exe`. Não são necessários comandos nem privilégios administrativos para uso normal.

O firmware original oferece somente efeitos RGB nativos; o RGB por tecla exige firmware personalizado compatível. Não substitua os drivers HID.

### Firmware — Fury Assistent (versão em desenvolvimento)

Os comandos anteriores do PowerShell apenas abriam o aplicativo ou consultavam o dispositivo; não gravavam firmware. O Fury Assistent é oferecido ao concluir a configuração do código-fonte se apenas os efeitos nativos forem confirmados. No Linux, feche UNO e os efeitos em segundo plano e abra um terminal na raiz do repositório completo:

```bash
python3 fury_assistent.py
```

Leia primeiro o [guia de firmware e os comandos manuais](firmware/README.md). O assistente mantém as confirmações manuais, os dois backups e as verificações de cada etapa. A recuperação física não foi verificada. No Windows, somente orientação; a gravação não está implementada. O novo assistente não foi testado em hardware e não está incluído no ZIP v4.7 já publicado.

### Executar a partir do código-fonte

Instale Python 3.12 x64 com Tcl/Tk, abra PowerShell no repositório e execute `install-windows.cmd` e depois `launch-windows.cmd`.

## Gamer e cores automáticas (3.9)

A aba Gamer inclui 28 efeitos reativos e cinco variantes FNF. Em **Personalizar FNF**, escolha quatro teclas físicas distintas (D/F/J/K, A/S/K/L, Z/X/N/M ou uma combinação personalizada), quatro cores e o brilho em repouso. Salve a configuração em perfis. As alterações afetam somente a iluminação, não as teclas configuradas no jogo. FNF combo reage a pressionamentos próximos, não à pontuação do jogo. FNF musical pulsa com o áudio do sistema. Inicie e minimize a janela para jogar. Parar libera a entrada. Com **Continuar Gamer ao fechar** ativo, o processo em segundo plano mantém o efeito e as opções FNF; ao reabrir, o controle retorna ao aplicativo. No modo demo, clique nas teclas da prévia. Fn pode não gerar eventos USB. No Linux, atualize a regra udev acima e reconecte. Nenhuma tecla é registrada ou transmitida.

Há 86 visualizadores musicais. Em Música ou Gamer → Fonte das cores, escolha Manual, Cores pelo áudio, Capa do álbum ou **Capa + ritmo**. A última opção combina as cores da capa com as frequências do áudio. A capa vem do reprodutor (MPRIS com playerctl/Pillow no Linux, WinRT no Windows). Se não houver capa, as cores são derivadas do áudio. No FNF, a fonte automática substitui temporariamente as quatro cores sem apagar a paleta manual. Também funciona no visualizador em segundo plano. Nenhum áudio é gravado ou enviado; apenas capas HTTPS de servidores permitidos ou imagens locais são usadas. A versão 4.7 foi testada no Windows 11; as capas não foram verificadas separadamente.

## Fury Strike e reprodução atual

Fury Strike continua disponível; Fury Command é o novo tema padrão. Os temas anteriores continuam disponíveis. A barra superior mostra título, artista, reprodutor e estado da sessão local (playerctl no Linux, WinRT no Windows). Não identifica músicas por impressão acústica, não salva títulos nem transmite metadados. Se não houver sessão compatível, os efeitos RGB continuam funcionando.

Use `python3 furyrgb.py playback-status` e `python3 furyrgb.py playback-stop` para consultar/parar Música ou Gamer em segundo plano. A atualização não altera o firmware. Apenas pressionamentos do TS61 são usados para animar a iluminação enquanto Gamer estiver ativo, inclusive com a janela fechada.
