# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Kaschte's original tent ruin with Blender 2.49b Internal."""
import Blender


def main():
    scene = Blender.Scene.GetCurrent()
    render = scene.getRenderingContext()
    assert Blender.Get('version') == 249
    assert (render.sizeX, render.sizeY, render.imagePlanes) == (128, 128, 32)
    assert render.alphaMode == 1

    textures = {'dirt_texture1.png.001': 'dirt_texture1.png',
                'Unbenannt-1.jpg': 'Unbenannt-1.jpg'}
    for name, filename in textures.items():
        image = Blender.Image.Get(name)
        image.filename = '//resources/' + filename
        image.reload()

    render.sizeX = 256
    render.sizeY = 256
    render.enableRGBAColor()
    render.renderPath = '//raw/'
    rig = Blender.Object.Get('Empty')
    initial_rotation = rig.RotZ
    for view, angle in enumerate((45, 135, 225, 315)):
        rig.RotZ = initial_rotation - view * 1.5707963267948966
        scene.update()
        render.render()
        render.saveRenderedImage('%d.png' % angle)


if __name__ == '__main__':
    main()
