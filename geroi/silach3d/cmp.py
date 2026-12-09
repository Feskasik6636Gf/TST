import sys
from PIL import Image
r=Image.open('analiz/ref_walk.jpg').convert('RGB'); m=Image.open('out/walk_front.png').convert('RGB')
H=1209; r=r.resize((round(r.width*H/r.height),H)); m=m.resize((round(m.width*H/m.height),H))
c=Image.new('RGB',(r.width*2+20,H),'white'); c.paste(r,(0,0)); c.paste(m,(r.width+20,0))
c.save('out/compare.jpg',quality=88)
