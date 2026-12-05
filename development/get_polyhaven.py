#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Download Poly Haven assets (CC0, https://polyhaven.com) into external/polyhaven/<id>/.

  python3 development/get_polyhaven.py island_tree_01 fir_tree_01 ...
  python3 development/get_polyhaven.py --texture grass_ground ...

Models come as .blend with their textures (1k); textures as the diffuse, normal and
roughness maps (2k). The files are not kept in git; the render scripts read them.
"""

import argparse
import json
import os
import urllib.request

API = 'https://api.polyhaven.com/files/'
OUT = 'external/polyhaven'
HEADERS = {'User-Agent': 'to-the-unknown-asset-script'}


def fetch(url):
	with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS)) as response:
		return response.read()


def download(url, path):
	if os.path.exists(path):
		return
	os.makedirs(os.path.dirname(path), exist_ok=True)
	data = fetch(url)
	with open(path + '.part', 'wb') as f:
		f.write(data)
	os.replace(path + '.part', path)
	print(path, len(data) // 1024, 'KiB')


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('assets', nargs='+')
	parser.add_argument('--texture', action='store_true', help='the assets are textures')
	args = parser.parse_args()
	for asset in args.assets:
		files = json.loads(fetch(API + asset))
		base = os.path.join(OUT, asset)
		if args.texture:
			for kind in ('Diffuse', 'nor_gl', 'Rough'):
				entry = files[kind]['2k']['png']
				download(entry['url'], os.path.join(base, os.path.basename(entry['url'])))
		else:
			entry = files['blend']['1k']['blend']
			download(entry['url'], os.path.join(base, os.path.basename(entry['url'])))
			for name, include in entry['include'].items():
				download(include['url'], os.path.join(base, name))


if __name__ == '__main__':
	main()
