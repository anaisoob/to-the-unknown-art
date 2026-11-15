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
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

import hashlib
import textwrap

from fife.extensions.pychan.widgets import HBox, Label, TextField

from horizons.component.ambientsoundcomponent import AmbientSoundComponent


def _get_horizons_main():
    """Lazy import to avoid circular dependency."""
    import horizons.main
    return horizons.main


import horizons.globals
from horizons.constants import MULTIPLAYER, NETWORK
from horizons.extscheduler import ExtScheduler
from horizons.gui.style import apply_menu_theme
from horizons.gui.util import load_uh_widget, show_too_many_players
from horizons.gui.widgets.icongroup import hr as HRule
from horizons.gui.widgets.imagebutton import CancelButton, OkButton
from horizons.gui.widgets.menufooter import layout_menu_footer
from horizons.gui.widgets.minimap import Minimap
from horizons.gui.windows import Dialog, Popup, Window
from horizons.i18n import gettext as T
from horizons.network import enet, localserver
from horizons.network.common import ErrorType
from horizons.network.networkinterface import NetworkInterface
from horizons.savegamemanager import SavegameManager
from horizons.util.color import Color
from horizons.util.python import parse_port
from horizons.util.python.callback import Callback
from horizons.world import load_raw_world

from .playerdataselection import PlayerDataSelection


def parse_server_address(text):
	"""'host' or 'host:port' -> (host, port); None if it can't be used."""
	host, _, port = text.strip().partition(':')
	host = host.strip()
	if not host:
		return None
	try:
		return host, parse_port(port, allow_zero=False) if port.strip() else NETWORK.SERVER_PORT
	except ValueError:
		return None


class MultiplayerConnect(Dialog):
	"""First step of the Multiplayer entry: host a game on this computer or join one.

	There are no public servers; players play in their own network.
	@return: ('host', None), ('join', (host, port)) or None
	"""
	modal = True
	focus = 'server_address'

	def prepare(self):
		self._gui = load_uh_widget('multiplayer_connect.xml')
		self._gui.findChild(name='headline').text = T("Multiplayer")
		self._gui.findChild(name='notice').text = T(
			"For now, multiplayer works only within your own network: one player hosts "
			"the game on their computer, the others join with its address. There are no "
			"public servers; they may come if there is enough interest.")
		self._gui.findChild(name='limits').text = T(
			"Multiplayer games can't be saved yet, and the game ends for everyone when "
			"one player leaves.")
		self._gui.findChild(name='host_headline').text = T("Host a game")
		self._gui.findChild(name='host_text').text = T("You choose the map, the others join you.")
		self._gui.findChild(name='host').text = T("Host on this computer")
		self._gui.findChild(name='join_headline').text = T("Join a game")
		self._gui.findChild(name='address_label').text = T("Server address:")
		address = self._gui.findChild(name='server_address')
		address.text = str(horizons.globals.fife.get_uh_setting("MPServerAddress") or "")
		# Enter in the address field joins
		address.capture(Callback(self._abort, 'join'))
		self._gui.findChild(name='join').text = T("Join")
		self._gui.adaptLayout()
		self.return_events = {
			# not None: Esc triggers the cancel event, and None means "no event"
			CancelButton.DEFAULT_NAME: 'cancel',
			'host': 'host',
			'join': 'join',
		}

	def act(self, retval):
		if retval == 'host':
			return ('host', None)
		if retval != 'join':
			return None
		text = self._gui.findChild(name='server_address').text
		server = parse_server_address(text)
		if server is None:
			self._windows.open_popup(T("Multiplayer"),
			                         T("Enter the address of the computer that hosts the game, "
			                           "for example 192.168.1.20."))
			# back to this dialog, not to the main menu
			return self._windows.open(self)
		horizons.globals.fife.set_uh_setting("MPServerAddress", text.strip())
		horizons.globals.fife.save_settings()
		return ('join', server)


