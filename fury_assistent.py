"""Fury Assistent: optional firmware guide and Linux staged installer.

The GUI never writes firmware. The Linux terminal helper delegates to the
existing checked installers, preserving every original interactive confirmation.
Windows DFU is not implemented or validated.
"""
import argparse
from pathlib import Path
import subprocess
import sys
import time

NAME = "Fury Assistent"
ROOT = Path(__file__).resolve().parent
GUIDE = "https://github.com/amirlopezrodriguezchristian-commits/FuryTS61-UNO/blob/main/firmware/README.md"
SCRIPTS = (
    "firmware/enter_dfu.py", "firmware/stage1/backup.py",
    "firmware/stage1/preflight.py", "firmware/stage1/flash_stage1.py",
    "firmware/stage2/flash_stage2.py", "firmware/hotfix/flash_fix.py",
)
STRINGS = {
    "es": (
        "Solo se confirmaron los efectos nativos del teclado. ¿Quieres abrir Fury Assistent para consultar los requisitos del firmware RGB por tecla?",
        "Este asistente puede no funcionar y puede dejar inservible tu teclado. ¿Deseas continuar con precaución?",
        "Sí, acepto que mi teclado pueda tener una falla y quedar inutilizable.",
        "Salir",
        "En Linux, cierra UNO y cualquier efecto en segundo plano. Desde la raíz del repositorio completo, ejecuta el comando indicado. El asistente conserva las confirmaciones de cada etapa. Requiere un teclado de repuesto, dos respaldos y coincidencia exacta de firmware. La recuperación física no está verificada.",
        "El flasheo desde Windows aún no está verificado. No se modificará el firmware ni se cambiarán los drivers. Consulta la guía de Linux; puedes continuar usando los efectos nativos.",
        "Copiar comando", "Ver guía de firmware",
    ),
    "en": (
        "Only native lighting was confirmed. Open Fury Assistent to review the per-key RGB firmware requirements?",
        "This assistant may fail and may render your keyboard unusable. Continue with caution?",
        "Yes, I accept that my keyboard may fail and become unusable.",
        "Exit",
        "On Linux, close UNO and all background effects. From the full repository root, run the command shown. The assistant preserves each stage's confirmations. A spare keyboard, two backups and exact firmware match are required. Physical recovery is unverified.",
        "Windows flashing is not verified. No firmware or drivers will be changed. See the Linux guide or continue using native effects.",
        "Copy command", "View firmware guide",
    ),
    "pt-br": (
        "Somente os efeitos nativos foram confirmados. Abrir Fury Assistent para consultar os requisitos de firmware RGB por tecla?",
        "Este assistente pode falhar e inutilizar o teclado. Deseja continuar com cuidado?",
        "Sim, aceito que meu teclado possa falhar e ficar inutilizável.",
        "Sair",
        "No Linux, feche o UNO e os efeitos em segundo plano. Na raiz do repositório completo, execute o comando indicado. O assistente mantém as confirmações de cada etapa. É preciso um teclado reserva, dois backups e firmware idêntico. A recuperação física não foi verificada.",
        "A gravação pelo Windows não foi verificada. O firmware e os drivers não serão alterados. Consulte o guia Linux ou continue usando os efeitos nativos.",
        "Copiar comando", "Ver guia de firmware",
    ),
}

def should_offer(report, checking=False, demo=False):
    return not demo and not checking and getattr(report, "mode", None) == "native"

_offered = False

def offer(parent, language, report, checking=False, demo=False):
    global _offered
    if _offered or not should_offer(report, checking, demo):
        return
    import tkinter as tk
    from tkinter import messagebox
    import webbrowser
    strings = STRINGS.get(language.lower().replace("_", "-"), STRINGS["en"])
    _offered = True
    if not messagebox.askyesno(NAME, strings[0], parent=parent, default="no"):
        return
    win = tk.Toplevel(parent); win.title(NAME); win.transient(parent)
    win.configure(bg="#141923"); win.resizable(False, False)
    content = tk.Frame(win, bg="#141923", padx=24, pady=20)
    content.pack(fill="both", expand=True)
    def label(value, color="#e5e9f2", size=12):
        tk.Label(content, text=value, fg=color, bg="#141923", font=("TkDefaultFont", size),
                 wraplength=500, justify="left").pack(anchor="w", pady=(0, 12))
    label(NAME, "#59d9e5", 20)
    label(strings[1], "#ffb36a")
    accepted = tk.BooleanVar(master=win, value=False)
    buttons = tk.Frame(content, bg="#141923")
    def proceed():
        if not accepted.get():
            return
        checkbox.destroy(); consent.destroy()
        linux = sys.platform.startswith("linux")
        label(strings[4] if linux else strings[5])
        if linux:
            command = "python3 fury_assistent.py"
            label(command, "#59d9e5")
            def copy():
                win.clipboard_clear(); win.clipboard_append(command); win.update_idletasks()
            tk.Button(content, text=strings[6], command=copy).pack(fill="x", pady=4)
        tk.Button(content, text=strings[7], command=lambda: webbrowser.open(GUIDE)).pack(fill="x", pady=4)
    checkbox = tk.Checkbutton(content, text=strings[2], variable=accepted, bg="#141923",
                             fg="#e5e9f2", selectcolor="#263044", wraplength=500, justify="left",
                             activebackground="#141923", activeforeground="#ffffff")
    checkbox.pack(anchor="w", pady=(0, 12))
    consent = tk.Button(content, text="OK", state="disabled", command=proceed)
    consent.pack(fill="x", pady=4)
    accepted.trace_add("write", lambda *_: consent.configure(state="normal" if accepted.get() else "disabled"))
    buttons.pack(fill="x", side="bottom", pady=(8, 0))
    tk.Button(buttons, text=strings[3], command=win.destroy).pack(side="right")
    win.protocol("WM_DELETE_WINDOW", win.destroy); win.grab_set(); parent.wait_window(win)

