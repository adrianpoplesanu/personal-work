extends Control

enum SelectMode { NONE, SPELL, ATTACK }

const CARD_VIEW_SCENE := preload("res://scenes/card_view.tscn")

var match_controller: MatchController
var select_mode: SelectMode = SelectMode.NONE
var selected_card_id: int = 0
var selected_attacker_id: int = 0

var _status_label: Label
var _end_turn_button: Button
var _opponent_hero_view: CardView
var _player_hero_view: CardView
var _opponent_info: Label
var _player_info: Label
var _opponent_hand: HBoxContainer
var _player_hand: HBoxContainer
var _opponent_board: HBoxContainer
var _player_board: HBoxContainer
var _overlay: ColorRect
var _result_label: Label
var _restart_button: Button


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build_ui()
	match_controller = MatchController.new()
	add_child(match_controller)
	match_controller.state_changed.connect(_refresh)
	match_controller.match_ended.connect(_on_match_ended)
	match_controller.start_match()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		_cancel_targeting()
		return
	if _is_left_click(event) and _is_targeting():
		_cancel_targeting()


func _gui_input(event: InputEvent) -> void:
	if _is_left_click(event) and _is_targeting():
		_cancel_targeting()


func _build_ui() -> void:
	var background := ColorRect.new()
	background.color = Color(0.09, 0.12, 0.1)
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(background)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 16)
	margin.add_theme_constant_override("margin_right", 16)
	margin.add_theme_constant_override("margin_top", 12)
	margin.add_theme_constant_override("margin_bottom", 8)
	add_child(margin)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 6)
	margin.add_child(root)

	_opponent_hero_view = _make_hero_view()
	root.add_child(_wrap_hero(_opponent_hero_view))

	_opponent_info = _make_info_label()
	root.add_child(_opponent_info)

	_opponent_hand = _make_card_row()
	root.add_child(_opponent_hand)

	_opponent_board = _make_card_row()
	root.add_child(_opponent_board)

	var center := HBoxContainer.new()
	center.alignment = BoxContainer.ALIGNMENT_CENTER
	center.add_theme_constant_override("separation", 16)
	root.add_child(center)

	_status_label = Label.new()
	_status_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status_label.add_theme_font_size_override("font_size", 16)
	center.add_child(_status_label)

	_end_turn_button = Button.new()
	_end_turn_button.text = "End Turn"
	_end_turn_button.custom_minimum_size = Vector2(120, 36)
	_end_turn_button.pressed.connect(_on_end_turn_pressed)
	center.add_child(_end_turn_button)

	_player_board = _make_card_row()
	root.add_child(_player_board)

	_player_hand = _make_card_row()
	root.add_child(_player_hand)

	_player_info = _make_info_label()
	root.add_child(_player_info)

	_player_hero_view = _make_hero_view()
	root.add_child(_wrap_hero(_player_hero_view))

	_overlay = ColorRect.new()
	_overlay.color = Color(0, 0, 0, 0.72)
	_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay.visible = false
	add_child(_overlay)

	var overlay_box := VBoxContainer.new()
	overlay_box.set_anchors_preset(Control.PRESET_CENTER)
	overlay_box.offset_left = -160
	overlay_box.offset_right = 160
	overlay_box.offset_top = -70
	overlay_box.offset_bottom = 70
	overlay_box.alignment = BoxContainer.ALIGNMENT_CENTER
	overlay_box.add_theme_constant_override("separation", 16)
	_overlay.add_child(overlay_box)

	_result_label = Label.new()
	_result_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_result_label.add_theme_font_size_override("font_size", 28)
	overlay_box.add_child(_result_label)

	_restart_button = Button.new()
	_restart_button.text = "Restart"
	_restart_button.custom_minimum_size = Vector2(140, 40)
	_restart_button.pressed.connect(_on_restart_pressed)
	overlay_box.add_child(_restart_button)