def open_multiplayer(windows, multiplayermenu):
	"""Main menu entry: choose host or join, then show the games on that server."""
	choice = windows.open(MultiplayerConnect(windows))
	if not choice:
		return
	mode, server = choice
	if mode == 'host':
		if enet is not None:
			problem = localserver.start(localserver.DEFAULT_PORT)
			if problem is not None:
				windows.open_error_popup(T("Could not start the server"),
				                         T("The multiplayer server could not be started on this computer."),
				                         details=problem)
				return
		server = ('localhost', localserver.DEFAULT_PORT)
	_use_server(*server)
	if mode == 'host' and enet is not None:
		lan = localserver.lan_address()
		if lan:
			text = T("Other players in your network join with this address: {address}").format(address=lan)
		else:
			text = T("Other players in your network join with the address of this computer.")
		windows.open_popup(T("Your server is running"), text)
	multiplayermenu.start(mode)


def _use_server(host, port):
	if NetworkInterface() is not None:
		NetworkInterface().set_server_address(host, port)
	else:
		NETWORK.SERVER_ADDRESS = host
		NETWORK.SERVER_PORT = port


class MultiplayerMenu(Window):

	def __init__(self, mainmenu, windows):
		super().__init__(windows)
		self._mainmenu = mainmenu
		self._gui = load_uh_widget('multiplayermenu.xml')
		self._gui.mapEvents({
			'cancel': self._windows.close,
			'join': self._join_game,
			'create': self._create_game,
			'refresh': Callback(self._refresh, play_sound=True)
		})

		self._gui.findChild(name='gamelist').capture(self._update_game_details)
		self._playerdata = PlayerDataSelection()
		self._gui.findChild(name="playerdataselectioncontainer").addChild(self._playerdata.get_widget())

		# to track if the menu window is opened or not.
		self._is_open = False
		# 'host' or 'join': open the game creation or the host's lobby right away
		# instead of the list of games (see `start`)
		self._action = None
		self._acted = False

	def start(self, action):
		"""Connect and go on to create a game ('host') or into the lobby of the first
		open game on the server ('join'). The list of games is not shown: in a game
		within one's own network there is one game on the server."""
		self._action = action
		self._acted = False
		self._windows.open(self)

	def hide(self):
		# Save the player-data on hide so that other menus gets updated data
		self._playerdata.save_settings()
		self._gui.hide()
		ExtScheduler().rem_all_classinst_calls(self)

	def show(self):
		if not self._check_connection():
			return

		if not self._refresh():
			self._windows.close()
			return

		if not self._is_open:
			self._is_open = True
			# subscribe "error" when this menu window is firstly opened
			# only unsubscribe if this menu window is closed
			NetworkInterface().subscribe("error", self._on_error)

		# get updated player data
		self._playerdata.update_data()

		if self._action is not None or self._acted:
			# never shown: act once, close when the player comes back from the
			# game creation or the lobby (or when there was nothing to join)
			action, self._action = self._action, None
			if action is None:
				ExtScheduler().add_new_object(self._close_if_on_top, self, run_in=0)
			else:
				self._acted = True
				ExtScheduler().add_new_object(Callback(self._act, action), self, run_in=0)
			return

		apply_menu_theme(self._gui)
		self._gui.show()

		# TODO: Remove once loading a game is implemented again
		self._gui.findChild(name='load').parent.hide()

		ExtScheduler().add_new_object(self._refresh, self, run_in=5, loops=-1)

	def close(self):
		# if the window is not open (due to connection errors), just do nothing
		if not self._is_open:
			return

		self.hide()

		NetworkInterface().unsubscribe("error", self._on_error)
		self._is_open = False

		# the window is also closed when a game starts, don't disconnect in that case
		if NetworkInterface().is_connected and not NetworkInterface().is_joined:
			NetworkInterface().disconnect()

	def on_return(self):
		self._join_game()

	def _check_connection(self):
		"""
		Check if all dependencies for multiplayer games are met and we can connect to
		the master server. If any dependency is not met, the window is closed.
		"""
		# It is important to close this window before showing the error popup.
		# Otherwise closing the popup will trigger `show` again, a new attempt
		# to connect is made, which ends up in an endless loop.

		if enet is None:
			self._windows.close()
			headline = T("Unable to find pyenet")
			descr = T('The multiplayer feature requires the library "pyenet", '
			          "which could not be found on your system.")
			self._windows.open_error_popup(headline, descr)
			return False

		if NetworkInterface() is None:
			try:
				NetworkInterface.create_instance()
			except RuntimeError as e:
				self._windows.close()
				headline = T("Failed to initialize networking.")
				descr = T("Network features could not be initialized with the current configuration.")
				advice = T("Check the settings you specified in the network section.")
				self._windows.open_error_popup(headline, descr, advice, str(e))
				return False

		if not NetworkInterface().is_connected:
			try:
				NetworkInterface().connect()
			except TypeError as terr:
				self._windows.close()
				headline = T("Pyenet type error")
				descr = T("You are probably using an incompatible pyenet installation")
				self._windows.open_error_popup(headline, descr, details=str(terr))
				return False
			except Exception as err:
				self._windows.close()
				headline = T("Fatal Network Error")
				descr = T("Could not connect to the server at {address}.").format(
					address=f"{NETWORK.SERVER_ADDRESS}:{NETWORK.SERVER_PORT}")
				advice = T("Check the address, and that the hosting player has chosen 'Host on this "
				           "computer'. A firewall on that computer must let UDP port {port} through.").format(
					port=NETWORK.SERVER_PORT)
				self._windows.open_error_popup(headline, descr, advice, str(err))
				return False

		if NetworkInterface().is_joined:
			if not NetworkInterface().leavegame():
				self._windows.close()
				return False

		return True

	def _on_error(self, exception, fatal=True):
		"""Error callback"""
		if not fatal:
			self._windows.open_popup(T("Error"), str(exception))
		else:
			self._windows.open_popup(T("Fatal Network Error"),
		                             T("Something went wrong with the network:") + '\n' +
		                             str(exception))
			# FIXME: this shouldn't be necessary, the main menu window is still somewhere
			# in the stack and we just need to get rid of all MP related windows
			self._mainmenu.show_main()

	def _display_game_name(self, game):
		same_version = game.version == NetworkInterface().get_clientversion()
		template = "{password}{gamename}: {name} ({players}, {limit}){version}"
		return template.format(
			password="(Password!) " if game.has_password else "",
			name=game.map_name,
			gamename=game.name,
			players=game.player_count,
			limit=game.player_limit,
			version=" " + T("Version differs!") if not same_version else "")

	def _refresh(self, play_sound=False):
		"""Refresh list of games.

		@param play_sound: whether to play the refresh sound
		@return bool, whether refresh worked
		"""
		if play_sound:
			if not horizons.globals.fife.get_uh_setting("MuteUISounds"):
				AmbientSoundComponent.play_special('refresh')

		self._games = NetworkInterface().get_active_games()
		if self._games is None:
			return False

		gamelist = [self._display_game_name(g) for g in self._games]
		self._gui.distributeInitialData({'gamelist': gamelist})
		self._gui.distributeData({'gamelist': 0})
		self._update_game_details()
		return True

	def _update_game_details(self):
		"""Set map name and other misc data in a widget."""
		try:
			index = self._gui.collectData('gamelist')
			game = self._games[index]
		except IndexError:
			return

		self._gui.findChild(name="game_map").text = T("Map: {map_name}").format(map_name=game.map_name)
		self._gui.findChild(name="game_name").text = T("Name: {game_name}").format(game_name=game.name)
		self._gui.findChild(name="game_creator").text = T("Creator: {game_creator}").format(game_creator=game.creator)
		self._gui.findChild(name="game_playersnum").text = T("Players: {player_amount}/{player_limit}").format(
		                           player_amount=game.player_count,
		                           player_limit=game.player_limit)

		vbox_inner = self._gui.findChild(name="game_info")
		vbox_inner.adaptLayout()

	def _act(self, action):
		if action == 'host':
			self._create_game()
		else:
			games = [g for g in self._games if g.uuid != -1 and g.player_count < g.player_limit]
			if not games:
				self._windows.open_popup(T("Multiplayer"),
				                         T("The host hasn't started a game yet. Try again in a moment."))
			else:
				self._join_game(games[0])
		# nothing opened on top (e.g. joining failed): back to the main menu
		self._close_if_on_top()

	def _close_if_on_top(self):
		if self._windows._windows and self._windows._windows[-1] is self:
			self._windows.close()

	def _join_game(self, game=None):
		"""Joins a multiplayer game. Displays lobby for that specific game"""
		if game is None:
			try:
				index = self._gui.collectData('gamelist')
				game = self._games[index]
			except IndexError:
				return

		if game.uuid == -1: # -1 signals no game
			if not horizons.globals.fife.get_uh_setting("MuteUISounds"):
				AmbientSoundComponent.play_special('error')
			return

		if game.version != NetworkInterface().get_clientversion():
			self._windows.open_popup(T("Wrong version"),
			                          T("The game's version differs from your version. "
			                            "Every player in a multiplayer game must use the same version. "
			                            "This can be fixed by every player updating to the latest version. "
			                            "Game version: {game_version} Your version: {own_version}").format(
			                            game_version=game.version,
			                            own_version=NetworkInterface().get_clientversion()))
			return

		NetworkInterface().change_name(self._playerdata.get_player_name())
		NetworkInterface().change_color(self._playerdata.get_player_color().id)

		if game.password:
			# ask the player for the password
			popup = PasswordInput(self._windows)
			password = self._windows.open(popup)
			if password is None:
				return
			password = hashlib.sha1(password.encode(encoding='utf-8')).hexdigest()
			success = NetworkInterface().joingame(game.uuid, password)
			if not success:
				return
		elif not NetworkInterface().joingame(game.uuid, ''):
			return

		window = GameLobby(self._windows)
		self._windows.open(window)

	def _create_game(self):
		NetworkInterface().change_name(self._playerdata.get_player_name())
		NetworkInterface().change_color(self._playerdata.get_player_color().id)
		self._windows.open(CreateGame(self._windows))


