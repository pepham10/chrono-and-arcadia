"""The turn order and the battle loop."""
import random

import ui
from items import roll_drops, use_item


def next_unit(units):
    """Each unit's gauge fills at its speed. The first to reach 1000 acts."""
    def wait(u):
        return (1000 - u.gauge) / u.get_speed()
    actor = min(units, key=lambda u: (wait(u), random.random()))
    passed = wait(actor)
    for u in units:
        u.gauge += passed * u.get_speed()
    actor.gauge = 0
    return actor


def show(champions, foes):
    ui.divider()
    for f in foes:
        ui.say("  " + ui.status_line(f))
    ui.say("\n  " + "- " * 27 + "\n")
    for h in champions:
        ui.say("  " + ui.status_line(h))


def champion_turn(champion, champions, foes, bag):
    if getattr(champion, "aiming", False):
        champion.fire(foes)
        return
    show(champions, foes)
    while True:
        choice = ui.menu(f"{ui.bold(champion.name)}'s turn", ["Attack", "Special move", "Pass", "Items"])
        if choice == 0 and champion.attack(foes, champions):
            return
        if choice == 1 and champion.use_special(foes, champions):
            return
        if choice == 2:
            ui.say(f"  {champion.name} holds position.")
            return
        if choice == 3 and use_item(bag, champions, foes):
            return


def battle(champions, foes, bag):
    """Fight until one side is down. Returns True if the champions win."""
    for unit in champions + foes:
        unit.gauge = random.uniform(0, 200)
    remaining = list(foes)

    while remaining and any(h.alive for h in champions):
        actor = next_unit([u for u in champions + remaining if u.alive])
        ui.say("\n" + ui.bold(f">> {actor.name}"))
        active = list(actor.fx)
        if actor.is_champion:
            for method in actor.cooldowns:
                actor.cooldowns[method] = max(0, actor.cooldowns[method] - 1)
            if actor.max_mana:
                actor.mana = min(actor.max_mana, actor.mana + random.randint(12, 22))
        actor.tick_bleeds()

        if actor.alive:
            if "stun" in actor.fx:
                ui.say(f"  {actor.name} is stunned and loses the turn.")
                if getattr(actor, "aiming", False):
                    actor.aiming = False
                    ui.say("  The aim is broken.")
            elif actor.is_champion:
                if hasattr(actor, "mend"):
                    actor.mend(champions)
                champion_turn(actor, champions, remaining, bag)
            else:
                actor.act(champions)
            actor.end_turn(active)

        for foe in [f for f in remaining if not f.alive]:
            remaining.remove(foe)
            roll_drops(bag, foe, champions)
        if not actor.is_champion:
            ui.pause()

    return not remaining
