from pathlib import Path
from elftools.elf.elffile import ELFFile
import re,struct,json
p=Path('work/hyper-light-drifter')
with (p/'controls.elf').open('rb') as f:
 e=ELFFile(f);sy={s.name:s['st_value'] for s in e.get_section_by_name('.symtab').iter_symbols()}
s=(p/'build_probe7.py').read_text().replace('probe7','probe17')
s=re.sub(r'a=\d+;assert struct.unpack_from.*\n','',s)
for base,name in [(0x4c,'startup_room'),(0xf8,'menu_background')]:
 s=s.replace(f'va+{base:#x}',str(sy[name]))
b=(p/'extracted/lib/arm64-v8a/libyoyo.so').read_bytes()
hooks=[(0x981820,'controller_update'),(0xe52940,'character_input'),(0x14451f8,'menu_draw'),(0x141cb18,'menu_step'),(0xde32c8,'fire_light'),(0xe2a0a4,'fire_rail'),(0xe34cb0,'fire_blast')]
hooks+=json.loads((p/'weapon-hooks.json').read_text())
lines=[f'a=0xd9f7e4;assert struct.unpack_from("<I",b,a)[0]==0xd63f0100;struct.pack_into("<I",b,a,0x94000000|((({sy["aim_movement_lock"]}-a)//4)&0x3ffffff))']
lines.append(f'a=0xda1b44;assert struct.unpack_from("<I",b,a)[0]==0xd63f0100;struct.pack_into("<I",b,a,0x94000000|((({sy["aim_animation_phase"]}-a)//4)&0x3ffffff))')
for a in [0x14022a4,0x13c612c]:
 lines.append(f'a={a};assert struct.unpack_from("<I",b,a)[0]=={struct.unpack_from("<I",b,a)[0]};struct.pack_into("<I",b,a,0x94000000|((({sy["fixed_backdrop"]}-a)//4)&0x3ffffff))')
for a in [0xda42c4,0xda44b8]:
 lines.append(f'a={a};assert struct.unpack_from("<I",b,a)[0]=={struct.unpack_from("<I",b,a)[0]};struct.pack_into("<I",b,a,0x94000000|((({sy["walk_sprite"]}-a)//4)&0x3ffffff))')
for a,name in hooks:
 lines.append(f'a={a};assert struct.unpack_from("<I",b,a)[0]=={struct.unpack_from("<I",b,a)[0]};struct.pack_into("<I",b,a,0x14000000|((({sy[name]}-a)//4)&0x3ffffff))')
s=s.replace('b.extend(bytes(off-len(b)))','\n'.join(lines)+'\nb.extend(bytes(off-len(b)))')
s=s.replace("(p/'probe17-game.droid').write_bytes(game)", "game=bytearray((p/'final-rooms.droid').read_bytes())\n(p/'probe17-game.droid').write_bytes(game)")
(p/'build_probe17.py').write_text(s)
