class_name GameRules
extends RefCounted

const HUMAN_INDEX := 0
const COMPUTER_INDEX := 1
const HUMAN_HERO_ID := -1
const COMPUTER_HERO_ID := -2
const OPENING_HAND := 3

var players: Array[PlayerState] = []
var current_player_index: int = HUMAN_INDEX
var match_over: bool = false
var winner_index: int = -1
var next_instance_id: int = 1
var last_event: String = ""


func start_match() -> void:
	players.clear()
	var human := PlayerState.new()
	human.setup(HUMAN_INDEX, true)
	var computer := PlayerState.new()
	computer.setup(COMPUTER_INDEX, false)
	players.append(human)
	players.append(computer)
	current_player_index = HUMAN_INDEX
	match_over = false
	winner_index = -1
	next_instance_id = 1
	last_event = "Match started."
	for _i in OPENING_HAND:
		_draw_card(human)
		_draw_card(computer)
	start_turn()


func current_player() -> PlayerState:
	return players[current_player_index]


func opponent_player() -> PlayerState:
	return players[1 - current_player_index]


func player_by_index(index: int) -> PlayerState:
	return players[index]


func start_turn() -> void:
	if match_over:
		return
	var player := current_player()
	player.turns_taken += 1
	player.max_mana = mini(PlayerState.MANA_CAP, player.max_mana + 1)
	player.current_mana = player.max_mana
	player.ready_minions_for_turn()
	_draw_card(player)
	last_event = "%s turn %d. Mana %d/%d." % [
		_player_name(player),
		player.turns_taken,
		player.current_mana,
		player.max_mana,
	]


func end_turn() -> bool:
	if match_over:
		return false
	current_player().current_mana = 0
	current_player_index = 1 - current_player_index
	start_turn()
	_check_winner()
	return true


func can_play_card(player: PlayerState, card: CardInstance) -> bool:
	if match_over or card == null:
		return false
	if player.player_index != current_player_index:
		return false
	if player.find_hand_card(card.instance_id) == null:
		return false
	if card.mana_cost() > player.current_mana:
		return false
	if card.is_minion() and player.board_is_full():
		return false
	return true


func legal_spell_targets(player: PlayerState, card: CardInstance) -> Array[int]:
	var targets: Array[int] = []
	if card == null or not card.is_spell():
		return targets
	var opponent := players[1 - player.player_index]
	if card.spell_effect() == CardPool.SpellEffect.DAMAGE:
		targets.append(opponent.hero_id())
		for minion in opponent.board:
			targets.append(minion.instance_id)
	elif card.spell_effect() == CardPool.SpellEffect.HEAL:
		targets.append(player.hero_id())
		for minion in player.board:
			targets.append(minion.instance_id)
	return targets


func legal_attack_targets(player: PlayerState, attacker: CardInstance) -> Array[int]:
	var targets: Array[int] = []
	if attacker == null or not attacker.can_attack():
		return targets
	if player.find_board_minion(attacker.instance_id) == null:
		return targets
	var opponent := players[1 - player.player_index]
	if opponent.board.size() > 0:
		for minion in opponent.board:
			targets.append(minion.instance_id)
	else:
		targets.append(opponent.hero_id())
	return targets


func play_card(instance_id: int, target_id: int = 0) -> bool:
	if match_over:
		return false
	var player := current_player()
	var card := player.find_hand_card(instance_id)
	if not can_play_card(player, card):
		return false
	if card.is_minion():
		return _play_minion(player, card)
	if card.is_spell():
		return _play_spell(player, card, target_id)
	return false


func attack(attacker_id: int, target_id: int) -> bool:
	if match_over:
		return false
	var player := current_player()
	var attacker := player.find_board_minion(attacker_id)
	if attacker == null or not attacker.can_attack():
		return false
	var legal := legal_attack_targets(player, attacker)
	if not legal.has(target_id):
		return false
	var opponent := opponent_player()
	if _is_hero_id(target_id):
		opponent.take_hero_damage(attacker.attack_value())
		last_event = "%s hits %s for %d." % [
			attacker.title(),
			_player_name(opponent),
			attacker.attack_value(),
		]
	else:
		var defender := opponent.find_board_minion(target_id)
		if defender == null:
			return false
		defender.take_damage(attacker.attack_value())
		attacker.take_damage(defender.attack_value())
		last_event = "%s fights %s." % [attacker.title(), defender.title()]
	attacker.attacks_this_turn += 1
	_cleanup_boards()
	_check_winner()
	return true


