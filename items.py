"""Items, the shop and loot drops."""
import random

import ui
from champions import pick

# name: (description, base price, max shop stock, drop chance)
# name: (description, base price, shop stock, drop chance, most you can carry)
ITEMS = {
    "Small Potion": ("heal 25-40% of max HP", 40, 2, 0.04, 3),
    "Large Potion": ("heal 55-80% of max HP", 90, 1, 0.012, 2),
    "Mana Potion": ("restore 60-140 mana", 45, 2, 0.035, 3),
    "Phoenix Down": ("revive a fallen champion at full HP", 280, 1, 0.003, 1),
    "Power Tonic": ("ATK x2 for 3 turns, or cure ATK down", 70, 1, 0.015, 2),
    "Iron Tonic": ("DEF x2 for 3 turns, or cure DEF down", 60, 1, 0.015, 2),
    "Remedy": ("cure bleed and stun", 35, 2, 0.025, 2),
    "Firebomb": ("damage all enemies", 80, 1, 0.015, 2),
    "Haste Draught": ("speed +40% for 3 turns", 55, 1, 0.015, 2),
}


def available(champions):
    """Mana potions only appear if someone in the duo uses mana."""
    return [n for n in ITEMS if n != "Mana Potion" or any(h.max_mana for h in champions)]


def use_item(bag, champions, foes):
    """Returns True if an item was actually used."""
    owned = [name for name in ITEMS if bag.get(name)]
    if not owned:
        ui.warn("Your bag is empty.")
        return False
    index = ui.menu("Items", [f"{n} x{bag[n]}: {ITEMS[n][0]}" for n in owned], back=True)
    if index is None:
        return False
    name = owned[index]

    if name == "Firebomb":
        if not foes:
            ui.warn("Nothing to throw it at.")
            return False
        for foe in list(foes):
            foe.take(int(random.randint(180, 260) + foe.max_hp * 0.08))
    else:
        if name == "Phoenix Down":
            choices = [h for h in champions if not h.alive]
        elif name == "Mana Potion":
            choices = [h for h in champions if h.alive and h.max_mana]
        else:
            choices = [h for h in champions if h.alive]
        if not choices:
            ui.warn("Nobody can use that right now.")
            return False
        champion = pick("Use on who?", choices)
        if champion is None:
            return False
        if name == "Small Potion":
            champion.heal(int(champion.max_hp * random.uniform(0.25, 0.40)))
        elif name == "Large Potion":
            champion.heal(int(champion.max_hp * random.uniform(0.55, 0.80)))
        elif name == "Mana Potion":
            gained = min(random.randint(60, 140), champion.max_mana - champion.mana)
            champion.mana += gained
            ui.say(f"  {champion.name} restores {gained} mana.")
        elif name == "Phoenix Down":
            champion.hp = champion.max_hp
            champion.gauge = 0
            ui.say(ui.yellow(f"  {champion.name} rises again!"))
        elif name in ("Power Tonic", "Iron Tonic"):
            up, down = ("atk_up", "atk_down") if name == "Power Tonic" else ("def_up", "def_down")
            if champion.fx.pop(down, None):
                ui.say("  The debuff is cancelled.")
            else:
                champion.fx[up] = 3
                ui.say(f"  {champion.name} feels stronger.")
        elif name == "Remedy":
            champion.bleeds.clear()
            champion.fx.pop("stun", None)
            ui.say(f"  {champion.name} is cleansed.")
        else:
            champion.fx["haste"] = 3
            ui.say(f"  {champion.name} speeds up.")
    bag[name] -= 1
    return True


def roll_drops(bag, foe, champions):
    for name in available(champions):
        chance, limit = ITEMS[name][3], ITEMS[name][4]
        if bag.get(name, 0) < limit and random.random() < chance * (2 if foe.boss else 1):
            bag[name] = bag.get(name, 0) + 1
            ui.say(ui.cyan(f"  {foe.name} dropped a {name}!"))


def make_shop(champions):
    """One healing potion plus two other items, each with [price, stock]."""
    healing = random.choice(["Small Potion", "Large Potion"])
    others = random.sample([n for n in available(champions) if n != healing], 2)
    return {name: [int(ITEMS[name][1] * random.uniform(0.85, 1.15)), ITEMS[name][2]]
            for name in [healing] + others}


def shop(stock, gold, bag):
    """Buy from the shop until the player backs out. Returns the gold left."""
    while True:
        names = list(stock)
        labels = [f"{n} ({stock[n][0]}g, {stock[n][1]} left, you have {bag.get(n, 0)}/{ITEMS[n][4]}): {ITEMS[n][0]}"
                  for n in names]
        index = ui.menu(f"SHOP  |  Gold: {ui.yellow(gold)}", labels, back=True)
        if index is None:
            return gold
        name = names[index]
        price, left = stock[name]
        if not left:
            ui.warn("Sold out.")
        elif bag.get(name, 0) >= ITEMS[name][4]:
            ui.warn(f"You can only carry {ITEMS[name][4]} of those.")
        elif price > gold:
            ui.warn("Not enough gold.")
        elif ui.menu(f"Buy {name} for {price}g?", ["Yes", "No"]) == 0:
            gold -= price
            stock[name][1] -= 1
            bag[name] = bag.get(name, 0) + 1
