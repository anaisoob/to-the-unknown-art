# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install all native frames of the status icon animations."""

from pathlib import Path
from shutil import copyfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "external/uh-gfx/hd-status-icons"
TARGET = ROOT / "content/gfx/misc/status_icons"


def validate_image(path, size):
	with Image.open(path) as image:
		image.load()
		if image.mode != "RGBA" or image.size != (size, size):
			raise ValueError(f"Expected RGBA {size}×{size}: {path}")


def main():
	originals = ASSETS / "original-sd"
	native = ASSETS / "native"
	original_frames = {path.relative_to(originals) for path in originals.rglob("*.png")}
	expected = {path.with_name(path.stem + "@2x.png") for path in original_frames}
	found = {path.relative_to(native) for path in native.rglob("*.png")}
	if not original_frames or found != expected:
		raise ValueError("Native status frames must correspond one-to-one with the SD backup.")

	for marker in originals.rglob("tm_*"):
		target_marker = TARGET / marker.relative_to(originals)
		if target_marker.read_bytes() != marker.read_bytes():
			raise ValueError(f"Unexpected animation timing change: {target_marker}")

	for path in sorted(original_frames):
		validate_image(originals / path, 64)
		hd = path.with_name(path.stem + "@2x.png")
		validate_image(native / hd, 128)
		sd = TARGET / path
		if sd.exists() and sd.read_bytes() != (originals / path).read_bytes():
			raise ValueError(f"SD backup does not match the shipped frame: {sd}")

	for path in sorted(expected):
		copyfile(native / path, TARGET / path)
	for path in sorted(original_frames):
		(TARGET / path).unlink(missing_ok=True)
	print(f"Installed {len(expected)} native status icon frames.")


if __name__ == "__main__":
	main()
