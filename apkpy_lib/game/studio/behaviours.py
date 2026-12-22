"""Ready behaviours, shown as cards by group (Players, Enemies, Shooting, Things, Characters, On the screen): a
player that runs and jumps, an enemy that chases, a coin, a door that needs a key, hearts for the lives...

From an object's page, the chosen one is added to that object. From the list of objects, it makes a new object,
and puts one in the start scene. Either way recipes.py writes it into the game's Python as the Studio writes
everything, in one step that Ctrl+Z takes back, and the page then says what was written.
"""
import contextlib
import tkinter as tk

from PIL import Image, ImageTk

from . import starter_art
from .code import api_names, slug
from .recipes import BY_KEY, Cook, listed
from .ui import ACCENT, BAD, LINE, MUTED, PANEL, Scrolling, px

PICTURE = 64              # the card's picture, in pixels of a screen at 100%
COLUMNS = 4
DARK = (27, 31, 46, 255)


def card_picture(key, side):
    """The starter picture key (its first frame), scaled up by whole steps (at most 4: a bullet stays small) on a
    dark square of side pixels."""
    img = starter_art.image(key)
    w, h = starter_art.frame_size(key)
    img = img.crop((0, 0, w, h))
    step = max(1, min((side - 8) // w, (side - 8) // h, 4 * side // PICTURE))
    img = img.resize((w * step, h * step), Image.NEAREST)
    square = Image.new("RGBA", (side, side), DARK)
    square.alpha_composite(img, ((side - img.width) // 2, (side - img.height) // 2))
    return square


class Behaviours(tk.Frame):
    """done(message, name) is called after the change: name is the new object's, or None when target was given.
    target: (source, path of its Entity(...), what to call it) to add to; None to make a new object."""

    def __init__(self, parent, code, done, target=None, cancel=None):
        tk.Frame.__init__(self, parent)
        self.code, self.done, self.target = code, done, target
        self.cards, self.images = {}, []
        self.chosen = None
        self.own_name = False               # the name follows the card until it is typed
        pad = px(self, 18)
        if target is None:
            title, words = "A new object, ready to play", ("Choose what it does. It comes with a picture and "
                                                          "sounds to start from, and everything can be changed after.")
        else:
            title, words = ("Add a ready behaviour to %s" % target[2],
                            "Only what it lacks is added: what it has already stays as it is.")
        tk.Label(self, text=title, font=("", 17, "bold"), anchor="w").pack(fill="x", padx=pad, pady=(pad, 0))
        tk.Label(self, text=words, fg=MUTED, anchor="w").pack(fill="x", padx=pad, pady=(0, px(self, 8)))

        form = tk.Frame(self)
        form.pack(side="bottom", fill="x", padx=pad, pady=(px(self, 6), pad))
        self.build_form(form, cancel)
        tk.Frame(self, bg=LINE, height=1).pack(side="bottom", fill="x")

        scroll = Scrolling(self)
        scroll.pack(fill="both", expand=True, padx=(pad - px(self, 6), 0))
        self.grid_of_cards(scroll.inner)
        first = next(iter(self.cards), None)
        if first:
            self.choose(first)

    # ── the cards ──

    def grid_of_cards(self, parent):
        row = 0
        side = px(self, PICTURE)
        for group, recipes in listed().items():
            recipes = [r for r in recipes if self.target is not None or r.alone]
            if not recipes:
                continue
            tk.Label(parent, text=group, font=("", 11, "bold"), fg=MUTED, anchor="w").grid(
                row=row, column=0, columnspan=COLUMNS, sticky="w", padx=px(self, 6), pady=(px(self, 10), 0))
            row += 1
            for i, recipe in enumerate(recipes):
                if i and i % COLUMNS == 0:
                    row += 1
                self.card(parent, recipe, side).grid(row=row, column=i % COLUMNS, padx=px(self, 6), pady=px(self, 6),
                                                     sticky="nsew")
            row += 1
        for c in range(COLUMNS):
            parent.columnconfigure(c, weight=1, uniform="card")

    def card(self, parent, recipe, side):
        card = tk.Frame(parent, bg=PANEL, highlightthickness=2, highlightbackground=LINE, cursor="hand2")
        widgets = [card]
        if recipe.icon:
            photo = ImageTk.PhotoImage(card_picture(recipe.icon, side), master=self)
            self.images.append(photo)
            picture = tk.Label(card, image=photo, bd=0, bg=PANEL)
            picture.pack(side="left", anchor="n", padx=px(self, 8), pady=px(self, 8))
            widgets.append(picture)
        words = tk.Frame(card, bg=PANEL)
        words.pack(side="left", fill="both", expand=True, pady=px(self, 6))
        name = tk.Label(words, text=recipe.title, bg=PANEL, font=("", 10, "bold"), anchor="w", justify="left",
                        wraplength=px(self, 150))
        name.pack(fill="x", padx=(0, px(self, 8)))
        text = tk.Label(words, text=recipe.doc, bg=PANEL, fg=MUTED, anchor="nw", justify="left",
                        wraplength=px(self, 150), font=("", 9))
        text.pack(fill="x", padx=(0, px(self, 8)))
        words.bind("<Configure>", lambda e: [w.configure(wraplength=max(px(self, 60), e.width - px(self, 10)))
                                             for w in (name, text)], add="+")
        widgets += [words, name, text]
        for widget in widgets:
            widget.bind("<Button-1>", lambda e, k=recipe.key: self.choose(k))
            widget.bind("<Double-Button-1>", lambda e, k=recipe.key: (self.choose(k), self.go()))
        self.cards[recipe.key] = card
        return card

    def choose(self, key):
        self.chosen = key
        for k, card in self.cards.items():
            colour = ACCENT if k == key else LINE
            card.configure(highlightbackground=colour, highlightcolor=colour)
        if self.target is None and not self.own_name:
            self.name.set(Cook(self.code).free_name(BY_KEY[key].name))
        self.say("")

    # ── the form ──

    def build_form(self, form, cancel):
        form.columnconfigure(1, weight=1)
        if self.target is None:
            tk.Label(form, text="Its name", anchor="w").grid(row=0, column=0, sticky="w", pady=px(self, 3))
            self.name = tk.StringVar(value="")
            entry = tk.Entry(form, textvariable=self.name, width=24)
            entry.grid(row=0, column=1, sticky="w", padx=px(self, 8))
            entry.bind("<Key>", lambda e: setattr(self, "own_name", True))
            entry.bind("<Return>", lambda e: self.go())
            scene = Cook(self.code).start_scene()
            self.put = tk.BooleanVar(value=scene is not None)
            tk.Checkbutton(form, variable=self.put, anchor="w", state="normal" if scene is not None else "disabled",
                           text="put one in the scene %s" % scene.name if scene is not None else "no scene to put it in"
                           ).grid(row=1, column=1, sticky="w", padx=px(self, 4))
        buttons = tk.Frame(form)
        buttons.grid(row=0, column=3, rowspan=2, sticky="e")
        tk.Button(buttons, text="Make it" if self.target is None else "Add it", command=self.go, bg=ACCENT,
                  fg="#ffffff", activebackground=ACCENT, activeforeground="#ffffff", padx=px(self, 14),
                  pady=px(self, 5)).pack(side="left")
        if cancel is not None:
            tk.Button(buttons, text="Cancel", command=cancel, padx=px(self, 10),
                      pady=px(self, 5)).pack(side="left", padx=(px(self, 6), 0))
        self.problem = tk.Label(form, text="", fg=BAD, anchor="w", justify="left", wraplength=px(self, 700))
        self.problem.grid(row=2, column=0, columnspan=4, sticky="w")

    def say(self, text, colour=BAD):
        self.problem.config(text=text, fg=colour)

    # ── doing it ──

    def go(self):
        if self.chosen is None:
            return self.say("Choose one of the cards first.")
        recipe = BY_KEY[self.chosen]
        main = self.code.main
        if main is None:
            return self.say("The game has no game/main.py.")
        cook = Cook(self.code)
        if self.target is not None:
            source, path, label = self.target
            try:
                with self.one_step(source, main):
                    added, kept = cook.apply_at(source, path, recipe)
            except (ValueError, OSError) as e:
                return self.say(str(e))
            return self.done(cook.summary(label, added, kept), None)
        word = slug(self.name.get())
        taken = {p.name for s in self.code.files() for p in s.pieces if p.name}
        if not word:
            return self.say("Give it a name: a word or two.")
        if word in taken:
            return self.say("There is already something called %s in the code." % word)
        if word in api_names():
            return self.say("%s is a name ApkPy uses itself (%s(...)): call it something else, such as %s_thing."
                            % (word, word, word))
        try:
            with self.one_step(main):
                cook.new_object(word, recipe, put=self.put.get())
        except (ValueError, OSError) as e:
            return self.say(str(e))
        self.done(cook.summary(word, cook.parts, None, cook.put_in), word)

    @staticmethod
    @contextlib.contextmanager
    def one_step(*sources):
        """The change is one step of undo in each file it touches."""
        with contextlib.ExitStack() as stack:
            for source in dict.fromkeys(sources):
                stack.enter_context(source.one_step())
            yield
