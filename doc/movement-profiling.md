# Real-engine movement diagnostics

This is an opt-in developer experiment, not a gameplay setting. Normal startup
never imports or installs `MovementProfile`. There is no new movement, building,
visibility or route cache. Logical movement still uses its existing live checks.

`MovingObject` separates its existing native presentation calls into small methods,
preserving their order and the existing five-endpoint interpolation workaround.
The diagnostic harness temporarily wraps those methods and the actual bound timer
callbacks. Closing it restores hooks and native positions, including skipped actors.

## Run

Use `development/benchmark_movement.py --help`. Supply a real FIFE package Python,
its matching `lib/`, a test site-packages directory, an input save and an output
directory under `dist/performance-pathfinding/`. For example, from this worktree:

```sh
python3 development/benchmark_movement.py \
  --save /path/to/original.sqlite \
  --python /path/to/package/python/bin/python3 \
  --lib /path/to/package/lib \
  --test-site /path/to/test/site-packages \
  --output /path/to/project/dist/performance-pathfinding/movement-real-engine
```

The runner creates a separate temporary copy and user directory for every sample.
It hashes the original before/after. Save migration applies only to the copy.
It runs the same ship order, a five-second simulation warmup, then ten paused
render frames before collecting 60 simulated seconds. The measurement clock
starts without a timer backlog. Camera/zoom stay fixed, with city and sea views.
Supported benchmark speeds are 1x, 6x and 20x, matching actual game speed presets.

Modes:

- `baseline`: instrument the existing movement presentation calls.
- `offscreen`: explicitly skip position sync, route/animation/follow updates and
  standing animations for units outside a conservative camera margin. Logical
  steps, velocities, scheduling, callbacks and collision/path checks continue.
- `offscreen-light`: the same experiment without per-unit timing wrappers; compare
  this against frames-only to avoid counting instrumentation savings as an optimization.
- `frames-only`: timer and frame timing without per-unit wrappers. Use a separate
  output directory to estimate instrumentation overhead.

`--cprofile` profiles each actual timer callback on its executing stack, avoiding
cross-greenlet call-stack distortion. It produces a separate `.prof`/`.calls.txt` run. Do not mix that run into
clean frame comparisons. `--repeats 3` alternates the mode order on each repeat.
Existing completed JSON samples are retained; use a fresh directory after code
changes. The CLI requires a virtual X11 display (`xvfb-run`) and forces software
OpenGL for reproducibility on the development host.

## Interpret

The JSON records process CPU, wall time, frame mean/p95/p99, Python callbacks and
intervals spent outside Python frame callbacks. That latter interval includes
native rendering, input and frame limiting: it is **not GPU time**. Software
rendering uses multiple CPU threads, so process CPU can exceed elapsed wall time.
Graphics and simulation groups report main-thread CPU and inclusive wall times.
Nested groups overlap and must not be added together. Extra wrappers have overhead;
compare against the frames-only control before extrapolating any improvement.

The runner compares exact start/end simulation ticks, PRNG state, object identities,
positions, inventories, health, levels and collector jobs/states across modes and
speeds. Snapshots are retained as JSON. This is an equality check on the recorded
logical state, not a proof of correctness for every possible future game state.

Offscreen mode is a fixed-camera counterfactual. Production culling would also
need entry/exit restoration while panning, zooming, selecting, teleporting and
loading. It must be evaluated on a real GPU and more maps before enabling it.
This experiment neither hides native instances nor disables all native animation
processing, so it measures the selected movement updates rather than the total
cost of every offscreen effect.
