"""Read-only firmware capability identification; no flashing or firmware writes."""
from dataclasses import dataclass
import shlex

UDEV_BASE = (
    'SUBSYSTEM=="hidraw", KERNELS=="0003:0603:0061.*", IMPORT{builtin}="usb_id"',
    'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="0603", ATTRS{idProduct}=="0061", ENV{ID_VENDOR_ID}=="0603", ENV{ID_MODEL_ID}=="0061", ENV{ID_USB_INTERFACE_NUM}=="02", TAG+="uaccess"',
)
UDEV_GAMER = 'SUBSYSTEM=="input", KERNEL=="event*", ATTRS{idVendor}=="0603", ATTRS{idProduct}=="0061", ENV{ID_INPUT_KEYBOARD}=="1", TAG+="uaccess"'
MESSAGES = {
    "custom": "RGB individual compatible (protocolo confirmado, no hash).",
    "native": "Solo efectos nativos. Firmware personalizado no confirmado.",
    "unknown": "No se pudo verificar el estado del firmware.",
    "permission": "Sin permiso para acceder al HID.",
    "absent": "Teclado no conectado.",
    "busy": "Teclado ocupado. Detén la reproducción y vuelve a comprobar.",
    "demo": "Modo demostración: firmware simulado.",
}
@dataclass(frozen=True)
class Report:
    mode: str
    enabled: bool = False
    effect: int = 0
    active: bool = False

    @property
    def native(self): return self.mode in ("custom", "native", "demo")
    @property
    def custom(self): return self.mode in ("custom", "demo")
    @property
    def message(self): return MESSAGES[self.mode]

def probe(device):
    try:
        r = device.native(1)
        if len(r) != 64 or r[:2] != b"\x85\x01" or r[2] not in (0,1):
            return Report("unknown")
    except PermissionError:
        return Report("permission")
    except Exception:
        return Report("unknown")
    try:
        active = device.custom(0)
    except Exception:
        return Report("native", bool(r[2]), r[3])
    return Report("custom", bool(r[2]), r[3], bool(active))

def commands(lighting, gamer):
    result = []
    if lighting:
        result.append("printf '%s\\n' " + " ".join(map(shlex.quote,UDEV_BASE)) +
                      " | sudo tee /etc/udev/rules.d/70-furyts61-uno.rules")
    if gamer:
        result.append("printf '%s\\n' " + shlex.quote(UDEV_GAMER) +
                      " | sudo tee /etc/udev/rules.d/71-furyts61-uno-gamer.rules")
    if result: result.append("sudo udevadm control --reload-rules")
    return "\n".join(result)

class Calibration:
    """Draft map. The caller must verify the physical LED before confirming."""
    def __init__(self,mapping):
        self.mapping=list(mapping)
        if len(self.mapping)!=61 or len(set(self.mapping))!=61 or not all(type(n) is int and 0<=n<116 for n in self.mapping):
            raise ValueError("Invalid map")
        self.index=0
    @property
    def done(self): return self.index==61
    @property
    def candidate(self): return self.mapping[self.index]
    def confirm(self,slot):
        if self.done or type(slot) is not int or not 0<=slot<116 or slot in self.mapping[:self.index]:
            raise ValueError("LED already confirmed or invalid")
        if slot in self.mapping:
            j=self.mapping.index(slot)
            self.mapping[j]=self.mapping[self.index]
        self.mapping[self.index]=slot
        self.index+=1
