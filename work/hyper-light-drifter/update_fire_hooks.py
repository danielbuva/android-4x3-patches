from pathlib import Path
from elftools.elf.elffile import ELFFile
p=Path('work/hyper-light-drifter')
s=(p/'controls.c').read_text()
a=s.index('/* Default keeps');z=s.index('extern __attribute__((visibility("hidden"))) unsigned var_state',a)
s=s[:a]+'''/* Read the selected player's physical right stick. Apply aim independently of
   movement, and refresh it at shot creation because light weapons use dir. */
static int right_aim(void *self,double *angle) {
    if (!(read_options()&2) || !game_globals) return 0;
    int player=(int)number(getvar(self,var_p));
    if (player<0 || player>1) return 0;
    Value input=*getvar(game_globals,player ? var_inputP2 : var_inputP1);
    Value using_pad={0,0,0},slot={-1,0,0};
    get_instance_variable(&input,var_usingGamepad[2],0x80000000,&using_pad,0,0);
    if (number(&using_pad)!=1) return 0;
    get_instance_variable(&input,var_gamepadSlot[2],0x80000000,&slot,0,0);
    int index=(int)number(&slot);
    if (index<0 || index>=gamepad_count || !gamepads[index]) return 0;
    float x=axis_value(gamepads[index],2),y=axis_value(gamepads[index],3);
    if (x*x+y*y<=0.01f) return 0;
    *angle=point_direction(0,0,x,y);
    return 1;
}
static void set_number(void *self,unsigned *descriptor,double value) {
    Value *v=((Value *(*)(void *,int))(*(void ***)self)[3])(self,descriptor[2]);
    *v=(Value){value,0,0};
}
__attribute__((section(".text.aim_hook"))) Value *character_input(void *self,void *other,Value *out,int count,Value **args) {
    Value *result=original_character_input(self,other,out,count,args);
    double angle;
    if (right_aim(self,&angle)) set_number(self,var_aimDir,angle);
    return result;
}
extern __attribute__((visibility("hidden"))) unsigned var_dir[4];
extern Value *original_fire_light(void *,void *,Value *,int,Value **);
extern Value *original_fire_rail(void *,void *,Value *,int,Value **);
extern Value *original_fire_blast(void *,void *,Value *,int,Value **);
static void prepare_shot(void *self) {
    double angle;
    if (right_aim(self,&angle)) {
        set_number(self,var_aimDir,angle);
        set_number(self,var_dir,angle);
    }
}
#define FIRE_HOOK(name) \\
Value *fire_##name(void *self,void *other,Value *out,int count,Value **args) { \\
    prepare_shot(self); \\
    return original_fire_##name(self,other,out,count,args); \\
}
FIRE_HOOK(light)
FIRE_HOOK(rail)
FIRE_HOOK(blast)
''' +s[z:]
(p/'controls.c').write_text(s)
with (p/'extracted/lib/arm64-v8a/libyoyo.so').open('rb') as f:
 e=ELFFile(f);v=next(x['st_value'] for x in e.get_section_by_name('.dynsym').iter_symbols() if x.name=='g_VAR_dir')
with (p/'controls-symbols.ld').open('a') as f:
 f.write(f'\nvar_dir = {v:#x};\nfire_light_continue = 0xde32cc;\nfire_rail_continue = 0xe2a0a8;\nfire_blast_continue = 0xe34cb4;\n')
with (p/'trampolines.S').open('a') as f:
 f.write('''\n.global original_fire_light
original_fire_light:
 str d12, [sp, #-0x90]!
 b fire_light_continue
.global original_fire_rail
original_fire_rail:
 str d12, [sp, #-0x90]!
 b fire_rail_continue
.global original_fire_blast
original_fire_blast:
 stp d11, d10, [sp, #-0x80]!
 b fire_blast_continue
''')
s=(p/'ui.c').read_text().replace('room->kind == 2','room->kind == 7');(p/'ui.c').write_text(s)
