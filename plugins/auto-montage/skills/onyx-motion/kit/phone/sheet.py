"""Check sheet of Blender stills (RGBA) on the film backdrop colour.  usage: python phone/sheet.py [cols] [thumb width]"""
import glob, os, sys
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__))
cols = int(sys.argv[1]) if len(sys.argv) > 1 else 5; tw = int(sys.argv[2]) if len(sys.argv) > 2 else 300
files = sorted(glob.glob(os.path.join(here, 'stills', 's_*.png'))); th = tw * 16 // 9; rows = -(-len(files) // cols)
sheet = Image.new('RGB', (cols * (tw + 4), rows * (th + 4)), (255, 40, 40))
for i, f in enumerate(files):
    im = Image.open(f).convert('RGBA'); bg = Image.new('RGBA', im.size, (18, 10, 46, 255)); bg.alpha_composite(im)
    sheet.paste(bg.convert('RGB').resize((tw, th), Image.LANCZOS), ((i % cols) * (tw + 4), (i // cols) * (th + 4)))
sheet.save(os.path.join(here, 'stills', 'sheet.jpg'), quality=88); print(len(files), [os.path.basename(f)[2:6] for f in files])
