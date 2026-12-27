"""The turn order and the battle loop."""
import random

import screen
import ui
from items import roll_drops, use_item


def confirm_ultimate(champion):
    """Show what the ultimate does, then ask before using it."""
    ui.say(f"\n  {ui.bold(champion.ultimate_name)}")
    ui.say(ui.wrap(champion.ultimate_desc, 4))
    if champion.ult < 100:
        ui.warn(f"Ultimate is not ready: {int(champion.ult)}% charged.")
        return False
    return ui.menu("Use it?", ["Yes", "Cancel"]) == 0


def champion_turn(champion, champions, foes, bag):
    if getattr(champion, "aiming", False):
        champion.fire(foes)
        return
    while True:
        ready = ui.yellow("READY!") if champion.ult >= 100 else f"{int(champion.ult)}%"
        choice = ui.menu(f"{ui.bold(champion.name)}'s turn", [
            "Attack",
            "Specials",
            "Guard: take 40% less damage until your next turn",
            "Items",
            f"Ultimate: {champion.ultimate_name} [{ready}]"])
        if choice == 4 and confirm_ultimate(champion) and champion.use_ultimate(foes, champions):
            return
        if choice == 0 and champion.attack(foes, champions):
            return
        if choice == 1 and champion.use_special(foes, champions):
            return
        if choice == 2:
            champion.fx["guard"] = 1
            ui.say(f"  {champion.name} braces for impact.")
            return
        if choice == 3 and use_item(bag, champions, foes):
            return


def battle(champions, foes, bag, title="BATTLE"):
    """Fight until one side is down. Returns True if the champions win."""
    for unit in champions + foes:
        unit.gauge = random.uniform(0, 200)
    remaining = list(foes)
    ui.LOG.clear()

    while remaining and any(h.alive for h in champions):
        units = remaining + [h for h in champions if h.alive]
        before = {u: u.gauge for u in units}
        actor = screen.advance(units)
        screen.show(title, champions, remaining, before, actor, ui.LOG)
        actor.gauge = 0
        ui.LOG.clear()
        ui.say("\n" + ui.bold(f">> {actor.name}"))
        actor.fx.pop("guard", None)  # a guard lasts until your next turn
        active = list(actor.fx)
        if actor.is_champion:
            for method in actor.cooldowns:
                actor.cooldowns[method] = max(0, actor.cooldowns[method] - 1)
            if actor.max_mana:
                actor.mana = min(actor.max_mana, actor.mana + random.randint(12, 22))
        if actor.is_champion:
            actor.attacked = False
            actor.was_countered = False
        actor.tick_bleeds()

        if actor.alive:
            if "stun" in actor.fx:
                ui.say(f"  {actor.name} is stunned and loses the turn.")
                actor.fx["steady"] = 1  # can't be stunned again right away
                if getattr(actor, "aiming", False):
                    actor.aiming = False
                    ui.say("  The aim is broken.")
            elif actor.is_champion:
                if hasattr(actor, "mend"):
                    actor.mend(champions)
                champion_turn(actor, champions, remaining, bag)
            else:
                actor.act(champions)
                actor.after_turn()
            actor.end_turn(active)
            if actor.is_champion:
                actor.gain(5 + (4 if actor.attacked else 0))

        for foe in [f for f in remaining if not f.alive]:
            remaining.remove(foe)
            roll_drops(bag, foe, champions)
        if not actor.is_champion:
            ui.pause()

    return not remaining and any(h.alive for h in champions)
