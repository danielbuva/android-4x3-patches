from pathlib import Path
import struct,sys
sys.path.insert(0,'src')
from android4x3.apk import repack_with_optional_branding
from android4x3.signing import align_apk,sign_apk
p=Path('work/hyper-light-drifter');b=bytearray((p/'extracted/lib/arm64-v8a/libyoyo.so').read_bytes());payload=(p/'trace.bin').read_bytes();va=0x1e10000;off=(len(b)+65535)&~65535
ph=struct.unpack_from('<Q',b,32)[0];n=struct.unpack_from('<H',b,56)[0]
notes=[]
for i in range(n):
 h=struct.unpack_from('<IIQQQQQQ',b,ph+i*56)
 if h[0]==4:notes.append(i)
 if h[0]==1:assert h[3]+h[6]<=va
assert len(notes)==1
struct.pack_into('<IIQQQQQQ',b,ph+notes[0]*56,1,5,off,va,va,len(payload),len(payload),65536)
a=0x1347298;assert struct.unpack_from('<I',b,a)[0]==0x9419baee
struct.pack_into('<I',b,a,0x94000000|(((va-a)//4)&0x3ffffff))
b.extend(bytes(off-len(b)));b.extend(payload);(p/'trace-lib.so').write_bytes(b)
repack_with_optional_branding(Path.cwd(),p/'source.apk',p/'probe2-unsigned.apk',{'lib/arm64-v8a/libyoyo.so':p/'trace-lib.so'})
align_apk(p/'probe2-unsigned.apk',p/'probe2-aligned.apk');sign_apk(p/'probe2-aligned.apk',p/'probe2.apk')
