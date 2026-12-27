"""The five classes Chrono and Arcadia can take. To balance the game, start with the numbers here."""
import random

import ui
from units import Unit, hit


def pick(title, units):
    """Choose a unit from a list. Returns None if the player backs out."""
    if len(units) == 1 and not units[0].is_champion:  # allies: allow backing out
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

    ult = 0.0          # ultimate charge, 0 to 100. Carries over between waves.
    charge_rate = 0.41 # how fast this class charges
    was_countered = False
    attacked = False   # did this turn's action damage anything?

    def gain(self, amount):
        """Charge the ultimate, with some luck. No charging during a transformation."""
        if not self.alive or "tempest" in self.fx or "bastion" in self.fx:
            return
        before = self.ult
        self.ult = min(100, self.ult + amount * self.charge_rate * random.uniform(0.6, 1.4))
        if before < 100 <= self.ult:
            ui.say(ui.yellow(ui.bold(f"  * {self.name}'s ultimate is READY! *")))

    def take(self, amount):
        lost = super().take(amount)
        if lost:
            self.gain(3)
        return lost

    def use_ultimate(self, foes, allies):
        if self.ult < 100:
            ui.warn(f"Ultimate is not ready: {int(self.ult)}% charged.")
            return False
        ui.say(ui.yellow(ui.bold(f"  *** {self.name}: {self.ultimate_name}! ***")))
        if not self.ultimate(foes, allies):
            return False
        self.ult = 0
        return True

    def passive(self, target):
        """Runs after a damaging action on a target that survived."""

    scales_text = ""     # extra scaling note for the class card
    lifesteal = 0.0      # chance that a hit heals this champion
    shield_chance = 0.0  # chance that a hit gives a short shield

    def hit(self, target, power=1.0, extra_crit=0.0):
        """A hit that can trigger lifesteal or a shield."""
        if not self.alive:  # a counterattack can drop someone mid-combo
            return
        self.attacked = True
        dealt = hit(self, target, power, extra_crit)
        target.react(self)
        if not self.alive:
            return
        if self.alive and self.hp < self.max_hp and random.random() < self.lifesteal:
            ui.say(ui.green("  Lifesteal!"))
            self.heal(max(1, int(dealt * 0.4)))
        if random.random() < self.shield_chance:
            amount = int(self.max_hp * 0.10)
            if amount > self.shield:
                self.add_shield(amount, 2)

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
        for name, desc, cooldown, cost, method in self.specials:
            wait = self.cooldowns.get(method, 0)
            price = f" ({cost} mana)" if cost else ""
            state = ""
            if wait:
                state = ui.red(f"  NOT READY: {wait} more turn(s)")
            elif cost > self.mana:
                state = ui.red(f"  NOT ENOUGH MANA ({self.mana}/{cost})")
            labels.append(f"{ui.bold(name)}{price}{state}\n{ui.highlight(ui.wrap(desc))}")
        index = ui.menu("Specials", labels, back=True)
        if index is None:
            return False
        _, _, cooldown, cost, method = self.specials[index]
        name = self.specials[index][0]
        if self.cooldowns.get(method, 0):
            ui.warn(f"{name} is on cooldown: ready in {self.cooldowns[method]} turn(s).")
            return False
        if cost > self.mana:
            ui.warn(f"Not enough mana: {name} needs {cost}, you have {self.mana}.")
            return False
        if not getattr(self, method)(foes, allies):
            return False
        self.mana -= cost
        self.cooldowns[method] = cooldown + 1
        return True


