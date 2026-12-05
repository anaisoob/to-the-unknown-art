#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Compare the original ambient mushroom display size with its smaller scale."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path('dist/hd-buildings/screenshots/fuller-fir-mushrooms')


def main():
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 24)
	small = ImageFont.truetype(font_path, 18)
	sheet = Image.new('RGB', (1860, 800), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 15), 'MUSHROOMS / Original and smaller display size / Same game scene at zoom 2x', font=font, fill='white')
	for column, (name, label) in enumerate((('before', 'A / Original size'), ('after', 'B / 30% smaller'))):
		image = Image.open(OUT / f'mushrooms-{name}.png').convert('RGB')
		left = (image.width - 900) // 2
		top = (image.height - 600) // 2
		image = image.crop((left, top, left + 900, top + 600))
		x = 20 + column * 930
		draw.text((x, 85), label, font=font, fill='white')
		sheet.paste(image, (x, 125))
	draw.text((20, 755), 'All six original mushroom sets. Native images remain 64x64 (SD); only their in-game display size changes.', font=small, fill='#ccd6cd')
	sheet.save(OUT / 'mushrooms-comparison.png')
	print(OUT / 'mushrooms-comparison.png')


if __name__ == '__main__':
	main()
