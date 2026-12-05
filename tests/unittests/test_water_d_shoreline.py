# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared shore boundaries must agree despite independently painted guides."""

import importlib
from pathlib import Path

import pytest

np = pytest.importorskip('numpy', reason='optional offline artwork generator')


@pytest.mark.parametrize('beach', [False, True])
def test_depth_profiles_join_across_all_coast_shapes(monkeypatch, beach):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'development'))
    generator = importlib.import_module('make_water_d')
    u, v = np.meshgrid(np.linspace(-.5, .5, 129), np.linspace(-.5, .5, 129))
    x, y = u + .5, v + .5
    edges = {}
    for bits in range(1, 15):
        corners = [(bits >> bit) & 1 for bit in range(4)]
        a, b, c, d = corners
        field = a*(1-x)*(1-y) + b*(1-x)*y + c*x*(1-y) + d*x*y + int(beach)
        # Two disagreeing painted guides for every topology, including corners.
        for sign in (-1, 1):
            guide = field + sign * .08 * np.cos(13*u + 7*v)
            result = generator.joined_depth(guide, u, v, beach=beach)
            assert result[64, 64] == guide[64, 64], 'retain interior guide detail'
            for key, edge in (((a, b), result[:, 0]), ((c, d), result[:, -1]),
                              ((a, c), result[0, :]), ((b, d), result[-1, :])):
                if key in edges:
                    assert np.allclose(edge, edges[key], atol=1e-12)
                else:
                    edges[key] = edge
    assert set(edges) == {(0, 0), (0, 1), (1, 0), (1, 1)}
