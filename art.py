"""ASCII art. In boss art, text inside {braces} is drawn in the second color."""
import re

import ui

# (primary, secondary) color for each area
COLORS = [("31", "1;32"),  # Bone Fields: red, soulfire green
          ("34", "1;36"),  # Magic Academy: blue, cyan
          ("35", "1;31"),  # Dark Order: purple, blood red
          ("33", "1;37")]  # Holy Empire: gold, white

MOBS = [
    r"""
         .-''''-.
        /  _  _  \          /|
       |  (@)(@)  |        / |
       |    /\    |       /  /
        \ |||||| /       /  /
      ___'------'___    /  /
     /  _ |=||=| _  \__/__/_
    /_/ | |=||=| | \__[____]
   (m)  |_|=||=|_|    (m)
         /_/  \_\
       _/_/    \_\_
""",
    r"""
          .    /^\       *        (@)    .
       *      / . \               -||-
             /  *  \      .        ||
            /_______\              ||
       ___.'_________'.___         ||
            ( o   o )        ______||
         .   \  ~  /        /  /  /||
          __.-'---'-.__    /__/__/_||
         /  /|  *  |\  \___/       ||
        /__/ | *** | \__\          ||
            /___|___\              ||
""",
    r"""
               _.---._
             .'  ___  '.
            /  .'   '.  \          |
           |  /  o o  \  |        /_\
           |  \   ^   /  |        |:|
            \  '.___.'  /         |:|
         .-' \__ ||| __/ '-.     _|:|_
        /  /|   \|||/   |\  \___[_____]
       /__/ |    |||    | \_______(m)
            |    |||    |
           /_____|_|_____\
""",
    r"""
              _/\_              /\
            _|    |_            ||
           |  _||_  |           ||
           | |_  _| |           ||
           |___||___|           ||
        .----'----'----.      __||__
       /  |    ||    |  \____[__  __]
      | []|  ==||==  |_______(m)||
       \__|    ||    |          ()
          |____||____|
          /___/  \___\
""",
]

FLIP = str.maketrans("/\\()<>[]{}", "\\/)(><][}{")


def mirror(text):
    return text[::-1].translate(FLIP)


def visible(text):
    return len(re.sub(r"[{}]", "", text))


def symmetrical(rows):
    """Build a picture from (left half, middle character) pairs."""
    width = max(visible(left) for left, _ in rows)
    return "\n".join(" " * (width - visible(left)) + left + middle +
                     mirror(" " * (width - visible(left)) + left)
                     for left, middle in rows)


BOSSES = {name: symmetrical(rows) for name, rows in {
    "Bone Colossus": [
        (r"{\}          _.----", "-"),
        (r" {\\}      .'      ", " "),
        (r"  {\\}    /   ___  ", " "),
        (r"   \\____|   /{@@}\ ", " "),
        (r"    '----|   \__/  ", " "),
        (r"          \      ", "{^}"),
        (r"           \  {|||}", "{|}"),
        (r"      .-----'.___", "_"),
        (r"     /  .--.   ===", "{#}"),
        (r"    /  / {()} \  ===", "{#}"),
        (r"   (  (      )  ===", "{#}"),
        (r"    \__\____/   __", "_"),
        (r"    {/|||\}    /  / ", " "),
        (r"           __/  /  ", " "),
        (r"          (_____/  ", " "),
    ],
    "Archmage Veyra": [
        (r"               ", "^"),
        (r" {.}          / ", " "),
        (r"             /  ", "{*}"),
        (r"  {*}       /  {.}", " "),
        (r"     ______/_____", "_"),
        (r"     '-----.______", "_"),
        (r"           |  {(o)}  ", " "),
        (r"            \      ", "'"),
        (r"             '.  {--}", "{-}"),
        (r"        .----' \___", "_"),
        (r"       /  /|  {\}    ", " "),
        (r"      /  / |    {<}", "{@}"),
        (r"     (mmm) |      ", "{|}"),
        (r"          /       ", "{|}"),
        (r"         /________", "{|}"),
    ],
    "Dread Commander": [
        (r"{|\}              _.---", "-"),
        (r"{| \\}          .'  ___", "_"),
        (r"{|  \\}        /  .'   ", " "),
        (r" \   \\       |  /  {>} ", " "),
        (r"  '---\\___   |  |    ", "|"),
        (r"           |  |   {==}", "{=}"),
        (r"     .------'. \____", "_"),
        (r"    /   ___   '._    ", " "),
        (r"   |   |###|     \   ", "{V}"),
        (r"   |___|###|     |  {(}", "{X}"),
        (r"     (mmm)       |____", "{|}"),
        (r"                 |   |", " "),
        (r"                /____|", " "),
    ],
    "Seraph Emperor": [
        (r"                  {_.---}", "{-}"),
        (r"                 {(_____}", "{_}"),
        (r" __               /    ", " "),
        (r" \'-._           |  {(^)} ", " "),
        (r"  \'-._'-._       \    ", "-"),
        (r"   '-._'-._'-._    '.__", "_"),
        (r"      '-._'-._ '. .-'  ", " "),
        (r"         '-._  './  {\ }", "{|}"),
        (r"             '-.|   {-(}", "{+}"),
        (r"                |   {/ }", "{|}"),
        (r"               /       ", "|"),
        (r"              /   {||}   ", "|"),
        (r"             /_________", "|"),
    ],
}.items()}

# the flames rising on each side of a boss in its second phase (right side is mirrored)
AURAS = {"Bone Colossus": ["  )  ", " )  *", "  ) )", "* )  "],
         "Archmage Veyra": ["  *  ", " ~  .", "  ~  ", ". ~ *"],
         "Dread Commander": [" ))  ", "  )) ", " )) ~", "~ )) "],
         "Seraph Emperor": [r" \ . ", r"* -  ", r" / * ", r". |  "]}


def draw(picture, area, two_tone=False):
    """Color a picture line by line."""
    primary, secondary = COLORS[area]
    lines = []
    for line in picture.strip("\n").split("\n"):
        if not two_tone:
            lines.append(ui.paint(line, primary))
            continue
        parts = re.split(r"[{}]", line)  # odd-numbered parts were in braces
        lines.append("".join(ui.paint(p, secondary if i % 2 else primary)
                             for i, p in enumerate(parts) if p))
    return "\n".join(lines)


def aura(boss, area):
    """The boss picture with its second-phase aura flaring on both sides."""
    flames = AURAS[boss]
    framed = []
    for n, line in enumerate(BOSSES[boss].split("\n")):
        flame = flames[n % len(flames)]
        framed.append("{" + flame + "}  " + line + "  {" + mirror(flame) + "}")
    return draw("\n".join(framed), area, two_tone=True)