func _refresh() -> void:
	if match_controller == null:
		return
	var rules := match_controller.rules
	var human := rules.player_by_index(GameRules.HUMAN_INDEX)
	var computer := rules.player_by_index(GameRules.COMPUTER_INDEX)

	_opponent_hero_view.setup_hero(GameRules.COMPUTER_HERO_ID, "Computer", computer.hero_health, "computer", false)
	_player_hero_view.setup_hero(GameRules.HUMAN_HERO_ID, "Human", human.hero_health, "human", true)
	_opponent_info.text = "Mana %d/%d    Hand %d    Board %d/7" % [
		computer.current_mana,
		computer.max_mana,
		computer.hand.size(),
		computer.board.size(),
	]
	_player_info.text = "Mana %d/%d    Hand %d/10    Board %d/7" % [
		human.current_mana,
		human.max_mana,
		human.hand.size(),
		human.board.size(),
	]
	_status_label.text = rules.last_event
	_end_turn_button.disabled = not match_controller.is_human_turn()

	_rebuild_hand(_opponent_hand, computer.hand, true, false)
	_rebuild_hand(_player_hand, human.hand, false, true)
	_rebuild_board(_opponent_board, computer.board, false)
	_rebuild_board(_player_board, human.board, true)
	_update_hero_highlights()

	if rules.match_over:
		_overlay.visible = true
		if rules.winner_index == GameRules.HUMAN_INDEX:
			_result_label.text = "You win"
		elif rules.winner_index == GameRules.COMPUTER_INDEX:
			_result_label.text = "Computer wins"
		else:
			_result_label.text = "Draw"
	else:
		_overlay.visible = false


func _rebuild_hand(row: HBoxContainer, cards: Array[CardInstance], face_down: bool, interactive: bool) -> void:
	_clear_row(row)
	var rules := match_controller.rules
	var human := rules.player_by_index(GameRules.HUMAN_INDEX)
	for card in cards:
		var view := CARD_VIEW_SCENE.instantiate() as CardView
		row.add_child(view)
		view.setup_from_card(card, face_down)
		if interactive:
			view.card_pressed.connect(_on_hand_card_pressed)
			var playable := match_controller.is_human_turn() and rules.can_play_card(human, card)
			view.set_dimmed(not playable)
			if card.instance_id == selected_card_id:
				view.set_highlight("selected")
		else:
			view.mouse_filter = Control.MOUSE_FILTER_IGNORE


func _rebuild_board(row: HBoxContainer, minions: Array[CardInstance], friendly: bool) -> void:
	_clear_row(row)
	var rules := match_controller.rules
	var human := rules.player_by_index(GameRules.HUMAN_INDEX)
	for minion in minions:
		var view := CARD_VIEW_SCENE.instantiate() as CardView
		row.add_child(view)
		view.setup_from_card(minion, false)
		view.card_pressed.connect(_on_board_minion_pressed.bind(friendly))
		if minion.instance_id == selected_attacker_id:
			view.set_highlight("selected")
		elif _is_legal_target(minion.instance_id):
			view.set_highlight("target")
		elif friendly and match_controller.is_human_turn() and minion.can_attack():
			view.set_highlight("ready")
		if friendly and match_controller.is_human_turn() and not minion.can_attack() and select_mode == SelectMode.NONE:
			view.set_dimmed(true)
		if not friendly and select_mode == SelectMode.ATTACK and not rules.legal_attack_targets(human, human.find_board_minion(selected_attacker_id)).has(minion.instance_id):
			view.set_dimmed(true)


func _update_hero_highlights() -> void:
	_player_hero_view.set_highlight("target" if _is_legal_target(GameRules.HUMAN_HERO_ID) else "")
	_opponent_hero_view.set_highlight("target" if _is_legal_target(GameRules.COMPUTER_HERO_ID) else "")


