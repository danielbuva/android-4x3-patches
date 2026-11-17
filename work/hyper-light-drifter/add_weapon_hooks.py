from pathlib import Path
from elftools.elf.elffile import ELFFile
from capstone import *
import json
p=Path('work/hyper-light-drifter');b=(p/'extracted/lib/arm64-v8a/libyoyo.so').read_bytes();md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
with (p/'extracted/lib/arm64-v8a/libyoyo.so').open('rb') as f:
 e=ELFFile(f);sy={s.name:s['st_value'] for s in e.get_section_by_name('.dynsym').iter_symbols()}
hooks=[];c='\n/* Weapon updates can create shots inline. Scope facing to that update so\n   movement and dash direction remain owned by the original input path. */\n'
for name in ['CrystalGun','RailGunLight','RailGunScope','RailGunZap','RailGunAuto','RailGun','RailGunBlast']:
 a=next(a for s,a in sy.items() if 'gml_Script_Char_SUpdate'+name+'P' in s)
 asm=next(md.disasm(b[a:a+4],a));assert (asm.mnemonic in ['str','stp'] and '[sp,' in asm.op_str) or (asm.mnemonic=='sub' and asm.op_str.startswith('sp, sp,'))
 short='weapon_'+name.lower();hooks.append([a,short])
 c+=f'''extern Value *original_{short}(void *,void *,Value *,int,Value **);
Value *{short}(void *self,void *other,Value *out,int count,Value **args) {{
    double angle;
    if (!right_aim(self,&angle)) return original_{short}(self,other,out,count,args);
    Value saved=*getvar(self,var_dir);
    set_number(self,var_dir,angle);
    set_number(self,var_aimDir,angle);
    Value *result=original_{short}(self,other,out,count,args);
    Value *direction=((Value *(*)(void *,int))(*(void ***)self)[3])(self,var_dir[2]);
    *direction=saved;
    return result;
}}
'''
 with (p/'controls-symbols.ld').open('a') as f:f.write(f'{short}_continue = {a+4:#x};\n')
 with (p/'trampolines.S').open('a') as f:f.write(f'\n.global original_{short}\noriginal_{short}:\n {asm.mnemonic} {asm.op_str}\n b {short}_continue\n')
with (p/'controls.c').open('a') as f:f.write(c)
(p/'weapon-hooks.json').write_text(json.dumps(hooks))
