from pathlib import Path
import struct,sys
sys.path.insert(0,'src')
from android4x3.apk import repack_with_optional_branding
from android4x3.signing import align_apk,sign_apk
p=Path('work/hyper-light-drifter');b=bytearray((p/'extracted/lib/arm64-v8a/libyoyo.so').read_bytes());payload=(p/'controls.bin').read_bytes();va=0x1e10000;off=(len(b)+65535)&~65535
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
a=0x147b368
assert struct.unpack_from('<I',b,a)[0] == 0x9414ecaa
struct.pack_into('<I',b,a,0x94000000|(((31522892-a)//4)&0x3ffffff))
a=0x14465b8
assert struct.unpack_from('<I',b,a)[0] == 0x9415ca26
struct.pack_into('<I',b,a,0x94000000|(((31523064-a)//4)&0x3ffffff))
# Press-start text and its shadow move with the preserved title illustration.
for a,old in ((0x1b6a970,206.0),(0x1b6a990,205.0)):
 assert struct.unpack_from('<d',b,a)[0]==old
 struct.pack_into('<d',b,a,old+45.0)
# Menu panels use 135 - panel_height/2; center on the taller 360 canvas.
for a in (0x141af94,0x141b178):
 assert struct.unpack_from('<I',b,a)[0]==0xd2dc0008
 assert struct.unpack_from('<I',b,a+8)[0]==0xf2e80c08
 struct.pack_into('<I',b,a,0xd2d00008) # mov x8, #0x8000 << 32
 struct.pack_into('<I',b,a+8,0xf2e80cc8) # movk x8, #0x4066 << 48 = double 180
# Full-screen dimming rectangles retain horizontal bounds and extend to 360.
for a in (0x1445d08,0x1445e28):
 assert struct.unpack_from('<I',b,a)[0]==0x52a870e9
 struct.pack_into('<I',b,a,0x52a87689) # float 360, 0x43b40000
# Center all three shared quit/overwrite/erase message bands, preserving 480x72 artwork.
assert struct.unpack_from('<d',b,0x1b6aa30)[0]==80.0
struct.pack_into('<d',b,0x1b6aa30,144.0)
for a in (0x14499e8,0x1465ff0,0x14669ac):
 assert struct.unpack_from('<I',b,a)[0]==0xd2d00008
 assert struct.unpack_from('<I',b,a+12)[0]==0xf2e80ac8
 struct.pack_into('<I',b,a,0xd2c80008)
 struct.pack_into('<I',b,a+12,0xf2e80c68)
a=0xd9f7e4;assert struct.unpack_from("<I",b,a)[0]==0xd63f0100;struct.pack_into("<I",b,a,0x94000000|(((31530496-a)//4)&0x3ffffff))
a=0xda1b44;assert struct.unpack_from("<I",b,a)[0]==0xd63f0100;struct.pack_into("<I",b,a,0x94000000|(((31531828-a)//4)&0x3ffffff))
a=20980388;assert struct.unpack_from("<I",b,a)[0]==2484522815;struct.pack_into("<I",b,a,0x94000000|(((31523460-a)//4)&0x3ffffff))
a=20734252;assert struct.unpack_from("<I",b,a)[0]==2484584349;struct.pack_into("<I",b,a,0x94000000|(((31523460-a)//4)&0x3ffffff))
a=14303940;assert struct.unpack_from("<I",b,a)[0]==2486194719;struct.pack_into("<I",b,a,0x94000000|(((31532984-a)//4)&0x3ffffff))
a=14304440;assert struct.unpack_from("<I",b,a)[0]==2486194594;struct.pack_into("<I",b,a,0x94000000|(((31532984-a)//4)&0x3ffffff))
a=9967648;assert struct.unpack_from("<I",b,a)[0]==2847767549;struct.pack_into("<I",b,a,0x14000000|(((31533380-a)//4)&0x3ffffff))
a=15018304;assert struct.unpack_from("<I",b,a)[0]==1840786411;struct.pack_into("<I",b,a,0x14000000|(((31533736-a)//4)&0x3ffffff))
a=21254648;assert struct.unpack_from("<I",b,a)[0]==1840722925;struct.pack_into("<I",b,a,0x14000000|(((31536860-a)//4)&0x3ffffff))
a=21089048;assert struct.unpack_from("<I",b,a)[0]==4229435370;struct.pack_into("<I",b,a,0x14000000|(((31533916-a)//4)&0x3ffffff))
a=14561992;assert struct.unpack_from("<I",b,a)[0]==4229369836;struct.pack_into("<I",b,a,0x14000000|(((31524948-a)//4)&0x3ffffff))
a=14852260;assert struct.unpack_from("<I",b,a)[0]==4229369836;struct.pack_into("<I",b,a,0x14000000|(((31525124-a)//4)&0x3ffffff))
a=14896304;assert struct.unpack_from("<I",b,a)[0]==1840786411;struct.pack_into("<I",b,a,0x14000000|(((31525300-a)//4)&0x3ffffff))
a=14550684;assert struct.unpack_from("<I",b,a)[0]==1840849897;struct.pack_into("<I",b,a,0x14000000|(((31525668-a)//4)&0x3ffffff))
a=14561428;assert struct.unpack_from("<I",b,a)[0]==3506537471;struct.pack_into("<I",b,a,0x14000000|(((31525952-a)//4)&0x3ffffff))
a=14659896;assert struct.unpack_from("<I",b,a)[0]==1840722925;struct.pack_into("<I",b,a,0x14000000|(((31526236-a)//4)&0x3ffffff))
a=14710896;assert struct.unpack_from("<I",b,a)[0]==1840722925;struct.pack_into("<I",b,a,0x14000000|(((31526520-a)//4)&0x3ffffff))
a=14752612;assert struct.unpack_from("<I",b,a)[0]==1840722925;struct.pack_into("<I",b,a,0x14000000|(((31526804-a)//4)&0x3ffffff))
a=14837360;assert struct.unpack_from("<I",b,a)[0]==4229369836;struct.pack_into("<I",b,a,0x14000000|(((31527088-a)//4)&0x3ffffff))
a=14880968;assert struct.unpack_from("<I",b,a)[0]==4229369836;struct.pack_into("<I",b,a,0x14000000|(((31527372-a)//4)&0x3ffffff))
a=14806840;assert struct.unpack_from("<I",b,a)[0]==1840786411;struct.pack_into("<I",b,a,0x14000000|(((31527656-a)//4)&0x3ffffff))
a=14819880;assert struct.unpack_from("<I",b,a)[0]==1840786411;struct.pack_into("<I",b,a,0x14000000|(((31527940-a)//4)&0x3ffffff))
a=14923164;assert struct.unpack_from("<I",b,a)[0]==4229500904;struct.pack_into("<I",b,a,0x14000000|(((31528224-a)//4)&0x3ffffff))
a=14935576;assert struct.unpack_from("<I",b,a)[0]==1840849897;struct.pack_into("<I",b,a,0x14000000|(((31528508-a)//4)&0x3ffffff))
a=14646424;assert struct.unpack_from("<I",b,a)[0]==1840849897;struct.pack_into("<I",b,a,0x14000000|(((31528792-a)//4)&0x3ffffff))
a=14610932;assert struct.unpack_from("<I",b,a)[0]==1840786411;struct.pack_into("<I",b,a,0x14000000|(((31529076-a)//4)&0x3ffffff))
a=14628484;assert struct.unpack_from("<I",b,a)[0]==1840786411;struct.pack_into("<I",b,a,0x14000000|(((31529360-a)//4)&0x3ffffff))
a=14608684;assert struct.unpack_from("<I",b,a)[0]==3506537471;struct.pack_into("<I",b,a,0x14000000|(((31529644-a)//4)&0x3ffffff))
a=14602436;assert struct.unpack_from("<I",b,a)[0]==3506881535;struct.pack_into("<I",b,a,0x14000000|(((31529928-a)//4)&0x3ffffff))
a=14607004;assert struct.unpack_from("<I",b,a)[0]==3506537471;struct.pack_into("<I",b,a,0x14000000|(((31530212-a)//4)&0x3ffffff))
a=14343476;assert struct.unpack_from("<I",b,a)[0]==4229369836;struct.pack_into("<I",b,a,0x14000000|(((31530576-a)//4)&0x3ffffff))
b.extend(bytes(off-len(b)));b.extend(payload);(p/'trace-lib.so').write_bytes(b)
game=bytearray((p/'extracted/assets/assets/game.droid').read_bytes())
assert struct.unpack_from('<II',game,0x218b00+8)==(480,270)
struct.pack_into('<I',game,0x218b00+12,360)
# Title uses the ordinary room projection, independently of the gameplay camera.
# Preserve its fixed 480x270 artwork centered on the 480x360 canvas.
assert struct.unpack_from('<I',game,0x218e3c+56)[0]==3530
assert struct.unpack_from('<I',game,0x218e3c+64)[0]==1
struct.pack_into('<f',game,0x218e3c+20,45.0)
struct.pack_into('<I',game,0x218e3c+64,0)
game=bytearray((p/'final-rooms.droid').read_bytes())
(p/'probe17-game.droid').write_bytes(game)
repack_with_optional_branding(Path.cwd(),p/'source.apk',p/'probe17-unsigned.apk',{'lib/arm64-v8a/libyoyo.so':p/'trace-lib.so','assets/assets/game.droid':p/'probe17-game.droid'})
align_apk(p/'probe17-unsigned.apk',p/'probe17-aligned.apk');sign_apk(p/'probe17-aligned.apk',p/'probe17.apk')