class Piercer(Champion):
    title = "Piercer"
    scales_text = "Lifesteal from damage dealt."
    role = "Damage. Crits and delays."
    passive_text = "20% chance to crit (double damage). Each hit has a 25% chance to lifesteal (heal 40% of the damage)."
    base = (890, 215, 85, 125)
    lifesteal = 0.25
    specials = [("Twin Guns", "Two shots (95% each) at any targets, +25% crit. Each delays its target 10%.", 3, 0, "twin"),
                ("Deadeye", "Spend this turn aiming; next turn fire a 220% shot, +35% crit. A stun breaks the aim.", 4, 0, "aim")]

    ultimate_name = "Dead Man's Mark"
    ultimate_desc = "A 260% shot (+30% crit) that delays 30% and marks the target: it takes +40% damage from all sources for 4 of its turns."

    def ultimate(self, foes, allies):
        target = pick("Mark who?", foes)
        if target is None:
            return False
        target.fx["mark"] = 4
        ui.say(f"  {target.name} is marked for death.")
        self.hit(target, 2.6, 0.30)
        if target.alive:
            target.shift(-0.30)
        return True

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
            if target.alive:
                target.shift(-0.10)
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
    scales_text = "Bleed deals 18-28% of your ATK per turn. Lifesteal from damage dealt."
    role = "Damage. Speed and bleed."
    passive_text = "Attacks have a 25% chance to bleed. Each hit has a 30% chance to lifesteal (heal 40% of the damage)."
    base = (1260, 232, 110, 150)
    lifesteal = 0.30
    specials = [("Crescent Slash", "Hit all enemies (80% each), 55% chance to bleed each.", 3, 0, "slash"),
                ("Shadow Veil", "Hide for 1-2 turns: single attacks can't pick you (half damage if you're alone); charged area moves do half and reveal you. Your next attack or Slash ambushes (+60%) and ends it.", 4, 0, "veil")]

    def __init__(self, who):
        super().__init__(self.base, who)

    ultimate_name = "Crimson Tempest"
    ultimate_desc = "For your next 4 turns: +60% speed, 35% evasion, +25% damage, 60% extra bleed chance per hit. Your turn meter jumps 50%."

    def ultimate(self, foes, allies):
        self.fx["tempest"] = 4
        self.shift(0.5)
        return True

    def hit(self, target, power=1.0, extra_crit=0.0):
        super().hit(target, power, extra_crit)
        if "tempest" in self.fx and target.alive and random.random() < 0.6:
            target.add_bleed(self.get_atk())

    def passive(self, target):
        if random.random() < 0.25:
            target.add_bleed(self.get_atk())

    def attack(self, foes, allies):
        target = pick("Attack who?", foes)
        if target is None:
            return False
        self.strike(target, self.ambush())
        return True

    def ambush(self):
        if self.fx.pop("hidden", None):
            ui.say(f"  {self.name} strikes from the veil: ambush!")
            return 1.6
        return 1.0

    def slash(self, foes, allies):
        bonus = self.ambush()
        for foe in list(foes):
            self.hit(foe, 0.8 * bonus)
            if foe.alive and random.random() < 0.55:
                foe.add_bleed(self.get_atk())
        return True

    def veil(self, foes, allies):
        self.fx["hidden"] = random.randint(1, 2)
        ui.say(f"  {self.name} melts into the shadows.")
        return True


