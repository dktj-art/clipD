from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root=Path(__file__).resolve().parents[1]
image=Image.new('RGBA',(1024,1024),(0,0,0,0))
draw=ImageDraw.Draw(image)
draw.rounded_rectangle((32,32,992,992),radius=220,fill='#183a2b')
draw.rounded_rectangle((210,210,814,814),radius=155,fill='#c4f284')
font=ImageFont.truetype(str(root/'assets/fonts/NotoSans.ttf'),610)
draw.text((355,55),'c',font=font,fill='#183a2b')
draw.rounded_rectangle((655,361,722,437),radius=12,fill='#183a2b')
image.save(root/'assets/Clipdesk.png')
image.save(root/'assets/Clipdesk.icns')
