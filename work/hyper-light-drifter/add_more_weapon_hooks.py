from pathlib import Path
p=Path('work/hyper-light-drifter');s=(p/'add_weapon_hooks.py').read_text();s=s.replace("hooks=[];", "hooks=json.loads((p/'weapon-hooks.json').read_text());")
s=s.replace("['CrystalGun','RailGunLight','RailGunScope','RailGunZap','RailGunAuto','RailGun','RailGunBlast']","['Pistol','PistolZeliska','DiamondBlunderbuss','DiamondShotgun','DiamondCharge','ScuttlerPistol','TracerPistol','Rifle','BurstRifle','ChargeShot']")
exec(compile(s,'<authored weapon hook generator>','exec'))
