"""Run the game:  python main.py"""
import random

import ui
import art
from combat import battle
from enemies import SECTIONS, make_wave
from champions import CLASSES
from items import make_shop, shop, use_item

FINAL_WAVE = 20
REVIVE_SHARE = 0.25  # HP a fallen champion gets back after a won wave
GAINS = {"hp": 120, "atk": 25, "def": 22, "spd": 10}  # per stat point


HOW_TO_PLAY = [
    "Turn meter: faster units fill it sooner and act more often.",
    "Ultimates charge as you fight and carry over between waves.",
    "Bosses spend a turn CHARGING big moves. Delay, stun, shield or Guard.",
    "HP and mana carry over. A boss win restores half HP and all mana.",
    "Bleed stacks and ignores defense. Shields and Guard reduce it.",
    "After a lost turn, a unit can't be stunned again right away.",
]


def show_guide():
    ui.divider("HOW TO PLAY")
    for line in HOW_TO_PLAY:
        ui.say("  - " + line)
    ui.pause()
    ui.divider("THE CLASSES")
    for c in CLASSES:
        resource = f"  |  {c.max_mana} mana" if c.max_mana else ""
        ui.say(f"\n  {ui.bold(c.title.upper())}  {c.role}")
        ui.say(f"    HP {c.base[0]}  ATK {c.base[1]}  DEF {c.base[2]}  SPD {c.base[3]}{resource}")
        ui.say(ui.wrap("Passive: " + c.passive_text, 4))
        if c.scales_text:
            ui.say(ui.wrap("Scaling: " + c.scales_text, 4))
        ui.say(ui.wrap(f"Specials: {c.specials[0][0]}, {c.specials[1][0]}  |  "
                       f"Ultimate: {c.ultimate_name}", 4))


def choose_champions():
    show_guide()
    champions = []
    for who in ("Chrono", "Arcadia"):
        options = [c for c in CLASSES if c not in [type(h) for h in champions]]
        labels = [f"{ui.bold(c.title)}  {c.role}" for c in options]
        ui.divider()
        champions.append(options[ui.menu(f"Choose {ui.cyan(who)}'s class", labels)](who))
    return champions


def level_up(champions, points):
    for champion in champions:
        # small automatic growth every wave
        champion.max_hp += 38
        champion.atk += 6
        champion.defense += 4
        if champion.alive:
            champion.hp += 38
        for left in range(points, 0, -1):
            choice = ui.menu(f"{ui.cyan(champion.name)}: {left} stat point(s)", [
                f"HP  {champion.max_hp} (+{GAINS['hp']})", f"ATK {champion.atk} (+{GAINS['atk']})",
                f"DEF {champion.defense} (+{GAINS['def']})", f"SPD {champion.speed} (+{GAINS['spd']})"])
            if choice == 0:
                champion.max_hp += GAINS["hp"]
                if champion.alive:
                    champion.hp += GAINS["hp"]
            elif choice == 1:
                champion.atk += GAINS["atk"]
            elif choice == 2:
                champion.defense += GAINS["def"]
            else:
                champion.speed += GAINS["spd"]


def camp(champions, bag, gold):
    """Between waves: shop, heal, or move on."""
    stock = make_shop(champions)
    while True:
        ui.divider("CAMP")
        for h in champions:
            ui.say("  " + ui.status_line(h))
        ui.say(f"\n  Gold: {ui.yellow(gold)}")
        options = ["Go to the next wave", "Visit the shop", "Use an item"]
        healer = next((h for h in champions if h.alive and hasattr(h, "bless")), None)
        if healer:
            options.append(f"{healer.name}: cast Bless (40 mana)")
        choice = ui.menu("Your move", options)
        if choice == 0:
            return gold
        if choice == 1:
            gold = shop(stock, gold, bag)
        elif choice == 2:
            use_item(bag, champions, [])
        elif healer.mana < 40:
            ui.warn(f"Not enough mana: Bless needs 40, you have {healer.mana}.")
        elif healer.bless([], champions):
            healer.mana -= 40


def play():
    ui.divider()
    ui.say(ui.yellow(ui.bold("\n        C H R O N O   &   A R C A D I A\n")))
    ui.say(f"  Two champions. Four realms. {FINAL_WAVE} waves. No second chances.")
    champions = choose_champions()
    bag = {"Small Potion": 2, "Phoenix Down": 1}
    gold = 60

    for wave in range(1, FINAL_WAVE + 1):
        boss = wave % 5 == 0
        area = (wave - 1) // 5
        ui.divider(f"WAVE {wave}/{FINAL_WAVE}  {SECTIONS[area][0]}{'  ** BOSS **' if boss else ''}")
        foes = make_wave(wave)
        print(art.draw(art.BOSSES[foes[0].name] if boss else art.MOBS[area], area, two_tone=boss))
        ui.say("  Enemies: " + ", ".join(f.name for f in foes))
        ui.pause()

        title = f"WAVE {wave}/{FINAL_WAVE}  {SECTIONS[area][0]}{'  ** BOSS **' if boss else ''}"
        if not battle(champions, foes, bag, title):
            ui.say(ui.red(f"\nDEFEAT. Chrono and Arcadia have fallen on wave {wave}."))
            return
        if wave == FINAL_WAVE:
            ui.say(ui.yellow("\nThe Seraph Emperor has fallen. Chrono and Arcadia are victorious!"))
            return

        # fight-only effects end; HP and mana carry over
        for champion in champions:
            champion.clear()
            champion.cooldowns.clear()
            champion.gain(8)
        earned = random.randint(35, 55) + 3 * wave
        if boss:
            earned *= 2
        gold += earned
        ui.divider("VICTORY")
        ui.say(ui.green(f"  Wave cleared! +{earned} gold."))
        if boss:  # a real breather before the next area
            for champion in champions:
                champion.hp = min(champion.max_hp, champion.hp + int(champion.max_hp * 0.5))
                champion.mana = champion.max_mana
            ui.say(ui.green("  Chrono and Arcadia rest: +50% HP and full mana."))
        for champion in champions:
            if not champion.alive:
                champion.hp = int(champion.max_hp * REVIVE_SHARE)
                ui.say(ui.green(f"  {champion.name} recovers with {champion.hp} HP."))
        level_up(champions, 2 if boss else 1)
        gold = camp(champions, bag, gold)


if __name__ == "__main__":
    try:
        while True:
            play()
            if ui.menu("Begin a new run?", ["Yes", "No"]) == 1:
                break
    except (KeyboardInterrupt, EOFError):
        ui.say("\nUntil next time.")