func _on_hand_card_pressed(instance_id: int) -> void:
	if not match_controller.is_human_turn():
		return
	if _is_targeting():
		_cancel_targeting()
		return
	var rules := match_controller.rules
	var human := rules.player_by_index(GameRules.HUMAN_INDEX)
	var card := human.find_hand_card(instance_id)
	if card == null or not rules.can_play_card(human, card):
		return
	if card.is_minion():
		_clear_selection()
		match_controller.play_card(instance_id)
		return
	select_mode = SelectMode.SPELL
	selected_card_id = instance_id
	selected_attacker_id = 0
	_refresh()


func _on_board_minion_pressed(instance_id: int, friendly: bool) -> void:
	if not match_controller.is_human_turn():
		return
	if _is_targeting():
		_try_target(instance_id)
		return
	if not friendly:
		return
	var rules := match_controller.rules
	var human := rules.player_by_index(GameRules.HUMAN_INDEX)
	var minion := human.find_board_minion(instance_id)
	if minion == null or not minion.can_attack():
		return
	select_mode = SelectMode.ATTACK
	selected_attacker_id = instance_id
	selected_card_id = 0
	_refresh()


func _on_hero_pressed(hero_id: int) -> void:
	if _is_targeting():
		_try_target(hero_id)


func _try_target(target_id: int) -> void:
	if not _is_legal_target(target_id):
		_cancel_targeting()
		return
	if select_mode == SelectMode.SPELL:
		var card_id := selected_card_id
		_clear_selection()
		match_controller.play_card(card_id, target_id)
	elif select_mode == SelectMode.ATTACK:
		var attacker_id := selected_attacker_id
		_clear_selection()
		match_controller.attack(attacker_id, target_id)


func _is_legal_target(target_id: int) -> bool:
	if not match_controller.is_human_turn():
		return false
	var rules := match_controller.rules
	var human := rules.player_by_index(GameRules.HUMAN_INDEX)
	if select_mode == SelectMode.SPELL:
		var card := human.find_hand_card(selected_card_id)
		return card != null and rules.legal_spell_targets(human, card).has(target_id)
	if select_mode == SelectMode.ATTACK:
		var attacker := human.find_board_minion(selected_attacker_id)
		return attacker != null and rules.legal_attack_targets(human, attacker).has(target_id)
	return false


func _on_end_turn_pressed() -> void:
	_clear_selection()
	match_controller.end_human_turn()


func _on_restart_pressed() -> void:
	_clear_selection()
	_overlay.visible = false
	match_controller.start_match()


func _on_match_ended(_winner_index: int) -> void:
	_clear_selection()
	_refresh()


func _clear_selection() -> void:
	select_mode = SelectMode.NONE
	selected_card_id = 0
	selected_attacker_id = 0


func _is_targeting() -> bool:
	return select_mode == SelectMode.SPELL or select_mode == SelectMode.ATTACK


func _cancel_targeting() -> void:
	if not _is_targeting():
		return
	_clear_selection()
	_refresh()


func _is_left_click(event: InputEvent) -> bool:
	if event is InputEventMouseButton:
		var mouse := event as InputEventMouseButton
		return mouse.pressed and mouse.button_index == MOUSE_BUTTON_LEFT
	return false


func _clear_row(row: HBoxContainer) -> void:
	for child in row.get_children():
		row.remove_child(child)
		child.queue_free()


func _make_card_row() -> HBoxContainer:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.custom_minimum_size = Vector2(0, 186)
	row.add_theme_constant_override("separation", 8)
	return row


func _make_hero_view() -> CardView:
	var view := CARD_VIEW_SCENE.instantiate() as CardView
	view.card_pressed.connect(_on_hero_pressed)
	return view


func _wrap_hero(view: CardView) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.custom_minimum_size = Vector2(0, 186)
	row.add_child(view)
	return row


func _make_info_label() -> Label:
	var label := Label.new()
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", 14)
	return label
