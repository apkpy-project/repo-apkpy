from apkpy_lib import *

# Marble Garden: the app (ApkPy). The game itself is game/main.py (ApkPyGame).
home = Screen(id="home")

enable_game()

label("Marble Garden", id="title", screen=home)
label("Tilt the phone to roll the marble. Pick up the eight gems; mind the thorns.", id="hint", screen=home)
result = label("", id="result", screen=home)


def finished(ok, value):
    if '"win"' in value:
        result.set_value("All eight. Well rolled!")


def play():
    game_play("title", "{}", on_result=finished)


button("Play", command=play, screen=home)

style = """
title { font-size: 28px; font-weight: bold; }
hint { font-size: 16px; }
result { font-size: 18px; }
"""

run(start_screen=home, theme=Theme(mode="dark"))
