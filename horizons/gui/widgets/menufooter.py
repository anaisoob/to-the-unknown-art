"""One footer layout for menu dialogs of every size and palette."""

INSET = 32
GAP = 12
HEIGHT = 40


def layout_menu_footer(widget):
	footer = widget.findChild(name='menu_footer')
	if footer is None:
		return
	footer.fixed_size = (widget.width - 2 * INSET, HEIGHT)
	# PyChan positions are relative to the parent's content area. Account for
	# padding so the visible margins remain equal across different dialogs.
	top, _right, _bottom, left = widget.padding
	border = widget.border_size
	footer.position = (INSET - left - border,
	                   widget.height - INSET - HEIGHT - top - border)
	for name, align_right in (('secondary_actions', False), ('primary_actions', True)):
		group = footer.findChild(name=name)
		if group is None:
			continue
		# Local visibility works even before the parent dialog has been shown.
		# Popups can remove Cancel and save dialogs can hide unavailable actions.
		children = [child for child in group.children if child.real_widget.isSetVisible()]
		width = sum(child.width for child in children) + GAP * max(0, len(children) - 1)
		group.fixed_size = (width, HEIGHT)
		group.position = (footer.width - width if align_right else 0, 0)
		x = 0
		for child in children:
			child.margins = 0
			child.position = (x, (HEIGHT - child.height) // 2)
			x += child.width + GAP
