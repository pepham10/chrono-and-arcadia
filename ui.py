"""All printing and input lives here."""
import os
import re
import sys
import textwrap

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


# keyword -> color, so status effects stand out in fast-moving text
KEYWORDS = [(r"bleed\w*", "31;1"), (r"stun\w*", "35;1"),
            (r"delay\w*|pushed back|surges forward", "33;1"), (r"mana|MP", "34;1"),
            (r"shield\w*|ward|guard\w*|braces|veil\w*", "36;1"),
            (r"ATK down|DEF down|debuff\w*|taunt\w*|mark\w*", "35;1"),
            (r"recovers|heal\w*|lifesteal|rises again|cleanse\w*", "32;1"),
            (r"revive\w*|charg\w*|ready|cooldown|crit\w*|counter\w*", "33;1")]
PATTERN = re.compile("|".join(rf"\b({word})\b" for word, _ in KEYWORDS), re.IGNORECASE)


def highlight(text):
    """Color the keywords in any part of the text that isn't already colored."""
    if not COLOR:
        return text
    parts = re.split(r"(\033\[[0-9;]*m)", str(text))
    colored = False
    for i, part in enumerate(parts):
        if i % 2:
            colored = part != "\033[0m"
        elif not colored:
            parts[i] = PATTERN.sub(lambda m: paint(m[0], KEYWORDS[m.lastindex - 1][1]), part)
    return "".join(parts)


def warn(text):
    """For anything that stops an action from happening."""
    say(paint(f"  !!! {text} !!!", "31;1"))


def wrap(text, indent=7):
    return textwrap.fill(text, 76, initial_indent=" " * indent, subsequent_indent=" " * indent)


def say(text=""):
    print(highlight(text))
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
        print(highlight(f"  {i}. {option}"))
    if back:
        print("  0. Back")
    while True:
        choice = input("> ").strip()
        if back and choice == "0":
            return None
        if choice.isdecimal() and 1 <= int(choice) <= len(options):
            return int(choice) - 1
        warn("Type one of the numbers above.")
