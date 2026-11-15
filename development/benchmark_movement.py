#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Run real-engine A/B diagnostics on COPIES of a save. Output never replaces it."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument('--save', type=Path, required=True)
	parser.add_argument('--python', type=Path, required=True, help='real FIFE runtime Python')
	parser.add_argument('--lib', type=Path, required=True, help='matching native library directory')
	parser.add_argument('--test-site', type=Path, required=True, help='site-packages providing pytest and greenlet')
	parser.add_argument('--output', type=Path, required=True)
	parser.add_argument('--speeds', nargs='+', type=int, choices=[1,6,20], default=[1,6,20])
	parser.add_argument('--scenes', nargs='+', choices=['city','sea'], default=['city','sea'])
	parser.add_argument('--modes', nargs='+', choices=['baseline','offscreen','offscreen-light','frames-only'], default=['baseline','offscreen'])
	parser.add_argument('--seconds', type=int, default=60, help='simulation seconds per sample')
	parser.add_argument('--repeats', type=int, default=1)
	parser.add_argument('--cprofile', action='store_true', help='separate diagnostic; not clean frame measurements')
	args = parser.parse_args()
	root = Path(__file__).resolve().parents[1]
	source = args.save.resolve()
	before = hashlib.sha256(source.read_bytes()).hexdigest()
	args.output = args.output.resolve()
	args.output.mkdir(parents=True,exist_ok=True)
	try:
		for repeat in range(args.repeats):
			for scene in args.scenes:
				for speed in args.speeds:
					modes = args.modes if repeat%2==0 else list(reversed(args.modes))
					for mode in modes:
						label = f'{scene}-{speed}x-{mode}-{repeat+1}' + ('-cprofile' if args.cprofile else '')
						output = args.output/f'{label}.json'
						if output.exists():
							print('Already completed:',label,flush=True)
							continue
						with tempfile.TemporaryDirectory(prefix='ttu-movement-run-') as tmp:
							tmp = Path(tmp)
							copied = tmp/'input.sqlite'
							shutil.copy2(source,copied)
							env = os.environ.copy()
							env.update(UH_USER_DIR=str(tmp/'user'),FAIL_FAST='1',SDL_VIDEODRIVER='x11',
							           SDL_AUDIODRIVER='dummy',LIBGL_ALWAYS_SOFTWARE='1',
							           LD_LIBRARY_PATH=str(args.lib.resolve()),
							           PYTHONPATH=os.pathsep.join((str(root),str(args.test_site.resolve()))),
							           UH_MOVEMENT_DIAGNOSTICS='1',UH_MOVEMENT_MODE=mode,
							           UH_MOVEMENT_SPEED=str(speed),UH_MOVEMENT_SCENE=scene,
							           UH_MOVEMENT_SECONDS=str(args.seconds),UH_MOVEMENT_OUTPUT=str(output))
							if args.cprofile:
								env['UH_MOVEMENT_CPROFILE']='1'
							else:
								env.pop('UH_MOVEMENT_CPROFILE',None)
							command=['xvfb-run','-a',str(args.python.resolve()),'-s','run_ttu.py','--sp-seed','42',
							         '--load-game',str(copied),'--gui-test',
							         'tests.gui.ingame.test_movement_profile.test_real_engine_movement_profile']
							print('Running:',label,flush=True)
							with (args.output/f'{label}.log').open('w') as log:
								result=subprocess.run(command,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,
								                      timeout=max(180,args.seconds/speed*5+120))
							if result.returncode:
								raise RuntimeError(f'{label} failed; see its log')
							data=json.loads(output.read_text())
							print('Completed:',label,'wall',round(data['wall_seconds'],3),
							      'p99',round(data['frame_intervals'].get('p99_ms',0),3),flush=True)
		# Every mode must advance the same logical simulation, including PRNG state.
		checks = []
		for scene in args.scenes:
			for repeat in range(args.repeats):
				rows = [json.loads(p.read_text()) for p in args.output.glob(f'{scene}-*x-*-{repeat+1}.json')]
				if not rows:
					continue
				for key in ('start_tick','end_tick','logical_start_sha256','logical_end_sha256'):
					assert len({r[key] for r in rows}) == 1, f'Logical divergence in {scene}: {key}'
				checks.append(dict(scene=scene,repeat=repeat+1,samples=len(rows),logical_match=True))
		(args.output/'validation.json').write_text(json.dumps(checks,indent=2)+'\n')
	finally:
		assert hashlib.sha256(source.read_bytes()).hexdigest()==before, 'INPUT SAVE CHANGED'
		(args.output/'input-sha256.txt').write_text(before+'\n')


if __name__=='__main__':
	main()