class PasswordInput(Popup):
	"""Popup where players enter a password to join multiplayer games."""
	focus = 'password'

	def __init__(self, windows):
		title = T('Password of the game')
		text = T('Enter password:')
		super().__init__(windows, title, text, show_cancel_button=True)

	def prepare(self, **kwargs):
		super().prepare(**kwargs)
		pw = TextField(name='password', fixed_size=(320, 20))
		box = self._gui.findChild(name='message_box')
		box.addChild(pw)

	def act(self, send_password):
		if not send_password:
			return
		return self._gui.collectData("password")


class CreateGame(Window):
	"""Interface for creating a multiplayer game"""

	def __init__(self, windows):
		super().__init__(windows)

		self._gui = load_uh_widget('multiplayer_creategame.xml')
		self._gui.mapEvents({
			'cancel': self._windows.close,
			'create': self.act,
		})

		self._files = []
		self._maps_display = []
		self._map_preview = None

	def hide(self):
		self._gui.hide()

	def show(self):
		self._files, self._maps_display = SavegameManager.get_maps()

		self._gui.distributeInitialData({
			'maplist': self._maps_display,
			'playerlimit': list(range(2, MULTIPLAYER.MAX_PLAYER_COUNT))
		})

		if self._maps_display: # select first entry
			self._gui.distributeData({
				'maplist': 0,
				'playerlimit': 0
			})
			self._update_infos()

		self._gui.findChild(name="maplist").mapEvents({
			'maplist/action': self._update_infos
		})
		self._gui.mapEvents({
			'playerlimit/action': self._update_player_warning
		})

		gamenametextfield = self._gui.findChild(name='gamename')
		def gamename_clicked():
			if gamenametextfield.text == 'Unnamed Game':
				gamenametextfield.text = ""
		gamenametextfield.capture(gamename_clicked, event_name='mouseClicked')
		apply_menu_theme(self._gui)
		self._gui.show()

	def act(self):
		mapindex = self._gui.collectData('maplist')
		mapname = self._maps_display[mapindex]
		maxplayers = self._gui.collectData('playerlimit') + 2 # 1 is the first entry
		gamename = self._gui.collectData('gamename')
		password = self._gui.collectData('password')
		maphash = ""

		password = hashlib.sha1(password.encode(encoding='utf-8')).hexdigest() if password != "" else ""
		game = NetworkInterface().creategame(mapname, maxplayers, gamename, maphash, password)
		if game:
			# FIXME When canceling the lobby, I'd like the player to return to the main mp
			# menu, and not see the 'create game' again. We need to close this window, however,
			# this will trigger the display of the main gui, which will part the game in
			# `MultiplayerMenu._check_connection`
			#self._windows.close()
			window = GameLobby(self._windows)
			self._windows.open(window)

	def _update_infos(self):
		index = self._gui.collectData('maplist')
		mapfile = self._files[index]
		number_of_players = SavegameManager.get_recommended_number_of_players(mapfile)

		lbl = self._gui.findChild(name="recommended_number_of_players_lbl")
		lbl.text = T("Recommended number of players: {number}").format(number=number_of_players)

		# offer as many places as the map is made for; a larger limit shows a warning
		max_players = SavegameManager.get_max_recommended_players(mapfile)
		if max_players is not None:
			limit = max(2, min(max_players, MULTIPLAYER.MAX_PLAYER_COUNT - 1))
			self._gui.distributeData({'playerlimit': limit - 2}) # the list starts at 2
		self._update_player_warning()

		self._update_map_preview(mapfile)

	def _update_player_warning(self):
		mapfile = self._files[self._gui.collectData('maplist')]
		max_players = SavegameManager.get_max_recommended_players(mapfile)
		players = self._gui.collectData('playerlimit') + 2 # the list starts at 2
		show_too_many_players(self._gui.findChild(name="too_many_players_lbl"), players, max_players)

	def _update_map_preview(self, map_file):
		if self._map_preview:
			self._map_preview.end()

		world = load_raw_world(map_file)
		self._map_preview = Minimap(
			self._gui.findChild(name='map_preview_minimap'),
			session=None,
			view=None,
			world=world,
			targetrenderer=horizons.globals.fife.targetrenderer,
			imagemanager=horizons.globals.fife.imagemanager,
			cam_border=False,
			use_rotation=False,
			tooltip=None,
			on_click=None,
			preview=True)

		self._map_preview.draw()


