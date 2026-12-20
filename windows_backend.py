"""Windows-only runtime adapters for FuryRGB. No firmware updates or driver changes.

Keep third-party imports lazy so Linux and the offline tests need no Windows wheels.
"""
import diagnostics as diag
import array
import math
import sys
import threading
import time

VID, PID = 0x0603, 0x0061
USAGE_PAGE, USAGE = 0xFF00, 1


def vendor_interfaces(hid):
    """Never open the standard keyboard/mouse interfaces or a DFU device."""
    return [d for d in hid.enumerate(VID, PID)
            if d.get("vendor_id") == VID and d.get("product_id") == PID
            and d.get("usage_page") == USAGE_PAGE and d.get("usage") == USAGE
            and d.get("interface_number", -1) in (-1, 2)
            and isinstance(d.get("path"), bytes)]


class WindowsHIDTransport:
    """HIDAPI transport for the unnumbered 64-byte vendor reports."""
    def __init__(self, hid_module=None):
        self.hid_module = hid_module
        self.device = None

    def __enter__(self):
        if self.hid_module is None:
            try:
                import hid
            except ImportError as exc:
                raise RuntimeError("Falta hidapi. Instala requirements-windows.txt.") from exc
            self.hid_module = hid
        candidates = vendor_interfaces(self.hid_module)
        if len(candidates) != 1:
            raise RuntimeError("Conecta exactamente un FuryCube RFG61 en modo normal.")
        dev = self.hid_module.device()
        try:
            dev.open_path(candidates[0]["path"])
            if dev.set_nonblocking(1) != 0:
                raise RuntimeError("No se pudo configurar HID.")
        except BaseException:
            dev.close()
            raise
        self.device = dev
        return self

    def __exit__(self, *_):
        dev, self.device = self.device, None
        if dev is not None:
            dev.close()

    def exchange(self, body, expected):
        # Cython HIDAPI read(0 timeout) respects set_nonblocking. The explicit
        # report-ID zero is required for writes to a device without report IDs.
        if self.device is None:
            raise RuntimeError("HID no conectado.")
        diag.hid_tx(body)
        packet = (b"\x00" + body).ljust(65, b"\x00")
        if len(packet) != 65:
            raise RuntimeError("Envío HID incompleto")
        for _ in range(8):
            if not self.device.read(65, 0):
                break
        if self.device.write(packet) != 65:
            raise RuntimeError("Envío HID incompleto")
        # Windows may return either the unnumbered payload or zero + payload.
        data = bytes(self.device.read(65, 1500))
        if not data:
            raise RuntimeError("Sin respuesta del teclado")
        if len(data) == 65 and data[0] == 0:
            data = data[1:]
        if len(data) != 64 or not data.startswith(expected):
            raise RuntimeError("Respuesta HID inesperada: " + data[:12].hex(" "))
        diag.record("HID RX · 64 bytes · OK")
        return data


from song_colors import energy_palette_levels

class WindowsLevels:
    """Analyze transient PCM in memory using the same approximate three bands."""
    def __init__(self, rate, channels):
        if not 8000 <= rate <= 384000 or not 1 <= channels <= 32:
            raise ValueError("Formato de audio no compatible.")
        self.channels = channels
        self.bass = self.mid = 0.0
        self.peak = [.025] * 3
        self.prev = [0.0] * 3
        self.color_levels = (0.0,0.0,0.0)
        # Match the original low-pass coefficients at different sample rates.
        self.a = 1 - (1 - .065) ** (16000 / rate)
        self.b = 1 - (1 - .43) ** (16000 / rate)

    def update(self, data):
        samples = array.array("f")
        samples.frombytes(data)
        if sys.byteorder != "little":
            samples.byteswap()
        channels = self.channels
        n = len(samples) // channels
        if not n:
            return tuple(self.prev)
        bass, mid = self.bass, self.mid
        sums = [0.0, 0.0, 0.0]
        for off in range(0, n * channels, channels):
            # Audio may have stereo or multichannel output; no mic fallback.
            x = sum(samples[off:off+channels]) / channels
            if not math.isfinite(x):
                x = 0.0
            x = max(-1.0, min(1.0, x))
            bass += self.a * (x - bass)
            mid += self.b * (x - mid)
            sums[0] += bass * bass
            sums[1] += (mid - bass) ** 2
            sums[2] += (x - mid) ** 2
        self.bass, self.mid = bass, mid
        raw = tuple(math.sqrt(v/n) for v in sums)
        for i,v in enumerate(raw):
            self.peak[i] = max(v, self.peak[i] * .997, .025)
            level = min(1.0, v / self.peak[i]) if v >= .002 else 0.0
            self.prev[i] = (.85 * level + .15 * self.prev[i] if level > self.prev[i]
                            else .65 * level + .35 * self.prev[i])
        self.color_levels=energy_palette_levels(raw,self.prev)
        return tuple(self.prev)


