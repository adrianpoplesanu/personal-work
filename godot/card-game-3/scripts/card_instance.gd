class_name CardInstance
extends RefCounted

var instance_id: int = 0
var definition: Dictionary = {}
var current_health: int = 0
var max_health: int = 0
var summoning_sick: bool = true
var attacks_this_turn: int = 0


func setup(new_id: int, card_definition: Dictionary) -> void:
	instance_id = new_id
	definition = card_definition.duplicate(true)
	max_health = int(definition.get("health", 0))
	current_health = max_health
	summoning_sick = true
	attacks_this_turn = 0


func card_id() -> String:
	return str(definition.get("id", ""))


func title() -> String:
	return str(definition.get("title", "Card"))


func description() -> String:
	return str(definition.get("description", ""))


func mana_cost() -> int:
	return int(definition.get("mana", 0))


func attack_value() -> int:
	return int(definition.get("attack", 0))


func is_minion() -> bool:
	return CardPool.is_minion(definition)


func is_spell() -> bool:
	return CardPool.is_spell(definition)


func spell_effect() -> int:
	return int(definition.get("effect", CardPool.SpellEffect.NONE))


func spell_value() -> int:
	return int(definition.get("effect_value", 0))


func can_attack() -> bool:
	return is_minion() and not summoning_sick and attacks_this_turn < 1 and current_health > 0


func prepare_for_turn() -> void:
	summoning_sick = false
	attacks_this_turn = 0


func take_damage(amount: int) -> void:
	current_health -= amount


func heal(amount: int) -> void:
	current_health = mini(max_health, current_health + amount)


func is_dead() -> bool:
	return is_minion() and current_health <= 0
