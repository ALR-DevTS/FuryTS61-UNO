# FuryRGB TS61 — Português (Brasil)

![FuryRGB 4.0 - Fury Command](docs/screenshots/home.png)


Controlador de iluminação RGB por tecla para FuryCube TS61/RFG61 no Linux. O projeto foi desenvolvido pelo mantenedor com assistência do ChatGPT e Claude; parte do código, pesquisa de firmware, documentação e testes foi gerada ou editada por IA. É experimental e não oficial.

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
python3 furyrgb.py udev-rule | sudo tee /etc/udev/rules.d/70-furyrgb.rules
sudo udevadm control --reload-rules
```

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
