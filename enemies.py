"""Enemy waves and bosses. The difficulty knobs are at the top."""
import random

import art
import ui
from units import Unit, hit

DIFFICULTY = 1.0                    # multiplies everything below
AREA_POWER = [1.91, 1.81, 1.63, 1.57]   # enemy strength in each area

# (area name, effect on hit, chance, weak enemies, medium, elite, boss)
SECTIONS = [
    ("Bone Fields", "bleed", 0.16,
     ["Rattler", "Skeleton Grunt"], ["Skeleton Reaver", "Skeleton Swordsman"],
     ["Death Knight", "Bone Golem"], "Bone Colossus"),
    ("Magic Academy", "debuff", 0.18,
     ["Apprentice", "Familiar"], ["Pyromancer", "Frost Adept"],
     ["Battle Professor", "Arcane Construct"], "Archmage Veyra"),
    ("Dark Order", "stun", 0.12,
     ["Cultist", "Shade"], ["Dark Acolyte", "Night Assassin"],
     ["Order Enforcer", "Void Priest"], "Dread Commander"),
    ("Holy Empire", "crit", 0.18,
     ["Squire", "Zealot"], ["Crusader", "Imperial Lancer"],
     ["Paladin", "Inquisitor"], "Seraph Emperor"),
]

# boss name -> (move name, damage, hits everyone?, extra effect)
BOSS_MOVES = {
    "Bone Colossus": ("Marrow Storm", 0.9, True, "bleed"),
    "Archmage Veyra": ("Arcane Nova", 1.0, True, "debuff"),
    "Dread Commander": ("Shackling Blow", 1.5, False, "stun"),
    "Seraph Emperor": ("Judgement", 1.1, True, None),
}


# each boss's own quirk: (first phase, second phase)
COUNTER_CHANCE = (0.18, 0.32)   # Bone Colossus strikes back when hit
BUFF_CHANCE = (0.22, 0.34)      # Archmage Veyra empowers herself
LIFESTEAL = (0.6, 0.9)          # Dread Commander heals from damage dealt
HEAL_CHANCE = (0.22, 0.28)      # Seraph Emperor heals after a turn...
HEAL_AMOUNT = (0.035, 0.055)    # ...by this share of max HP

# boss strength (HP and ATK), tuned separately from regular waves
BOSS_POWER = [0.935, 0.97, 0.79, 0.91]

# what each boss does when it enters its second phase
PHASE_LINES = {
    "Bone Colossus": "REFORGES its shattered bones!",
    "Archmage Veyra": "AWAKENS her forbidden magic!",
    "Dread Commander": "UNSHACKLES the abyss within!",
    "Seraph Emperor": "ASCENDS in blinding glory!",
}


