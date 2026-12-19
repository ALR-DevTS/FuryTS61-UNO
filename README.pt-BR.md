# FuryRGB TS61 — Português (Brasil)

Controlador de iluminação RGB por tecla para FuryCube TS61/RFG61 no Linux. O projeto foi desenvolvido pelo mantenedor com assistência do ChatGPT e Claude; parte do código, pesquisa de firmware, documentação e testes foi gerada ou editada por IA. É experimental e não oficial.

## Instalação

Baixe o ZIP de Releases ou clone o repositório. No CachyOS/Arch:

```bash
sudo pacman -S --needed python tk libpulse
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
