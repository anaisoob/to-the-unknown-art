#!/usr/bin/env python3
"""Synthesize the cannon shots (content/audio/sounds/cannon0..2.ogg, mono).

A shot is a short crack of noise, a deep thump falling in pitch and a long,
dark rumble that rolls over the water. The variants differ in pitch, length and
noise, so a volley does not sound like one clip repeated. Needs ffmpeg.

	uv run --no-project --with numpy python development/make_cannon_sound.py
"""

import os
import subprocess
import tempfile
import wave

import numpy as np

RATE = 44100
OUT = os.path.join(os.path.dirname(__file__), '..', 'content', 'audio', 'sounds')
VARIANTS = 3


def lowpass(signal, cutoff):
	"""Two passes of a one-pole low-pass filter."""
	alpha = 1 - np.exp(-2 * np.pi * cutoff / RATE)
	for _ in range(2):
		out = np.empty_like(signal)
		acc = 0.0
		for i, x in enumerate(signal):
			acc += alpha * (x - acc)
			out[i] = acc
		signal = out
	return signal


def shot(rng, pitch, length):
	n = int(RATE * length)
	t = np.arange(n) / RATE
	attack = np.minimum(1, t / 0.002) # 2 ms: no click at the start
	# the crack of the powder
	crack = lowpass(rng.standard_normal(n), 2500) * np.exp(-t / 0.035) * 1.6
	# the thump: a sine falling from 2.2x to 1x pitch
	freq = pitch * (1 + 1.2 * np.exp(-t / 0.05))
	thump = np.sin(2 * np.pi * np.cumsum(freq) / RATE) * np.exp(-t / 0.22)
	# the rumble rolling over the water, with a slow flutter
	flutter = 1 + 0.35 * np.sin(2 * np.pi * rng.uniform(5, 9) * t + rng.uniform(0, 6))
	rumble = lowpass(rng.standard_normal(n), 260) * np.exp(-t / (0.3 * length)) * flutter * 3.0
	signal = attack * (crack + thump + rumble)
	fade = np.minimum(1, (n - np.arange(n)) / (0.05 * RATE)) # no click at the end
	signal *= fade
	return 0.89 * signal / np.max(np.abs(signal))


def main():
	rng = np.random.default_rng(7)
	for variant in range(VARIANTS):
		samples = shot(rng, pitch=rng.uniform(48, 62), length=rng.uniform(1.6, 2.1))
		with tempfile.TemporaryDirectory() as tmp:
			path = os.path.join(tmp, 'shot.wav')
			with wave.open(path, 'wb') as wav:
				wav.setnchannels(1)
				wav.setsampwidth(2)
				wav.setframerate(RATE)
				wav.writeframes((samples * 32767).astype('<i2').tobytes())
			subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', path, '-ac', '1',
			                '-c:a', 'libvorbis', '-q:a', '8',
			                os.path.join(OUT, f'cannon{variant}.ogg')], check=True)


if __name__ == '__main__':
	main()
