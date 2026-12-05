#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""A native-pixel comparison of old grass, its native HD rerender and current mix."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path('dist/hd-buildings/screenshots/classic-grass')
OUT = Path('dist/previews/classic-grass')


def main():
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 24)
	small = ImageFont.truetype(font_path, 18)
	sheet = Image.new('RGB', (2460, 1340), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 14), 'GRASS / Original look, native HD rerender and current mixture', font=font, fill='white')
	draw.text((20, 50), 'Same paused game scene. B uses the original 3D model, original Internal materials and native @2x pixels.', font=small, fill='#ccd6cd')
	styles = (('original', 'A / Original grass'), ('classic-hd', 'B / Classic grass in HD'), ('current-mix', 'C / Current mixture'))
	for row, zoom in enumerate((2, 1)):
		for col, (name, label) in enumerate(styles):
			image = Image.open(ROOT / f'{name}-zoom{zoom}.png').convert('RGB')
			left, top = (image.width - 1024) // 2, (image.height - 768) // 2
			image = image.crop((left + 150, top + 190, left + 950, top + 730))
			x, y = 20 + col * 820, 95 + row * 595
			draw.text((x, y), f'{label} / Zoom {zoom}x', font=font, fill='white')
			sheet.paste(image, (x, y + 38))
	draw.text((20, 1290), 'B: six grass variants rerendered in Blender 2.79. Coast silhouettes remain from the original sprites for this preview.', font=small, fill='#ccd6cd')
	draw.text((20, 1316), 'Preview only: the installed build still uses C. Sources: Jana Weigel / Unknownscribe, CC BY-SA 3.0.', font=small, fill='#ccd6cd')
	sheet.save(OUT / 'comparison.png')
	print(OUT / 'comparison.png')


if __name__ == '__main__':
	main()
