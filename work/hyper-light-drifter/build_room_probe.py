from pathlib import Path
import json,struct,sys
sys.path.insert(0,'src')
from android4x3.apk import repack_with_optional_branding,verify_zip
from android4x3.signing import align_apk,sign_apk
p=Path('work/hyper-light-drifter'); b=bytearray((p/'extracted/assets/assets/game.droid').read_bytes())
for r in json.loads((p/'rooms.json').read_text()):
 if r['name']=='_rm_INIT':
  v=r['views'][0];a=v['values'];assert a[:9]==[1,0,0,960,540,0,0,960,540]
  struct.pack_into('<i',b,v['offset']+16,720)
  struct.pack_into('<i',b,v['offset']+32,720)
  print(r['name'],'camera/port height 540 -> 720')
(p/'probe-game.droid').write_bytes(b)
repack_with_optional_branding(Path.cwd(),p/'source.apk',p/'probe1-unsigned.apk',{'assets/assets/game.droid':p/'probe-game.droid'})
verify_zip(p/'probe1-unsigned.apk',full=True)
align_apk(p/'probe1-unsigned.apk',p/'probe1-aligned.apk');sign_apk(p/'probe1-aligned.apk',p/'probe1.apk')
