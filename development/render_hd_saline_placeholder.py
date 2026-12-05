# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the meadow behind the saline placeholder in Blender 2.49b."""
import Blender


def main():
    assert Blender.Get('version') == 249
    assert Blender.Get('filename').endswith('/farm-dauerflucher.blend')
    scene = Blender.Scene.GetCurrent()
    render = scene.getRenderingContext()
    assert (render.sizeX, render.sizeY) == (192, 192)
    grass = Blender.Image.Get('grass_4.png')
    grass.filename = '//grass_4.png'
    grass.reload()
    scene.layers = [1, 3]
    render.enableRGBAColor()
    render.sizeX, render.sizeY = 256, 256
    render.renderPath = '//../saline-placeholder/native/'
    for frame, angle in enumerate((45, 135, 225, 315), 1):
        Blender.Set('curframe', frame)
        scene.update()
        render.render()
        render.saveRenderedImage('%d.png' % angle)


if __name__ == '__main__':
    main()
