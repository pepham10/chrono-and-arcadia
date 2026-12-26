"""The battle screen: health bars, the animated turn meter and the turn forecast."""
import sys
import time

import ui

WIDTH = 20  # characters in a turn meter
ANIMATE = ui.COLOR and "--fast" not in sys.argv


def clear():
    if ui.COLOR:  # only in a real terminal
        print("\033[2J\033[H", end="")


def advance(units):
    """Fill every meter until someone is full, and return who got there first."""
    def wait(u):
        return (1000 - u.gauge) / u.get_speed()
    actor = min(units, key=wait)
    passed = wait(actor)
    for u in units:
        u.gauge = min(1000, u.gauge + passed * u.get_speed())
    actor.gauge = 1000
    return actor


def forecast(units, actor, turns=5):
    """Who acts after this turn, if nothing changes anyone's meter or speed."""
    gauges = {u: 0 if u is actor else u.gauge for u in units}
    order = []
    for _ in range(turns):
        first = min(units, key=lambda u: (1000 - gauges[u]) / u.get_speed())
        passed = (1000 - gauges[first]) / first.get_speed()
        for u in units:
            gauges[u] += passed * u.get_speed()
        gauges[first] = 0
        order.append(first.name)
    return order


def row(unit, gauge, acting):
    """One line: name, health, then the turn meter."""
    paint = ui.cyan if unit.is_champion else ui.red
    name = paint(f"{unit.name:<22.22}")
    hp = f"{ui.bar(unit.hp, unit.max_hp, 10)} {unit.hp:>4}/{unit.max_hp:<4}"
    if not unit.alive:
        return f"{name} {hp} {ui.red('(down)')}"
    filled = int(gauge / 1000 * WIDTH)
    meter = paint(("=" * filled + ">")[:WIDTH]) + "." * max(0, WIDTH - filled - 1)
    mark = ui.yellow(" <<") if acting else ""
    return f"{name} {hp} |{meter}|{mark}"


def details(unit):
    """A second line for mana, speed and status effects."""
    mana = f"MP {unit.mana}/{unit.max_mana}  " if getattr(unit, "max_mana", 0) else ""
    return f"    SPD {int(unit.get_speed())}  {mana}{unit.status().strip()}"


def meters(units, gauges, actor):
    lines = []
    for unit in units:
        lines.append(row(unit, gauges.get(unit, 0), unit is actor))
        lines.append(details(unit))
    return lines


def show(title, champions, foes, before, actor, history):
    """Redraw the whole battle, sliding the meters up to the next turn."""
    history = list(history)  # copy before the headers get logged
    clear()
    ui.divider(title)
    if history:
        print("  Last turn:")
        for line in history[-10:]:
            print("  " + line.strip("\n"))
    ui.divider("TURN METER")

    units = foes + champions
    frames = 12 if ANIMATE else 1
    for frame in range(1, frames + 1):
        now = {u: before.get(u, 0) + (u.gauge - before.get(u, 0)) * frame / frames
               for u in units}
        lines = meters(units, now, actor if frame == frames else None)
        print("\n".join(lines), flush=True)
        if frame < frames:
            time.sleep(0.045)
            print(f"\033[{len(lines)}F", end="")  # jump back up and redraw

    living = [u for u in units if u.alive]
    print("\n  Then: " + " > ".join(n.split(" (")[0] for n in forecast(living, actor)))
