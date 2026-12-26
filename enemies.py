"""Enemy waves and bosses. The difficulty knobs are at the top."""
import random

import ui
from units import Unit, hit

DIFFICULTY = 1.0                    # multiplies everything below
AREA_POWER = [1.63, 1.49, 1.33, 1.31]   # enemy strength in each area

# (area name, effect on hit, chance, weak enemies, medium, elite, boss)
SECTIONS = [
    ("Bone Fields", "bleed", 0.16,
     ["Rattler", "Skeleton Grunt"], ["Skeleton Archer", "Skeleton Swordsman"],
     ["Death Knight", "Bone Golem"], "Bone Colossus"),
    ("Magic Academy", "debuff", 0.18,
     ["Apprentice", "Familiar"], ["Pyromancer", "Frost Adept"],
     ["Battle Professor", "Arcane Construct"], "Archmage Veyra"),
    ("Dark Order", "stun", 0.12,
     ["Cultist", "Shade"], ["Dark Acolyte", "Night Assassin"],
     ["Order Enforcer", "Void Priest"], "Dread Commander"),
    ("Holy Empire", "crit", 0.18,
     ["Squire", "Zealot"], ["Crusader", "Imperial Archer"],
     ["Paladin", "Inquisitor"], "Seraph Emperor"),
]

# boss name -> (move name, damage, hits everyone?, extra effect)
BOSS_MOVES = {
    "Bone Colossus": ("Marrow Storm", 0.9, True, "bleed"),
    "Archmage Veyra": ("Arcane Nova", 1.0, True, "debuff"),
    "Dread Commander": ("Shackling Blow", 1.5, False, "stun"),
    "Seraph Emperor": ("Judgement", 1.1, True, None),
}


class Enemy(Unit):
    is_champion = False

    def __init__(self, name, stats, section, boss=False):
        super().__init__(name, *[int(s * random.uniform(0.92, 1.08)) for s in stats])
        self.boss = boss
        _, self.effect, self.chance, *_ = section
        if self.effect == "crit":
            self.crit = self.chance
        self.cooldown = 1
        self.taunter = None
        self.healed = False
        self.enraged = False

    def strike(self, target, power=1.0, effect=None):
        hit(self, target, power)
        if not target.alive:
            return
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
        if not targets:
            ui.say(f"  {self.name} can't find anyone to hit.")
            return
        target = random.choice(targets)
        if "taunted" in self.fx and self.taunter in targets:
            target = self.taunter

        if self.boss:
            if not self.enraged and self.hp < self.max_hp * 0.5:
                self.enraged = True
                self.atk = int(self.atk * 1.15)
                ui.say(ui.red(ui.bold(f"  !! {self.name} is ENRAGED !!")))
            if self.name == "Seraph Emperor" and not self.healed and self.hp < self.max_hp * 0.35:
                self.healed = True
                ui.say(ui.yellow(f"  {self.name} calls on Divine Mercy!"))
                self.heal(int(self.max_hp * 0.15))
                return
            self.cooldown -= 1
            if self.cooldown <= 0 and random.random() < 0.6:
                name, power, everyone, effect = BOSS_MOVES[self.name]
                self.cooldown = 3
                ui.say(ui.red(ui.bold(f"  *** {self.name} uses {name}! ***")))
                for champion in targets if everyone else [target]:
                    # area moves only apply their effect half the time
                    applied = effect if not everyone or random.random() < 0.5 else None
                    self.strike(champion, power, applied)
                    if name == "Shackling Blow" and champion.alive:
                        champion.shift(-0.30)
                return
        ui.say(f"  {self.name} attacks {target.name}.")
        self.strike(target)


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
        stats = (total_hp * 1.9, atk * 1.2, defense * 1.1, speed * 1.3)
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
