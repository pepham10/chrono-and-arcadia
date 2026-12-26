"""The battle screen: health bars, and the animated turn meter."""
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


def row(unit, gauge, acting, width):
    """One line: name, health, then the turn meter."""
    def paint(text):  # champions are cyan, enemies wear their area's color
        return ui.paint(text, "36" if unit.is_champion else unit.color)

    name = paint(f"{unit.name:<{width}}")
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
    ult = ""
    if unit.is_champion:
        ult = ui.yellow("ULT READY  ") if unit.ult >= 100 else f"ULT {int(unit.ult)}%  "
    return f"    SPD {int(unit.get_speed())}  {ult}{mana}{unit.status().strip()}"


def meters(units, gauges, actor):
    lines = []
    width = max(22, max(len(u.name) for u in units))
    for unit in units:
        lines.append(row(unit, gauges.get(unit, 0), unit is actor, width))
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
            print(ui.highlight("  " + line.strip("\n")))
    ui.divider("TURN METER")

    units = foes + champions
    frames = 12 if ANIMATE else 1
    for frame in range(1, frames + 1):
        now = {u: before.get(u, 0) + (u.gauge - before.get(u, 0)) * frame / frames
               for u in units}
        lines = meters(units, now, actor if frame == frames else None)
        print(ui.highlight("\n".join(lines)), flush=True)
        if frame < frames:
            time.sleep(0.045)
            print(f"\033[{len(lines)}F", end="")  # jump back up and redraw
