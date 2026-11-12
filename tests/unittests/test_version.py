# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.
#
# Unknown Horizons is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################


import pytest

from horizons.constants import is_release_version


@pytest.mark.parametrize('version,result', [
	('0.1.0', True),
	('1.12.3', True),
	('0.1.0-3-gabc1234', False),
	('0.1.0-dirty', False),
	('2019.1', False),
	('36c33ab', False),
	('0.0', False)])
def test_is_release_version(version, result):
	"""Only an exact release tag is a release build; it checks for updates."""
	assert is_release_version(version) == result


def test_package_version_file_is_read(tmp_path, mocker):
	"""A self-contained package has no git; its version is in content/packages/gitversion.txt."""
	import horizons.constants as constants
	(tmp_path / 'horizons').mkdir()
	(tmp_path / 'content' / 'packages').mkdir(parents=True)
	(tmp_path / 'content' / 'packages' / 'gitversion.txt').write_text('0.1.0\n')
	mocker.patch.object(constants, '__file__', str(tmp_path / 'horizons' / 'constants.py'))
	mocker.patch('run_ttu.get_content_dir_parent_path', return_value=str(tmp_path))
	mocker.patch('subprocess.check_output', side_effect=OSError)

	assert constants.get_git_version() == '0.1.0'


def test_version_in_a_git_worktree(tmp_path, mocker):
	"""Without release tags the version is the commit, also in a git worktree,
	where .git is a file (it used to fall back to the default version, which
	made the game look like a release)."""
	from horizons import constants
	subprocess_run = mocker.patch.object(constants.subprocess, 'check_output')
	subprocess_run.side_effect = [constants.subprocess.CalledProcessError(128, 'git describe'), 'abc1234\n']
	(tmp_path / '.git').write_text('gitdir: /elsewhere\n')
	mocker.patch('run_ttu.get_content_dir_parent_path', return_value=str(tmp_path))
	assert constants.get_git_version() == 'abc1234'
