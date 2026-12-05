#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Native screenshot comparison: SD and native-HD mushrooms at the same size."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path('dist/hd-buildings/screenshots/hd-mushrooms')


def main():
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 24)
	small = ImageFont.truetype(font_path, 18)
	sheet = Image.new('RGB', (1860, 800), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 15), 'MUSHROOMS / Native HD rerender / Same smaller display size and paused game scene', font=font, fill='white')
	for column, (name, label) in enumerate((('mushrooms-sd-zoom2', 'A / Previous SD images'),
	                                      ('mushrooms-hd-r45-zoom2', 'B / Native HD images'))):
		image = Image.open(OUT / f'{name}.png').convert('RGB')
		left, top = (image.width - 900) // 2, (image.height - 600) // 2
		image = image.crop((left, top, left + 900, top + 600))
		x = 20 + column * 930
		draw.text((x, 85), label, font=font, fill='white')
		sheet.paste(image, (x, 125))
	draw.text((20, 755), 'Six original variants. SD: 64x64 at scale 0.7. HD: 128x128 at scale 0.35. Original 3D model and packed textures.', font=small, fill='#ccd6cd')
	sheet.save(OUT / 'comparison.png')
	print(OUT / 'comparison.png')


if __name__ == '__main__':
	main()
