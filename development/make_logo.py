#!/usr/bin/env python3
"""Make the To The Unknown logo and its icons from the scene rendered by
development/render_logo.py: the scene in a round brass frame, the name on a
parchment ribbon below.

	external/blender-4.5.16-linux-x64/blender -b --factory-startup \\
		--python development/render_logo.py -- --out /tmp/logo-scene.png
	development/make_logo.py /tmp/logo-scene.png

Writes content/gfx/ttu.png (296x348, main menu and tutorial),
content/gui/images/logos/ttu_32.png (window icon), content/packages/to-the-unknown.ico and
content/packages/to-the-unknown.xpm (the round medallion only).
"""

import math
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = 'content/fonts/LinLibertineB.ttf'
TEXT = 'To The Unknown'

# drawn at twice the final size
W, H = 592, 696
CX, CY, R = W // 2, 268, 222        # the round scene
FRAME = 18                          # width of the brass ring
SCENE_CENTER = (0.42, 0.45)         # part of the render shown, relative
SCENE_ZOOM = 0.85                   # share of the render width shown

INK = (40, 26, 10)
PARCH, PARCH_D = (232, 214, 172), (186, 160, 112)
BRASS, BRASS_L, BRASS_D = (176, 132, 62), (232, 196, 120), (92, 64, 26)


def scene_disc(scene):
	size = int(scene.width * SCENE_ZOOM)
	x = int(scene.width * SCENE_CENTER[0] - size / 2)
	y = int(scene.height * SCENE_CENTER[1] - size / 2)
	disc = scene.convert('RGBA').crop((x, y, x + size, y + size)).resize((2 * R, 2 * R), Image.LANCZOS)
	layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
	layer.paste(disc, (CX - R, CY - R))
	mask = Image.new('L', (W, H), 0)
	ImageDraw.Draw(mask).ellipse((CX - R, CY - R, CX + R, CY + R), fill=255)
	layer.putalpha(mask)
	return layer


def brass_ring(img):
	d = ImageDraw.Draw(img)
	r, w = R, FRAME
	d.ellipse((CX - r - w, CY - r - w, CX + r + w, CY + r + w), outline=BRASS_D, width=w + 6)
	d.ellipse((CX - r - w + 3, CY - r - w + 3, CX + r + w - 3, CY + r + w - 3), outline=BRASS, width=w)
	inner = r + w // 2 + 1
	d.ellipse((CX - inner, CY - inner, CX + inner, CY + inner), outline=BRASS_L, width=3)
	for k in range(12):  # rivets
		a = math.radians(k * 30)
		x, y = CX + (r + w / 2) * math.cos(a), CY + (r + w / 2) * math.sin(a)
		d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=BRASS_D)
		d.ellipse((x - 3, y - 4, x + 2, y + 1), fill=BRASS_L)


def ribbon(img, cy=560, width=430, height=74, font_size=50):
	d = ImageDraw.Draw(img)
	x0, x1 = (W - width) // 2, (W + width) // 2
	y0, y1 = cy - height // 2, cy + height // 2
	tail = 46
	for edge, out in ((x0 + 10, x0 - tail), (x1 - 10, x1 + tail)):
		notch = out + (22 if out < edge else -22)
		d.polygon([(edge, y0 + 16), (out, y0 + 16), (notch, y1 + 4), (out, y1 + 22), (edge, y1 + 22)],
		          fill=PARCH_D, outline=BRASS_D)
	d.rectangle((x0, y0, x1, y1), fill=PARCH, outline=BRASS_D, width=3)
	d.line((x0 + 6, y0 + 7, x1 - 6, y0 + 7), fill=PARCH_D, width=2)
	d.line((x0 + 6, y1 - 7, x1 - 6, y1 - 7), fill=PARCH_D, width=2)
	font = ImageFont.truetype(FONT, font_size)
	text_width = d.textlength(TEXT, font=font)
	d.text((W / 2 - text_width / 2, cy - font_size * 0.62), TEXT, font=font, fill=INK)


def with_shadow(img):
	shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
	shadow.putalpha(img.split()[3].point(lambda v: v * 110 // 255))
	shadow = shadow.filter(ImageFilter.GaussianBlur(8))
	out = Image.new('RGBA', img.size, (0, 0, 0, 0))
	out.alpha_composite(shadow, (0, 6))
	out.alpha_composite(img)
	return out


def main(scene_path):
	scene = Image.open(scene_path)
	medallion = Image.new('RGBA', (W, H), (0, 0, 0, 0))
	medallion.alpha_composite(scene_disc(scene))
	brass_ring(medallion)

	logo = medallion.copy()
	ribbon(logo)
	logo = with_shadow(logo)
	logo.resize((W // 2, H // 2), Image.LANCZOS).save('content/gfx/ttu.png', optimize=True)

	edge = R + FRAME + 4
	icon = medallion.crop((CX - edge, CY - edge, CX + edge, CY + edge))
	icon.resize((32, 32), Image.LANCZOS).save('content/gui/images/logos/ttu_32.png', optimize=True)
	icon.save('content/packages/to-the-unknown.ico', sizes=[(16, 16), (32, 32), (48, 48)])
	write_xpm(icon.resize((64, 64), Image.LANCZOS), 'content/packages/to-the-unknown.xpm')


def write_xpm(img, path, name='to_the_unknown'):
	"""Pillow reads XPM but cannot write it: a palette of up to 254 colours plus
	'None' for transparent pixels, two characters per pixel."""
	alpha = img.split()[3]
	pal = img.convert('RGB').quantize(254, method=Image.Quantize.MEDIANCUT)
	colours = pal.getpalette()[:3 * 254]
	chars = [a + b for a in CHARS for b in CHARS]
	used = sorted(set(pal.tobytes()))
	code = {index: chars[i + 1] for i, index in enumerate(used)}
	lines = [f'"{img.width} {img.height} {len(used) + 1} 2",', f'"{chars[0]} c None",']
	for index in used:
		r, g, b = colours[3 * index:3 * index + 3]
		lines.append(f'"{code[index]} c #{r:02X}{g:02X}{b:02X}",')
	for y in range(img.height):
		row = ''.join(chars[0] if alpha.getpixel((x, y)) < 128 else code[pal.getpixel((x, y))]
		              for x in range(img.width))
		lines.append(f'"{row}",')
	lines[-1] = lines[-1].rstrip(',')
	with open(path, 'w') as xpm:
		xpm.write(f'/* XPM */\nstatic char *{name}[] = {{\n' + '\n'.join(lines) + '\n};\n')


CHARS = '.#abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'


if __name__ == '__main__':
	main(sys.argv[1])
