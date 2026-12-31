class_name MatchController
extends Node

signal state_changed
signal match_ended(winner_index: int)

const AI_ACTION_DELAY := 0.55

var rules: GameRules = GameRules.new()
var ai: ComputerAI = ComputerAI.new()
var ai_running: bool = false


func start_match() -> void:
	ai_running = false
	rules.start_match()
	state_changed.emit()
	if rules.current_player_index == GameRules.COMPUTER_INDEX:
		_run_computer_turn()


func is_human_turn() -> bool:
	return not rules.match_over and not ai_running and rules.current_player_index == GameRules.HUMAN_INDEX


func play_card(instance_id: int, target_id: int = 0) -> bool:
	if not is_human_turn():
		return false
	var played := rules.play_card(instance_id, target_id)
	if played:
		_after_action()
	return played


func attack(attacker_id: int, target_id: int) -> bool:
	if not is_human_turn():
		return false
	var attacked := rules.attack(attacker_id, target_id)
	if attacked:
		_after_action()
	return attacked


func end_human_turn() -> void:
	if not is_human_turn():
		return
	rules.end_turn()
	state_changed.emit()
	if rules.match_over:
		match_ended.emit(rules.winner_index)
		return
	_run_computer_turn()


func _after_action() -> void:
	state_changed.emit()
	if rules.match_over:
		match_ended.emit(rules.winner_index)


func _run_computer_turn() -> void:
	if ai_running or rules.match_over:
		return
	ai_running = true
	state_changed.emit()
	await get_tree().create_timer(AI_ACTION_DELAY).timeout
	while not rules.match_over and rules.current_player_index == GameRules.COMPUTER_INDEX:
		var action := ai.choose_action(rules)
		var action_type := str(action.get("type", "end_turn"))
		var acted := false
		if action_type == "play_minion":
			acted = rules.play_card(int(action.get("card_id", 0)))
		elif action_type == "play_spell":
			acted = rules.play_card(int(action.get("card_id", 0)), int(action.get("target_id", 0)))
		elif action_type == "attack":
			acted = rules.attack(int(action.get("attacker_id", 0)), int(action.get("target_id", 0)))
		else:
			rules.end_turn()
			break
		if not acted:
			rules.end_turn()
			break
		state_changed.emit()
		if rules.match_over:
			break
		await get_tree().create_timer(AI_ACTION_DELAY).timeout
	ai_running = false
	state_changed.emit()
	if rules.match_over:
		match_ended.emit(rules.winner_index)