def usb_counts(sysfs=Path("/sys/bus/usb/devices")):
    counts = [0, 0]
    for dev in sysfs.iterdir():
        try:
            pair = ((dev / "idVendor").read_text().strip(), (dev / "idProduct").read_text().strip())
        except FileNotFoundError:
            continue
        if pair == ("0603", "0061"): counts[0] += 1
        if pair == ("342d", "dfa3"): counts[1] += 1
    return tuple(counts)

def staged_install(directory, run=subprocess.run, ask=input, output=print, devices=usb_counts):
    """Use the repository's original commands; never supply their consent input."""
    directory = Path(directory).expanduser().resolve()
    if directory.exists() or ROOT == directory or ROOT in directory.parents:
        raise ValueError("Elige una carpeta nueva de respaldos fuera del repositorio.")
    if any(not (ROOT / s).is_file() for s in SCRIPTS):
        raise RuntimeError("Faltan las herramientas originales. Usa el repositorio completo.")
    def call(script, *args):
        run(["sudo", "python3", str(ROOT / script), *map(str, args)], cwd=ROOT, check=True)
    def wait_dfu():
        deadline = time.monotonic() + 12
        while True:
            state = devices()
            if state == (0, 1):
                return
            if state[0] > 1 or state[1] > 1 or time.monotonic() >= deadline:
                raise RuntimeError("DFU único no confirmado; no se continuará.")
            time.sleep(0.2)
    def confirm(prompt):
        if ask(prompt + " [CONTINUAR/Salir]: ").strip() != "CONTINUAR":
            raise RuntimeError("Cancelado. Si estás en DFU, consulta la guía antes de reiniciar.")
    output("Fury Assistent — Linux | Procedimiento experimental de firmware.")
    output("Cierra UNO y sus efectos en segundo plano. Usa un teclado de repuesto, alimentación estable y un único TS61. No hay recuperación física verificada.")
    confirm("¿Aceptas que el teclado pueda quedar inutilizable?")
    if devices() != (1, 0):
        raise RuntimeError("Se necesita un único teclado normal y ningún dispositivo DFU.")
    call(SCRIPTS[0])
    wait_dfu()
    call(SCRIPTS[1], directory)
    # The privileged backup and preflight scripts validate the exact stock SHA
    # and two independent reads. Backup files intentionally remain private.
    original = str(directory / "RFG61-original.bin")
    second = str(directory / "RFG61-second.bin")
    call(SCRIPTS[2], original, second)
    confirm("Preflight completo. Conserva los respaldos en almacenamiento seguro. ¿Iniciar etapa 1?")
    call(SCRIPTS[3], original, second, "--install")
    confirm("Solo tras VERIFICACION COMPLETA, reconecta y comprueba que el teclado normal funciona. ¿Entrar de nuevo a DFU?")
    if devices() != (1, 0):
        raise RuntimeError("No se confirmó el teclado normal tras la etapa 1.")
    call(SCRIPTS[0])
    wait_dfu()
    call(SCRIPTS[4], original, second, "--install")
    output("Etapa 2 completada; conserva DFU. No pruebes RGB ni reconectes.")
    call(SCRIPTS[5], original, second, "--install")
    output("Hotfix verificado por el instalador. Sigue la guía para reconectar y comprobar el teclado; no se solicitó reinicio automático.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.parse_args()
    if not sys.platform.startswith("linux"):
        parser.exit(1, "Windows DFU is not verified; no firmware operation is available.\n")
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.exit(1, "An interactive terminal is required.\n")
    try:
        print("Guía:", GUIDE)
        folder = input("Carpeta NUEVA para los respaldos privados (fuera del repositorio): ").strip()
        if not folder:
            return 1
        staged_install(Path(folder))
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, KeyboardInterrupt, EOFError) as exc:
        print("DETENIDO:", exc, "\nNo repitas operaciones ni reinicies si el dispositivo está en DFU; consulta la guía.", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