func find_minion_owner(instance_id: int) -> PlayerState:
	for player in players:
		if player.find_board_minion(instance_id) != null:
			return player
	return null


func find_minion(instance_id: int) -> CardInstance:
	for player in players:
		var minion := player.find_board_minion(instance_id)
		if minion != null:
			return minion
	return null


func is_hero_id(target_id: int) -> bool:
	return _is_hero_id(target_id)


func hero_owner_index(hero_id: int) -> int:
	if hero_id == HUMAN_HERO_ID:
		return HUMAN_INDEX
	if hero_id == COMPUTER_HERO_ID:
		return COMPUTER_INDEX
	return -1


func _play_minion(player: PlayerState, card: CardInstance) -> bool:
	player.current_mana -= card.mana_cost()
	player.remove_hand_card(card.instance_id)
	card.summoning_sick = true
	card.attacks_this_turn = 0
	player.board.append(card)
	last_event = "%s %s %s." % [_player_name(player), "play" if player.is_human else "plays", card.title()]
	return true


func _play_spell(player: PlayerState, card: CardInstance, target_id: int) -> bool:
	var legal := legal_spell_targets(player, card)
	if not legal.has(target_id):
		return false
	player.current_mana -= card.mana_cost()
	player.remove_hand_card(card.instance_id)
	_apply_spell(player, card, target_id)
	_cleanup_boards()
	_check_winner()
	return true


func _apply_spell(player: PlayerState, card: CardInstance, target_id: int) -> void:
	var value := card.spell_value()
	if card.spell_effect() == CardPool.SpellEffect.DAMAGE:
		if _is_hero_id(target_id):
			var owner := players[hero_owner_index(target_id)]
			owner.take_hero_damage(value)
			last_event = "%s %s %s on %s for %d damage." % [
				_player_name(player),
				"cast" if player.is_human else "casts",
				card.title(),
				_player_name(owner),
				value,
			]
		else:
			var minion := find_minion(target_id)
			if minion != null:
				minion.take_damage(value)
				last_event = "%s %s %s on %s for %d damage." % [
					_player_name(player),
					"cast" if player.is_human else "casts",
					card.title(),
					minion.title(),
					value,
				]
	elif card.spell_effect() == CardPool.SpellEffect.HEAL:
		if _is_hero_id(target_id):
			var owner := players[hero_owner_index(target_id)]
			owner.heal_hero(value)
			last_event = "%s %s %s on %s for %d health." % [
				_player_name(player),
				"cast" if player.is_human else "casts",
				card.title(),
				_player_name(owner),
				value,
			]
		else:
			var minion := find_minion(target_id)
			if minion != null:
				minion.heal(value)
				last_event = "%s %s %s on %s for %d health." % [
					_player_name(player),
					"cast" if player.is_human else "casts",
					card.title(),
					minion.title(),
					value,
				]


func _draw_card(player: PlayerState) -> void:
	var drawn := CardInstance.new()
	drawn.setup(next_instance_id, CardPool.random_card())
	next_instance_id += 1
	if player.hand_is_full():
		last_event = "%s burns %s; hand is full." % [_player_name(player), drawn.title()]
		return
	player.hand.append(drawn)


func _cleanup_boards() -> void:
	for player in players:
		player.remove_dead_minions()


func _check_winner() -> void:
	var human_dead := players[HUMAN_INDEX].is_hero_dead()
	var computer_dead := players[COMPUTER_INDEX].is_hero_dead()
	if not human_dead and not computer_dead:
		return
	match_over = true
	if human_dead and computer_dead:
		winner_index = -1
		last_event = "Both heroes fell. Draw."
	elif computer_dead:
		winner_index = HUMAN_INDEX
		last_event = "You win."
	else:
		winner_index = COMPUTER_INDEX
		last_event = "Computer wins."


func _is_hero_id(target_id: int) -> bool:
	return target_id == HUMAN_HERO_ID or target_id == COMPUTER_HERO_ID


func _player_name(player: PlayerState) -> String:
	return "You" if player.is_human else "Computer"
