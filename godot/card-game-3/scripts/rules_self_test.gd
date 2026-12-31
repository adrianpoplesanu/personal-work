extends SceneTree

var _failures: int = 0


func _initialize() -> void:
	_test_opening_and_mana()
	_test_summoning_sickness_and_forced_trades()
	_test_spells_and_heal_cap()
	_test_hand_and_board_caps()
	_test_hero_death()
	_test_mana_cap()
	_test_ai_match_simulation()
	if _failures == 0:
		print("RULES_SELF_TEST_PASSED")
		quit(0)
	else:
		print("RULES_SELF_TEST_FAILED: %d" % _failures)
		quit(1)


func _test_opening_and_mana() -> void:
	var rules := GameRules.new()
	rules.start_match()
	_expect(rules.players[0].hand.size() == 4, "human should have 4 cards after opening draw and first turn draw")
	_expect(rules.players[1].hand.size() == 3, "computer should still have opening 3 before its first turn")
	_expect(rules.players[0].max_mana == 1, "human starts with 1 mana")
	_expect(rules.players[0].current_mana == 1, "human mana should be refilled")
	rules.end_turn()
	_expect(rules.current_player_index == GameRules.COMPUTER_INDEX, "computer should act second")
	_expect(rules.players[1].hand.size() == 4, "computer draws on first turn")
	_expect(rules.players[1].max_mana == 1, "computer first turn mana is 1")
	rules.end_turn()
	_expect(rules.players[0].max_mana == 2, "human mana increases on second turn")
	_expect(rules.players[0].current_mana == 2, "unused mana does not carry over")


func _test_summoning_sickness_and_forced_trades() -> void:
	var rules := _fresh_human_turn()
	var human := rules.players[0]
	var computer := rules.players[1]
	human.current_mana = 10
	human.max_mana = 10
	var attacker := _put_in_hand(rules, human, _minion("Tester", 1, 3, 3))
	_expect(rules.play_card(attacker.instance_id), "minion should be playable")
	var board_minion := human.board[0]
	_expect(not board_minion.can_attack(), "minion cannot attack the turn it is played")
	board_minion.prepare_for_turn()
	_expect(board_minion.can_attack(), "minion can attack after a turn starts")
	var enemy := _put_on_board(rules, computer, _minion("Dummy", 1, 1, 2))
	_expect(not rules.attack(board_minion.instance_id, GameRules.COMPUTER_HERO_ID), "must attack enemy minions when present")
	_expect(rules.attack(board_minion.instance_id, enemy.instance_id), "can attack enemy minion")
	_expect(human.board.is_empty() or human.board[0].current_health == 2, "attacker should take return damage")
	_expect(computer.board.is_empty(), "defender with 2 health should die to 3 attack")


func _test_spells_and_heal_cap() -> void:
	var rules := _fresh_human_turn()
	var human := rules.players[0]
	var computer := rules.players[1]
	human.current_mana = 10
	human.hero_health = 20
	var lightning := _put_in_hand(rules, human, _spell("Lightning", 3, CardPool.SpellEffect.DAMAGE, 3))
	_expect(rules.play_card(lightning.instance_id, GameRules.COMPUTER_HERO_ID), "damage spell can hit enemy hero")
	_expect(computer.hero_health == 27, "lightning should deal 3")
	var heal := _put_in_hand(rules, human, _spell("Greater Heal", 4, CardPool.SpellEffect.HEAL, 8))
	human.hero_health = 28
	_expect(rules.play_card(heal.instance_id, GameRules.HUMAN_HERO_ID), "heal spell can target friendly hero")
	_expect(human.hero_health == 30, "heal cannot exceed max health")
	human.current_mana = 10
	var fireball := _put_in_hand(rules, human, _spell("Fireball", 4, CardPool.SpellEffect.DAMAGE, 6))
	var enemy := _put_on_board(rules, computer, _minion("Dummy", 1, 1, 5))
	_expect(rules.play_card(fireball.instance_id, enemy.instance_id), "damage spell can hit enemy minion")
	_expect(computer.board.is_empty(), "fireball should kill a 5 health minion")


