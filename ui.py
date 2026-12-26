"""All printing and input lives here."""
import os
import sys

os.system("")  # turns on ANSI colors in Windows terminals
COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if COLOR else text


def red(t): return paint(t, "31")
def green(t): return paint(t, "32")
def yellow(t): return paint(t, "33")
def cyan(t): return paint(t, "36")
def bold(t): return paint(t, "1")


LOG = []  # recent messages, shown again after the screen is redrawn


def say(text=""):
    print(text)
    LOG.append(str(text))


def divider(title=""):
    line = f"=== {title} " if title else ""
    say("\n" + bold(line + "=" * max(3, 56 - len(line))))


def bar(value, maximum, width=20):
    """A health bar that turns yellow, then red, as it empties."""
    filled = -(-width * value // maximum)  # round up
    color = green if value > maximum * 0.5 else yellow if value > maximum * 0.25 else red
    return "[" + color("#" * filled) + "-" * (width - filled) + "]"


def status_line(unit, name_width=22):
    mana = f"  MP {unit.mana}/{unit.max_mana}" if getattr(unit, "max_mana", 0) else ""
    if hasattr(unit, "ult"):
        mana += f"  ULT {int(unit.ult)}%"
    down = red("  (down)") if not unit.alive else ""
    return (f"{unit.name:<{name_width}} {bar(unit.hp, unit.max_hp)} "
            f"{unit.hp:>4}/{unit.max_hp:<4}{mana}{unit.status()}{down}")


def pause():
    input("  [Enter] ")


def menu(title, options, back=False):
    """Show numbered options. Returns the chosen index, or None for 'back'."""
    print(f"\n{title}")
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")
    if back:
        print("  0. Back")
    while True:
        choice = input("> ").strip()
        if back and choice == "0":
            return None
        if choice.isdecimal() and 1 <= int(choice) <= len(options):
            return int(choice) - 1
        print("  Type one of the numbers above.")
