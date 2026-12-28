"""Cartas y tropas cuyo nombre interno del juego no sale en los datos del framework. Lo usan el simulador y el espejo."""

CARTA_A_MOTOR = {"three_musketeers": "ThreeMusketeers"}
MOTOR_A_TROPA = {
    "WizardHero_air": "wizard", "DarkPrinceHero_Walking": "dark_prince",
    "Furnace_EV1": "furnace", "MinionHorde_EV1": "minion", "electro_dragon_ev1": "electro_dragon",
    "SkeletonArmy_EV1_Soldier": "skeleton", "SkeletonArmy_EV1_General": "skeleton", "BarbLogBarbarianHero": "barbarian",
    "Berserker": "berserker", "BossBandit": "boss_bandit", "MovingCannon": "cannon_cart", "BrokenCannon": "cannon_cart",
    "Furnace_rework": "furnace", "GoblinHut_Rework": "goblin_hut", "GiantBuffer": "rune_giant",
    "SuspiciousBush": "suspicious_bush", "GoblinDemolisher": "goblin_demolisher", "GoblinMachine": "goblin_machine",
    "GoblinDemolisher_kamikaze_form": "goblin_demolisher", "Goblin_Stab": "goblin", "BarrelGoblin": "goblin",
    "BushGoblin": "goblin", "SpearGoblinGiant": "spear_goblin", "Graveyard_rework_Skeleton": "skeleton",
    "SkeletonKingSkeleton": "skeleton", "DeliveryRecruit": "royal_recruit", "goblinstein": "goblinstein",
    "goblinstein_doctor": "goblinstein_doctor", "MergeMaiden_Normal": "spirit_empress",
    "MergeMaiden_Mounted": "spirit_empress_mounted", "Phoenix": "phoenix_large", "PhoenixNoRespawn": "phoenix_small",
    "ThreeMusketeer_Rework_Character_1": "musketeer", "ThreeMusketeer_Rework_Character_2": "musketeer",
    "ThreeMusketeer_Rework_Character_3": "musketeer",
}


def tropa_base(motor: str) -> str:
    """El nombre interno de la tropa normal. La visión reconoce igual a la evolucionada y al héroe."""
    return motor if motor in MOTOR_A_TROPA else motor.split("_EV1")[0].removesuffix("Hero")


def separa(mazo) -> tuple[list[str], list[int]]:
    """``["cannon_ev1", "musketeer_hero", "zap"]`` -> las cartas y sus formas: 0 normal, 1 evolución, 2 héroe."""
    formas = [1 if c.endswith("_ev1") else 2 if c.endswith("_hero") else 0 for c in mazo]
    return [c.removesuffix("_ev1").removesuffix("_hero") for c in mazo], formas
