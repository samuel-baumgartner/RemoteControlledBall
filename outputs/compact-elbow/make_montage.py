from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
r=Path(__file__).resolve().parent
out=Image.new('RGB',(1600,1680),'white');draw=ImageDraw.Draw(out)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
for i,label in enumerate(['Root0 / fold0','Root0 / fold+35','Root+40 / fold-35','Root+40 / fold+35']):
 im=Image.open(r/f'pose{i}.png');x=(i%2)*800;y=(i//2)*840;out.paste(im,(x,y+40));draw.text((x+30,y+10),label,fill='#222222',font=font)
out.save(r/'poses.png')
