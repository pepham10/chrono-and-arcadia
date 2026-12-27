"""The base class shared by champions and enemies, plus damage and status effects."""
import random

import ui

NAMES = {"atk_down": "ATK down", "def_down": "DEF down", "atk_up": "ATK x2",
         "def_up": "DEF up", "haste": "Haste", "stun": "Stunned",
         "shield": "Shield", "hidden": "Hidden", "taunted": "Taunted", "guard": "Guarding", "tempest": "TEMPEST", "bastion": "BASTION",
         "mark": "Marked", "empower": "Empowered"}


class Unit:
    def __init__(self, name, hp, atk, defense, speed):
        self.name = name
        self.max_hp = self.hp = hp
        self.atk, self.defense, self.speed = atk, defense, speed
        self.crit = 0.0
        self.gauge = 0.0
        self.shield = 0
        self.fx = {}      # effect name -> turns left
        self.bleeds = []  # each entry is [damage, turns left]

    def shift(self, amount):
        """Move the turn meter: 0.25 is a quarter forward, -0.25 a quarter back."""
        self.gauge = max(0, min(999, self.gauge + amount * 1000))
        way = "surges forward" if amount > 0 else "is delayed: pushed back"
        ui.say(f"  {self.name} {way} {abs(int(amount * 100))}% on the turn meter.")

    evasion = 0.35  # chance to dodge a hit, only during Crimson Tempest

    def dodges(self):
        if "tempest" in self.fx and random.random() < self.evasion:
            ui.say(ui.paint(f"  {self.name} EVADES the blow!", "1;36"))
            return True
        return False

    def react(self, attacker):
        """Runs after a champion's hit. Only some bosses do anything."""

    @property
    def alive(self):
        return self.hp > 0

    def get_atk(self):
        value = self.atk
        if "atk_up" in self.fx:
            value *= 2
        if "atk_down" in self.fx:
            value *= 0.7
        if "tempest" in self.fx or "empower" in self.fx:
            value *= 1.25
        return value

    def get_def(self):
        value = self.defense
        if "def_up" in self.fx:
            value *= self.def_boost
        if "def_down" in self.fx:
            value *= 0.6
        return value

    def get_speed(self):
        value = self.speed * (1.4 if "haste" in self.fx else 1)
        return value * (1.6 if "tempest" in self.fx else 1)

    def_boost = 2.0

    def take(self, amount):
        """Apply damage, using up any shield first."""
        if "guard" in self.fx:
            amount = int(amount * 0.6)
        if "bastion" in self.fx:
            amount = int(amount * 0.5)
        if "mark" in self.fx:
            amount = int(amount * 1.4)
        blocked = min(self.shield, amount)
        self.shield -= blocked
        if self.shield <= 0:
            self.fx.pop("shield", None)
        lost = min(self.hp, amount - blocked)
        self.hp -= lost
        note = f" ({blocked} blocked by shield)" if blocked else ""
        ui.say(f"  {self.name} takes {ui.red(amount - blocked)} damage{note}.")
        if not self.alive:
            ui.say(ui.bold(f"  {self.name} falls!"))
            self.clear()
        return lost

    def heal(self, amount):
        gained = min(amount, self.max_hp - self.hp)
        self.hp += gained
        ui.say(f"  {self.name} recovers {ui.green(gained)} HP.")

    def clear(self):
        self.fx.clear()
        self.bleeds.clear()
        self.shield = 0

    def add_bleed(self, source_atk):
        damage = int(source_atk * random.uniform(0.18, 0.28))
        turns = random.randint(2, 5)
        self.bleeds.append([damage, turns])
        ui.say(f"  {self.name} is bleeding ({damage} per turn, {turns} turns).")

    def add_debuff(self):
        kind = random.choice(["atk_down", "def_down"])
        turns = self.fx[kind] = random.randint(2, 3)
        cut = "30% less damage dealt" if kind == "atk_down" else "defense cut 40%"
        ui.say(f"  {self.name} suffers {NAMES[kind]} ({cut}, {turns} turns).")

    def add_stun(self):
        if "steady" in self.fx:
            ui.say(f"  {self.name} just recovered and resists the stun.")
            return
        self.fx["stun"] = 1
        ui.say(f"  {self.name} is stunned and will lose a turn!")

    def add_shield(self, amount, turns):
        """A weaker shield never replaces a stronger one."""
        self.shield = max(self.shield, amount)
        self.fx["shield"] = max(self.fx.get("shield", 0), turns)
        ui.say(f"  {self.name} gains a {amount} shield for {turns} turns.")

    def tick_bleeds(self):
        if not self.bleeds:
            return
        total = sum(b[0] for b in self.bleeds)
        for bleed in self.bleeds:
            bleed[1] -= 1
        self.bleeds = [b for b in self.bleeds if b[1] > 0]
        ui.say(f"  {self.name} bleeds.")
        self.take(total)

    def end_turn(self, active):
        """Count down only the effects that were already on at the turn's start."""
        for name in active:
            if name in self.fx:
                self.fx[name] -= 1
                if self.fx[name] <= 0:
                    del self.fx[name]
                    if name == "shield":
                        self.shield = 0

    def status(self):
        tags = [f"{NAMES[n]} {t}t" for n, t in self.fx.items() if n in NAMES and n != "shield"]
        if self.shield:
            tags.append(f"Shield {self.shield} {self.fx.get('shield', 1)}t")
        if self.bleeds:
            total = sum(x[0] for x in self.bleeds)
            tags.append(f"Bleed x{len(self.bleeds)} ({total}/turn)")
        return f" [{', '.join(tags)}]" if tags else ""


def hit(attacker, target, power=1.0, extra_crit=0.0):
    """One damaging hit. Defense reduces it; 300 defense halves it."""
    damage = attacker.get_atk() * power * random.uniform(0.85, 1.15)
    damage *= 300 / (300 + target.get_def())
    if random.random() < attacker.crit + extra_crit:
        damage *= 2 if attacker.is_champion else 1.75
        ui.say(ui.yellow("  Critical hit!"))
    return target.take(max(1, int(damage)))
