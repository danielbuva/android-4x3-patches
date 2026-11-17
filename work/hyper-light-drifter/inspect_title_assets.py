import struct,json
from pathlib import Path
b=Path('work/hyper-light-drifter/extracted/assets/assets/game.droid').read_bytes()
u=lambda p:struct.unpack_from('<I',b,p)[0]
s=lambda p:b[p:b.index(b'\0',p)].decode()
p=8;chunks={}
while p<len(b):
 n=b[p:p+4].decode();z=u(p+4);chunks[n]=(p+8,z);p+=8+z

import bz2
from PIL import Image
for idx in [3530,3630,3631]:
 p=u(chunks['SPRT'][0]+4+4*idx); name=s(u(p)); t=u(p+88); rect=struct.unpack_from('<11H',b,t); print(idx,name,rect)
 tx=u(chunks['TXTR'][0]+4+4*rect[10]); off=u(tx+24); data=bz2.decompress(b[off+12:])
 pixels=data[12:];w,h=struct.unpack_from('<HH',data,4);pos=0;run=0;c=[0,0,0,255];index=[[0,0,0,0] for _ in range(64)];out=bytearray()
 def signed(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
 for n in range(w*h):
  if run:run-=1
  elif pos<len(pixels):
   x=pixels[pos];pos+=1
   if x&0xc0==0:c=index[x].copy()
   elif x&0xe0==0x40:run=x&31
   elif x&0xe0==0x60:run=((x&31)<<8|pixels[pos])+32;pos+=1
   elif x&0xc0==0x80:
    for i,v in enumerate(((x>>4)&3,(x>>2)&3,x&3)):c[i]=(c[i]+signed(v,2))&255
   elif x&0xe0==0xc0:
    x=(x<<8)|pixels[pos];pos+=1
    for i,v in enumerate(((x>>8)&31,(x>>4)&15,x&15)):c[i]=(c[i]+signed(v,5 if i==0 else 4))&255
   elif x&0xf0==0xe0:
    x=(x<<16)|(pixels[pos]<<8)|pixels[pos+1];pos+=2
    for i,v in enumerate(((x>>15)&31,(x>>10)&31,(x>>5)&31,x&31)):c[i]=(c[i]+signed(v,5))&255
   else:
    for i,flag in enumerate((8,4,2,1)):
     if x&flag:c[i]=pixels[pos];pos+=1
   index[(c[0]^c[1]^c[2]^c[3])&63]=c.copy()
  out.extend(c)
 im=Image.frombytes('RGBA',(w,h),bytes(out)); x,y,sw,sh=rect[:4]; im.crop((x,y,x+sw,y+sh)).save('work/hyper-light-drifter/'+name+'.png')
