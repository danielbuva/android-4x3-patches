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
(n/'hooks.json').write_text(json.dumps({'startup':sy['startup_room'],'background':sy['menu_background'],'entries':hooks},indent=2)+'\n')
f=json.loads((g/'fingerprints.json').read_text());f['payload_sha256']=hashlib.sha256(payload).hexdigest();f['native_4x3']=hashlib.sha256((p/'trace-lib.so').read_bytes()).hexdigest()
(g/'fingerprints.json').write_text(json.dumps(f,indent=2)+'\n')
s=(g/'patch_impl.py').read_text().replace('PAYLOAD_ADDRESS = 0x1E10000','PAYLOAD_ADDRESS = 0x1E10000\nHOOKS = json.loads((DIRECTORY / "native/hooks.json").read_text())')
s=s.replace('target: int) -> None:', 'target: int, *, link: bool = True) -> None:').replace('0x94000000 | ((delta // 4)', '(0x94000000 if link else 0x14000000) | ((delta // 4)')
s=s.replace('branch(result, 0x147B368, 0x9414ECAA, PAYLOAD_ADDRESS + 0x4C)','branch(result, 0x147B368, 0x9414ECAA, HOOKS["startup"])\n        for offset, expected, target_address, _name in HOOKS["entries"]:\n            branch(result, offset, expected, target_address, link=False)')
s=s.replace('branch(result, 0x1347298, 0x9419BAEE, PAYLOAD_ADDRESS)','branch(result, 0x1347298, 0x9419BAEE, PAYLOAD_ADDRESS)\n        branch(result, 0x14465B8, 0x9415CA26, HOOKS["background"])\n        if struct.unpack_from("<d", result, 0x1B6AA30)[0] != 80.0:\n            raise PatchError("Hyper Light Drifter: dialog band mismatch")\n        struct.pack_into("<d", result, 0x1B6AA30, 144.0)\n        for offset in (0x14499E8, 0x1465FF0, 0x14669AC):\n            word(result, offset, 0xD2D00008, 0xD2C80008)\n            word(result, offset + 12, 0xF2E80AC8, 0xF2E80C68)')
(g/'patch_impl.py').write_text(s)
# Independently derive the companion output fingerprint from guarded common hooks.
x=bytearray(b);off=(len(x)+65535)&~65535;ph=struct.unpack_from('<Q',x,32)[0]
for i in range(struct.unpack_from('<H',x,56)[0]):
 if struct.unpack_from('<I',x,ph+56*i)[0]==4:
  struct.pack_into('<IIQQQQQQ',x,ph+56*i,1,5,off,0x1e10000,0x1e10000,len(payload),len(payload),65536)
for a,expected,target,name in hooks+[[0x147b368,0x9414ecaa,sy['startup_room'],'startup']]:
 assert struct.unpack_from('<I',x,a)[0]==expected
 struct.pack_into('<I',x,a,(0x94000000 if name=='startup' else 0x14000000)|(((target-a)//4)&0x3ffffff))
x.extend(bytes(off-len(x)));x.extend(payload)
f['native_original_aspect']=hashlib.sha256(x).hexdigest();(g/'fingerprints.json').write_text(json.dumps(f,indent=2)+'\n')
