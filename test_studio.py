from furyrgb import *
class Fake(HID):
    def __init__(self):self.active=False;self.commands=[];self.buf=bytearray(SLOTS*3);self.committed=None
    def exchange(self,body,expected):
        self.commands.append(body)
        if body[:4]!=MAGIC:
            assert body[:2]==bytes([0x85,1])
            return bytes([0x85,1,1,1])+bytes(60)
        op=body[4]
        if op==1:self.active=True
        elif op==2:
            start,n=body[5:7]
            assert self.active and 1<=n<=19 and start+n<=116 and len(body)==7+n*3
            self.buf[start*3:(start+n)*3]=body[7:]
        elif op==3:self.committed=bytes(self.buf)
        elif op==4:self.active=False
        return MAGIC+bytes([0,int(self.active),19,116])+bytes(56)
def main():
    assert len(KEYS)==len(set(DEFAULT_MAP))==61
    assert all(sum(w for _,w in row)==15 for row in ROWS)
    cols=['#ff0000' if i%2 else '#0000ff' for i in range(61)]
    f=frame_for(DEFAULT_MAP,cols,50)
    assert len(f)==348
    assert f[47*3:47*3+3]==bytes([0,0,128])
    assert f[61*3:61*3+3]==bytes(3)
    assert frame_for(DEFAULT_MAP,cols,0)==bytes(348)
    k=Fake();k.send_frame(f);assert k.committed==f
    assert sum(1 for c in k.commands if c.startswith(MAGIC) and c[4]==2)==7
    before=len(k.commands);k.send_frame(bytes(348),f);assert k.commands[before][4]==2;assert k.committed==bytes(348)
    assert sum(1 for c in k.commands if c.startswith(MAGIC) and c[4]==1)==1
    k.exit_custom();assert not k.active
    print("PASS: mapa 61 teclas, escalado, siete bloques de 19, commit, segunda trama y salida.")
if __name__=="__main__":main()
