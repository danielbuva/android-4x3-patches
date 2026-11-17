exec(open('work/hyper-light-drifter/read_rooms.py').read().split("r=chunks['ROOM']")[0])
r=chunks['ROOM'][0]
for j in range(u(r)):
 p=u(r+4+j*4)
 if s(u(p))=='rm_title':
  print('room',hex(p),[hex(u(p+i)) for i in range(0,100,4)])
  lp=u(p+88)
  for i in range(u(lp)):
   q=u(lp+4+i*4);print('layer',s(u(q)),hex(q),[u(q+o) for o in range(4,80,4)])
