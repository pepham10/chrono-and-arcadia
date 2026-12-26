"""The five classes Chrono and Arcadia can take. To balance the game, start with the numbers here."""
import random

import ui
from units import Unit, hit


def pick(title, units):
    """Choose a unit from a list. Returns None if the player backs out."""
    if len(units) == 1:
        return units[0]
    labels = [f"{u.name}  {u.hp}/{u.max_hp} HP{u.status()}" for u in units]
    index = ui.menu(title, labels, back=True)
    return None if index is None else units[index]


class Champion(Unit):
    is_champion = True
    max_mana = 0
    specials = []  # (name, description, cooldown, mana cost, method name)

    def __init__(self, stats, who):
        super().__init__(f"{who} ({self.title})", *stats)
        self.mana = self.max_mana
        self.cooldowns = {}

    def passive(self, target):
        """Runs after a damaging action on a target that survived."""

    lifesteal = 0.0      # chance that a hit heals this champion
    shield_chance = 0.0  # chance that a hit gives a short shield

    def hit(self, target, power=1.0, extra_crit=0.0):
        """A hit that can trigger lifesteal or a shield."""
        dealt = hit(self, target, power, extra_crit)
        if self.alive and self.hp < self.max_hp and random.random() < self.lifesteal:
            ui.say(ui.green("  Lifesteal!"))
            self.heal(max(1, int(dealt * 0.4)))
        if random.random() < self.shield_chance:
            amount = int(self.max_hp * 0.10)
            if amount > self.shield:
                self.shield = amount
                self.fx["shield"] = 2
                ui.say(f"  {self.name} gains a {amount} ward.")

    def strike(self, target, power=1.0, extra_crit=0.0):
        self.hit(target, power, extra_crit)
        if target.alive:
            self.passive(target)

    def attack(self, foes, allies):
        target = pick("Attack who?", foes)
        if target is None:
            return False
        self.strike(target)
        return True

    def use_special(self, foes, allies):
        labels = []
        for name, desc, _, cost, method in self.specials:
            wait = self.cooldowns.get(method, 0)
            extra = f", {cost} mana" if cost else ""
            state = ui.red(f" (ready in {wait})") if wait else ""
            labels.append(f"{name}: {desc}{extra}{state}")
        index = ui.menu("Special moves", labels, back=True)
        if index is None:
            return False
        _, _, cooldown, cost, method = self.specials[index]
        if self.cooldowns.get(method, 0) or cost > self.mana:
            ui.say("  Not ready (cooldown or mana).")
            return False
        if not getattr(self, method)(foes, allies):
            return False
        self.mana -= cost
        self.cooldowns[method] = cooldown + 1
        return True


class Piercer(Champion):
    title = "Piercer"
    blurb = "Deadly gunslinger. 20% crit for double damage, plus lifesteal."
    base = (900, 210, 85, 125)
    lifesteal = 0.25
    specials = [("Twin Guns", "Two shots with +25% crit", 3, 0, "twin"),
                ("Deadeye", "Take aim, then fire a devastating shot next turn", 4, 0, "aim")]

    def __init__(self, who):
        self.aiming = False
        super().__init__(self.base, who)
        self.crit = 0.20

    def clear(self):
        super().clear()
        self.aiming = False

    def twin(self, foes, allies):
        first = pick("First shot?", foes)
        second = pick("Second shot?", foes) if first else None
        if second is None:
            return False
        for target in (first, second):
            if not target.alive:  # don't waste the shot
                living = [f for f in foes if f.alive]
                if not living:
                    break
                target = random.choice(living)
            self.strike(target, 0.95, 0.25)
        return True

    def aim(self, foes, allies):
        self.aiming = True
        ui.say(f"  {self.name} takes aim...")
        return True

    def fire(self, foes):
        self.aiming = False
        target = pick("Deadeye target?", foes) or foes[0]
        self.strike(target, 2.2, 0.35)