class GameLobby(Window):
	"""Chat with other players, change name, wait for the game to begin."""

	def __init__(self, windows):
		super().__init__(windows)

		self._gui = load_uh_widget('multiplayer_gamelobby.xml')

		self._gui.mapEvents({
			'cancel': self._cancel,
			'ready_btn': self._on_ready_button_pressed,
		})

		NetworkInterface().subscribe("game_prepare", self._prepare_game)

	def _on_ready_button_pressed(self):
		ready_button = self._gui.findChild(name="ready_btn")
		ready_button.toggle()
		ready_label = self._gui.findChild(name="ready_lbl")
		if ready_button.is_active:
			ready_label.text = T("Ready") + ":"
		else:
			ready_label.text = T("Not ready") + ":"
		ready_label.adaptLayout()
		layout_menu_footer(self._gui)
		NetworkInterface().toggle_ready()

	def hide(self):
		self._gui.hide()

	def _cancel(self):
		"""When the lobby is cancelled, close the window and leave the game.

		We can't do this in `close`, because the window will be closed when a game starts
		as well, and we don't want to leave the game then.
		"""
		self._windows.close()
		NetworkInterface().leavegame()

	def on_escape(self):
		self._cancel()

	def close(self):
		self.hide()

		NetworkInterface().unsubscribe("lobbygame_chat", self._on_chat_message)
		NetworkInterface().unsubscribe("lobbygame_join", self._on_player_joined)
		NetworkInterface().unsubscribe("lobbygame_leave", self._on_player_left)
		NetworkInterface().unsubscribe("lobbygame_kick", self._on_player_kicked)
		NetworkInterface().unsubscribe("lobbygame_changename", self._on_player_changed_name)
		NetworkInterface().unsubscribe("lobbygame_changecolor", self._on_player_changed_color)
		NetworkInterface().unsubscribe("lobbygame_toggleready", self._on_player_toggled_ready)
		NetworkInterface().unsubscribe("game_details_changed", self._update_game_details)
		NetworkInterface().unsubscribe("game_prepare", self._prepare_game)
		NetworkInterface().unsubscribe("error", self._on_error)

	def open(self):
		textfield = self._gui.findChild(name="chatTextField")
		textfield.capture(self._send_chat_message)
		welcome_string = T("Enter your message")
		def chatfield_clicked():
			if textfield.text == welcome_string:
				textfield.text = ""
		textfield.text = welcome_string
		textfield.capture(chatfield_clicked, event_name="mouseClicked")

		self._update_game_details()

		NetworkInterface().subscribe("lobbygame_chat", self._on_chat_message)
		NetworkInterface().subscribe("lobbygame_join", self._on_player_joined)
		NetworkInterface().subscribe("lobbygame_leave", self._on_player_left)
		NetworkInterface().subscribe("lobbygame_kick", self._on_player_kicked)
		NetworkInterface().subscribe("lobbygame_changename", self._on_player_changed_name)
		NetworkInterface().subscribe("lobbygame_changecolor", self._on_player_changed_color)
		NetworkInterface().subscribe("lobbygame_toggleready", self._on_player_toggled_ready)
		NetworkInterface().subscribe("game_details_changed", self._update_game_details)
		NetworkInterface().subscribe("error", self._on_error)

		self.show()

	def show(self):
		apply_menu_theme(self._gui)
		self._gui.show()

	def _on_error(self, error, fatal=True):
		if error.cmd_type == ErrorType.TerminateGame:
			# We can't use `_cancel` here, since that calls `leavegame`, which isn't
			# possible since the game was terminated already.
			self._windows.close()

	def _prepare_game(self, game):
		_get_horizons_main().prepare_multiplayer(game)

	def _update_game_details(self):
		"""Set map name and other misc data"""
		game = NetworkInterface().get_game()

		self._gui.findChild(name="game_map").text = T("Map: {map_name}").format(map_name=game.map_name)
		self._gui.findChild(name="game_name").text = T("Name: {game_name}").format(game_name=game.name)
		self._gui.findChild(name="game_creator").text = T("Creator: {game_creator}").format(game_creator=game.creator)
		self._gui.findChild(name="game_playersnum").text = T("Players: {player_amount}/{player_limit}").format(
		                           player_amount=game.player_count,
		                           player_limit=game.player_limit)

		self._update_players_box(game)
		self._gui.findChild(name="game_info").adaptLayout()

	def _update_players_box(self, game):
		"""Updates player list."""
		players_vbox = self._gui.findChild(name="players_vbox")
		players_vbox.removeAllChildren()

		hr = HRule()
		players_vbox.addChild(hr)

		def _add_player_line(player):
			name = player['name']
			pname = Label(name=f"pname_{name}")
			pname.helptext = T("Click here to change your name and/or color")
			pname.text = name
			pname.min_size = pname.max_size = (130, 15)

			if name == NetworkInterface().get_client_name():
				pname.capture(Callback(self._show_change_player_details_popup, game))

			pcolor = Label(name=f"pcolor_{name}", text="   ")
			pcolor.helptext = T("Click here to change your name and/or color")
			pcolor.background_color = player['color']
			pcolor.min_size = pcolor.max_size = (15, 15)

			if name == NetworkInterface().get_client_name():
				pcolor.capture(Callback(self._show_change_player_details_popup, game))

			pstatus = Label(name=f"pstatus_{name}")
			pstatus.text = "\t\t\t" + player['status']
			pstatus.min_size = pstatus.max_size = (120, 15)

			picon = HRule(name=f"picon_{name}")

			hbox = HBox()
			hbox.addChildren(pname, pcolor, pstatus)

			if NetworkInterface().get_client_name() == game.creator and name != game.creator:
				pkick = CancelButton(name=f"pkick_{name}")
				pkick.helptext = T("Kick {player}").format(player=name)
				pkick.capture(Callback(NetworkInterface().kick, player['sid']))
				pkick.path = "images/buttons/delete_small"
				pkick.min_size = pkick.max_size = (20, 15)
				hbox.addChild(pkick)

			players_vbox.addChildren(hbox, picon)

		for player in game.get_player_list():
			_add_player_line(player)

		players_vbox.adaptLayout()

	def _show_change_player_details_popup(self, game):
		"""Shows a dialog where the player can change its name and/or color"""

		assigned = [p["color"] for p in NetworkInterface().get_game().get_player_list()
		            if p["name"] != NetworkInterface().get_client_name()]
		unused_colors = set(Color.get_defaults()) - set(assigned)

		playerdata = PlayerDataSelection(color_palette=unused_colors)
		playerdata.set_player_name(NetworkInterface().get_client_name())
		playerdata.set_color(NetworkInterface().get_client_color())

		dialog = load_uh_widget('set_player_details.xml')
		dialog.findChild(name="playerdataselectioncontainer").addChild(playerdata.get_widget())

		def _change_playerdata():
			NetworkInterface().change_name(playerdata.get_player_name())
			NetworkInterface().change_color(playerdata.get_player_color().id)
			dialog.hide()
			self._update_game_details()

		def _cancel():
			dialog.hide()

		dialog.mapEvents({
			OkButton.DEFAULT_NAME: _change_playerdata,
			CancelButton.DEFAULT_NAME: _cancel
		})

		apply_menu_theme(dialog)
		dialog.show()

	# Functions for handling events on the left side (chat)

	def _send_chat_message(self):
		"""Sends a chat message. Called when user presses enter in the input field"""
		msg = self._gui.findChild(name="chatTextField").text
		if msg:
			self._gui.findChild(name="chatTextField").text = ""
			NetworkInterface().chat(msg)

	def _print_event(self, msg, wrap="*"):
		line_max_length = 40
		if wrap:
			msg = f"{wrap} {msg} {wrap}"

		lines = textwrap.wrap(msg, line_max_length)

		chatbox = self._gui.findChild(name="chatbox")
		chatbox.items = chatbox.items + lines
		chatbox.selected = len(chatbox.items) - 1

	def _on_chat_message(self, game, player, msg):
		self._print_event(player + ": " + msg, wrap="")

	def _on_player_joined(self, game, player):
		self._print_event(T("{player} has joined the game").format(player=player.name))

	def _on_player_left(self, game, player):
		self._print_event(T("{player} has left the game").format(player=player.name))

	def _on_player_toggled_ready(self, game, plold, plnew, myself):
		self._update_players_box(NetworkInterface().get_game())
		if myself:
			if plnew.ready:
				self._print_event(T("You are now ready"))
			else:
				self._print_event(T("You are not ready anymore"))
		else:
			if plnew.ready:
				self._print_event(T("{player} is now ready").format(player=plnew.name))
			else:
				self._print_event(T("{player} not ready anymore").format(player=plnew.name))

	def _on_player_changed_name(self, game, plold, plnew, myself):
		if myself:
			self._print_event(T("You are now known as {new_name}").format(new_name=plnew.name))
		else:
			self._print_event(T("{player} is now known as {new_name}").format(player=plold.name, new_name=plnew.name))

	def _on_player_changed_color(self, game, plold, plnew, myself):
		if myself:
			self._print_event(T("You changed your color"))
		else:
			self._print_event(T("{player} changed their color").format(player=plnew.name))

	def _on_player_kicked(self, game, player, myself):
		if myself:
			self._windows.open_popup(T("Kicked"), T("You have been kicked from the game by creator"))
			self._windows.close()
		else:
			self._print_event(T("{player} got kicked by creator").format(player=player.name))