class Enemy(Unit):
    is_champion = False
    def_boost = 1.5

    def __init__(self, name, stats, section, boss=False):
        super().__init__(name, *[int(s * random.uniform(0.92, 1.08)) for s in stats])
        self.boss = boss
        self.key = name  # the plain name, even after the phase tag is added
        self.area = SECTIONS.index(section)
        self.color = art.COLORS[self.area][0]
        _, self.effect, self.chance, *_ = section
        if self.effect == "crit":
            self.crit = self.chance
        self.cooldown = 1
        self.taunter = None
        self.phase_two = False
        self.charging = False

    def status(self):
        warning = f" CHARGING {BOSS_MOVES[self.key][0]}!" if self.charging else ""
        return super().status() + ui.yellow(warning)

    def add_stun(self):
        super().add_stun()
        if self.charging:
            self.charging = False
            self.cooldown = 2
            ui.say(ui.yellow(f"  {self.name}'s charge is broken!"))

    def react(self, attacker):
        """Bone Colossus may counter, at most once per champion turn."""
        if (self.key == "Bone Colossus" and self.boss and self.alive and attacker.alive
                and "stun" not in self.fx and not attacker.was_countered
                and random.random() < COUNTER_CHANCE[self.phase_two]):
            attacker.was_countered = True
            ui.say(ui.paint(f"  {self.name} counters with a bone spur!", "1;33"))
            self.strike(attacker, 0.6)

    def after_turn(self):
        """Quirks that trigger once a boss finishes acting."""
        if not (self.boss and self.alive):
            return
        if self.key == "Archmage Veyra" and random.random() < BUFF_CHANCE[self.phase_two]:
            kind, label = random.choice([("empower", "ATK"), ("def_up", "DEF")])
            self.fx[kind] = 2
            ui.say(ui.paint(f"  {self.name} weaves an arcane ward: {label} up for 2 turns!", "1;36"))
        if (self.key == "Seraph Emperor" and self.hp < self.max_hp
                and random.random() < HEAL_CHANCE[self.phase_two]):
            ui.say(ui.paint(f"  Holy light mends {self.name}.", "1;37"))
            self.heal(int(self.max_hp * HEAL_AMOUNT[self.phase_two]))

    def take(self, amount):
        lost = super().take(amount)
        if self.boss and self.alive and not self.phase_two and self.hp < self.max_hp * 0.5:
            self.enter_phase_two()
        return lost

    def enter_phase_two(self):
        self.phase_two = True
        self.atk = int(self.atk * 1.15)
        self.defense = int(self.defense * 1.15)
        self.chance += 0.10  # bleed, debuff, stun or crit
        if self.effect == "crit":
            self.crit = self.chance
        self.name = f"{self.key} [2ND PHASE]"
        ui.say(ui.paint(f"\n  >>> {self.key} {PHASE_LINES[self.key]} <<<", "1;" + self.color))
        print(art.aura(self.key, self.area))  # not logged, so it shows only once
        ui.pause()

    def strike(self, target, power=1.0, effect=None):
        if target.dodges():  # no damage and no on-hit effect
            return
        if "hidden" in target.fx:  # only reachable when no partner is standing
            power *= 0.5
            ui.say(f"  The veil softens the blow on {target.name}.")
        dealt = hit(self, target, power)
        if self.boss and self.key == "Dread Commander" and dealt and self.alive:
            ui.say(f"  {self.name} drains life from the wound.")
            self.heal(int(dealt * LIFESTEAL[self.phase_two]))
        if not target.alive:
            return
        if "bastion" in target.fx and self.alive:
            ui.say(f"  {target.name} counters!")
            target.hit(self, 0.9)
        if effect is None and random.random() < self.chance:
            effect = self.effect
        if effect == "bleed":
            target.add_bleed(self.get_atk())
        elif effect == "debuff":
            target.add_debuff()
        elif effect == "stun":
            target.add_stun()

    def act(self, champions):
        targets = [h for h in champions if h.alive and "hidden" not in h.fx]
        living = [h for h in champions if h.alive]
        if not living:
            return
        # the veil only redirects attacks while a partner can take them instead
        targets = targets or living
        target = random.choice(targets)
        if self.taunter and not self.taunter.alive:
            self.fx.pop("taunted", None)
        if "taunted" in self.fx and self.taunter in targets:
            target = self.taunter
        target = next((h for h in targets if "bastion" in h.fx), target)

        if self.boss:
            if self.charging:
                self.unleash([h for h in champions if h.alive] if BOSS_MOVES[self.key][2] else targets, target)
                return
            self.cooldown -= 1
            if self.cooldown <= 0 and random.random() < 0.65:
                self.charging = True
                move = BOSS_MOVES[self.key][0]
                ui.say(ui.yellow(ui.bold(f"  ... {self.name} begins charging {move}!")))
                return
        ui.say(f"  {self.name} attacks {target.name}.")
        self.strike(target)

    def unleash(self, targets, target):
        """The boss's big move, one turn after it starts charging."""
        name, power, everyone, effect = BOSS_MOVES[self.key]
        self.charging = False
        self.cooldown = 2
        ui.say(ui.red(ui.bold(f"  *** {self.name} unleashes {name}! ***")))
        for champion in targets if everyone else [target]:
            # area moves only apply their effect half the time
            applied = effect if not everyone or random.random() < 0.5 else None
            scale = 1.2
            if champion.fx.pop("hidden", None):
                scale = 0.6
                ui.say(f"  The blast catches {champion.name} and breaks the veil!")
            self.strike(champion, power * scale, applied)
            if name == "Shackling Blow" and champion.alive:
                champion.shift(-0.30)


def make_wave(wave):
    """Build the enemies for a wave, with random group size and stats."""
    area = (wave - 1) // 5
    section = SECTIONS[area]
    w = (wave - 1) * 1.25
    power = DIFFICULTY * AREA_POWER[area]
    total_hp = (700 + 120 * w) * power
    atk = (115 + 12 * w) * power
    defense, speed = 55 + 6 * w, 100 + 2.5 * w

    if wave % 5 == 0:
        bp = BOSS_POWER[area]
        stats = (total_hp * 1.9 * bp, atk * 1.2 * bp, defense * 1.1, speed * 1.3)
        return [Enemy(section[6], stats, section, boss=True)]

    # (name list, possible group sizes, attack multiplier, speed multiplier)
    weak, medium, elite = section[3], section[4], section[5]
    names, sizes, atk_mult, spd_mult = random.choice([
        (weak, [3, 4], 0.7, 1.05), (medium, [2, 3], 0.95, 1.0), (elite, [2], 1.15, 0.9)])
    count = 2 if wave == 1 else random.choice(sizes)
    foes = []
    for letter in "ABCD"[:count]:
        stats = (total_hp / count, atk * atk_mult, defense, speed * spd_mult)
        foes.append(Enemy(f"{random.choice(names)} {letter}", stats, section))
    return foes
