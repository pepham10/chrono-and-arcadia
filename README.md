# Chrono & Arcadia

A turn-based RPG that runs entirely in your terminal. Choose classes for Chrono and Arcadia, survive 20 waves, and beat the boss waiting at every fifth one.

## Run it

Needs Python 3.8 or newer. No other dependencies.

```bash
python main.py      # use python3 on macOS/Linux
```

Type a number and press Enter. Ctrl+C quits (there is no saving).

## Classes

| Class | Role | Passive | Special moves |
|---|---|---|---|
| Piercer | Deadly gunslinger | Crits, lifesteal | Twin Guns, Deadeye |
| Blade | Swift swordmaster | Bleed, lifesteal | Crescent Slash, Shadow Veil |
| Dark Knight | Armored vanguard | Stun, wards | Skull Crush, Challenge |
| Warlock | Dark spellcaster (mana) | Debuff, wards | Lightning, Radiance |
| Divine | Holy healer (mana) | Mends allies | Bless, Aegis |

## The campaign

| Waves | Area | Enemy trait | Boss |
|---|---|---|---|
| 1-5 | Bone Fields | Bleed | Bone Colossus |
| 6-10 | Magic Academy | Debuffs | Archmage Veyra |
| 11-15 | Dark Order | Stun | Dread Commander |
| 16-20 | Holy Empire | Crits | Seraph Emperor |

- HP and mana carry over between waves. Heal at camp.
- A fallen champion gets back up with 25% HP when the wave is won. Mid-fight, use a Phoenix Down.
- Beating a boss restores 50% HP to both (even if fallen) and all mana.
- Each boss enters a second phase at half health, and each has its own quirk to work around.
- You can only carry a few of each item.
- Chrono and Arcadia share one bag and one gold pouch.
- The shop always stocks at least one healing potion.
- Too easy or too hard? Change `DIFFICULTY` at the top of `enemies.py`.
- Run it from the project folder, in a terminal at least 80 columns wide.

## Ultimates

Each champion charges an ultimate by taking turns, dealing and taking damage, and clearing waves. The charge carries over between waves, so you can save it for a boss.

| Class | Ultimate |
|---|---|
| Piercer | Dead Man's Mark: a huge shot, then the target takes +40% damage |
| Blade | Crimson Tempest: faster, evasive, more damage and heavy bleeding |
| Dark Knight | Last Bastion: a wall that draws attacks and counters them |
| Warlock | Void Collapse: blasts, delays and weakens every enemy |
| Divine | Miracle: revives, heals, cleanses and shields the duo |

## Battle rules

- Key words such as bleed, stun, delay and mana are color highlighted.
- Charged area moves hit a veiled Blade for half damage and break the veil.
- A veiled Blade who is the last one standing can still be hit, for half damage.
- After losing a turn to a stun, a unit resists the next one for a turn.
- A revived champion starts with an empty turn meter.
- A weaker shield never replaces a stronger one.

## Boss charges

Bosses spend a turn charging their big move before unleashing it. Use that window: push them back on the meter, stun them to break the charge, shield up, or Guard.

## The turn meter

Every unit's meter fills at its speed, and the first one to fill acts. Watch the meters to predict who is next. Some moves change it:

- Lightning, Skull Crush and the Dread Commander's Shackling Blow push a target back.
- Bless moves your ally forward.
- Haste Draught makes a meter fill faster.

Run `python main.py --fast` to turn off the meter animation.