class DarkKnight(Champion):
    title = "Dark Knight"
    scales_text = "Counters from ATK. Shields from your max HP."
    role = "Tank. Control and protection."
    passive_text = "Attacks have a 12% chance to stun. Each hit has a 35% chance to shield you (10% of max HP, 2 turns)."
    base = (1240, 143, 200, 95)
    shield_chance = 0.35
    def_boost = 1.5
    specials = [("Skull Crush", "160% damage, delays 20%, and stuns (always; 50% on bosses). A stun breaks boss charges.", 3, 0, "crush"),
                ("Challenge", "Each enemy has an 80% chance (bosses 60%) to target you for 2 turns; area moves still hit both. You get +50% DEF for 3 turns.", 4, 0, "challenge")]

    def __init__(self, who):
        super().__init__(self.base, who)

    ultimate_name = "Last Bastion"
    ultimate_desc = "For 3 turns: take half damage, draw single attacks and counter every hit (unless stunned). Both get a shield (25% of your max HP)."

    def ultimate(self, foes, allies):
        self.fx["bastion"] = 3
        for ally in (a for a in allies if a.alive):
            ally.add_shield(int(self.max_hp * 0.25), 3)
        ui.say("  An iron wall rises around the duo.")
        return True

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
    scales_text = "Shields from your max HP."
    role = "Magic. Area damage and weakening."
    passive_text = "Attacks have a 20% chance to debuff (ATK -30% or DEF -40%). Each hit has a 35% chance to shield you. Regains 12-22 mana a turn."
    base = (1180, 320, 105, 110)
    shield_chance = 0.25
    max_mana = 200
    specials = [("Lightning", "160% damage, 70% chance to debuff, delays 25%.", 1, 45, "lightning"),
                ("Radiance", "85% damage to all enemies; your passive can debuff each.", 2, 80, "radiance")]

    def __init__(self, who):
        super().__init__(self.base, who)

    ultimate_name = "Void Collapse"
    ultimate_desc = "170% damage to all, ATK and DEF down for 3 turns, delays 40% and cancels boss charges."

    def ultimate(self, foes, allies):
        for foe in list(foes):
            self.hit(foe, 1.7)
            if not foe.alive:
                continue
            foe.fx["atk_down"] = foe.fx["def_down"] = 3
            foe.shift(-0.40)
            if foe.charging:
                foe.charging = False
                ui.say(f"  {foe.name}'s charge is broken!")
        return True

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
    scales_text = "Heals and shields from your max HP (Miracle's heal and revive use the target's max HP)."
    role = "Support. Healing and shields."
    passive_text = "25% chance each turn to mend the most hurt champion. Regains 12-22 mana a turn."
    base = (1400, 120, 75, 115)
    heal_power = 0.75  # scales every heal and shield
    max_mana = 220
    specials = [("Bless", "Heal one champion (about 10-14% of your max HP). On your partner, also moves them 15% up the meter.", 1, 40, "bless"),
                ("Aegis", "Shield both champions (about 6-8% of your max HP) for 2-5 turns.", 2, 70, "aegis")]

    def __init__(self, who):
        super().__init__(self.base, who)

    ultimate_name = "Miracle"
    ultimate_desc = "Revive a fallen partner at 40% HP, heal the living 45-60%, cleanse bleed, stun and debuffs, and shield both for 3 turns."

    def ultimate(self, foes, allies):
        for ally in allies:
            if not ally.alive:
                ally.hp = int(ally.max_hp * 0.4)
                ally.gauge = 0
                ui.say(f"  {ally.name} rises again!")
            else:
                ally.heal(int(ally.max_hp * random.uniform(0.45, 0.60)))
            ally.bleeds.clear()
            for bad in ("stun", "atk_down", "def_down"):
                ally.fx.pop(bad, None)
            ally.add_shield(int(self.max_hp * 0.15), 3)
        return True

    def bless(self, foes, allies):
        target = pick("Bless who?", [a for a in allies if a.alive])
        if target is None:
            return False
        target.heal(int(self.max_hp * random.uniform(0.145, 0.195) * self.heal_power))
        if target is not self and foes:  # no meter at camp
            target.shift(0.15)
        return True

    def aegis(self, foes, allies):
        turns = random.randint(2, 5)
        for ally in (a for a in allies if a.alive):
            ally.add_shield(int(self.max_hp * random.uniform(0.08, 0.11) * self.heal_power), turns)
        return True

    def mend(self, allies):
        hurt = [a for a in allies if a.alive and a.hp < a.max_hp]
        if hurt and random.random() < 0.25:
            ui.say(ui.green("  Divine grace!"))
            target = min(hurt, key=lambda a: a.hp / a.max_hp)
            target.heal(int(self.max_hp * random.uniform(0.035, 0.065) * self.heal_power))


CLASSES = [Piercer, Blade, DarkKnight, Warlock, Divine]
