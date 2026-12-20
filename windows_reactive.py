"""Windows Raw Input for TS61 reactive lighting. No global keyboard hook.
Only the device path VID_0603/PID_0061 is accepted, and only make events
become short-lived LED indices. No key text is retained or transmitted.
"""
import ctypes
from ctypes import wintypes as W
import threading
import re

from reactive import EventBuffer, windows_key_index

def target_device(name):
    return bool(re.search(r"VID_0603&PID_0061(?:[&#\\]|$)",name,re.I))

class WindowsKeyInput(EventBuffer):
    def __init__(self):
        super().__init__()
        self.ready=threading.Event()
        self.done=threading.Event()
        self.thread=None
        self.thread_id=None

    def start(self):
        self.thread=threading.Thread(target=self._run,daemon=True,name="FuryRGB reactive input")
        self.thread.start()
        if not self.ready.wait(3) or self.error:
            self.stop()
            raise RuntimeError(self.error or "No se pudo iniciar la entrada del TS61.")

    def stop(self):
        self.done.set()
        if self.thread_id:
            ctypes.windll.user32.PostThreadMessageW(self.thread_id,0x12,0,0)
        if self.thread:self.thread.join(timeout=2)
        super().stop()

    def _run(self):
        try:self._messages()
        except Exception:
            self.error="No se pudo iniciar la entrada del TS61."
        finally:self.ready.set()

    def _messages(self):
        u=ctypes.WinDLL("user32",use_last_error=True)
        k=ctypes.WinDLL("kernel32",use_last_error=True)
        def fn(dll,name,restype,*args):
            f=getattr(dll,name);f.restype=restype;f.argtypes=args;return f
        ptr=ctypes.c_void_p; uptr=ctypes.c_size_t; iptr=ctypes.c_ssize_t
        callback_type=ctypes.WINFUNCTYPE(iptr,W.HWND,W.UINT,uptr,iptr)
        class RID(ctypes.Structure):
            _fields_=[("usage_page",W.USHORT),("usage",W.USHORT),("flags",W.DWORD),("target",W.HWND)]
        class Header(ctypes.Structure):
            _fields_=[("type",W.DWORD),("size",W.DWORD),("device",W.HANDLE),("param",uptr)]
        class Key(ctypes.Structure):
            _fields_=[("scan",W.USHORT),("flags",W.USHORT),("reserved",W.USHORT),("vkey",W.USHORT),("message",W.UINT),("extra",W.ULONG)]
        class WClass(ctypes.Structure):
            _fields_=[("style",W.UINT),("proc",callback_type),("cls_extra",ctypes.c_int),("wnd_extra",ctypes.c_int),
                      ("instance",W.HINSTANCE),("icon",W.HICON),("cursor",W.HANDLE),("background",W.HBRUSH),
                      ("menu",W.LPCWSTR),("name",W.LPCWSTR)]
        reg=fn(u,"RegisterRawInputDevices",W.BOOL,ctypes.POINTER(RID),W.UINT,W.UINT)
        data=fn(u,"GetRawInputData",W.UINT,W.HANDLE,W.UINT,ptr,ctypes.POINTER(W.UINT),W.UINT)
        info=fn(u,"GetRawInputDeviceInfoW",W.UINT,W.HANDLE,W.UINT,ptr,ctypes.POINTER(W.UINT))
        default=fn(u,"DefWindowProcW",iptr,W.HWND,W.UINT,uptr,iptr)
        register=fn(u,"RegisterClassW",W.ATOM,ctypes.POINTER(WClass))
        create=fn(u,"CreateWindowExW",W.HWND,W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,
                  ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,W.HWND,W.HMENU,W.HINSTANCE,ptr)
        destroy=fn(u,"DestroyWindow",W.BOOL,W.HWND)
        unregister=fn(u,"UnregisterClassW",W.BOOL,W.LPCWSTR,W.HINSTANCE)
        get_msg=fn(u,"GetMessageW",W.BOOL,ctypes.POINTER(W.MSG),W.HWND,W.UINT,W.UINT)
        dispatch=fn(u,"DispatchMessageW",iptr,ctypes.POINTER(W.MSG))
        inst=fn(k,"GetModuleHandleW",W.HMODULE,W.LPCWSTR)(None)
        self.thread_id=fn(k,"GetCurrentThreadId",W.DWORD)()
        cache={}
        def accepted(device):
            if not device:return False
            if device not in cache:
                size=W.UINT()
                info(device,0x20000007,None,ctypes.byref(size))
                if not 0<size.value<4096:return False
                name=ctypes.create_unicode_buffer(size.value+1)
                if info(device,0x20000007,name,ctypes.byref(size))==0xffffffff:return False
                cache[device]=target_device(name.value)
            return cache[device]
        held=set()
        @callback_type
        def proc(hwnd,msg,wparam,lparam):
            if msg==0x00fe:  # device arrival/removal; avoid reusing stale handles
                cache.clear();held.clear()
            if msg==0x00ff and not self.done.is_set():
                try:
                    n=W.UINT()
                    data(lparam,0x10000003,None,ctypes.byref(n),ctypes.sizeof(Header))
                    if ctypes.sizeof(Header)+ctypes.sizeof(Key)<=n.value<=4096:
                        buf=ctypes.create_string_buffer(n.value)
                        actual=data(lparam,0x10000003,buf,ctypes.byref(n),ctypes.sizeof(Header))
                        if actual==n.value:
                            head=Header.from_buffer_copy(buf)
                            if head.type==1 and accepted(head.device):
                                key=Key.from_buffer_copy(buf,ctypes.sizeof(Header))
                                idx=windows_key_index(key.scan,key.flags)
                                pair=(head.device,idx)
                                if key.flags&1:held.discard(pair)
                                elif idx is not None and pair not in held:
                                    held.add(pair);self.push(idx)
                except Exception:
                    self.error="Se desconectó la entrada del TS61."
            return default(hwnd,msg,wparam,lparam)
        name="FuryRGBInput"+str(self.thread_id)
        wc=WClass();wc.proc=proc;wc.instance=inst;wc.name=name
        if not register(ctypes.byref(wc)):raise ctypes.WinError(ctypes.get_last_error())
        hwnd=None
        try:
            # Message-only window, no keyboard suppression or injection.
            hwnd=create(0,name,None,0,0,0,0,0,W.HWND(-3),None,inst,None)
            if not hwnd:raise ctypes.WinError(ctypes.get_last_error())
            rid=RID(1,6,0x100|0x2000,hwnd) # INPUTSINK | DEVNOTIFY
            if not reg(ctypes.byref(rid),1,ctypes.sizeof(rid)):raise ctypes.WinError(ctypes.get_last_error())
            self.ready.set()
            msg=W.MSG()
            while not self.done.is_set():
                result=get_msg(ctypes.byref(msg),None,0,0)
                if result<=0:break
                dispatch(ctypes.byref(msg))
        finally:
            if hwnd:
                rid=RID(1,6,1,None) # RIDEV_REMOVE
                reg(ctypes.byref(rid),1,ctypes.sizeof(rid))
                destroy(hwnd)
            unregister(name,inst)
            self.thread_id=None
