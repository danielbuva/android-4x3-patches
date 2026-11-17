from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection
from capstone import *
import sys,struct
p='work/hyper-light-drifter/extracted/lib/arm64-v8a/libyoyo.so'
e=ELFFile(open(p,'rb')); sy=e.get_section_by_name('.dynsym'); reloc={}
for sec in e.iter_sections():
 if isinstance(sec,RelocationSection):
  st=e.get_section(sec['sh_link'])
  for r in sec.iter_relocations():
   if r['r_info_sym']: reloc[r['r_offset']]=st.get_symbol(r['r_info_sym']).name
names={s['st_value']:s.name for s in sy.iter_symbols() if s['st_value']}
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM);md.detail=True;md.skipdata=True
plt=e.get_section_by_name('.plt')
for at in range(0,len(plt.data()),16):
 ins=list(md.disasm(plt.data()[at:at+16],plt['sh_addr']+at))
 if len(ins)>1 and ins[0].mnemonic=='adrp' and ins[1].mnemonic=='ldr':
  names[plt['sh_addr']+at]=reloc.get(ins[0].operands[1].imm+ins[1].operands[1].mem.disp,'')
for s in sy.iter_symbols():
 if s['st_size'] and any(t in s.name for t in sys.argv[1:]):
  print('\nFUNCTION',s.name,hex(s['st_value']),s['st_size']); regs={}
  sec=e.get_section(s['st_shndx']); b=sec.data()[s['st_value']-sec['sh_addr']:][:s['st_size']]
  for i in md.disasm(b,s['st_value']):
   if i.id==0: continue
   note=''; op=i.operands
   if i.mnemonic=='adrp':regs[op[0].reg]=op[1].imm
   elif i.mnemonic in ('ldr','ldur') and len(op)>1 and op[1].type==3 and op[1].mem.base in regs:
    a=regs[op[1].mem.base]+op[1].mem.disp
    note=reloc.get(a,hex(a))
    if i.reg_name(op[0].reg).startswith('d'):
     for sg in e.iter_segments():
      if sg['p_type']=='PT_LOAD' and sg['p_vaddr']<=a<sg['p_vaddr']+sg['p_filesz']-8:
       note+=' double='+str(struct.unpack_from('<d',sg.data(),a-sg['p_vaddr'])[0]);break
    regs.pop(op[0].reg,None)
   elif op and op[0].type==1 and i.mnemonic not in ('str','stp','cmp','tst','bl','blr'):
    regs.pop(op[0].reg,None)
   if i.mnemonic=='bl': note=names.get(op[0].imm,note)
   if note or i.mnemonic in ('mov','movk','fmov','bl','blr'): print(f'{i.address:x} {i.mnemonic} {i.op_str} {note}')