class Blade(Champion):
    title = "Blade"
    blurb = "Swift swordmaster. 25% bleed on attack, plus lifesteal."
    base = (1060, 195, 105, 150)
    lifesteal = 0.25
    specials = [("Crescent Slash", "Strike all enemies, 55% bleed", 3, 0, "slash"),
                ("Shadow Veil", "Vanish for 1-2 turns and ambush from the shadows", 4, 0, "veil")]

    def __init__(self, who):
        super().__init__(self.base, who)

    def passive(self, target):
        if random.random() < 0.25:
            target.add_bleed(self.get_atk())

    def attack(self, foes, allies):
        target = pick("Attack who?", foes)
        if target is None:
            return False
        self.strike(target, 1.6 if "hidden" in self.fx else 1.0)
        return True

    def slash(self, foes, allies):
        for foe in list(foes):
            self.hit(foe, 0.8)
            if foe.alive and random.random() < 0.55:
                foe.add_bleed(self.get_atk())
        return True

    def veil(self, foes, allies):
        self.fx["hidden"] = random.randint(1, 2)
        ui.say(f"  {self.name} melts into the shadows.")
        return True


class DarkKnight(Champion):
    title = "Dark Knight"
    blurb = "Armored vanguard. 12% stun on attack, plus protective wards."
    base = (1200, 155, 200, 95)
    shield_chance = 0.35
    def_boost = 1.5
    specials = [("Skull Crush", "Delays and stuns (50% vs. bosses)", 3, 0, "crush"),
                ("Challenge", "Taunt enemies and gain +50% DEF", 4, 0, "challenge")]

    def __init__(self, who):
        super().__init__(self.base, who)

    def passive(self, target):
        if random.random() < 0.12:
            target.add_stun()

    def crush(self, foes, allies):
        target = pick("Crush who?", foes)
        if target is None:
            return False
        self.hit(target, 1.6)
        if target.alive:
            target.shift(-0.25)
        if target.alive:
            target.shift(-0.20)
        if target.alive and (not target.boss or random.random() < 0.5):
            target.add_stun()
        return True

    def challenge(self, foes, allies):
        self.fx["def_up"] = 3
        ui.say(f"  {self.name} roars a challenge!")
        for foe in foes:
            if random.random() < (0.6 if foe.boss else 0.8):
                foe.fx["taunted"] = 2
                foe.taunter = self
                ui.say(f"  {foe.name} is taunted.")
            else:
                ui.say(f"  {foe.name} ignores it.")
        return True


class Warlock(Champion):
    title = "Warlock"
    blurb = "Dark spellcaster (mana). 20% debuff, plus protective wards."
    base = (1150, 290, 105, 110)
    shield_chance = 0.25
    max_mana = 200
    specials = [("Lightning", "Bolt: 70% debuff, delays target", 1, 45, "lightning"),
                ("Radiance", "Sear all enemies with light", 2, 80, "radiance")]

    def __init__(self, who):
        super().__init__(self.base, who)

    def passive(self, target):
        if random.random() < 0.20:
            target.add_debuff()

    def lightning(self, foes, allies):
        target = pick("Strike who?", foes)
        if target is None:
            return False
        self.hit(target, 1.6)
        if target.alive and random.random() < 0.70:
            target.add_debuff()
        return True

    def radiance(self, foes, allies):
        for foe in list(foes):
            self.strike(foe, 0.85)
        return True


class Divine(Champion):
    title = "Divine"
    blurb = "Holy healer (mana). 25% chance each turn to mend an ally."
    base = (1400, 120, 75, 115)
    heal_power = 0.86  # scales every heal and shield
    max_mana = 220
    specials = [("Bless", "Heal; an ally also acts sooner", 1, 40, "bless"),
                ("Aegis", "Shield the duo for 2-5 turns", 2, 70, "aegis")]

    def __init__(self, who):
        super().__init__(self.base, who)

    def bless(self, foes, allies):
        target = pick("Bless who?", [a for a in allies if a.alive])
        if target is None:
            return False
        target.heal(int(self.max_hp * random.uniform(0.145, 0.195) * self.heal_power))
        if target is not self:
            target.shift(0.15)
        return True

    def aegis(self, foes, allies):
        turns = random.randint(2, 5)
        for ally in (a for a in allies if a.alive):
            ally.shield = int(self.max_hp * random.uniform(0.08, 0.11) * self.heal_power)
            ally.fx["shield"] = turns
            ui.say(f"  {ally.name} gains a {ally.shield} shield.")
        return True

    def mend(self, allies):
        hurt = [a for a in allies if a.alive and a.hp < a.max_hp]
        if hurt and random.random() < 0.25:
            ui.say(ui.green("  Divine grace!"))
            target = min(hurt, key=lambda a: a.hp / a.max_hp)
            target.heal(int(self.max_hp * random.uniform(0.035, 0.065) * self.heal_power))


CLASSES = [Piercer, Blade, DarkKnight, Warlock, Divine]
