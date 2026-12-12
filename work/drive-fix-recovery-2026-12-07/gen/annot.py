from PIL import Image, ImageDraw, ImageFont
import sys
im = Image.open(sys.argv[1]).convert("RGB")
W, H = im.size
px = lambda x: 237.9 + 5.92*x
py = lambda y: 450.5 - 5.9*y
crop = (300, 120, 1180, 900)
d = ImageDraw.Draw(im)
try:
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
    FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
except Exception:
    F = FB = ImageFont.load_default()
def label(xy, text, anchor_pt, col, font=F):
    d.line([xy, anchor_pt], fill=col, width=2)
    d.ellipse([anchor_pt[0]-4, anchor_pt[1]-4, anchor_pt[0]+4, anchor_pt[1]+4], fill=col)
    bb = d.multiline_textbbox(xy, text, font=font)
    d.rectangle([bb[0]-5, bb[1]-4, bb[2]+5, bb[3]+4], fill=(255, 255, 255), outline=col, width=2)
    d.multiline_text(xy, text, fill=(20, 20, 20), font=font)
# shaft start markers
for (x, col, t), dy in zip([(55.7, (37, 99, 217), "pitch core starts x 55.7"), (58.6, (210, 60, 60), "hand tube starts x 58.6"), (73.7, (18, 137, 122), "shoulder tube starts x 73.7")], (0, 26, 52)):
    d.line([(px(x), py(-3)), (px(x), py(-46) + dy)], fill=col, width=3)
    d.text((px(x)+6, py(-46) + dy - 10), t, fill=col, font=FB)
label((830, 170), "Blue = pitch shaft (core, Ø6)\nonly free between x 55.7 and 58.6", (px(57.2), py(0)), (37, 99, 217))
label((830, 260), "Red = hand tube (Ø11.6)\ncovers the core from x 58.6 on", (px(64), py(5.6)), (210, 60, 60))
label((830, 350), "Teal = shoulder tube (Ø17.2)\nstarts only at x 73.7", (px(80), py(8.5)), (18, 137, 122))
label((330, 140), "Pitch 103T gear, x 66–69:\nsits on the HAND tube,\ncannot reach the pitch core", (px(67.5), py(30)), (37, 99, 217), FB)
label((330, 260), "Shoulder 103T gear, x 69.5–72.5:\nalso on the HAND tube; the\nshoulder tube starts after it", (px(71), py(20)), (18, 137, 122), FB)
label((330, 420), "66T hand pulley, x 59.5–65.5:\non the hand tube (correct)", (px(62.5), py(14)), (150, 50, 50))
im.crop(crop).save(sys.argv[2])
