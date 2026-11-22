# SPDX-License-Identifier: GPL-2.0-or-later
"""The optional water review must not introduce tile or loop discontinuities."""

import importlib
from pathlib import Path

import pytest

np = pytest.importorskip('numpy', reason='optional offline artwork generator')


@pytest.fixture
def motion(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'development'))
    return importlib.import_module('preview_water_d_motion')


def test_shared_large_sea_tiles_have_same_field_at_every_phase(motion):
    x, y = np.meshgrid(np.linspace(-2, 3, 13), np.linspace(-1, 2, 9))
    original = motion.basis(x, y)
    right = motion.basis(x + motion.PERIOD, y)
    below = motion.basis(x, y + motion.PERIOD)
    for phase in (0, .7, 2.3, 5.8):
        expected = motion.evaluate(original, phase)
        assert np.allclose(expected, motion.evaluate(right, phase), atol=2e-6)
        assert np.allclose(expected, motion.evaluate(below, phase), atol=2e-6)


def test_animation_loops_and_has_multiple_distinct_phases(motion):
    x, y = np.meshgrid(np.linspace(-2, 3, 11), np.linspace(-1, 2, 7))
    fields = motion.basis(x, y)
    start = motion.evaluate(fields, 0)
    assert np.allclose(start, motion.evaluate(fields, 2 * np.pi), atol=1e-6)
    assert np.abs(start - motion.evaluate(fields, .7)).mean() > .05


def test_neighbouring_coast_tiles_sample_identical_overlap(motion):
    x0, y0 = motion.preview.coordinates(128, 128, 2, 3)
    x1, y1 = motion.preview.coordinates(128, 128, 3, 3)
    a, b = motion.basis(x0, y0), motion.basis(x1, y1)
    for phase in (0, 1.5, 4.2):
        first, second = motion.evaluate(a, phase), motion.evaluate(b, phase)
        assert np.allclose(first[:, :-32, 64:], second[:, 32:, :64], atol=2e-6)