func _test_hand_and_board_caps() -> void:
	var rules := _fresh_human_turn()
	var human := rules.players[0]
	human.hand.clear()
	for _i in PlayerState.HAND_MAX:
		_put_in_hand(rules, human, _minion("Filler", 1, 1, 1))
	var before := human.hand.size()
	rules._draw_card(human)
	_expect(human.hand.size() == before, "full hand burns the draw")
	human.board.clear()
	human.current_mana = 10
	for _i in PlayerState.BOARD_MAX:
		_put_on_board(rules, human, _minion("Board", 1, 1, 1))
	var extra := _put_in_hand(rules, human, _minion("Extra", 1, 1, 1))
	_expect(not rules.can_play_card(human, extra), "cannot play a minion onto a full board")
	_expect(not rules.play_card(extra.instance_id), "full board play is rejected")


func _test_hero_death() -> void:
	var rules := _fresh_human_turn()
	var human := rules.players[0]
	var computer := rules.players[1]
	human.current_mana = 10
	computer.hero_health = 3
	var fireball := _put_in_hand(rules, human, _spell("Fireball", 4, CardPool.SpellEffect.DAMAGE, 6))
	_expect(rules.play_card(fireball.instance_id, GameRules.COMPUTER_HERO_ID), "lethal spell should resolve")
	_expect(rules.match_over, "match ends at 0 hero health")
	_expect(rules.winner_index == GameRules.HUMAN_INDEX, "human wins when computer hero dies")


func _test_mana_cap() -> void:
	var rules := GameRules.new()
	rules.start_match()
	for _i in 24:
		if rules.match_over:
			break
		rules.current_player().hero_health = 30
		rules.players[0].hero_health = 30
		rules.players[1].hero_health = 30
		rules.end_turn()
	_expect(rules.players[0].max_mana == 10, "human mana caps at 10")
	_expect(rules.players[1].max_mana == 10, "computer mana caps at 10")


func _test_ai_match_simulation() -> void:
	var rules := GameRules.new()
	var ai := ComputerAI.new()
	rules.start_match()
	var safety := 0
	while not rules.match_over and safety < 400:
		safety += 1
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
			continue
		if not acted:
			rules.end_turn()
	_expect(rules.match_over, "AI simulation should finish a match")
	_expect(safety < 400, "AI simulation should not stall")
	_expect(rules.players[0].max_mana <= 10 and rules.players[1].max_mana <= 10, "mana stays capped during simulation")


func _fresh_human_turn() -> GameRules:
	var rules := GameRules.new()
	rules.start_match()
	rules.players[0].hand.clear()
	rules.players[1].hand.clear()
	rules.players[0].board.clear()
	rules.players[1].board.clear()
	rules.players[0].current_mana = 10
	rules.players[0].max_mana = 10
	return rules


func _put_in_hand(rules: GameRules, player: PlayerState, definition: Dictionary) -> CardInstance:
	var card := CardInstance.new()
	card.setup(rules.next_instance_id, definition)
	rules.next_instance_id += 1
	player.hand.append(card)
	return card


func _put_on_board(rules: GameRules, player: PlayerState, definition: Dictionary) -> CardInstance:
	var card := CardInstance.new()
	card.setup(rules.next_instance_id, definition)
	rules.next_instance_id += 1
	card.prepare_for_turn()
	player.board.append(card)
	return card


func _minion(title: String, mana: int, attack: int, health: int) -> Dictionary:
	return {
		"id": title.to_lower(),
		"title": title,
		"description": "Test minion.",
		"mana": mana,
		"attack": attack,
		"health": health,
		"type": CardPool.CardType.MINION,
		"effect": CardPool.SpellEffect.NONE,
		"effect_value": 0,
	}


func _spell(title: String, mana: int, effect: int, value: int) -> Dictionary:
	return {
		"id": title.to_lower(),
		"title": title,
		"description": "Test spell.",
		"mana": mana,
		"attack": 0,
		"health": 0,
		"type": CardPool.CardType.SPELL,
		"effect": effect,
		"effect_value": value,
	}


func _expect(condition: bool, message: String) -> void:
	if condition:
		return
	_failures += 1
	print("FAIL: %s" % message)
