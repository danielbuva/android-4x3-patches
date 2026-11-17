from pathlib import Path
import json,hashlib,struct
from elftools.elf.elffile import ELFFile
p=Path('work/hyper-light-drifter');g=Path('games/hyper-light-drifter');n=g/'native'
for a,b in [('ui.c','layout.c'),('controls.c','controls.c'),('trampolines.S','trampolines.S'),('controls-symbols.ld','symbols.ld')]: (n/b).write_bytes((p/a).read_bytes())
(n/'layout.ld').write_text((p/'controls.ld').read_text().replace('work/hyper-light-drifter/controls-symbols.ld','symbols.ld'))
payload=(p/'controls.bin').read_bytes();(n/'payload.hex').write_text('\n'.join(payload[i:i+32].hex() for i in range(0,len(payload),32))+'\n')
with (p/'controls.elf').open('rb') as f:
 e=ELFFile(f);sy={s.name:s['st_value'] for s in e.get_section_by_name('.symtab').iter_symbols()}
b=(p/'extracted/lib/arm64-v8a/libyoyo.so').read_bytes()
hooks=[]
for a,name in [(0x981820,'controller_update'),(0xe52940,'character_input'),(0x14451f8,'menu_draw'),(0x141cb18,'menu_step'),(0xde32c8,'fire_light'),(0xe2a0a4,'fire_rail'),(0xe34cb0,'fire_blast')]:
 hooks.append([a,struct.unpack_from('<I',b,a)[0],sy[name],name])
for a,name in json.loads((p/'weapon-hooks.json').read_text()):
 hooks.append([a,struct.unpack_from('<I',b,a)[0],sy[name],name])
(n/'hooks.json').write_text(json.dumps({'startup':sy['startup_room'],'background':sy['menu_background'],'aim_movement':sy['aim_movement_lock'],'aim_animation':sy['aim_animation_phase'],'entries':hooks},indent=2)+'\n')
f=json.loads((g/'fingerprints.json').read_text());f['payload_sha256']=hashlib.sha256(payload).hexdigest();f['native_4x3']=hashlib.sha256((p/'trace-lib.so').read_bytes()).hexdigest()
(g/'fingerprints.json').write_text(json.dumps(f,indent=2)+'\n')
# Independently derive the companion output fingerprint from guarded common hooks.
x=bytearray(b);off=(len(x)+65535)&~65535;ph=struct.unpack_from('<Q',x,32)[0]
for i in range(struct.unpack_from('<H',x,56)[0]):
 if struct.unpack_from('<I',x,ph+56*i)[0]==4:
  struct.pack_into('<IIQQQQQQ',x,ph+56*i,1,5,off,0x1e10000,0x1e10000,len(payload),len(payload),65536)
for a,expected,target,name in hooks+[[0x147b368,0x9414ecaa,sy['startup_room'],'startup'],[0xd9f7e4,0xd63f0100,sy['aim_movement_lock'],'aim_movement'],[0xda1b44,0xd63f0100,sy['aim_animation_phase'],'aim_animation']]:
 assert struct.unpack_from('<I',x,a)[0]==expected
 struct.pack_into('<I',x,a,(0x94000000 if name in ('startup','aim_movement','aim_animation') else 0x14000000)|(((target-a)//4)&0x3ffffff))
x.extend(bytes(off-len(x)));x.extend(payload)
f['native_original_aspect']=hashlib.sha256(x).hexdigest();(g/'fingerprints.json').write_text(json.dumps(f,indent=2)+'\n')
