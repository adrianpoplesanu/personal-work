class_name CardView
extends PanelContainer

signal card_pressed(instance_id: int)

const CARD_SIZE := Vector2(124, 186)
const ART_DIR := "res://art/cards/"

var instance_id: int = 0
var face_down: bool = false

var _mana_label: Label
var _title_label: Label
var _description_label: Label
var _attack_label: Label
var _health_label: Label
var _mana_badge: Panel
var _attack_badge: Panel
var _stats_row: HBoxContainer
var _art_rect: TextureRect
var _style: StyleBoxFlat


func _ready() -> void:
	custom_minimum_size = CARD_SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build()
	gui_input.connect(_on_gui_input)


func setup_from_card(card: CardInstance, show_back: bool = false) -> void:
	if _title_label == null:
		_build()
	instance_id = card.instance_id
	face_down = show_back
	if show_back:
		_show_back()
		return
	_mana_badge.visible = true
	_mana_label.text = str(card.mana_cost())
	_title_label.visible = true
	_title_label.text = card.title()
	_description_label.visible = true
	_description_label.text = card.description()
	_art_rect.custom_minimum_size = Vector2(0, 70)
	_art_rect.size_flags_vertical = Control.SIZE_FILL
	_set_art(card.card_id())
	if card.is_minion():
		_stats_row.visible = true
		_attack_badge.visible = true
		_attack_label.text = str(card.attack_value())
		_health_label.text = str(card.current_health)
		_apply_colors(Color(0.16, 0.28, 0.46), Color(0.78, 0.86, 0.98))
	else:
		_stats_row.visible = false
		if card.spell_effect() == CardPool.SpellEffect.HEAL:
			_apply_colors(Color(0.16, 0.38, 0.24), Color(0.78, 0.95, 0.82))
		else:
			_apply_colors(Color(0.42, 0.18, 0.18), Color(0.98, 0.82, 0.78))


func setup_hero(hero_id: int, title: String, health: int, art_id: String, friendly: bool) -> void:
	if _title_label == null:
		_build()
	instance_id = hero_id
	face_down = false
	_mana_badge.visible = false
	_title_label.visible = true
	_title_label.text = title
	_description_label.visible = false
	_description_label.text = ""
	_art_rect.custom_minimum_size = Vector2(0, 108)
	_art_rect.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_set_art(art_id)
	_stats_row.visible = true
	_attack_badge.visible = false
	_health_label.text = str(health)
	if friendly:
		_apply_colors(Color(0.18, 0.24, 0.38), Color(0.78, 0.86, 0.98))
	else:
		_apply_colors(Color(0.22, 0.16, 0.28), Color(0.75, 0.68, 0.86))


func set_highlight(kind: String) -> void:
	if _style == null:
		return
	match kind:
		"selected":
			_style.border_color = Color(1.0, 0.86, 0.28)
			_style.border_width_left = 3
			_style.border_width_top = 3
			_style.border_width_right = 3
			_style.border_width_bottom = 3
		"target":
			_style.border_color = Color(0.95, 0.35, 0.28)
			_style.border_width_left = 3
			_style.border_width_top = 3
			_style.border_width_right = 3
			_style.border_width_bottom = 3
		"ready":
			_style.border_color = Color(0.45, 0.9, 0.5)
			_style.border_width_left = 2
			_style.border_width_top = 2
			_style.border_width_right = 2
			_style.border_width_bottom = 2
		_:
			_style.border_color = Color(0.08, 0.08, 0.1)
			_style.border_width_left = 2
			_style.border_width_top = 2
			_style.border_width_right = 2
			_style.border_width_bottom = 2
	add_theme_stylebox_override("panel", _style)


func set_dimmed(dimmed: bool) -> void:
	modulate = Color(0.55, 0.55, 0.55) if dimmed else Color.WHITE


func _build() -> void:
	if _title_label != null:
		return
	_style = StyleBoxFlat.new()
	_style.bg_color = Color(0.16, 0.28, 0.46)
	_style.border_color = Color(0.08, 0.08, 0.1)
	_style.set_border_width_all(2)
	_style.set_corner_radius_all(8)
	_style.content_margin_left = 6
	_style.content_margin_right = 6
	_style.content_margin_top = 6
	_style.content_margin_bottom = 6
	add_theme_stylebox_override("panel", _style)

	var root := VBoxContainer.new()
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_theme_constant_override("separation", 3)
	add_child(root)

	var mana_row := HBoxContainer.new()
	mana_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(mana_row)

	var mana_badge := _make_stat_badge(Color(0.18, 0.42, 0.92))
	_mana_badge = mana_badge["panel"]
	_mana_label = mana_badge["label"]
	mana_row.add_child(_mana_badge)

	_art_rect = TextureRect.new()
	_art_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_art_rect.custom_minimum_size = Vector2(0, 70)
	_art_rect.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_art_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_art_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	root.add_child(_art_rect)

	_title_label = _make_label("Card", 11, Color.WHITE)
	_title_label.custom_minimum_size = Vector2(0, 16)
	_title_label.autowrap_mode = TextServer.AUTOWRAP_OFF
	_title_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	root.add_child(_title_label)

	_description_label = _make_label("", 9, Color(0.9, 0.9, 0.92))
	_description_label.custom_minimum_size = Vector2(0, 26)
	_description_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_description_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_description_label.max_lines_visible = 2
	_description_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	root.add_child(_description_label)

	_stats_row = HBoxContainer.new()
	_stats_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_stats_row)

	var attack_badge := _make_stat_badge(Color(0.82, 0.16, 0.16))
	_attack_badge = attack_badge["panel"]
	_attack_label = attack_badge["label"]
	_stats_row.add_child(_attack_badge)

	var spacer := Control.new()
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_stats_row.add_child(spacer)

	var health_badge := _make_stat_badge(Color(0.18, 0.62, 0.28))
	_health_label = health_badge["label"]
	_stats_row.add_child(health_badge["panel"])


func _show_back() -> void:
	_mana_badge.visible = false
	_mana_label.text = ""
	_title_label.visible = false
	_title_label.text = ""
	_description_label.visible = false
	_description_label.text = ""
	_stats_row.visible = false
	_art_rect.custom_minimum_size = Vector2(0, 160)
	_art_rect.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_set_art("card_back")
	_apply_colors(Color(0.22, 0.16, 0.28), Color(0.75, 0.68, 0.86))


func _set_art(card_id: String) -> void:
	var path := ART_DIR + card_id + ".png"
	if ResourceLoader.exists(path):
		_art_rect.texture = load(path)
		_art_rect.visible = true
	else:
		_art_rect.texture = null
		_art_rect.visible = false


func _apply_colors(bg: Color, _accent: Color) -> void:
	_style.bg_color = bg
	add_theme_stylebox_override("panel", _style)


func _make_stat_badge(bg: Color) -> Dictionary:
	var panel := Panel.new()
	panel.custom_minimum_size = Vector2(22, 22)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var badge_style := StyleBoxFlat.new()
	badge_style.bg_color = bg
	badge_style.set_corner_radius_all(11)
	panel.add_theme_stylebox_override("panel", badge_style)

	var label := _make_label("0", 12, Color.WHITE)
	label.set_anchors_preset(Control.PRESET_FULL_RECT)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	panel.add_child(label)
	return {"panel": panel, "label": label}


func _make_label(text: String, size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	return label


func _on_gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mouse := event as InputEventMouseButton
		if mouse.pressed and mouse.button_index == MOUSE_BUTTON_LEFT:
			accept_event()
			card_pressed.emit(instance_id)
