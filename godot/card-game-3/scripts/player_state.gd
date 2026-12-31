class_name PlayerState
extends RefCounted

const HERO_MAX_HEALTH := 30
const HAND_MAX := 10
const BOARD_MAX := 7
const MANA_CAP := 10

var player_index: int = 0
var is_human: bool = true
var hero_health: int = HERO_MAX_HEALTH
var max_mana: int = 0
var current_mana: int = 0
var turns_taken: int = 0
var hand: Array[CardInstance] = []
var board: Array[CardInstance] = []


func setup(index: int, human: bool) -> void:
	player_index = index
	is_human = human
	hero_health = HERO_MAX_HEALTH
	max_mana = 0
	current_mana = 0
	turns_taken = 0
	hand.clear()
	board.clear()


func hero_id() -> int:
	return -1 if is_human else -2


func is_hero_dead() -> bool:
	return hero_health <= 0


func hand_is_full() -> bool:
	return hand.size() >= HAND_MAX


func board_is_full() -> bool:
	return board.size() >= BOARD_MAX


func find_hand_card(instance_id: int) -> CardInstance:
	for card in hand:
		if card.instance_id == instance_id:
			return card
	return null


func find_board_minion(instance_id: int) -> CardInstance:
	for minion in board:
		if minion.instance_id == instance_id:
			return minion
	return null


func remove_hand_card(instance_id: int) -> CardInstance:
	for i in hand.size():
		if hand[i].instance_id == instance_id:
			var card: CardInstance = hand[i]
			hand.remove_at(i)
			return card
	return null


func remove_dead_minions() -> void:
	var remaining: Array[CardInstance] = []
	for minion in board:
		if not minion.is_dead():
			remaining.append(minion)
	board = remaining


func take_hero_damage(amount: int) -> void:
	hero_health -= amount


func heal_hero(amount: int) -> void:
	hero_health = mini(HERO_MAX_HEALTH, hero_health + amount)


func ready_minions_for_turn() -> void:
	for minion in board:
		minion.prepare_for_turn()
