# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original ground-level signal fire in Blender 2.49b Internal."""
import sys

import Blender


def main():
    assert Blender.Get('version') == 249
    offset = int(sys.argv[sys.argv.index('--') + 1])
    assert 1 <= offset <= 5
    assert Blender.Get('filename').endswith('/signalfire-II-BLENDER_v248.blend')
    scene = Blender.Scene.GetCurrent()
    render = scene.getRenderingContext()
    assert (render.sizeX, render.sizeY) == (64, 128)

    textures = ('planks_a.png', 'stones.png', 'stones_bump.png')
    for image in Blender.Image.Get():
        if image.name in textures:
            image.filename = '//../signalfire/resources/' + image.name
            image.reload()

    render.enableRGBAColor()
    render.sizeX, render.sizeY = 128, 256
    render.renderPath = '//native/'
    # The archived step is five. Start in the first five frames so the old
    # animation renderer evaluates the original particle emission and motion.
    render.startFrame(offset)
    render.endFrame(75)
    Blender.Set('curframe', offset)
    scene.update()
    render.renderAnim()


if __name__ == '__main__':
    main()
