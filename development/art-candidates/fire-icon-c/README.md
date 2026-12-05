# Fire status icon candidate C

The reviewed Blender fire with the irregular charred fuel bed is a candidate
for a future replacement of `as_on_fire`. Activation is pending a separate
decision. The game continues to use its existing fire frames from
`content/gfx/misc/status_icons/as_on_fire`.

The 21 native 128×128 RGBA frames in `frames/` use the existing numbering and
a one-second loop at a 64×64 logical display size. The candidate combines a
Blender 4.5 Mantaflow fire and smoke simulation with a separate Cycles render
of the charred fuel.

The editable Blender scenes, complete relative simulation cache and composition
scripts are archived locally under
`external/uh-gfx/hd-status-icons/fire-candidate-c/vatra-blender-izvor.tar`.
The artwork is released under the project's Creative Commons Attribution
ShareAlike 3.0 Unported audiovisual license.