class WindowsAudioMonitor:
    """WASAPI default output loopback via PyAudioWPatch; no recording or uploads."""
    def __init__(self, audio_module=None):
        self.audio_module = audio_module
        self._audio = self.stream = None
        self.stop_event = threading.Event()
        self.ready = threading.Event()
        self._levels = (0.0, 0.0, 0.0)
        self._color_levels = (0.0, 0.0, 0.0)
        self._error = None
        self.last_sample = 0.0

    @property
    def levels(self):
        # Silent/suspended output devices may not generate callbacks. Do not
        # display stale sound levels while waiting for the next audio buffer.
        return self._levels if time.monotonic()-self.last_sample<.35 else (0.0,0.0,0.0)

    @property
    def color_levels(self):
        return self._color_levels if time.monotonic()-self.last_sample<.35 else (0.0,0.0,0.0)

    @property
    def error(self):
        if self._error:
            return self._error
        if self.stream is not None and not self.stop_event.is_set():
            try:
                if not self.stream.is_active():
                    return "La captura de audio terminó."
            except OSError as exc:
                return str(exc)
        return None

    def start(self):
        diag.record("WASAPI loopback start")
        if self.audio_module is None:
            try:
                import pyaudiowpatch
            except ImportError as exc:
                raise RuntimeError("Falta PyAudioWPatch. Instala requirements-windows.txt.") from exc
            self.audio_module = pyaudiowpatch
        pa = self.audio_module
        self._audio = pa.PyAudio()
        try:
            info = self._audio.get_default_wasapi_loopback()
            if not info.get("isLoopbackDevice"):
                raise RuntimeError("No se encontró el monitor de la salida de audio.")
            rate = int(info["defaultSampleRate"])
            channels = int(info["maxInputChannels"])
            analyzer = WindowsLevels(rate, channels)
            def callback(data, frame_count, time_info, status):
                if self.stop_event.is_set():
                    return (None, pa.paComplete)
                try:
                    if data:
                        self._levels = analyzer.update(data)
                        self._color_levels = analyzer.color_levels
                    else:
                        self._levels = (0.0, 0.0, 0.0)
                        self._color_levels = (0.0, 0.0, 0.0)
                    self.last_sample = time.monotonic()
                    self.ready.set()
                    return (None, pa.paContinue)
                except Exception as exc:
                    self._error = str(exc)
                    return (None, pa.paAbort)
            self.stream = self._audio.open(
                format=pa.paFloat32, channels=channels, rate=rate,
                input=True, input_device_index=int(info["index"]),
                frames_per_buffer=max(80, int(rate / 100)),
                stream_callback=callback, start=False,
            )
            self.last_sample = time.monotonic()
            self.stream.start_stream()
            return str(info.get("name", "WASAPI loopback"))
        except BaseException:
            self.stop()
            raise

    def stop(self):
        self.stop_event.set()
        stream, self.stream = self.stream, None
        audio, self._audio = self._audio, None
        try:
            if stream is not None:
                try:
                    if stream.is_active():
                        stream.stop_stream()
                except OSError:
                    pass
                finally:
                    try:stream.close()
                    except OSError:pass
        finally:
            if audio is not None:
                try:audio.terminate()
                except OSError:pass
