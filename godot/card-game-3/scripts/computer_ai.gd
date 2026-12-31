class_name ComputerAI
extends RefCounted


func choose_action(rules: GameRules) -> Dictionary:
	if rules.match_over or rules.current_player_index != GameRules.COMPUTER_INDEX:
		return {"type": "end_turn"}

	var play_action := _choose_play(rules)
	if not play_action.is_empty():
		return play_action

	var attack_action := _choose_attack(rules)
	if not attack_action.is_empty():
		return attack_action

	return {"type": "end_turn"}


func _choose_play(rules: GameRules) -> Dictionary:
	var player := rules.current_player()
	var playable: Array[CardInstance] = []
	for card in player.hand:
		if rules.can_play_card(player, card):
			if card.is_spell() and card.spell_effect() == CardPool.SpellEffect.HEAL:
				if _best_heal_target(rules, player, card) == 0:
					continue
			playable.append(card)

	if playable.is_empty():
		return {}

	playable.sort_custom(func(a: CardInstance, b: CardInstance) -> bool:
		if a.mana_cost() == b.mana_cost():
			return a.is_minion() and not b.is_minion()
		return a.mana_cost() > b.mana_cost()
	)

	var chosen: CardInstance = playable[0]
	if chosen.is_minion():
		return {"type": "play_minion", "card_id": chosen.instance_id}

	var target_id := 0
	if chosen.spell_effect() == CardPool.SpellEffect.DAMAGE:
		target_id = _best_damage_target(rules, player, chosen)
	else:
		target_id = _best_heal_target(rules, player, chosen)
	if target_id == 0:
		return {}
	return {"type": "play_spell", "card_id": chosen.instance_id, "target_id": target_id}


func _choose_attack(rules: GameRules) -> Dictionary:
	var player := rules.current_player()
	var ready: Array[CardInstance] = []
	for minion in player.board:
		if minion.can_attack():
			ready.append(minion)
	if ready.is_empty():
		return {}

	ready.sort_custom(func(a: CardInstance, b: CardInstance) -> bool:
		return a.attack_value() > b.attack_value()
	)
	var attacker: CardInstance = ready[0]
	var targets := rules.legal_attack_targets(player, attacker)
	if targets.is_empty():
		return {}
	var target_id := _best_attack_target(rules, attacker, targets)
	return {"type": "attack", "attacker_id": attacker.instance_id, "target_id": target_id}


func _best_damage_target(rules: GameRules, player: PlayerState, card: CardInstance) -> int:
	var opponent := rules.players[1 - player.player_index]
	var damage := card.spell_value()
	if opponent.hero_health <= damage:
		return opponent.hero_id()

	var killable: CardInstance = null
	for minion in opponent.board:
		if minion.current_health <= damage:
			if killable == null or minion.attack_value() > killable.attack_value():
				killable = minion
	if killable != null:
		return killable.instance_id

	var biggest: CardInstance = null
	for minion in opponent.board:
		if biggest == null or minion.attack_value() > biggest.attack_value():
			biggest = minion
	if biggest != null and biggest.attack_value() >= 4:
		return biggest.instance_id
	return opponent.hero_id()


func _best_heal_target(rules: GameRules, player: PlayerState, _card: CardInstance) -> int:
	if player.hero_health <= 15:
		return player.hero_id()

	var wounded: CardInstance = null
	var missing := 0
	for minion in player.board:
		var lost := minion.max_health - minion.current_health
		if lost > missing:
			missing = lost
			wounded = minion
	if wounded != null and missing >= 2:
		return wounded.instance_id
	if player.hero_health < PlayerState.HERO_MAX_HEALTH:
		return player.hero_id()
	return 0


func _best_attack_target(rules: GameRules, attacker: CardInstance, targets: Array[int]) -> int:
	var opponent := rules.opponent_player()
	if targets.size() == 1 and rules.is_hero_id(targets[0]):
		return targets[0]

	var lethal_trade: CardInstance = null
	var safe_kill: CardInstance = null
	var weakest: CardInstance = null
	for target_id in targets:
		var defender := opponent.find_board_minion(target_id)
		if defender == null:
			continue
		if weakest == null or defender.current_health < weakest.current_health:
			weakest = defender
		var kills := defender.current_health <= attacker.attack_value()
		var survives := attacker.current_health > defender.attack_value()
		if kills and survives:
			if safe_kill == null or defender.attack_value() > safe_kill.attack_value():
				safe_kill = defender
		elif kills:
			if lethal_trade == null or defender.attack_value() > lethal_trade.attack_value():
				lethal_trade = defender

	if safe_kill != null:
		return safe_kill.instance_id
	if lethal_trade != null:
		return lethal_trade.instance_id
	if weakest != null:
		return weakest.instance_id
	return targets[0]
