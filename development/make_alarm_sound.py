#!/usr/bin/env python3
"""Make the alarm when the player is attacked (content/audio/sounds/alarm_bell.ogg, mono):
a ship's bell rung twice in pairs, "ding-ding, ding-ding", as on board when an enemy is
sighted. Synthesised here (no recording, nothing to credit): each strike sums the
inharmonic partials of a small bell, each dying away at its own rate, with a short
metallic click of the clapper. It sounds unlike the horn of an attack order
(attack_order.ogg), so "I attack" and "I am attacked" are told apart by ear.

	python3 development/make_alarm_sound.py   (needs ffmpeg)
"""

import math
import os
import random
import struct
import subprocess
import tempfile
import wave

RATE = 44100
LENGTH = 2.6 # seconds
FUNDAMENTAL = 760.0 # Hz: a small ship's bell
# partials of a bell (ratio to the fundamental, loudness, decay time in seconds)
PARTIALS = ((0.5, 0.35, 1.6), (1.0, 1.0, 1.1), (1.19, 0.45, 0.8), (1.51, 0.35, 0.6),
            (2.0, 0.5, 0.55), (2.51, 0.22, 0.35), (2.66, 0.18, 0.3), (3.01, 0.15, 0.25),
            (4.17, 0.08, 0.15))
STRIKES = (0.0, 0.26, 0.85, 1.11) # two pairs
OUT = os.path.join(os.path.dirname(__file__), '..', 'content', 'audio', 'sounds', 'alarm_bell.ogg')


def strike(t, rand):
	"""The sound of one strike *t* seconds after it."""
	value = 0.0
	for ratio, loudness, decay in PARTIALS:
		value += loudness * math.exp(-t / decay) * math.sin(2 * math.pi * FUNDAMENTAL * ratio * t)
	if t < 0.012: # the clapper
		value += 0.5 * (1 - t / 0.012) * rand.uniform(-1, 1)
	return value


def main():
	rand = random.Random(7)
	samples = []
	for i in range(int(RATE * LENGTH)):
		t = i / RATE
		value = sum(strike(t - start, rand) for start in STRIKES if t >= start)
		samples.append(value)
	peak = max(abs(v) for v in samples) or 1.0
	with tempfile.TemporaryDirectory() as tmp:
		raw = os.path.join(tmp, 'alarm.wav')
		with wave.open(raw, 'wb') as out:
			out.setnchannels(1)
			out.setsampwidth(2)
			out.setframerate(RATE)
			out.writeframes(b''.join(struct.pack('<h', int(v / peak * 30000)) for v in samples))
		subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-ac', '1',
		                '-af', 'afade=t=out:st=2.2:d=0.4,loudnorm=I=-18:TP=-2', '-ar', '44100',
		                '-c:a', 'libvorbis', '-q:a', '6', OUT], check=True)


if __name__ == '__main__':
	main()
