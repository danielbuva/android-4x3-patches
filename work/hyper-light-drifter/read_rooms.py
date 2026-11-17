import struct,json
from pathlib import Path
b=Path('work/hyper-light-drifter/extracted/assets/assets/game.droid').read_bytes()
u=lambda p:struct.unpack_from('<I',b,p)[0]
s=lambda p:b[p:b.index(b'\0',p)].decode()
p=8;chunks={}
while p<len(b):
 n=b[p:p+4].decode();z=u(p+4);chunks[n]=(p+8,z);p+=8+z
r=chunks['ROOM'][0];out=[]
for j in range(u(r)):
 p=u(r+4+j*4);name=s(u(p));v=u(p+44);views=[]
 for k in range(u(v)):
  vp=u(v+4+k*4);a=struct.unpack_from('<14i',b,vp)
  views.append(dict(offset=vp,values=a))
 out.append(dict(name=name,offset=p,width=u(p+8),height=u(p+12),views=views))
Path('work/hyper-light-drifter/rooms.json').write_text(json.dumps(out,indent=2))
for r in out:
 print(r['name'],r['width'],r['height'],[(v['offset'],v['values'][:9]) for v in r['views'] if v['values'][0]])
