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

from weakref import WeakSet

from fife.fifechan import Color

BROWN = {64: Color(80, 80, 40, 64),
         96: Color(80, 80, 40, 96),
         128: Color(80, 80, 40, 128),
         192: Color(80, 80, 40, 192),
         255: Color(80, 80, 40, 255),
}

WHITE = {32: Color(255, 255, 255, 32),
         64: Color(255, 255, 255, 64),
         96: Color(255, 255, 255, 96),
         160: Color(255, 255, 255, 160),
         255: Color(255, 255, 255, 255),
}

NOTHING = Color(0, 0, 0, 0)

STYLES = {
'default': {
		'default': {
			'background_color': NOTHING,
			'base_color': NOTHING,
			'foreground_color': BROWN[255],
			'selection_color': BROWN[192],
			'border_size': 0,
			'margins': (0, 0),
			'font': 'default',
			'vertical_scrollbar': 1,
			'horizontal_scrollbar': 0,
		},
		'Button': {
			'base_color': BROWN[64],
			'foreground_color': BROWN[192],
			'margins': (10, 5),
		},
		#TODO combine the following two after the tuple notation bug is fixed:
		# http://github.com/fifengine/fifengine/issues/656
		'CheckBox': {
			'background_color': WHITE[96],
		},
		'RadioButton': {
			'background_color': WHITE[96],
		},
		'ListBox': {
			'selection_color': WHITE[160],
		},
		'ScrollArea': {
			'selection_color': WHITE[255],
			'background_color': WHITE[64],
			'base_color': BROWN[64],
		},
		#TODO combine the following two after the tuple notation bug is fixed
		# the track (background) was transparent and the marker faint, so
		# nothing showed that this is a slider
		'Slider': {
			'background_color': BROWN[64],
			'base_color': BROWN[255],
		},
		'StepSlider': {
			'background_color': BROWN[64],
			'base_color': BROWN[255],
		},
		'TextField': {
			'selection_color': BROWN[96],
			'background_color': WHITE[64],
		},
},

'menu': { #Used in the main menu
		'default': {
			'font': 'headline_light',
		},
		'Label': {
			'background_color': Color(0, 0, 0, 0),
			'font': 'mainmenu_entry',
		},
},

'resource_bar': {
		'default': {
			'font': 'resourcebar',
		},
},

'headline': { # style for headlines
		'default': {
			'font': 'headline',
		},
},

'transparent': { # style for transparent widgets
		'default': {
			'background_color': Color(0, 0, 0, 0),
		},
		'ScrollArea': {
			'background_color': Color(0, 0, 0, 0),
		},
},
}


# Menu colors are scoped to menu trees; the in-game HUD keeps its artwork.
MENU_TEXT = (238, 229, 208, 255)
MENU_GOLD = (198, 160, 92, 255)
MENU_SURFACE = (28, 36, 41, 255)
MENU_SELECTION = (108, 86, 48, 255)
MENU_FONTS = {
	name: 'dark_' + name for name in (
		'default', 'default_bold', 'default_load', 'unifont',
		'headline', 'headline_light', 'tooltip', 'pause_entry', 'pause_title', 'pause_small',
	)
}

# Weak references let closed dialogs and their callbacks be collected normally.
_menu_roots = WeakSet()
_action_buttons = WeakSet()
_preview_theme = None


def current_menu_theme():
	import horizons.globals

	if _preview_theme is not None:
		return _preview_theme
	if horizons.globals.fife is not None and horizons.globals.fife.get_uh_setting('MenuTheme') == 'dark':
		return 'dark'
	return 'light'


def register_action_button(button):
	_action_buttons.add(button)


def preview_menu_theme(theme):
	"""Preview without writing the setting; None restores the saved preference."""
	global _preview_theme
	_preview_theme = theme if theme in ('light', 'dark') else None
	refresh_menu_theme()


def refresh_menu_theme():
	theme = current_menu_theme()
	for button in list(_action_buttons):
		button.set_theme(theme)
	for root in list(_menu_roots):
		apply_menu_theme(root)


def _card_path(light_path, dark):
	return light_path.replace('/cards/', '/cards/dark/') if dark else light_path


def apply_menu_theme(widget):
	"""Apply either palette to static and dynamically created menu controls.

	Light colors are captured before recoloring so repeated theme changes restore
	the original shades and per-control overrides exactly. Font metrics match.
	"""
	if not getattr(widget, '_menu_theme', False):
		return
	_menu_roots.add(widget)
	dark = current_menu_theme() == 'dark'
	inverse_fonts = {value: key for key, value in MENU_FONTS.items()}

	def restyle(child):
		font = child.font
		if font == 'light_default':
			font = 'default'
		if dark and font in MENU_FONTS:
			child.font = MENU_FONTS[font]
		elif not dark and font in inverse_fonts:
			child.font = inverse_fonts[font]
		if not dark and child.font == 'default':
			child.font = 'light_default'
		path = getattr(child, '_menu_background_image', None)
		if path and getattr(child, '_menu_card_dark', None) != dark:
			child.background_image = _card_path(path, dark)
			child._resetTiling()
			child._menu_card_dark = dark
		if child.name == 'menu_card' and getattr(child, '_menu_card_dark', None) != dark:
			child.image = _card_path('content/gui/images/background/cards/card_book.png', dark)
			child._menu_card_dark = dark
		if child.name == 'menu_book' and getattr(child, '_menu_card_dark', None) != dark:
			# the logbook: the leather book in the light theme, the dark card in the dark one
			child.image = 'content/gui/images/background/' + ('cards/dark/card_book.png' if dark else 'book.png')
			child._menu_card_dark = dark
		if child.name == 'defaultButton':
			child.path = 'images/buttons/actions/' + ('dark' if dark else 'light') + '/reset'
		kind = child.__class__.__name__
		if kind == 'Button' and child.name.endswith(('_left', '_right')):
			return  # selected section colors are set by the sidebar
		if kind not in ('ListBox', 'TextField', 'ScrollArea', 'DropDown', 'Button', 'CheckBox', 'RadioButton', 'Slider', 'StepSlider'):
			return
		properties = ('foreground_color', 'selection_color', 'background_color', 'base_color')
		if not hasattr(child, '_menu_light_colors'):
			child._menu_light_colors = {}
			for prop in properties:
				color = getattr(child, prop)
				child._menu_light_colors[prop] = (color.r, color.g, color.b, color.a)
		if not dark:
			for prop, color in child._menu_light_colors.items():
				setattr(child, prop, color)
		elif kind in ('Slider', 'StepSlider'):
			child.background_color = MENU_SURFACE
			child.base_color = MENU_GOLD
		else:
			child.foreground_color = MENU_TEXT
			child.selection_color = MENU_SELECTION
			child.background_color = child.base_color = MENU_SURFACE

	widget.deepApply(restyle)
	callback = getattr(widget, '_menu_theme_callback', None)
	if callback:
		callback()
	from horizons.gui.widgets.menufooter import layout_menu_footer
	layout_menu_footer(widget)
