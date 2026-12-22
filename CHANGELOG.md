# Changelog

All notable changes to ApkPy will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [Unreleased]

---

## [1.16.0] - 2026-12-22

Components animate, a picture flies from one screen to the next, and lists and
charts arrive. Every app is on Material 3, with one colour for the whole
palette, liquid glass and any family of Google Fonts. `apkpy translate` brings
the functions of a Python module into an app, each one checked against CPython.
The Studio places a game's things with the mouse.
Notes: [releases/1.16.0.md](releases/1.16.0.md).

### Added

- **`apkpy translate <module>`.** Point it at a module written in Python and it
  writes the parts ApkPy translates into `<module>_apkpy.py`, beside your app:
  `import statistics_apkpy as statistics`. Each function is taken out with what
  it reads, called with the arguments the module's own tests use, run on the
  desktop JVM and compared with CPython; only what gives the same answers is
  kept, and each of the others gets one line saying why. Across 43 standard
  modules, 49 functions came out the same, among them `bisect`'s searches,
  `calendar.isleap`, `statistics`'s medians and 23 of `operator`'s.
  The Java runs with Android's own org.json, fetched once from Maven Central
  (18 KB, checked by its SHA-1) into `~/.apkpy/translate/`.
- **A helper file may work a value out** (`_half = half`, `LOW, HIGH = LIMITS`),
  as the standard library writes its modules, and only what the app reaches
  is translated: a function of a helper the app never calls no longer stops
  the build.

- **Your Python now runs on real Java types where the compiler can prove them.**
  Lists, dicts, counters and decimals built in a loop are real lists, dicts,
  `long`s and `double`s in the generated Java, and so are lists and dicts kept
  in `self.` or at the top of the file. Adding to a list no longer rewrites the
  whole list: 20,000 appends went from more than 25 seconds to about 15 ms on a
  desktop JVM. Anything the compiler cannot prove keeps working as before.
- **Material 3 for every app.** The theme is `Theme.Material3`, on Material
  1.12.0: pill buttons 40dp tall, labels written as you wrote them, and the
  bars on Material's surfaces.
- **`Theme(seed="#3B6CF6")`.** One colour gives the whole palette, light and
  dark, with Material's own algorithm. `scheme=` picks `tonal_spot`, `vibrant`,
  `expressive`, `neutral`, `fidelity` or `monochrome`, and every role has a
  token: `var(--primary-container)`, `var(--surface-container-high)`...
- **`Theme(dynamic=True)`: Material You.** On Android 12 and later the app takes
  its colours from the phone's wallpaper; a colour you named stays yours. In
  the Previewer, `Ctrl+Shift+W` tries another wallpaper.
- **Material's fifteen text styles.** `label("Hi", variant="display_large")`
  down to `label_small`, and `var(--title-lg)` in a stylesheet. Weights between
  regular and bold (`font-weight: 500`) now reach the phone.
- **`Theme(shape=)` and Material's corners.** `sharp`, `soft`, `standard` or
  `round` for the whole app, and `var(--radius-xs)` to `var(--radius-full)`.
- **`font(google="Inter")`.** Any family of Google Fonts by its name, fetched
  the first time from one fixed commit, checked against the size and SHA-1 on
  ApkPy's list, and kept in `~/.apkpy/fonts`. `weights=[300, 600]` and
  `italic=True` choose what comes; the family's licence goes into the APK.
- **Every weight from 100 to 900, in your own typeface too.** `font()` takes
  `light=`, `medium=` and `semibold=` files beside `regular=` and `bold=`, and
  `font-weight: 500` picks the medium on both sides.
- **The app's typeface reaches everything.** With `Theme(font_family=)`, the
  labels of a `bottom_nav`, tabs, the rows of a list, dialogs and buttons (in
  the family's medium) are in it as well.
- **Material Symbols.** `icon="rounded:favorite"`, in `outlined`, `rounded` or
  `sharp` and filled or not, or `Theme(icons="rounded")` for every icon of the
  app. Each one is fetched once and kept in `~/.apkpy/icons`; `icons.search()`
  finds them too. With no network, one line says which are missing and ApkPy's
  own icons stand in.
- **A container or card with `on_click` shows it is pressed.** Material's state
  layer, its text colour at 12%: a ripple inside its corners on the phone, the
  same colour in the Previewer. A `pressed-color` or `:pressed` block of your
  own takes its place, and `press: none` shows nothing.
- **`elevation: 0` to `5`.** Material's levels, as a shadow and the surface of
  that height, so they follow night mode and the wallpaper.
- **`comp.animate(...)`.** Any component moves from where it is to the values
  it is given: `opacity`, `x`, `y`, `scale`, `rotate`, `background` and `color`,
  with `duration=`, `curve=`, `delay=`, `loop=`, `reverse=` and `then=`.
  `card.animate(x=60, rotate=8, scale=1.1, curve="spring")`. On the phone it
  is one native animator; in the Previewer the same values move on the same
  clock.
- **Gestures:** `fade_in()`, `fade_out()`, `pop()`, `pulse()` and `shake()` (a
  field with a mistake), and `stop_animation()`.
- **Curves:** Material 3's `standard`, `emphasized`, `emphasized_decelerate`,
  `emphasized_accelerate`, `decelerate` and `accelerate`; `overshoot`,
  `bounce` and `spring`; the CSS words (`ease-out`...) and
  `cubic-bezier(x1, y1, x2, y2)`. The phone and the Previewer work each one
  out the same way, to the sixth decimal.
- **`@keyframes`, as in CSS.** Any number of stops (`0%, 100%`, `37.5%`),
  `transform: translate() scale() rotate()`, colours, and the `animation`
  shorthand with `animation-delay`, `-iteration-count` (`infinite` too),
  `-direction` (`alternate`...), `-timing-function` and `-fill-mode`, on
  every component. Before, only `from`/`to` played, once, and a picture or a
  box with an animation did nothing on the phone.
- **`transition:` on `set_state()`.** `transition: background-color 200ms` in
  a component's block and a chosen card changes colour gradually instead of
  at once, on both sides.
- **Charts and progress bars move.** `chart.set_items()`, `set_value()` and
  `progress.set_value()` move the bars, points, slices and rings from where
  they are to the new numbers, and a chart grows when its screen opens. The
  axis is the new one at once; the ring's percentage counts with it.
- **`label.count_to(1234, suffix=" steps")`.** The number a label shows
  counts to a new one, with as many decimals as the target has, in the
  theme's motion (`duration=` says otherwise). `set_state()` leaves it
  counting; `stop_animation()` stops it.
- **`comp.disable()` and `comp.enable()`.** A component, and everything inside
  it, stops answering taps and keys. It is drawn at 38% opacity, or as its
  `:disabled` block says (background, border, text colour, opacity), on both
  sides, from any screen.
- **`:pressed`, `:focus` and `:disabled` in the stylesheet.**
  `card:pressed { background-color: ... }` is the colour of a box or card
  while it is pressed, `inputs:focus { border-color: ... }` a field's border
  while it has the keyboard.
- **`label.set_value(text, animate="fade")` and `image.set_src(path,
  animate="scale")`.** The old content leaves and the new one arrives, by
  `fade`, `slide_up` or `scale`, in the theme's motion (`duration=` says
  otherwise).
- **`press: scale` on the phone.** It was only in the Previewer; a pressed
  component now shrinks to 97% and comes back on both sides.
- **`haptic: tick`** gives a light tick when a component is pressed.
- **Lists that move: `virtual_collection(appear="rise", stagger=40)`.** The
  rows arrive one after the other when the list first has rows (`rise`,
  `fade` or `scale`). After that a row added arrives, a row removed fades and
  the others close the gap, on both sides.
- **`expander("Title")`.** A title that opens and closes what is under it,
  with the height moving. `expand()`, `collapse()`, `toggle()` and
  `expanded=True`; `#id` styles the box and `#id_body` the part that opens.
  On the phone it stays as it was when the screen rotates, and TalkBack says
  whether it is open.
- **`Theme(motion="none")` reaches everything.** The shimmer, the skeleton,
  the bottom sheet and the image zoom now stand still with it, on both sides.
- **Eight screen transitions.** `transition=` takes `slide`, `slide_up`,
  `fade`, `fade_through`, `zoom`, `shared_x`, `shared_y` and `shared_z`, on the
  phone and in the Previewer. `Theme(transition=)` sets one for the whole app,
  and Back plays it in reverse, from `back()`, the Back button or the gesture.
- **Hero elements.** The same `hero="name"` on an `image`, `avatar`, `card` or
  `container` on two screens flies it from one place to the other, and home
  again on Back. In a list, the row you tap is the one that flies.

#### Games

- **Ready behaviours in the Studio.** On an object's page, "Add a ready
  behaviour..." gives it a whole behaviour in one click: runs and jumps, walks
  seen from above, walks back and forth, chases you, shoots at you, shoots
  with a button, a coin, a life, spikes, a key, a door that needs it, a
  checkpoint, the end of the level, a character that talks, hearts for the
  lives. Only what the object lacks is added, and the page says what was
  written. "New ready object..." makes a new object from one and puts it in
  the first scene. What a behaviour needs comes with it: a picture and sounds
  to start from, the bullet it fires, the button on the screen, the variables
  it counts. Ctrl+Z takes it all back in one go.
- **`Health(3)`, with the actions `damage()` and `heal()`.** An object with
  points to lose: it blinks after a hit and nothing hurts it for half a
  second, `on_hurt=` and `on_death=` run on a hit and at zero, and
  `var="lives"` keeps its points in a variable.
- **`Shooter(bullet())`.** Fires copies of a prefab every moment, while a key
  or an on-screen button is held, or at the player when it comes in range.
  `face=True` fires the way the sprite looks.
- **`Talk(["line", "line"])`.** A character that says its lines in a box at
  the bottom, letter by letter, while the world waits; on a tap, when the
  player comes close, or as the scene starts.
- **`Icons("lives", heart)`.** One picture per point of a variable, and an
  empty one for each that is lost.
- **`checkpoint()`, `store_max()`, `OnCollide(..., again=0.6)`,
  `Follow(range=)`.** Where `respawn()` brings the player back, the best
  score kept, spikes that hurt again while you stand on them, and an enemy
  that wakes up when you come close.
- **`Game(seed=0)` makes each game different.** Waves and `random` change
  every time the game starts, and a game brought back after Android closed
  it goes on with the same ones. Any other seed, 1 by default, still gives
  the same game each time.
- **A new example, `examples/games/cave`.** Lantern Cave: hearts for the
  lives, bats that wake up when you come close, a turret, spikes, a
  checkpoint, a key that opens the door, a friend who talks, and the lantern
  at the end. It is made only
  of these components, so the Studio changes every part of it.
- **The Studio writes long lines the way you would.** A component too long
  for its line is broken at its arguments, and `Game(...)` grows onto a
  second line when the variables no longer fit.
- **Hits you can feel: `shake()`, `flash()`, `slow_motion()` and
  `vibrate()`.** Four actions for any list of actions, and the same four
  for scripts (`game.shake(4)`). The world shakes and the interface stays
  still; the flash fades out; slow motion slows physics, timers and
  animations, not the finger. The app asks for the `VIBRATE` permission only
  when the game vibrates.
- **`Parallax(image, factor=0.5)`.** A background that moves slower than the
  camera (far hills), stays on the screen (`factor=0`, a sky), or repeats as
  a floor under the world (`factor=1`).
- **`Joystick()`, tilt and swipes.** A stick on the screen that the
  controllers read with every speed in between;
  `TopDownController(input="tilt")` to roll by tilting the phone (the arrows
  on a PC); `OnSwipe("up", ...)` for a swipe across the screen. Scripts read
  the tilt with `input.tilt_x()`.
- **Full-screen games keep their buttons in the corners.**
  `scene.add(..., ui=True, anchor="bottom-right")`: with
  `Game(scale="expand")` a longer phone shows more of the world, and the
  buttons stay in their corners. The Studio writes the anchor for the
  buttons it puts on the screen. Lantern Cave fills the screen this way.
- **A new example, `examples/games/marble`.** Marble Garden: tilt the phone
  to roll a marble to eight gems, a stick for the thumb, thorns that shake
  the screen, and a swipe to start.
- **The Studio places things with the mouse.** The Scenes page opens on
  **Layout**: the scene as a phone shows it when it opens, drawn by the
  engine itself. Drag a thing to move it (its `at=(x, y)` is written, and
  Ctrl+Z puts it back), with a grid and guides that line it up with the
  others and the screen's edges and middle. Drag an object from the list to
  add it, in the world or on the screen in the corner it is nearest to. See
  it on a tall phone, a 16:9 one, a tablet or the game's own size, or the
  whole world, zoomed out, with the part the phone shows first. The settings
  are in the **Settings** tab, as before.
- **Testing a game in the Studio's Play page.** Pause it, move it on one
  step at a time, play it at half or a quarter of its speed, and draw its
  colliders and solid tiles over it. The game's variables show on the right
  as they change; double-click one to change it while the game runs. With
  **Start again when saved**, saving any file of the game (in the Studio or
  in another editor) builds it and starts it again.
- **Glass.** `glass: liquid`, `clear` or `frosted` on a container, a card or
  the bottom bar shows what is behind it blurred, with its colours deepened,
  its curved edge bending what lies just outside it like a lens, and a light
  on the rim; `background-color` is the tint. `backdrop-filter: blur()
  saturate()` is the blur and the colour on their own, as in a browser. On the
  phone the blur needs Android 12 and the edge Android 13, and older phones
  show the tint more strongly; the Previewer draws the same glass from what
  it shows behind the box. A glass bottom bar floats, with the content running
  on under it. An unknown kind is `U2058`.
- **Glass moves.** Held, glass swells a little on a spring, with a light under
  the finger and a brighter rim; `press: scale` keeps the light without the
  swell and `press: none` keeps it still. A clear button inside leaves the
  press to the glass instead of filling with a colour of its own. On a glass
  bottom bar the chosen tab is a drop of glass that slides and stretches to
  the next tab, lifts under a finger and follows it along the bar. A glass
  shown again after `hide()` comes in as its blur builds up.
  `Theme(motion="none")` and the phone's animation setting turn it all off.
  The Previewer shows the light, the rim, the drop and the coming in.

### Changed

- **`Game(debug=True)` outlines the solid tiles too.** Over the colliders, a
  tile map's solid tiles are drawn as boxes, a block of ground as one box,
  only those in sight. Its line (frames per second, things, step) was written
  over the game's HUD; it is now in the bottom left corner, on a dark band.
- **The tabs of a bottom bar share one Activity, and switching is quick.**
  Each tab was an Activity with a bar of its own: the first visit to a tab
  made a window and a new bar, and every later one was a window brought
  forward. Now the bar is made once and the tabs are pages of one window. On
  an emulator, from the tap to the frame, a first visit went from about
  955 ms to 370 ms and going back to a tab from about 480 ms to 120 ms. A
  tab keeps its scroll, what was typed in it and its choices while another
  is shown, as before. Back walks the tabs visited, the way the Previewer
  does. Nothing changes in the code of an app: `navigate()`, `lifecycle()`,
  notifications that open a tab, permissions and results reach the tab that
  asked. An app whose tabs sit beside a `drawer()`, are held in different
  orientations, or use what follows a screen of its own (`timer`, `network`,
  `display`, `app_lock`, ads, NFC, sign-in, a wallpaper, `native.use()`)
  keeps an Activity per tab.

- **`apkpy run` makes an APK the phone runs at full speed.** It was
  debuggable, and Android runs a debuggable app's code in a slower mode made
  for a debugger: the same app opened in about two thirds of the time once
  that was off. It is still the quick debug build, signed with the debug key.
  `apkpy run --debuggable` keeps the old one, for a debugger, a WebView
  inspected from Chrome or a proxy with pinned certificates.

### Fixed

- **Words on a gradient screen showed as plain boxes in the Previewer** when
  the app had a glass bottom bar. The bar's first picture of the window came
  before every label was laid out, and from then on half the labels were
  measured while the other half were painted, pass after pass, without end.
  A label is measured again only when its words, letter or size change.
- **A label placed with `position: absolute` sat 16dp further in on the
  phone.** The indent a label gets in a column was added to its `left`. It is
  where `left` and `top` put it now, as in the Previewer.
- **`font-weight: 700` was not bold to the contrast check.** Only `bold` was,
  so 20sp text at 700 was held to body text's 4.5:1 instead of large text's
  3:1. Any weight of 700 or more counts now.
- **A call to a name nothing makes built without a word.** `switch(True, ...)`
  or `lable("Hi")` at the top of the file was left out of the phone's app,
  while the Previewer stopped with NameError. The build stops now with the
  same E1201, and names the ApkPy call when there is one
  (`inputs("", type="switch")`, `label`).
- **`animate(..., reverse=True)` without `loop=True` did nothing.** A card
  told to bounce went to `scale=1.1` and stayed there. On its own, `reverse`
  now goes there and comes back once; with `loop`, every second pass goes
  back, as before. Same on the phone and in the Previewer.
- **A component that grew or moved on the phone was clipped by its parent.**
  A full-width card at `scale=1.1` lost its round corners and its padding to
  the screen's padding, while the Previewer showed it whole. It paints past
  its parents now, as a CSS `transform` does, up to the first one that
  scrolls.
- **A switch in a row took the whole row on the phone.** Beside a label
  ("Audio cues", a spacer, the switch) it was as wide as the row and pushed
  the label onto two lines, while the Previewer drew it at its own size. In
  a row it is as wide as its thumb now, as in CSS; in a column it still
  takes the width, and a `width` is kept.
- **A bar chart with a large `border-radius` drew nothing in the Previewer.**
  Twelve narrow bars under `border-radius: 24px` stopped the drawing halfway,
  axis and all. The corners are rounded as far as the bars allow, as on the
  phone.

- **What scrolled went on under the status bar** on a screen with a floating
  bottom bar, a card with a shadow and no app bar. The bar opens the scroll's
  padding so the content can run on under it, and the shadow opened the
  screen's own clipping: with both, nothing held the content in at the top.
  The screen keeps its clipping now; shadows still show.
- **The default colour of a `ScrollList`'s bar read as a pale yellow.** The
  documentation and the Studio showed `"#ffffff80"`, but colours have their
  alpha first: it is `"#80ffffff"`, the half-white the engine draws.
- **The Studio showed a colour with alpha as another colour.** The swatch of
  `"#60e04040"` (a red, a third strong) was green: it read the first six
  digits. It shows the red now, and picking a new colour keeps the alpha.
- **Tilting the phone towards you hardly moved anything.** A phone held up
  in a hand is already near standing, and the tilt was read as gravity along
  the screen, which barely grows past 60 degrees: in Marble Garden the
  marble rolled up and sideways, but hardly down. The tilt is now read as
  angles, the same 25 degrees for all the way in every direction, however
  the phone is held.
- **The picture of a `Shape` with alpha showed another colour.** The Studio
  read `"#80e04040"` as its first six digits; it shows the red the engine
  draws now, and the background through it.
- **A scene's objects showed as "Entity".** In the Scenes page, an object
  put in the scene from its `@prefab` (`garden.add(hedge(40, 20))`) had no
  name and offered to change it as if it were written there. It shows its
  name now, and which object it is.

- **An object named like one of ApkPy's functions crashed the build** when
  it used that function (an object called `spawn` with `spawn(...)` inside).
  The build now says so (G1212), and the Studio no longer lets an object, an
  asset or a scene take one of ApkPy's names.
- **The Studio's Objects page closed with an error** on an object whose
  actions hold a name, such as `on_death=[LOSE]`. The name is shown as it is
  written.
- **Going to another object or scene showed an empty page.** This happened
  from a problem, from "used by" or after a new ready object, and the page
  kept the last one's scroll. It now starts at the top.
- **A character's lines broke at their commas in the Studio.** `Talk` lines
  were edited as a comma-separated list. They are now written one per line.

- **Filled cards, plain lists and switches ignored night mode and the
  wallpaper's colours.** They now read the theme's roles.
- **A pressed row or button showed the light palette's shade in night mode.**
  It is Material's state layer over the component's own colour. A
  `pressed-color` you wrote stays yours.
- **`alert()` and `confirm()` were the old square dialogs.** They are Material's.
- **The snackbar covered the bottom bar.** It sits above it, as in the Previewer.
- **A pale strip under the bottom bar.** On a screen with an `app_bar()` too,
  the space for the gesture line was left twice, the second time in the
  screen's colour. The bar's colour runs to the edge. On older phones the
  system's own bar takes the same colour.
- **Bars and cards were tinted on the phone.** Material mixed the primary
  colour into them, so a white surface beside an orange primary came out pink.
  The colour you write is the one drawn, as in the Previewer.
- **A list row after another component was pushed to the right** on the phone,
  past the edge of the column. It lines up with the rest.
- **Checkboxes and radio buttons sat in the middle of the screen** on the phone.
  They start at the column's edge, as in the Previewer, and `align-items` still
  places them.
- **The rows of a list had the screen's gap between them in the Previewer.**
  They touch, as on the phone, and the gap goes around the list.
- **A radio group was 16px further in than a checkbox** in the Previewer.
- **An empty list or dict handed to a function was true.** `if xs:` took the
  branch for a full one when the function also received another kind, was a
  method, or got an item of a list. The text `"[]"` stays true, as in Python.
- **A `0` handed to a function that also receives other kinds was true.**
- **The bold of your own typeface showed as its regular in the Previewer**
  when the bold file called itself by the family's name, as most do.
- **A notification sound or a wallpaper in an exported Android project** was
  written under `app/app/`, where the build does not look.
- **A function of your own called `t` stopped the build.** It was read as the
  translation lookup.
- **A list with items passed beside another kind and then kept in a list became
  text.** That call now stops the build and says why.
- **A `card { }` block lost its background, corners, padding and shadow.** The
  default card style sat above it. Filled and outlined cards still decide.
- **The default card shadow was dark blue** on the phone. It is black.
- **`t += v` in `for k, v in d.items()` glued text** (`6024` instead of `12`)
  after an earlier `t += d[k]`. A number stays a number through a sum.
- **`d["a.b"]` answered nothing.** A key with a dot is that key.
- **A whole number passed to a method from a `for i in range()`** went into the
  method's list as text: `['0', '1', '2']`.
- **Screen transitions on Android 14 and later** are asked for by the screen
  that opens, as those versions expect, and show the colour of the screen you
  are going to instead of the theme's.
- **An empty box with a `width`** was 1px wide in the Previewer. It is as wide
  as it says, as on the phone.
- **Python 3.8: whole-number keys read the wrong value.** On Python 3.8,
  `v = d[k]` in an app whose dict keeps whole-number keys (new in 1.15.1)
  was written as `d[""]`, and the phone read nothing, with no word said. The
  part of the translator that finds those keys read Python without the
  layer that gives every version the same tree; it goes through it now.
- **Python 3.8: a value the top of the file works out was left undeclared.**
  `FIRST = NAMES[0].title()` is worked out when the app is built; on Python
  3.8 the working-out failed, the name was never declared and the Gradle
  build stopped with "cannot find symbol".
- **A top-of-file value only the running app knows, read by a function.**
  `R = random.randint(1, 6)` or `X = compute()` at the top of the file, read
  inside a function, was left out of the Java and the Gradle build stopped
  with "cannot find symbol". It is refused now (`U2033`) with the line and
  what to write: work the value out inside the function, or in a small
  function that returns it.
- **An animation named in a style for every label stopped the build.**
  `label { animation-name: appear; }` -- the name from a type or a variant,
  not from `#id` -- wrote Java that javac refused. It plays now, as in the
  Previewer; `Theme(motion="none")` plays nothing on the phone either, and a
  name no `@keyframes` defines is left out on both sides.
- **A keyframe stop lost its last declaration** when it had no `;`
  (`from { opacity: 0 }`), which CSS allows.
- **`pressed-color` on a container or card did nothing in the Previewer.** It
  shows now, as it did on the phone, which also fades it in the theme's press
  time instead of changing at once.
- **A rounded field with no `padding` hid its right border** in the Previewer.
- **A list lost its changes when the phone turned.** A removed row came back
  and added rows went away, while the app's variables carried on. A list keeps
  its rows, its last-page state and what can still be undone across a
  rotation.
- **A list row with no picture showed a dark square in the Previewer.** The
  phone leaves the space out, and now the Previewer does too.
- **`inputs(on_change=fn)` with `def fn():`** stopped the build with a javac
  error. It is refused now (`U2053`) with what to write: `def fn(text):`.
- **Closing the Previewer while something was still due** printed `invalid
  command name ..._refresh` in the terminal. Nothing the window scheduled
  runs after it closes.
- **Tabs and pictures move in the same time on both sides.** A `pager()`
  slid for 250 ms on the phone and 144 ms in the Previewer, and a picture with
  `fade_in` took 220 ms there and 176 ms here; both take the theme's motion
  now, with the same curve.
- **Python as the standard library writes it.** Each of these was found by
  translating the standard library's own functions:
  - A number parameter changed only by `y -= 1` was taken for a set, and
    `y // 4` was refused.
  - A helper's float parameters went into a returned tuple as text,
    `('0.1', ...)`.
  - `data = sorted(data)` as a function's first line made `str()` of its
    answer show JSON, `[1,2,3]`.
  - `key(x)` with `key=None`, and a function value called inside a
    `background_job`, stopped the build with a javac error.
  - `def f()` written twice, with `_f = f` between the two, called itself
    until the app crashed. The first definition is kept, as in Python.
  - A helper a job calls with a number refused `x * 2`.
  - `f = a if n else b` stopped the build with a javac error.
  - `d = f()`, with `f` a function kept in a value, made `str(d)` show
    JSON.
  - `first = f()` at the top of the file, read by a function, went to
    javac and stopped there. It is refused with ApkPy's own message.
  - An object of a class from a helper file showed `<__main__.Box object
    at 0x...>` on the phone and `<shapes.Box object at 0x...>` in the
    Previewer. It shows the module's name on both.
  - A helper that changed an attribute while it loaded (`Box.size = 3`) was
    refused as `"that name"`. The message names `Box.size` now.
  - A whole float in a list, a tuple or a dict lost its `.0` on the phone:
    `str([1.0, 2.5])` showed `[1, 2.5]` and `str({"x": 3.0})` showed
    `{'x': 3}`. Read back, the item was an int: `sum([1.0, 2.0])` showed `3`
    and `[0.0] * 3` was `[0, 0, 0]`.
  - A parameter one call fills with an int and another with a float was read
    as a float everywhere: `inc(3)` showed `4.0`, `[x]` held `3.0`,
    `[inc(3)]` held `4.0`, and a sum over `[x, x]` stopped the app. It keeps
    the kind each call gave it, and so does what the function answers.
- The tests that compare an app's answers on the phone with CPython's run on
  the CI for Python 3.8 to 3.14. The words of an error are CPython 3.13's;
  the compatibility page says which ones other versions word differently.

### Tests

- 3,630 unit tests, 260 transpile checks and 370 game tests, all passing.

---

## [1.15.1] - 2026-11-19

A number is a condition and a dict keeps whole-number keys as numbers, as in
Python. `progress()` is a bar with a value, the launcher icon is adaptive,
the Previewer works on Python 3.8 to 3.11 again, and the games are in the
README with pictures. Three things that went wrong without a word now stop
the build with the line and what to write.
Notes: [releases/1.15.1.md](releases/1.15.1.md).

### Added

- **A number as a condition.** `if i % 2:`, `while n // 10:`, `x if n - 5
  else y`, `[i for i in range(n) if i % 3]` and `not i % 3`: 0 and 0.0 are
  false and every other number is true, as in Python. An arithmetic
  condition used to be refused (`U2033`); at the top of the file it is
  translated too.
- **Whole-number keys come back as numbers.** `counts[n] = counts.get(n, 0) + 1`
  then `str(counts)` is `{1: 3, 2: 1}`; `for k in d`, `for k, v in d.items()`,
  `sorted(d)`, `max(d)`, `list(d)` and `f"{d}"` give numbers, as in Python.
  It used to stop the build (`U2033`), because on the phone a dict's keys are
  text; when every key the dict is ever given is a whole number, the keys are
  now turned back into numbers where they are read.
- **`progress(value, max=100)`**: a bar that fills, with `set_value(v)`.
  Drawn natively, from the same numbers in the Previewer, with `color`,
  `track-color`, `height` and `border-radius`; TalkBack reads the percentage.
  It is `chart(kind="progress")`.
- **An adaptive launcher icon.** From the one PNG in `apkpy.toml`, the build
  writes the layers Android 8 and later cut to the phone's shape: a picture
  with a filled background fills it in its own colour, a transparent one sits
  in the middle on `icon_background` (new in `apkpy.toml`, white by default).
  It used to be shrunk inside a white circle. Android 12's starting screen
  uses it too.
- **Pictures of the games and the Studio** in the README and on the games
  page: each kind `apkpy start --game` makes, and the Studio's New game,
  Play, Objects, Scenes and Levels.
- `AGENTS.md` says where a game lives (`game/`), the commands that make and
  open one, and sends the assistant to the games guide before it writes one.

### Fixed

- **A signed release lost the pictures an app names in its data.**
  `apkpy release` shrinks resources, keeping only what the code names; a
  picture named in a list a row shows (`{"art": "art/cover.jpg"}`) is found
  by name while the app runs, so it was taken out, and the row showed no
  picture. The debug build kept it. Every picture and sound the app brings is
  now listed for the shrinker to keep (`res/raw/apkpy_app_keep.xml`). Seen
  on the showcase's signed Lumen and Afterglow of 1.15.0, rebuilt with this.
- **The Previewer on Python 3.8 to 3.11.** A label with a gradient behind it
  stopped the Previewer: Tk on those versions gives a size such as `padx`
  back as an object, which `int()` refuses. Python 3.12 and later gave a
  number, which is why it was not seen.
- **A name the top of the file sets inside if, for or while, read by a
  function.** `res = "odd"` inside an `if` at the top, read later by a
  button's function, became a variable of the screen's start that the
  function could not see: the Gradle build stopped on Java that javac
  refuses. It is refused now, with the line, and what to do instead (`U2033`).
- **`x = storage.get("k") + "!"` at the top of the file.** A saved value read
  inside a bigger expression (`int(...)`, `or "none"`, `+ "!"`) left the name
  undeclared, and the build stopped with `cannot find symbol` on every line
  that used it. It is refused now, with the line (`U2033`); on a line of its
  own, `x = storage.get("k")`, it works as before.
- **A dict with tuples for keys.** `{(1, 2): 'a'}` showed as
  `{'[1,2]': 'a'}` in `str(d)`, with no word. Looking a key up works; reading
  the keys back is refused now, with the line (`U2033`).

### Tests

- 3,026 unit tests, 260 transpile checks and 310 game tests, all passing.
- The 368 programs that measure the language, one for each piece of it, give
  CPython's answer on the phone for 95.2% of it by how often each piece is
  used (95.1% in 1.15.0), and none answers differently without a word.
- The tests run on GitHub's machines now have the org.json jar the JVM tests
  compile against, fetched from Maven Central and checked against its
  SHA-256: the tests that compare the Java's answers with CPython's were
  skipped there. The games' tests run even when another step fails.
- Tests that only passed on Python 3.12 or later, or with files only the
  maintainer's machine has, now pass or skip with the reason on every Python
  the CI runs (3.8 to 3.14).
- The order of a set's items differs between CPython 3.8 and 3.14 and the
  versions between: the compatibility page says so, and the test that holds
  the order runs on 3.9 to 3.13.

---

## [1.15.0] - 2026-11-14

An app can have a game, written in Python and made with a Studio, and twelve
templates start one. Boxes take gradients, see-through colours and shadows
with a colour; a field says which keyboard it wants; `draw_pad()` takes a
signature and `web_page()` shows HTML. The app reaches reminders at a time,
alarms, calls, the calendar, the gallery and the clipboard, and the phone runs
sets, `Counter`, `defaultdict` and functions kept as values. A hex colour
with alpha now puts it last, as CSS does: see Changed.
Notes: [releases/1.15.0.md](releases/1.15.0.md).

### Changed

- **An eight-digit hex colour is read with the alpha last, as CSS writes it.**
  `#00000080` is black at half strength, as in every browser, and
  `#RGBA` is its short form. It used to be read in Android's order, alpha
  first, so `#00000080` was a fully transparent box. A stylesheet written in
  Android's order -- `#80000000` for black at half strength -- now reads as a
  transparent colour; the build says so (`U2049`) and gives the colour to write
  instead. `#00000000` and `transparent` mean the same as before.
- **CSS colour names mean what they mean in CSS**, on the phone as in the
  Previewer: `green` is `#008000` (it was `#00FF00` on the phone), and every
  one of the 148 names reaches the phone as its colour (`orange` used to stop
  the build with `U2020`).
- **A screen's Java holds only what that screen uses.** Every screen was
  written with the whole kit of ApkPy's helpers (format, https, SQLite,
  TOTP, the styled dialog...) and with a method for every function of the
  app, called or not. Opened in Android Studio, a four-screen app had 10 600
  lines of screen Java, nine in ten of them never run; it now has 1 215, and
  ApkPy's own code in the APK went from 195 KB to 67 KB. Only private
  methods nothing reaches are left out, so what runs is the same. A function
  passed as `command=` is written in its click handler, as before; the copy
  of it as a method of its own, which nothing called, is gone.
- **For who reads ApkPy's own code: the compiler is a folder.**
  `apkpy_lib/core/compiler.py`, one file of 30 000 lines, is now the package
  `apkpy_lib/core/compiler/`: twenty modules, each needing only the ones
  listed before it in the package's docstring. Two of them are folders of
  their own, one class each with its methods kept in modules by what they do:
  `compiler/reader/` reads the app's source (`MultiScreenTranspiler`; its
  method of 1 400 lines that read a function's statements is now one short
  method that asks eleven others), and `compiler/activity_java/` writes a
  screen's Activity (`ActivityJava`, which was one function of 8 800
  lines). The names the rest of ApkPy takes from
  the compiler are where they were, and
  `from apkpy_lib.core.compiler import translate_python_to_android` is the
  same line as before. The Android projects it writes are the same byte for
  byte.

### Added

- **Games.** An app can have a game: 2D, or 2.5D in the style of the DS-era
  RPGs, written in Python in `game/` and run by a Java engine that is the same
  on the phone and on the PC. Written by Rúben Rego as ApkPyGame, and part of
  ApkPy from this version (`apkpy_lib.game`).
  - `apkpy start NAME --game` makes an app with a game. Four templates: `menus`
    (start, shop, pause and results screens around the game), `blank`,
    `monster-rpg` (the opening of a monster-catching RPG, with a Studio to make
    one without code) and `tutorial` (a red square that follows your finger,
    explained step by step). `apkpy game init` adds a game to an app.
  - Eight more templates, each a whole short game of its kind to make your
    own, with its art, its sounds, a pause and a results screen, in English
    and Portuguese: `platformer`, `shooter`, `runner`, `bricks`, `adventure`
    (top-down, with keys and doors), `tap`, `puzzle` (a board with its rules
    in a small `Script`) and `world` (2.5D). All but the puzzle are made of
    components only, so the Studio changes every part of them. A test plays
    each to the end with a replay that wins it.
  - `enable_game()` in `writehere.py` gives the app `game_play()`,
    `game_resume()`, `game_get()`, `game_set()`, `game_last_result()` and
    `game_suspended()`. A game can open one of the app's screens and come back
    to the same world, even after Android closed the app meanwhile.
  - `python writehere.py` shows the game inside the Previewer, with Back and
    turning; `apkpy run`, `build` and `release` build it with the app.
  - `apkpy game studio`: the Studio, one window to make a game, for every game
    and not only the RPG. It changes the game's own Python, rewriting only what
    changed, so the code stays yours and can be changed by hand too:
    - **Objects**: each `@prefab`, its components as forms (made from the same
      schema the build reads), its animations playing from its sheet, and your
      own `Script` behaviours with their typed fields;
    - **Scenes**: their settings, camera, rules and the things in them;
    - **My game**: the size, orientation, scaling, background and variables;
    - **Levels**: paint tiles and place objects in Tiled maps (`.tmj`), or make
      a new level with a starter set of tiles;
    - **Sounds**: listen, bring in, or make a sound (jump, coin, laser,
      explosion...) or a short tune, here, from nothing;
    - and it plays the game inside the window, edits the data tables of
      `@dataclass` records, draws pictures pixel by pixel, makes the files for
      the phone and the Play Store, and keeps copies of the project.
    A project adds sections of its own with `tools/studio_kit.py`: the
    `monster-rpg` template's maps, story and monsters are one.
    Started in a folder with no project, or from **New game...** in its side
    bar, the Studio makes a game: choose the kind from its picture, name it,
    and it opens on it.
  - `apkpy game play` opens the game alone, in a window.
  - `only_if("keys >= 1", ...)`: an action that runs the actions after it only
    when its condition holds (a door that needs a key, a shop that needs coins).
  - `deflect()`: an action that sends a ball away from the paddle it touched,
    turned by where it touched it, so the player aims.
  - `Canvas`: pixels the game paints while it runs. Scripts set and read
    pixels and draw lines, rectangles, circles, fills and stamps of images;
    with `brush=` the player paints with a finger. It starts from a colour or
    from a PNG, and a replay leaves the same pixels on the phone and on the PC.
    `examples/games/sketch` is a drawing game made with it.
  - A body stopped by a solid collider now touches it: `OnCollide` runs once
    when they meet (a ball and a brick, a hero and a locked door).
  - `GridController` cannot walk into any cell a solid `Block` is on (a house
    several cells wide), not only the cell in its middle.
  - Games without code (physics, controllers, spawners, timers, tweens,
    animation, particles, Tiled maps, touch buttons, variables and rules) and
    with code: `Script` classes in a small, typed part of Python, translated to
    Java by the build. Many files under `game/`, `@dataclass` classes, data
    tables from JSON, saves, and an interface kit (buttons, panels, lists,
    tabs, toggles, sliders, a keyboard, bars).
  - A replay ends in the same state on the phone as on the PC. The engine only
    goes into the APK of an app with a game.
- **Arithmetic on values whose type only the running app knows**:
  `item["price"] * item["qty"]`, `row["a"] - row["b"]`, `total / count` with a
  parameter, `-item["delta"]`. `-`, `*`, `/`, `//`, `%` and `**` worked only
  between numbers the code proves; with an item of a list of dicts, the
  answer of an API or a parameter they stopped the build. Now the phone
  works it out with Python's answers (`2 * 2.5` is `5.0`, `7 // 2` is `3`,
  `"ab" * 2` is `"abab"`) and Python's `TypeError`, message and all, where
  Python stops (`"tea" - 1`, `"ab" * 2.5`). The sum of two such values is
  decided the same way, and so is the name of a `for` over a list
  (`for x in xs: total += x * 2`, `[x * 2 for x in xs]`). A value nothing in
  the app types -- a parameter no call gives a number -- times a whole number
  still stops the build: its text `"5"` cannot say whether it is the number or
  the str, and Python repeats one and multiplies the other.
- **Bitwise operators on whole numbers**: `&`, `|`, `^`, `<<`, `>>`, `~`
  and `&=`, `|=`, `^=`, `<<=`, `>>=`, with Python's answers (a negative shift
  count raises the same `ValueError`). They glued text, or stopped the build.
- **Positional-only and keyword-only parameters**: `def sub(a, b, /)` and
  `def box(w, *, h=2)`, on a function and on a method. On a function they
  stopped the build at the body, because the names were never declared; on a
  method they were refused.
- **`set()`, `{1, 2}` and `{x for x in xs}`.** `add`, `discard`, `remove`,
  `pop`, `update`, `clear`, `|`, `&`, `-`, `^` and their `|=` forms, `<=`, `<`,
  `==`, `issubset`, `issuperset`, `isdisjoint`, `in`, `len`, `sorted`, `for` and
  `str()`, with CPython's order for numbers: `{3, 1, 2}` shows `{1, 2, 3}`, and
  `{16, 1, 2, 3, 4}` shows `{16, 1, 2, 3, 4}`, as CPython builds a literal of
  constants another way. A set of text keeps the order its items went in
  (CPython's changes from one run to the next). What would show or behave
  another way stops the build with the reason: a set inside a list, a tuple or
  a dict, `json.dumps()` of a set, a set compared with a list, `frozenset`,
  and changing a set at the top of the file. After items are taken out and
  others put in, a set of numbers can list them in another order than
  CPython's, which keeps the gaps in its table; `sorted(s)` is the same on
  both.
- **`Counter` and `defaultdict`** from `collections`. `Counter(items)`, `c[k]`
  (0 for a missing key, and nothing added), `c[k] += n`, `most_common(n)`,
  `update()`, `subtract()`, `total()`, and `str()` as `Counter({'tea': 2})`.
  `defaultdict(int)` (and `float`, `str`, `bool`, `list`, `dict`, or a lambda
  that gives a constant) with `d[k] += 1`, `d[k].append(x)` and reads that
  add the key, as Python's do; `str()` as `defaultdict(<class 'int'>, {...})`.
  A read of a missing key that may not run (after `and`, in one branch of
  `x if c else y`) or runs again and again (a `while` test) stops the build,
  as do `c + d` (`c.update(d)` does it), `defaultdict(set)` and a Counter in a
  list.
- **Functions as values**: `f = double`, `steps = [double, inc]`,
  `{"add": add}`, `apply(double, 3)`, `return double`, then `f(x)`,
  `actions[op](a, b)` and `pick("x")(1)`. The wrong number of arguments raises
  Python's `TypeError`, with its words. `str()` of a function stops the build:
  CPython shows where it is in memory, which changes on every run.
- **The top of the file is worked out at build**: `N = len(NAMES)`,
  `SQUARES = [i * i for i in range(5)]`, `sorted(...)`, `"-".join(...)`,
  `math`, `set(...)` and `Counter(...)` become the literal CPython makes when
  the app starts. They vanished, and javac stopped on a name never declared.
  A name changed in place, or from a function, is not read by a later line.
- **`dict()`, `dict(a=1)` and `dict(d)`**, and **`[*xs, 3]`, `(*xs, 3)` and
  `{*q}`**.
- **A list of tuples shows as Python shows it**: `sorted(d.items())`,
  `list(d.items())`, `[(1, 2), (3, 4)]` and `most_common()` show
  `[('a', 1), ('b', 2)]`; they showed `[['a', 1], ['b', 2]]`.
- **Names Java cannot take are renamed before translating**: a variable or a
  parameter called `default`, `new`, `case`, `final`, `R`, `org` or `View`
  stopped javac far from its line. `area(new=3)` keeps working.
- **`confirm(..., ok="Sair", cancel="Ficar")` and `alert(..., ok="Entendi")`**
  choose the text of the buttons. Without them the buttons are the system's
  own, in the phone's language ("OK" / "Cancelar" on a phone in Portuguese);
  they were "OK" and "Cancel" in English in every app.

- **`container(on_click=...)`, `card(on_click=...)` and `set_state()`.** A box
  takes a tap like a button, and `answer:selected { ... }` in the stylesheet is
  the look `answer.set_state("selected")` puts on (`None` takes it off) -- an
  answer card that lights up when it is chosen. On the phone each state is a
  drawable and a text colour compiled with the app; in the Previewer the
  component is drawn again in its place.
- **Several backgrounds on one box**: `background: radial-gradient(...),
  radial-gradient(...), #0C0C14` stacks them as CSS does, the first on top --
  three glows on a screen, on the phone (a layer-list) and in the Previewer.
- **A coloured `box-shadow`**: `0 8px 24px rgba(124, 92, 255, 0.55)` glows in
  that colour (Android 9+ colours its shadows; the Previewer draws it).
- **Colours in code.** A fenced block in `markdown()` names its language and
  its words are coloured as an editor colours them -- ```` ```cpp numbers ````
  also numbers the lines (Python, JavaScript/TypeScript/JSON, C, C++, Java,
  Kotlin, C#, Go, Rust, Swift, HTML/XML/SVG and CSS). `syntax: html` on an
  `inputs(type="textarea")` colours as you type. One table of patterns for
  both runtimes, so a keyword is the same colour on the phone and on the desk.
- **`web_page(html=..., url=...)`: a web page inside the screen.** A WebView on
  the phone, with the page's own `<style>` and `<script>`; `page.set_value()`
  shows other HTML or an address (with `url=` the app asks for the INTERNET
  permission). The Previewer draws the HTML a lab or a help page writes --
  headings, paragraphs, lists, bold, code, links, and the colours and sizes
  its `<style>` gives tags, classes and ids -- and opens an address in the
  computer's browser.
- **`draw_pad()`: a box to sign or scribble in with a finger.** A signature on
  a delivery, a sketch, a note by hand. `pad.save("signature.png")` keeps it
  as a PNG in the app's folder (`files.path("signature.png")`), `pad.clear()`
  wipes it, `pad.is_empty()` says whether anything is drawn, and
  `on_change=` hears each stroke. `hint="Sign here"` shows while it is empty;
  `pen=` is the line's width. The stroke is smoothed the same way on the
  phone and in the Previewer, a stroke down the box does not scroll the
  screen, and the drawing survives turning the phone. CSS: `color` (the ink),
  `background-color`, `border-color`, `border-radius`, `height`, `hint-color`.
- **The keyboard of a field.** `inputs(type="email")`, `type="phone"` and
  `type="url"` open the keyboard for each (a phone field in the Previewer
  takes the keys of a dial pad). `action="send"` (or `"next"`, `"done"`,
  `"search"`, `"go"`) is the key in the keyboard's corner and
  `on_submit=send` what it does: `send(text)` gets the field's text, or
  nothing if it takes no parameter. "done", "search" and "go" close the
  keyboard, "send" keeps it open for the next message, "next" moves to the
  next field; Enter does the same in the Previewer. A search field has the
  search key on its own. `autofill="email"` (`"password"`, `"new_password"`,
  `"username"`, `"otp"`, `"name"`, `"phone"`, `"address"`, `"postal_code"`)
  tells password managers and the keyboard what the field is.
  `hide_keyboard()` closes the keyboard -- after a search, so the results
  are not under it -- and `field.focus()` puts the cursor in a field and
  opens it, also as the screen opens.
- **A one-line field is one line on the phone.** A text or search field had
  no `android:inputType`, which makes an EditText multi-line: Enter typed a
  new line and the field grew, where the Previewer's field stays one line.
  It is now `inputType="text"`, and Enter moves to the next field as it does
  on the desk. A `type="textarea"` keeps its new lines.
- **`alert()` and `confirm()` in the app's own style.** A `dialog { ... }`
  block (with `dialog_title`, `dialog_message`, `dialog_ok` and
  `dialog_cancel`) draws them as the app's card -- background, border,
  corners, the colours and size of the text, buttons with a colour or a
  gradient -- on the phone and in the Previewer, with the screen dimmed
  behind. Without the block they are the system's, as before.
- **A floating bottom bar.** `bottom_nav { margin: 16px; border-radius: 28px;
  background-color: rgba(20, 19, 34, 0.78) }` makes it a card off the edges,
  with the content running on under it; `color`, `active-color` and
  `indicator-color` colour the items and the pill (they work on the bar that
  does not float too).
- **`shimmer: 2.4s`**: a band of light that crosses a box again and again, the
  shine on a progress bar (a colour may follow the time).
- **Line icons.** An `.svg` drawn with strokes -- Lucide, Feather, Tabler,
  Heroicons outline -- is drawn as it looks in a browser: `stroke`,
  `stroke-width`, `fill` and `style` read from the element or from the
  `<svg>`/`<g>` around it, `<line>` and `<polyline>`, round ends and corners.
  It used to be refused ("draws with strokes and no fill"). Minified path data
  whose arc flags are written together (`a2 2 0 013 5`) is read too.
- **`icon-size` on a button** (`icon-size: 17px`), on the phone and in the
  Previewer; it was 20 whatever the stylesheet said.
- **Gradients: `background: linear-gradient(...)` and `radial-gradient(...)`.**
  An angle (`135deg`, `0.25turn`) or a direction (`to right`, `to top left`),
  any number of stops with or without positions, `circle` or `ellipse` at a
  position, and `repeating-linear-gradient()`. On a screen, a container, a
  card, a button or a label, with its corners, border and shadow; the text
  inside stays on top. `background-image` keeps a `background-color` under
  it, so a scrim from `transparent` to `rgba(0, 0, 0, 0.6)` darkens it. On the
  phone it is a drawable of the app's own (`ApkpyGradient`, named from the
  layout's XML, so the layout, padding and shadow work as for a colour); in
  the Previewer the same geometry drawn with Pillow -- under the text of a
  card too, in the place its alignment puts it. A button with a gradient keeps
  a press: Android's ripple, and a veil in the Previewer. `background: <colour>`
  is read too, as `background-color`.
- **`rgb()`, `rgba()`, `hsl()` and `hsla()` in a stylesheet**, with commas or
  spaces, channels as numbers or percentages, the alpha as `0.5` or `50%`, and
  the hue in `deg`, `turn`, `rad` or `grad`. They used to reach the phone's XML
  as written, which the build refused, and stopped the Previewer when it
  opened. A `Theme(...)` takes the same forms.
- **`opacity` on any component.** It was read on an image only; now a
  container, a card, a button or a label fades with everything inside it
  (`android:alpha` on the phone).
- **See-through colours in the Previewer.** A glass panel
  (`background-color: rgba(255, 255, 255, 0.15)`) shows the colour behind it
  instead of its own at full strength, a text colour with alpha is mixed over
  what it sits on instead of stopping the Previewer, and a component with
  `opacity` is mixed towards what is behind it -- through a hover, a fade and a
  redraw.

- **Reminders: `notify(..., at="09:00")`** posts the notification at that
  time, even with the app closed, and `repeat="daily"` or `"weekly"` posts it
  again. `at=` is the next 09:00, or a day and an hour (`"2026-11-07 09:00"`),
  or what the person typed in a field. It comes back after the phone restarts
  and after the app is updated; `notifications.cancel(id)` takes it away
  before it is due, and opening the app sets again what Android forgot when
  the app was stopped. Android may post a reminder later to save battery --
  by up to three quarters of the time it waited and never more than an hour,
  so one for 09:00 set the evening before can come at 10:00. `exact=True`
  asks for it to the minute: from Android 12 that is a page of Settings,
  "Alarms & reminders", opened once, the first time; when the person allows
  it, the reminders waiting are set again to the minute, and if they do not,
  it is as without it. Only an app that writes `exact=True` declares the
  permission (`SCHEDULE_EXACT_ALARM`), and the Play asks such an app why it
  needs it. The build refuses a time it cannot read. In the Previewer it is
  posted while the Previewer is open, and the first `exact=True` shows the
  page as a sheet.
- **`clock.alarm(7, 30, "Wake up")` and `clock.timer(480, "Pasta")`** set them
  in the phone's clock app, where they ring with the app closed. No
  permission the person sees.
- **`phone.call(number, on_result=...)`** places the call at once
  (`phone.dial()` only opens the dialler). Android asks the person the first
  time.
- **`calendar.events(start="", end="", on_result=...)`** reads what is in the
  calendar: a JSON list of events (title, start, end, all_day, location,
  notes, calendar), the week from today when no time is given. Android asks
  the person the first time. The Previewer answers a few made-up events in
  the same shape.
- **`gallery.save(path, album="", on_result=...)`** puts a picture or a video
  in the phone's gallery, in an album named after the app or the one given.
  No permission from Android 10 on. On the desk the gallery is
  `~/.apkpy/gallery/<album>`.
- **`clipboard.paste()` and `clipboard.has_text()`** read what the person
  copied.
- **`display.on_screenshot(fn)`** calls `fn` when the person takes a
  screenshot of that screen (Android 14 and later; it answers
  `"unsupported"` before). In the Previewer, Ctrl+Shift+S takes one.

### Fixed

- **A label's own `padding` is used.** In a card or on a screen, a label is
  set 16dp in from the sides unless it says otherwise -- but `padding: 0px`
  did not say otherwise: "$486.20" sat 16dp right of "Spending" in the same
  card, on the phone and in the Previewer. The padding a label is given now
  replaces that indent, and with no background it is room around the text
  (top and bottom included), as in CSS. Four example apps move: their
  labels said `padding` and now get it.
- **A ring's percentage is the same on both sides.** 5 of 8 is 62.5%: the
  phone said 63% and the Previewer, rounding halves to even, 62%. Both say 63%.
- **Words placed over a picture are as wide as their text.** A column at
  `position: absolute` with only `left`/`top` set, in an app with a `Theme`,
  stayed 25px wide in the Previewer: "Morning reset" read "M".
- **A negative margin no longer closes the Previewer.** `margin: -8px ...`
  stopped it with "bad pad value", and on the phone the sign was lost: 8dp.
  A negative margin now counts as 0 on both.
- **Text over a picture is not reported for contrast.** The check (`U2035`)
  measured white words over a photo against the page behind it -- 1.07:1 --
  though what is behind them is the picture, which no colour stands for. A
  pill or a button over a picture that paints its own fill is still measured
  on it.
- **An `id=` the build cannot write out stops the build** (`U2033`) instead
  of being dropped: the component kept its styles in the Previewer and lost
  them on the phone. Inside a `for` over a list written in the file, an id
  chosen with `"a" if done else "b"`, joined with `name.lower()`, or taken
  from a tuple (`left[0]`, `left[-1]`) is now worked out while building.
- **A list or a dict read out of another one shows as Python shows it.**
  `str(d["a"])` of `{"a": ["tea"]}`, `str(rows[0])` of a list of lists,
  `f"{row}"` and `"%s" % row` in a `for` over one, and an item of a
  `defaultdict(list)` showed the JSON the phone keeps it as -- `["tea"]` for
  `['tea']`, `{"k":"v"}` for `{'k': 'v'}` -- with no word.
- **`def f(x, *_)` takes the values it does not read.** `f(1, 2, 3)` stopped
  in javac, far from the line: the unread `*_` was left out of the method and
  the call kept its three values. They are left out of the call too (and
  `**_` keywords the same); one that calls a function stops the build, as
  Python would still run it. Handed on as a value (`g = f`), such a function
  is refused, as the call through the value checks how many values it gets.
- **Number keys made in a loop are refused where they are read back.**
  `{x: x * 2 for x in xs}` and `d[x] = 1` in a `for` over a list of numbers
  made a dict whose keys `str(d)` showed as `'1'`. As for `{1: ...}` written
  out, the build now stops there (`U2033`); `d[3]` and `3 in d` still work.
- **A field low on a scrolling screen stays in sight when the keyboard opens.**
  Since Android 15 an app's window runs edge to edge, and the keyboard gives
  the screen its height as padding instead of shrinking it: the screen no
  longer scrolled the field into view, and you typed into a field you could
  not see -- the same for the next field "next" moved to. The screen now
  scrolls it above the keyboard (a tall `textarea` from its top).
- **A field's text is the phone's size in the Previewer.** A field you type
  in with no `font-size` was 13px on the desk and 18sp on the phone (the
  size Android gives an EditText), so a form looked smaller than it is.
- **A field's error, `validate()` and a draw pad inside a background job** are
  refused as calls that need a screen (J7004), with what you wrote
  (`name.set_error()`, `pad.clear()`). They read "not translated inside a job
  yet" (J7005) and the name of an internal command, and the Previewer ran
  them. `hide_keyboard()` and `field.focus()` are refused the same way.
- **Python 3.14.** It removed `ast.Str` and `ast.Num`, which until 3.13 still
  matched every string and number in the tree. On 3.14 an app that assigned a
  name (`total = count`) or used an f-string with a field stopped the build
  with C4001, "module 'ast' has no attribute 'Str'". The tests now also run
  as 3.14 would, without them, and Python 3.14 is in the CI.
- **The Previewer's reload in a virtual environment on Windows.** There a
  venv's `python.exe` is a launcher that starts the real Python as one more
  process, so the app did not recognise the watcher as its parent, became a
  watcher itself and started copies of the app without end. The app now
  recognises the watcher one step up as well. Reported by the ApkPyGame
  authors.
- **The Previewer's reload test on Linux:** an error's file name was taken from
  a Windows path with `os.path.basename`, which on Linux kept the whole path.
- **A number handed to a function stays a number in a list.** `made(n)` with
  `return [n, 1]` showed `['2', 1]` when another function had a parameter
  called `n`: the parameters were read as one scope for the whole file.
- **What answered something else in silence now stops the build, with the
  reason:** `a @ b` (it was `""`); `{**d, "b": 2}` (it lost `d`); a dict with
  numbers for keys where its keys are read back (`str(d)`, `for k in d`,
  `sorted(d)`, `most_common()` showed `'1'` for `1` -- looking a key up, `d[1]`,
  `1 in d`, `d.get(1)`, works); and a function one call gives a number and
  another text, that puts the value in a list (`[n]` showed `['2']` for 2).
- **`[*q]` and `(*xs, 3)`** showed `['']` and `('', 3)`.
- **`int(sum(prices))` with decimals gives the whole part**, as in Python.
  It stopped with `ValueError: invalid literal for int() with base 10:
  '6.75'`: the sum was read back as text. The same for `int(a - b)`.
- **`7.0 % 0` says `float modulo by zero`**, Python's words; it said
  `float modulo`.
- **`if xs:` inside a function is false for an empty list passed in.** The
  list arrived as its JSON text, `"[]"`, which is not empty, so
  `def first(xs): return xs[0] if xs else None` answered `""` for `first([])`
  instead of `None`. A parameter that every call fills with a list or a dict
  is one inside the function now, the way a parameter that every call fills
  with a number already was. `", ".join(d)` of a dict joins its keys.
- **Python that answered something else, in silence:** `if x:` on an item of a
  list (`[]`, `{}` and `None` in a list were true); `s.startswith(("a", "b"))`
  and `endswith()` with a tuple (they looked for the text of the tuple);
  `list("abc")` (it gave `"abc"` back); `(a, b), c = ...` (the inner pair was
  lost); `str(re.findall(...))` (it showed `["1","22"]`, not `['1', '22']`).
- **`True + True` is 2.** It stopped in javac.
- **What stopped in javac, far from its line, stops the build at that line
  with what to write instead:** `def f(*args)` and `def f(**kwargs)` when the
  body reads them, `f(*items)` and `cart.add(**options)` on the app's own
  functions and methods, `b"..."` and `2j`. A `*_` the body never reads is
  left out.
- **The advice for builtins is up to date.** `print`, `any`, `all`, `zip` and
  `enumerate` were still named as not translated; `range()`, `zip()` and
  `enumerate()` used as a value now say they translate as the list of a
  `for`.
- **A label's own `background-color` in the Previewer.** The phone has drawn
  it, with the label's padding and corners; the Previewer drew the parent's,
  so a pill badge was plain text. It is drawn now, rounded, over whatever is
  behind the label.
- **The contrast check (`U2035`) reads a see-through background over what is
  behind it**, and a text colour with alpha over its background. White text on
  a translucent white card on a red screen was reported at 1.00:1, and text at
  60% white at the ratio of full white.
- **A chart is as wide as its `width`.** `chart(kind="ring")` with
  `width: 92px` filled the whole line on the phone, so the text beside a ring
  in a row was squeezed to a sliver and wrapped one letter per line. The
  Previewer keeps the width too.
- **A flex row lays out what is in it the way CSS does, on the phone.** A
  column with no width starts as wide as its content (it was as wide as the
  row, so seven day columns were cut to equal slices and clipped the circles
  inside them), and a label or a button with `width: 48px` is that wide (it
  was as wide as its text).
- **A grid card is measured at the width of its cell.** It was measured at the
  width of the grid and then put in half of it, so a title that wrapped to a
  second line pushed the text under it out of the card.
- **A rule's shorthand wins over a wider rule's longhand.** With
  `label { padding-left: 0 }` and `badge { padding: 6px 12px }`, the badge has
  12px at the left, as in CSS; it had 0. The same for `margin`,
  `border-radius` and `border`.
- **The Previewer:** a long screen with a gradient took minutes to draw (the
  gradient was composed again for every label on it); a rounded label (an
  avatar, a badge) drew and cleared itself every 45 ms, and a screenshot
  caught it as a dark square half the time; an empty 32x32 circle was drawn
  32x44; a label with a `width` in a flex row stayed as narrow as its text; a
  button with `padding: 8px 0px` got the default side padding and broke a
  short word letter by letter; and a narrow child in a column ignored the
  column's `align-items`.
- **Screens open faster on the phone.** A flex or grid box measured each child
  three times, and each of those measured its own children three times: a
  label four boxes deep was measured 81 times before the first frame. A child
  is now measured again only when the answer can change, and the box's own
  settings are read once instead of on every pass -- a profile screen spent
  105 ms measuring and now spends 61. The first `web_page()` of the app no
  longer costs its screen 130 ms: the WebView is loaded while the first
  screen sits idle. And `shimmer` draws only while it is on screen, at 60
  frames a second; it kept a screen nobody saw redrawing 120 times a second.
- **A CSS value written over several lines is read.** A `background:` with
  three gradients, one per line, was dropped without a word.
- **A label with only a border is drawn with it in the Previewer** (an answer
  letter in a box).
- **A row's chip that hugs its content grows with it in the Previewer.** A
  chip measured before its text arrived kept that first width and cut
  "185 XP" to "1".
- **A button wears its stylesheet's padding.** It was only on its shape, and
  MaterialButton's own 16dp at the sides beat it: `padding: 8px 0px` on seven
  keys in a row broke "Tab" into one letter per line.
- **`apkpy run --release` makes an APK that installs.** It was unsigned, and
  a phone refuses an unsigned APK, so `--usb` and `--qr` installed nothing.
  It is now signed with the debug key, as a debug build is. The Play refuses
  an app signed with that key, so a published build is still made with
  `apkpy release`.
- **An outlined or text button is no longer reported at 1.00:1 contrast.**
  Its background is see-through, and the check (`U2035`) read its primary
  words on the primary colour instead of on what is behind the button.
- **`inputs(type=...)` with a type ApkPy does not make stops the build with
  a clear message**, and suggests the closest one (`type="pasword"`). A
  `type="phone"` field was left out of the phone's screen in silence, and the
  build then stopped in javac on a field it could not find.

### Tests

- 2,993 unit tests, 260 transpile checks and 310 game tests, all passing.
  Programs written for each piece of the language -- 368 of them -- ran as
  generated Java on the JVM and in CPython. By how often each piece is used,
  95.1% of the language now gives CPython's answer on the phone; the rest
  stops the build at its line, but for whole numbers past 64 bits.
- The games: their tests with pytest, and the engine's own Java tests. The
  eight new templates, the menus and the RPG were played on a phone (a Xiaomi
  with Android 16), and a replay ends in the same state there as on the PC.
- The four showcase apps were made again and every tab opened on that phone.

---

## [1.14.2] - 2026-10-30

Sorting with `key=` and the `json` module: `sorted()`, `list.sort()`, `min()`
and `max()` take a key inside a function, and `json.loads()` / `json.dumps()`
read and write what CPython does. Lists and dicts answer as CPython's do:
their items keep their type when compared and copied, and a list changed
through a second name stops the build instead of answering differently.
Notes: [releases/1.14.2.md](releases/1.14.2.md).

### Added

- **The Previewer reloads when you save.** `python writehere.py` watches the
  app's folder: saving a `.py` file there, or in a folder directly inside it,
  starts the new code behind the open window, on the same screen, with the
  screens behind it for Back, each scrolled as it was. What was typed and chosen
  comes back by the component's `id` -- text fields (never a password),
  switches, checkboxes, sliders, radios, selects, dates, chips, segmented
  buttons and a pager's page -- and so does how far the screen was scrolled,
  unless the new code starts that component differently. The old window
  closes once the new one is drawn, about half a second after the save: a
  second Python waits with ApkPy already loaded. A save that changes only
  `style` goes to the open window, which redraws in place. The editor keeps
  the keyboard. A change that does not start leaves the window running the
  last version, with the error and its line on it; the terminal has the
  whole traceback. `APKPY_RELOAD=0` turns it off.
- **`apkpy logs`: what the app prints on the phone, as it runs.** With the
  phone connected by USB, it shows the app's `print()` as it was printed,
  ApkPy's warnings and errors, and a crash with its error and the line of
  `writehere.py` it came from, with the line's text:
  `at writehere.py, line 13: n = int(field.get_value())`. The line comes from
  a map `apkpy run` and `apkpy build` keep in `~/.apkpy/lines/`, outside the
  project; the Java line stays beside it. It finds the app by the
  `application_id` in `apkpy.toml` (or `--app`), waits for it to be opened,
  and follows it through a crash and a reopen. `--all` adds what Android
  itself writes in the app's process; `--device` picks a phone when more than
  one is connected.
- **`import json`: `json.loads()` and `json.dumps()`.** `loads()` reads JSON
  while the app runs; a text that is not JSON raises `json.JSONDecodeError`
  (a `ValueError`) with CPython's message, line and column, word for word.
  `dumps()` writes CPython's text, with `indent=`, `sort_keys=`,
  `ensure_ascii=`, `separators=` and `allow_nan=`. `from json import loads,
  dumps` and `import json as j` work too. With `files`, they keep data in a
  file: `json.loads(files.read("data.json"))`. A call given text written out
  in the source is worked out while the app builds, so
  `CONFIG = json.loads('{"theme": "dark"}')` works at the top of the file.
  `json.load()` / `json.dump()`, `default=` and the other keywords that hand
  over a function, and a `json` call at the top of the file on a value only
  known while the app runs stop the build and say what to write instead.
- Example `47_saving_with_json.py`: a reading list kept in `books.json`, with
  the file's text editable on the screen.

- **`key=` for `sorted()`, `list.sort()`, `min()` and `max()`.** A lambda of
  one parameter (`key=lambda r: r["price"]`), the name of a function
  (`key=len`, or a `def` of the app), `str.lower`, or `d.get`, with
  `reverse=` and `default=`. Each key is worked out once per item and the
  order is stable, also reversed, as in CPython. A key read from a list or a
  dict keeps its type, so a price of 10 sorts after 9; so does a field of an
  object that holds `0` at first and `2.5` later. `top = max(items, key=len)
  if items else None` is translated as the `if` it stands for. A `key=` at the
  top of the file, inside a lambda or in the test of a `while` stops the build
  and says where to move it.
- Example `46_sorting_with_key.py`: a scoreboard ordered by score, by name or
  in the order players joined.

### Fixed

- A whole number appended to a list stays a number: `[len(w) for w in words]`
  held `'2'` and `'12'`, so `str()` showed quotes and `sorted()` put `'12'`
  first.
- A float appended to a list stays a number, as `d[k] = x` already stored
  it: `prices.append(price * qty)` stored text, so `str(prices)` showed
  quotes, `json.dumps()` wrote `"3.5"`, and `sorted()` stopped the app with
  `TypeError: '<' not supported between instances of 'str' and 'float'`.
- A list appended to a list stays a list: `[sorted(g) for g in groups]` held
  the JSON text of each group.
- An item read from a list or a dict and put into another one keeps its type:
  `b["n"] = a["n"]` stored `'5'`, and a request body sent it as text.
- A name given an item of a list or a dict keeps the item's type:
  `k = data["n"]` then `json.dumps({"k": k})` wrote `{"k": "5"}`,
  `[first, 1]` held `'10'`, and `sorted([first, 3])` stopped the app with
  `TypeError`. The same when the name is given an item again in a loop, or
  in each branch of an `if`.
- `sorted(NUMS, key=abs)` anywhere in the app made `max(NUMS)`, `min(NUMS)`
  and `NUMS[0]` text in every function: `[1, max(NUMS)]` held `'12'`.
- `storage.set(name, value)`, `storage.get(name, default)` and
  `storage.delete(name)` with the key in a name, an f-string or any
  expression used the key `""` on the phone: every value went to one place
  and each overwrote the last. A default in a name was `""` too. A key with
  quotes in it broke the Java, and two `storage.delete()` of one key in a
  function stopped javac.
- `on_click_navigate(detail, {"id": item["id"]})`, the data given without
  `data=` as the API reference shows it, opened the next screen with every
  `get_param()` at its default. So did a `transition` given third.
- `set_items([{"title": text}])`, a list written in the call with a name in
  it, showed an empty row on the phone; a name on its own in the list was
  left out.
- `markdown(...).set_value(text)` stopped the app on the phone with
  `ClassCastException`, and changed nothing in the Previewer. Both draw the
  new text now.
- An app that used `speech.say()` and not `speech.listen()` did not compile:
  `package ApkpyKitActivity does not exist`.
- A list, a dict or a text at the top of the file above 64 KB stopped javac
  (`cannot find symbol`, or `constant string too long`); it is built from
  pieces now.
- `gap` on a `virtual_collection(row=...)` spaced the rows in the Previewer
  and not on the phone, where the cards touched.
- Two items of a list or a dict compare as CPython compares them: numbers as
  numbers, text as text, and a number against text raises `TypeError`. The
  largest of `[9, 12, 10]` found in a `for` was `9`, because the items were
  compared as text; `max(["10", "9", "011"])` was `"011"`.
- The variable of a `for` over a list keeps the item's type when it is
  copied: `[x for x in scores]` held `'9'` and `'12'`; and over a list
  written out, `for x in [4, 9]` and `for g in [[1], [2]]`, too.
- An item of a list of numbers written at the top of the file is a number:
  `best = NUMS[0]`, `max(NUMS)`, `sum(FLOATS)` and `NUMS[1] * 2`, which
  stopped the build.
- A number worked out by `sum()`, `abs()` or `round()`, or a sum with one on
  one side, goes into a list, a dict and `json.dumps()` as a number:
  `json.dumps(sum(prices))` wrote `"22.25"`, and `sum(prices) + 30.5` was
  glued as text. So does a name given one: `a = sum(xs)` and
  `b = sum(ys)`, then `a + b`, gave `34` for 3 + 4. `max(a, b)` with a number
  among them is a number too, and `[n if ok else 0]` keeps each branch's
  type.
- What a function of the app returns, when every `return` gives a list, a
  dict or text, is read as that: `str(evens(xs))` showed the JSON `[2,4]`,
  and `"te" in names()` was `True`, finding the letters inside it. A
  parameter the function appends to is a list inside it too.
- `isinstance()` of an item of a list says what the item is: `"10"` read
  from a list was an `int`.
- `a = str(name.startswith("p"))` kept Java's `false`; it is `False`, as
  when written straight into the text.
- `def add(x, tags=None)` with `if tags is None: tags = []`, and any
  parameter given a new value inside an `if`, stopped javac with "variable
  tags is already defined".
- A refusal inside a comprehension names its variables as they were
  written; it showed `_apkpy_c2 * 2` for `x * 2`.
- On Python 3.9 and 3.10, a message that quotes a `lambda` without
  parameters writes `lambda: x`, as on the other versions; it wrote
  `lambda : x`.
- `int()` and `float()` of a text that is not a number raise Python's
  `ValueError` with CPython's message: `invalid literal for int() with base
  10: 'x'` and `could not convert string to float: 'x'`. They raised Java's
  `NumberFormatException` (`For input string: "x"`), which is what a crash,
  `apkpy logs` and `str(e)` in an `except ValueError` showed. `int()` also
  reads `1_000`, and `0x1f` with base 16 or 0, as CPython does; `float()`
  reads `inf` and `1_0.5`, and no longer reads `1.5f` or `0x1p3`, which
  Java took and CPython refuses. `int(None)` is CPython's `TypeError`.
- `markdown()`, `rich_text()`, `tree_view()` and the rows of a
  `virtual_collection(template=)` that name no colour of their own take the
  screen's `color`, then the Theme's text, then the colour that reads on what
  is under them -- the same rule on the phone and in the Previewer. Without a
  Theme the phone gave them a dark theme's colours: markdown was white on a
  light screen, and template rows were dark cards. The Previewer drew them
  black, also on a screen its author had made dark.
- A `label()` with no colour of its own follows the same rule, and reads on
  the card or container it sits in. Android drew it in Material's secondary
  grey (`#757575`) where the Previewer drew `#212121`.
- With a Theme, an inherited colour that does not read on what is under it
  gives way: the Theme's dark text in a dark card, or on a screen made dark,
  is light now, and a screen's `color:` reaches its labels (the Theme wrote
  its text as every label's own, so the screen's colour never got there). A
  colour the app names for the component itself always wins. The
  accessibility report (U2035) reads the colour that is drawn, so it no
  longer reports those labels and still reports what is unreadable.
- The top bar (`app_bar()`) without a Theme is dark in the Previewer too, as
  on the phone; it took the screen's colour under a white title. On the
  phone, a light `body` or bar background gets dark title text instead of
  white.
- The top bar runs under the status bar in its own colour on the phone, as
  in the Previewer, and the clock and battery follow its colour. The strip
  above it was the screen's colour: a light band over a dark bar. A
  `font-size` on the bar reaches the title on the phone (it was always
  Material's 20sp there).
- Previewer: a `button()` with no colour is Material's own button, as on the
  phone: the primary colour, white 14sp text, a 36px fill. It was grey with
  dark 11px text. Buttons that name no size have the phone's 14sp text; the
  top bar's title is the phone's 20sp and starts where the phone's does.
- `last = xs.pop()`, `v = d.pop(k, default)` and `g = d.get(k, default)` keep
  the item's type: `[last]` was `['9']` where CPython has `[9]`.
- Previewer: **bold**, *italic* and `code` in markdown are the size of the
  text around them, and headings are their full size again: the font was
  read in points and written back in pixels, 11px beside 14px text.
- Previewer: markdown and a tree have the phone's padding when the CSS gives
  none (10 at the sides), the rows of a list start their text where the
  phone does, a tree has no lines between rows (the phone has none), and
  markdown reads `secondary-color` and `accent-color` as the phone does.
- Previewer: a number field (`type="number"`) gets its placeholder back after
  `set_value("")` or a click away; it stayed blank.
- Previewer: a heads-up notification floats over the app with the screen
  showing around it, as on Android; it sat on a grey band that hid the top
  of the window, the app bar included.
- Previewer: `screen.get_param("id", "0")` is the text it stands for:
  `int()` of it raised `TypeError`, and `== "42"` was `False` after opening
  the screen with 42.
- Previewer: `json_get(text, "items.0")` gives the object as the phone does,
  in JSON (`{"id":1}`); it gave Python's `{'id': 1}`, which no JSON reader
  takes back.
- Previewer: a field given a value while its container was hidden came back
  with the hint's grey once shown, as if it were empty.
- Previewer: Back returns to where the screen was scrolled, as on Android,
  and so does a tab of the bottom bar brought forward; it went back to the
  top. A screen opened again starts at the top, as a new Activity does, and
  a screen drawn again (a turn, a new theme or language) keeps its place.

### Changed

- A name used at the top of the file above the line that makes it stops the
  build (`E1201`), as Python stops: `button("Save", command=save)` above
  `def save():` built and ran on the phone while the Previewer ended with
  NameError. The message says which line makes it, and that
  `command=lambda: save()` also works.
- One list or dict changed through a second name stops the build (`U2033`)
  where CPython would show the change under the first name too, and the
  phone would not: `l2 = l1` then `l2.append(x)`, `row = rows[0]` then
  `row["done"] = True`, `.append()` on the variable of a `for`, a default
  `tags=[]` that the function changes or hands on, and `add(CART, "tea")`
  when `add()` appends to the list it is given. Each one built and ran
  before, and answered differently. The message gives the form that answers
  the same on both: `list(l1)`, `rows[0]["done"] = True`, `tags=None`,
  `CART = add(CART, "tea")`. A second name that is only read, or never read
  again, still builds.
- The data of `on_click_navigate()` in a name, or a dict whose keys are
  worked out, stops the build (`U2033`) and says to write the dict in the
  call: each key is an extra of the Intent, and it was dropped without a
  word. `set_value()` on a `rich_text()` or a `tree_view()` stops the build
  too, where it stopped the app.

- `SECURITY.md` names the latest release on PyPI as the one supported; it
  still named 1.13.x.

### Tests

- 2,654 unit tests and 258 transpile checks, all passing.
  Programs generated at random were run as generated Java on the JVM and in
  CPython, 1,261 of them, and every difference found was fixed or now stops
  the build. The test app of `tests/features/test_shared_containers.py`
  gave the same six answers as CPython on a phone.
- The suites also run on Python 3.9, 3.10 and 3.12 on GitHub, so each version
  `setup.py` names is one a run checks.

---

## [1.14.1] - 2026-10-25

Classes reach the phone: a `class` in `writehere.py` or in a helper module is
translated, and an object behaves as it does in CPython.
Notes: [releases/1.14.1.md](releases/1.14.1.md).

### Added

- **Classes.** `__init__`, methods, one parent class and `super()`, class
  attributes (`Shape.count += 1`), `@staticmethod`, `@property`, and
  `__str__`, `__repr__` and `__eq__`. Every name that holds an object sees
  the same changes, so `tasks[0].done = True` is seen through the list and
  through any other name. `is` asks whether two names hold the same object,
  `isinstance()` and `type(x).__name__` follow the family tree, and the
  method that runs is the one of the object's own class. Reading a field
  that was never set raises `AttributeError`. A field that is always given
  the same kind is read as that kind, so `self.price * self.qty` is
  arithmetic. A method can be handed over as a value, `command=cart.clear`.
  An object made at the top of the file is made once, when the app starts.
- **`@dataclass`.** The `__init__`, `__repr__` and `__eq__` CPython writes
  from the fields, unless the class writes its own: `field(default=...)`,
  `field(default_factory=list)`, `init=`, `repr=`, `compare=`, a dataclass
  parent, `ClassVar` and `__post_init__`. `frozen=True`, `order=True` and
  `InitVar` stop the build with a line that says what to write instead.
- **Errors of your own.** `class TooLong(ValueError): pass` is raised and
  caught like Python's own errors: `except ValueError` catches it,
  `except TooLong` catches its subclasses, and `str(e)` is its message. An
  `__init__` that hands the message on with `super().__init__(message)` can
  give it a default, used by `raise NotFound()`.
- **Classes in a helper module.** `import shop` and then
  `shop.Product("tea", 2.0)`, translated with the classes of
  `writehere.py` -- dataclasses and error classes too
  (`except shop.SoldOut`).
- Example `examples/44_classes.py`: a month's budget with `Entry`,
  `Expense`, `Income` and `Budget`.
- Example `examples/45_dataclasses_and_errors.py`: a pantry list where each
  line is a dataclass and wrong input raises an error of the app's own,
  whose message the screen shows.

### Fixed

- A module-level list that a function gives a new value with `global`
  (`ITEMS = [...]` inside a function) was walked by `for` and searched by
  `in` as the list written at the top of the file, before the function ran.
  `ITEMS[0]` already read the new one. Present in 1.14.0.
- `str()` of a comparison or of a flag, put in a list
  (`[str(a == b), "x"]`), showed as `true` / `false` when the list was
  shown, where CPython shows `True` / `False`.
- The AGENTS.md that `apkpy init` writes listed as refused much of the
  Python that 1.14.0 translates (unpacking, comprehensions, `sorted`,
  `print`, several `except`). It lists what is translated now, classes
  included.
- A class left inside a function says to move it to the top of the file.

### Checked

- 46 class tests, three of them whole apps whose generated Java runs on the
  JVM against CPython; 3 tests of classes in a helper module; the three
  suites (2422 features, 44 core, 258 transpile).
- The 89 example apps swept against 1.14.0: none stops building that built
  before, examples 44 and 45 build, and the only other change in the
  generated code is the `str()` fix above.
- Both examples built with Gradle and run on a phone with Android 16: at
  every step each showed the labels CPython shows (9 of 9 and 8 of 8).

---

## [1.14.0] - 2026-10-20

The Python you write every day reaches the phone, Python that answered wrong
there now answers what CPython answers, an app can sign in with Microsoft or
any OpenID Connect provider, and the Previewer checks HTTPS certificates.
Notes: [releases/1.14.0.md](releases/1.14.0.md).

### Added

- **Python that stopped the build now translates.** Unpacking (`a, b =
  parts`, `a, b = b, a`, `for key, value in d.items()`, `enumerate()`,
  `zip()`, `first, *rest = items`, `a = b = 0`); changing an item
  (`row["k"] = v`, `items[i] = v`, `row["k"] += 1`, `del items[0]`); `None`
  and `is None`; `a or b`, `not x` and a comparison kept in a name; chained
  comparisons (`0 < x < 10`); the list methods `pop`, `insert`, `remove`,
  `sort`, `reverse`, `index`, `extend`, `clear`, and `sorted()` and
  `reversed()`; the dict methods `get` with a default, `keys`, `values`,
  `items` and `pop`; list and dict comprehensions inside a function, with
  `any()` and `all()`; `lstrip`, `rstrip`, `zfill`, `capitalize`,
  `swapcase`, `isalpha`, `isalnum`, `isnumeric`, `ljust`, `rjust`,
  `center`, `splitlines`, `chr`, `ord`, slices with a step and text
  repeated with `*`; f-string widths, alignment and percentages, `{x!r}`,
  `.format()` and `%` formatting; default values, `*args`, `**kwargs`, a
  function inside a function, recursion and a `lambda` kept in a name;
  `raise`, `try ... else`, more than one `except` (with CPython's family of
  error types) and `assert`; `print()`, to Logcat; `bool()`, `divmod()` and
  `pow()`.
- **`for ... else` and `while ... else`** inside a function: the `else` runs
  when the loop ends without its own `break`.
- **Tuples as values.** A tuple is read like a list and shows like a tuple,
  `(1, 2)` and `(1,)`, in `str()` and in an f-string. Changing one stops the
  build with CPython's words.
- **`isinstance(value, type)`**, with a tuple of types and `type(None)`.
  Answered when the app is built where the source says what the value is,
  and by the type the app reads it as otherwise; `bool` counts as `int`.
- **Sign-in with Microsoft and any OpenID Connect provider.**
  `auth.login("microsoft", client_id, tenant=...)` and
  `auth.login(issuer=..., client_id=...)`, which reads the provider's
  `/.well-known/openid-configuration`. `auth.claims()` gives the ID token as
  a dict. A token close to expiring is renewed on its own, and a revoked
  session signs the app out. On the phone the tokens are encrypted with a
  Keystore key and kept out of backups.

### Fixed

These compiled in 1.13.1 and, on the phone, did something the Previewer did
not:

- `n // 2` and `n ** 2` gave nothing, and `return a, b` returned nothing.
- `len(x) + 1`, `abs(n) + 1` and `twice(n) + 1` joined text: `"abc"` gave
  `31`.
- A `for` over a dict held in a name, or over text, ran no times, and
  `range(0, 10, 2)` ignored its step.
- `items[1:]` and `items + ["d"]` cut and joined the JSON as text, and
  `"x" in d` and `items.count("a")` searched it.
- `text[0]` gave nothing, and slices of text could cut an emoji in half.
- `-7 % 3`, a division by zero (`Infinity`), a whole number past 2^31 (it
  wrapped round), `int(2.5)` (it failed), `round(-0.025, 2)` and
  `round(1234, -2)` (invalid Java) disagreed with CPython.
- `while ... else` left its `else` out without a word.
- `f"{items}"` showed the JSON, `["a","b"]`, where CPython shows
  `['a', 'b']`.
- A number worked out inside a tuple or a dict written out
  (`{"likes": n - 1}`) went in as text, so a count of 0 was true.
- `greet("Ana")`, with `def greet(name, greeting="Hello")`, and
  `global COUNT` with `COUNT += 1` passed ApkPy and failed in `javac`.
- `flag = False` gave Java that did not compile, and `f(False)` reached
  the function as `"false"`, which is true.

### Security

- **The Previewer checks HTTPS certificates, as the phone does.** Audio,
  pictures, downloads and the city lookup switched the check off. A
  certificate that cannot be verified now fails the request: "The
  certificate of api.example.com could not be verified (self-signed
  certificate). The phone refuses this connection too."
- **`apkpy run --qr` serves the APK and nothing else.** It served the APK's
  whole folder, usually the project, with a listing, to the network while
  the QR was up. Every other path is now a 404.
- **`apkpy setup` checks what it downloads before it unpacks it**: the JDK
  against the sha256 Adoptium gives with it, Gradle against the sha256
  published beside it, and Google's command-line tools against the sha1 and
  size in Google's own package list. A file that does not match is deleted
  and the install stops, and so does an archive entry that would land
  outside its folder. A failed download says so in one line, where it
  showed a traceback.

Socket's review of 1.13.1 raised these three.

### Changed

- `certifi` is a new dependency, so that a Python from python.org on macOS,
  which has no root certificates of its own, can check HTTPS in the
  Previewer.
- The Previewer keeps sign-in tokens in `~/.apkpy/auth.json`, read once
  from the `auth_token.txt` of earlier versions.

### Tests

- 2,416 unit tests and 258 transpile checks. The generated Java of every
  new construct was compiled
  and run against CPython on the same inputs, emoji and accents included,
  and the test apps were run on a phone: every label and every `print()`
  line the same. The sign-in was run on a phone against a test provider; a
  real Entra tenant was not used.

---

## [1.13.1] - 2026-10-17

Fixes, and nothing new. ApkPy runs on every Python `setup.py` names, 3.8 and
later. With Python 3.13, every example app is built into the same files as
with 1.13.0.

### Fixed

- **`apkpy` did not start on Python 3.8 to 3.11.** Two f-strings, one in the
  Gradle writer and one in the Data Core migrations, used syntax Python
  accepts from 3.12 on: a backslash, and the enclosing quote, inside the
  braces. `setup.py` says 3.8 and later, and the suites had only been run on
  3.13. It has been so since at least 1.5.0. The files ApkPy writes are the
  same, byte for byte. A new test reads every file the way Python 3.11 does.
- **On Python 3.8, an index reached the phone as nothing.** Python 3.8 hands
  `parts[0]` over in a different shape, and the item read on the phone was
  the one at index "" -- empty -- while the Previewer showed the right one.
  The same went for `row["name"]` in a row and for the names of pictures in
  a list. The code is now read in one shape on every version.
- **On Python 3.8, nine error messages failed with an error of their own**
  (`ast.unparse` came in 3.9) instead of naming the code they were about.
- **On Python 3.8 to 3.10, `apkpy.toml` was skipped** unless `tomli` happened
  to be installed: a warning, and the app was built under the default name
  and application id. `tomli` is now installed with ApkPy on those versions.
- **In the Previewer on Linux, a rounded container could stay blank** after
  a container above it was hidden and shown again: the canvas it is drawn in
  unmapped the frame inside it and did not map it back. GitHub's Ubuntu
  machines found it.
- **On a Linux desktop with no language set** ("C" or "POSIX"), the
  Previewer took that for a language. It now treats it as none.

### Tests

- The suites run on GitHub (Actions > tests, started by hand) on Windows
  with Python 3.8, 3.11 and 3.13 and on Ubuntu with Python 3.13. Tests that
  need a Gradle cache or the `crypto` extra skip without them instead of
  failing.

---

## [1.13.0] - 2026-10-16

**ApkPy is open source.** From this release the whole of it -- the translator
from Python to Android, the Previewer, the `apkpy` command and the tests --
is in this repository under the Apache License 2.0. An exception at the end
of the `LICENSE` leaves the apps you build free of the licence's conditions:
what ApkPy writes into them, and an example you started from, are yours to
ship under your own terms. Pull
requests are welcome ([CONTRIBUTING.md](CONTRIBUTING.md)). Releases up to
1.12.1 stay under the licence they were published with. See
[what the licence says](https://repo-apkpy.pages.dev/project-continuity/).

### Added

- **Android reached from Python: `@native` over a function, and
  `native.use()`.** Reaching an Android API ApkPy has no function for meant
  writing that part in Java, in a string (`native.java()`). Kivy, BeeWare and
  Flet do it in a few lines of Python through Pyjnius or Chaquopy, because
  there is an interpreter on the phone to look a class up by name. ApkPy has
  none -- but it has the build. `Vibrator = native.use("android.os.Vibrator")`
  names a class at the top of the file, and a function under
  `@native(preview=...)` has a body that is Java written in Python:
  `context.getSystemService(Vibrator).vibrate(ms)`. When the app is built,
  every class, field and method the body names is looked up in `android.jar`
  -- the file the app is compiled against -- each line is given its Java type,
  and the function is written out as the Java somebody would have typed,
  into the same kind of block `native.java()` makes.
  What a runtime bridge cannot do follows from that. A method that does not
  exist, an argument of the wrong kind or a misspelt class stops the build,
  with the line and what was probably meant. And a class or method that
  arrived in a newer Android than the oldest phone the app runs on (7.0,
  API 24) stops it too, unless the line is under a test of
  `Build.VERSION.SDK_INT` -- the crash that otherwise only shows on an old
  phone. All `U2047`.
  Inside a body: its arguments (`str`, `int`, `float`, `bool`, `"long"`),
  `context`, `activity`, the named classes, and a small Python around them --
  `if`, `for`, `while`, `try`/`except`/`finally`, f-strings, the operators,
  `str()`/`int()`/`len()` and friends. A class is made by calling it, a list
  goes where an array is expected, `/` is Python's division, and
  `native.cast(Vibrator, value)` says what an `Object` is. A function answers
  text or a number. Not yet: listeners (an interface implemented in Python)
  and the classes of a library added with `native.gradle()`; for those,
  `native.java()` is still there.
  In the Previewer the body never runs and `preview=` answers, handed its
  arguments as what the function declared -- by `apkpy_lib/native_rules.py`,
  the rules the generated Java follows too; a test compiles those and asks
  both the same texts. Another translates twenty real functions (vibration,
  battery, clipboard, calendar, sensors, a file, window brightness) and has
  `javac` compile the result against `android.jar`.
  `examples/36_android_from_python.py` is the app.

- **The rest of the phone: twelve things an app could not do without
  writing Java.** Each is one call, and each has something to see and answer
  in the Previewer.

  | | |
  | --- | --- |
  | A touch you can feel | `haptics.tap()`, `tick()`, `heavy()`, `success()`, `error()`, `vibrate(ms)` |
  | Reading aloud | `speech.say(text, language=, rate=, pitch=, on_result=)`, `stop()`, `is_speaking()` |
  | Dictation | `speech.listen(prompt=, language=, on_result=)`, `can_listen()` |
  | A web page | `browser.open(url)` over the app, `browser.show(url=, html=, title=)` inside it |
  | A file for the person | `files.save_as(name, text, on_result=)`, `files.save_copy(path)` |
  | A download by the system | `downloads.start(url, name=, title=, on_result=)` |
  | The calendar | `calendar.add_event(title, start, end=, location=, notes=, all_day=)` |
  | The dialler and messages | `phone.dial(number)`, `phone.sms(number, text)` |
  | The microphone | `recorder.start(on_result=)`, `stop()`, `is_recording()`, `seconds()` |
  | Print, or a PDF | `printing.html(html, name=)`, `printing.text(text, name=)` |
  | A link that opens the app | `incoming.links("notes")`, `incoming.link()` |
  | Something shared into it | `incoming.shares("text")`, `incoming.text()`, `incoming.file()` |

  Three shapes of answer, and the same ones everywhere. A call that hands
  over to another app -- the dialler, the calendar, the browser -- answers at
  once with a word: `"ok"`, or why not (`"no_app"`, `"invalid"`). A call that
  needs the person or takes time answers later, in `on_result(ok, value)`:
  the words that were heard, the name the file was saved under, or the word
  for why not (`"cancelled"`, `"permission_denied"`, `"no_space"`). A
  question answers yes or no: `if recorder.is_recording():`. Every word a
  call can answer is written once, in a table both the build and the
  Previewer read, so the desk cannot answer a word the phone has never heard
  of.

  What it costs the app is what it uses. Handing over asks for no permission
  at all: the dialler, the messages app and the calendar open with
  everything filled in and the person presses the last button, which is why
  an app does not need the permissions Google Play keeps for diallers and
  SMS apps. `haptics.tap()` is Android's own touch effect and asks for
  nothing; only `vibrate(ms)` declares `VIBRATE`. The two follow different
  switches of the phone -- touch feedback, and the app's own vibration -- and
  each answers `off` when its switch is off, instead of the "performed"
  Android reports for a request it then ignores.
  `files.save_as()` goes
  through the system's picker, so no storage permission exists for it.
  `recorder` asks for the microphone the first time, in Android's dialog,
  and is the only call here that asks the person for anything. A browser tab
  is opened without adding a library to the app. An app that uses none of
  this is built exactly as it was.

  `incoming.links()` and `incoming.shares()` are declarations: written once
  at the top of the file, they add the filters to the manifest, and the app
  is opened at its first screen with `incoming.link()`, `incoming.text()` or
  `incoming.file()` answering what arrived until `incoming.clear()`.
  `preview=` on either says what the Previewer pretends came in.

  In the Previewer nothing is a message box. A call that hands over draws
  the other app arriving: a sheet rises over the app with what it was given
  -- the number, the event with its time and place, the message in its
  bubble -- and "Back to the app" is the person coming back. Dictation is the
  same sheet with a field to type what would have been said; the microphone
  is asked for with Android's own three answers; a voice is a caption for as
  long as it would speak; a download appears in the notification shade with
  its progress; a recording really records, and Android's green microphone
  lights in the status strip while it does. `browser.open()` and
  `downloads.start()` are done for real.

  HTML an app writes for `browser.show(html=)` or `printing.html()` does not
  have to be a whole page: a fragment is drawn in the app's own colours with
  readable margins, or printed as ink on paper with a margin, by the same
  rules on the phone and in the Previewer. A `<style>` of the app's own wins,
  and a whole `<html>` page is left exactly as written.

  A mistake stops the build with the line (`U2048`): a call that does not
  exist, an argument it does not take, an `on_result` that is not a function
  of `(ok, value)`, a scheme that already belongs to the phone (`tel`), an
  `https` link with no site, `incoming.link()` in an app that declares no
  link. Inside a background job these calls are refused the way every call
  that needs a screen is (`J7004`), with the same words on both sides. A
  name the app made its own is left alone: `phone = inputs("Phone")` is
  still the app's field.

  Not covered, and said so in the reference: reading the calendar, placing a
  call or sending a message without the person pressing anything, a WebView
  among other components (the page is over the whole screen), and `https`
  links that open the app without Android asking -- those need a file on the
  site that names the app.
  `examples/37_the_rest_of_the_phone.py` is the app.

- **Outside the app: a home-screen widget, a quick settings tile, ads,
  updates through Play and health data.** These were the five of the sixty
  capabilities on the coverage page still marked "no", and the page said why:
  none of them is a call, each is something the app *has* -- a component
  Android reads out of the installed package, or a library with an account
  behind it. So four of the five begin with one line at the top of the file,
  read when the app is built:

  ```python
  home_widget.define("Steps today", "0", caption="steps", icon="directions_walk")
  quick_tile.define("Walk", icon="directions_walk")
  ads.setup("test")
  health.policy("https://example.com/privacy")
  ```

  | | |
  | --- | --- |
  | A widget on the home screen | `home_widget.set(text, caption=, title=)`, `count()`, `pin()` |
  | A tile in quick settings | `quick_tile.set(active, subtitle=)`, `is_active()`, `opened()`, `clear()`, `offer(on_result=)` |
  | AdMob | `ads.banner(unit, position=)`, `hide_banner()`, `prepare(interstitial=, rewarded=)`, `interstitial(unit, on_result=)`, `rewarded(unit, on_result=)`, `consent(on_result=)`, `needs_privacy_options()`, `privacy_options(on_result=)` |
  | Updates from Google Play | `updates.check(on_result=)`, `start("flexible" or "immediate", on_result=)`, `install()` |
  | Health Connect | `health.available()`, `ask(kinds, on_result=)`, `allowed(kind)`, `read(kind, start=, end=, on_result=)` |

  **The widget** is a title, a large text, a caption and an icon, in the
  app's `Theme` colours for both the phone's light and dark modes. It has two
  drawings and takes the one that fits the room the person gives it: a row
  when it is one cell high, a card when it is dragged taller. It shows what
  it was last told with the app closed and after a restart, and a tap opens
  the app. **The tile** is lit or not, with a line under its name; a tap
  opens the app at its first screen, which asks `quick_tile.opened()` -- the
  same shape as a link that opened the app -- and from Android 13
  `offer()` has Android ask the person to add it.

  **Ads**: `"test"` is Google's sample ad, on the phone as well, so an app
  can be finished before there is an AdMob account. A banner belongs to the
  screen that asked for it; its room is taken at once, at the height the ad
  will have, so the screen does not jump under a finger when the ad arrives,
  and it waits while the keyboard is up. A full-screen ad fetched ahead with
  `prepare()` opens at once; one that was not is shown only if it arrives
  within a few seconds and is otherwise kept for the next call
  (`not_ready`). Before the first ad of any kind, Google's consent form is
  shown where the law requires it, and no ad is requested until it is
  answered -- without the app doing anything, and once however many ads a
  screen asks for at the same moment. An ad that does not come says nothing
  on the screen; why is in the log (`adb logcat -s ApkPy`), including the
  case every developer meets on their own phone: a private DNS or a VPN that
  filters ads.

  **Updates**: flexible downloads behind the app and `install()` restarts
  into it; immediate takes the screen until it is done. A copy of the app
  that did not come from Play answers `not_from_play`, which is all a build
  installed over a cable will ever say.

  **Health**: one number for a stretch of time -- steps, distance, calories,
  heart rate, sleep, weight, floors, exercise, hydration -- added up by
  Health Connect, so a walk counted twice is counted once. The build puts in
  the manifest only the permissions of the kinds the app names, and the
  screen Health Connect requires for the privacy policy.

  In the Previewer each has something to see. A change to the widget or the
  tile shows it for a moment at the top of the window, drawn as the system
  draws it; a banner is a strip that makes the screen shorter; a full-screen
  ad covers the window until it is closed, and a rewarded one counts down
  first; an update is Play's sheet, or Play's whole screen; health answers a
  plausible reading -- the same day always the same number, no two days
  quite alike -- so a week's chart looks like a week.

  Only what is used is built in: Google's ad library and Play's update
  library are added to an app that calls them and to no other. A call of a
  family whose line is missing stops the build and says which line to write
  (`U2048`), as do an ad unit that is not one, a kind of health record that
  does not exist, and one that is not written out in the source.

  Narrower than the words, and said so in the guide: one widget, with one
  design, changed from a screen and not from a background job; a tile that
  opens the app rather than running code on its own; health data that is
  read and not written, on Android 14 and newer; updates only for a copy
  installed from Play.
  `examples/38_outside_the_app.py` is the app.
- **Text kept in the app's own files: `files.read()`, `files.write()` and
  `files.append()`.** `files` could download a file, say whether it was
  there and delete it, but an app could not write a line of its own into
  one. `files.write("notes.txt", text)` keeps the text in the app's own
  folder, in place of what was there; `files.append("log.txt", line)` adds
  to the end, making the file if there is none; `files.read("notes.txt")`
  answers the text, or `""` when there is no such file. A name may have
  folders in it (`"drafts/monday.txt"`), which are made as needed, and the
  whole path that `files.path()` and `files.download()` answer means the
  same file as the bare name.

  `write()` and `append()` answer a word: `"ok"`, `"invalid"` for a name
  that is not a file's -- empty, leaving the folder (`"../x"`), or holding a
  character a file name cannot have -- or `"failed"`. The same names are
  taken and refused in the Previewer and on the phone, so an app that works
  on the desk works built. Text is UTF-8 and is kept exactly as given: no
  line ending is changed on the way in or out. A file is replaced whole or
  not at all, so an app closed in the middle of a save is left with the
  file it had. There is no permission to ask for, and an app that only
  keeps text is built with nothing else of the file picker.

  Not yet: a list of the files, and these three inside a background job
  (the build says so, `J7004`).
  `examples/39_text_files.py` is a journal that is still there the next
  time it opens.

- **Timers: `timer.after()`, `timer.every()`, `timer.cancel()` and
  `timer.running()`.** A function of the app run later, or again and again,
  with the app open. Until now `time.sleep` stopped the build and
  `service.every` is background work, fifteen minutes apart at the least;
  between the two there was nothing -- no clock, no countdown, no search
  that waits for the typing to stop. `timer.every(1, tick)` runs `tick`
  every second; `timer.after(2, hide_banner)` runs it once. The build's
  advice for `time.sleep` now names it.

  A timer is known by the function it calls, so there is nothing to keep:
  `timer.cancel(tick)` stops it and `if timer.running(tick):` asks. One
  function has one timer on a screen, and starting it again starts it over
  -- `timer.after(0.4, search)` in a field's `on_change` searches once,
  when the typing stops. The function is one written with `def` at the top
  of the file that takes nothing; a lambda, `tick()` with its brackets, the
  two arguments the wrong way round, or a timer started by a line at the
  top of the file stop the build (`U2048`), each with the line to write
  instead, and the Previewer refuses them in the same words.

  A timer runs only while its screen is on show. In the background, with
  the phone locked or under another screen of the app nothing runs; time
  keeps going by, and when the screen is back what fell due runs once, at
  once -- an `every()` goes on from there, a full period later, rather
  than firing five times in a burst. Closing the screen ends its timers; turning the
  phone or changing the theme does not, though Android builds the screen
  again. `after()` and `every()` answer `"ok"`, or `"invalid"` for a time
  that is not a number of seconds; seconds may be a fraction or the text
  of a field, and `every()` never runs more than twenty times a second.

  The Previewer keeps the same rules for the screen in its window. One
  difference: it keeps a screen left with Back, so a timer started there
  waits and carries on when the screen opens again, where the phone ends
  it. Not for work with the app closed -- that is still `service.every`
  and `background_job`, and inside a job a timer stops the build
  (`J7004`). `examples/40_timers.py` is a clock, a countdown that pauses,
  a search that waits and a message that goes away.

- **The connection: `network.online()`, `network.kind()`,
  `network.metered()` and `network.on_change()`.** Until now an app found
  out it was offline when an `https` call failed. `if network.online():`
  says whether the phone reaches the internet right now, `network.kind()`
  what the connection is -- `"wifi"`, `"mobile"`, `"ethernet"`, `"other"`
  or `"none"` -- and `network.metered()` whether the person pays for what
  goes over it, which is the question to ask before a big download.
  `network.on_change(changed)` calls `changed()` whenever one of the three
  answers changes: the "No connection" banner, sending what waited when the
  connection is back. Nobody is asked for a permission.

  Online is a connection the phone has seen reach the internet. A Wi-Fi
  that wants a login page first, or a router with no line behind it, is
  `"wifi"` and not online. A phone on Wi-Fi behind a VPN is on Wi-Fi, and
  a VPN left with nothing beneath it -- aeroplane mode, with a VPN app
  running -- is no connection, though Android goes on calling it one.

  The function is one written with `def` at the top of the file that takes
  nothing, as for a timer, and is refused in the same ways (`U2048`). It is
  told of a change, not of how things are as it is asked for -- call it
  once yourself when the screen opens. It belongs to the screen that asked
  and is told only while that screen is on show: what came and went
  meanwhile is not told, what is still changed when the screen is back is
  told once. Going from Wi-Fi to mobile data is one change, not a loss and
  a return.

  At the desk the connection is the Previewer's to take away, since a
  computer is never in a lift: a click on the connection in the status bar
  goes from Wi-Fi to mobile data to none and round again. With none, the
  status bar shows an aeroplane, `https` fails with the words Android uses,
  and a `background_job` that needs the network waits.
  `examples/41_network.py` is a banner that comes when the connection goes,
  messages that wait for it, and a download that waits for Wi-Fi.

- **The display: `display.keep_on()`, `display.brightness()`,
  `display.immersive()` and `display.orientation()`, with
  `Screen(orientation=)` and `run(orientation=)`.** A recipe that keeps the
  phone awake, a ticket at full brightness, a player with nothing around it
  and a screen that stays upright each took a `native.java()` block.
  `display.keep_on()` keeps the screen from dimming and locking while the
  screen is on show -- a flag of its window, not a wake lock.
  `display.brightness(1)` sets this screen's brightness, from 0 to 1, and
  `"auto"` gives it back to the phone, whose own setting is never touched.
  `display.immersive()` hides the status and navigation bars; a swipe from
  the edge still brings them back for a moment. `display.orientation()` is
  `"portrait"`, `"landscape"` (either side) or `"auto"`. Each answers `"ok"`,
  or `"invalid"` and changes nothing. Nobody is asked for a permission.

  What a screen asks is its own: a screen opened over it has none of it,
  closing it ends it, and turning the phone or changing the theme -- Android
  building the screen again -- keeps it. `Screen(id=..., orientation=)` and
  `run(start_screen=..., orientation=)` write the way up into the manifest,
  so a screen opens the right way with nothing turning on the way in; a
  screen's own wins over `run()`'s, and `display.orientation()` over both. A
  level or a way up written in the code is checked when the app is built,
  and so is a call from the top of the file (`U2048`: *For 90%, write
  0.9.*). On a display 600dp wide or more Android 16 ignores what an app
  says about the way up, and so does the Previewer with `device("Tablet")`.

  In the Previewer a cup and a sun in the status bar say that a screen keeps
  the phone on or sets its brightness, `immersive()` takes the status bar
  away, a screen on its side turns the window, and Ctrl+Left / Ctrl+Right
  turn the phone, as in the Android emulator.
  `examples/42_display.py` is a recipe that keeps the phone awake, a ticket
  at full brightness, which way up, and a player that lies down without its
  bars.

- **The app lock: `app_lock.after()`, `app_lock.now()`, `app_lock.off()`
  and `app_lock.locked()`.** A bank, a health record or a diary locks itself
  after a while away and opens with the phone's own fingerprint, face or
  screen lock -- what an audit asks of an app that keeps anything private.
  `app_lock.after(5)` locks the app once it has been away, or untouched while
  on show, for five minutes; `0` locks it every time it comes back, and a part
  of a minute is a number of minutes too. `app_lock.now()` locks it at once,
  `app_lock.off()` takes the rule away and `if app_lock.locked():` asks.

  The rule is kept on the phone, apart from `storage`, and a provider starts
  the lock with the app's process, before any screen: an app closed from the
  recent apps and opened again after the minutes comes back locked, and so
  does one that was locked when it was closed. Turning the phone, changing
  the theme and going from screen to screen are not being away.

  Locked, every screen is covered -- the app's name, a padlock and an Unlock
  button, in the app's own colours -- and the phone's own prompt asks for a
  fingerprint, a face or the screen lock (`BiometricPrompt`; on Android 7 to
  9, the phone's screen-lock check). Nothing typed reaches the app. Back
  leaves the app instead of reaching the screen underneath, TalkBack does not
  read what is covered, and from Android 13 the recent apps show no picture
  of an app with a rule. A phone with no screen lock has nothing to ask for:
  nothing is locked, `after()` and `now()` answer `"no_lock"`, and the rule
  holds once the person sets one. Minutes written in the code are checked when
  the app is built, and a call at the top of the file stops the build
  (`U2048`). In the Previewer minimising the window is the app going to the
  background, closing it is the app closed, and the prompt is the one
  `biometrics.unlock()` draws. `examples/43_app_lock.py` is a journal that
  locks a minute after you leave it.

### Changed

- **The build's errors for `timer` and `network` link to their own pages**
  (`guides/timers/`, `guides/network/`) instead of the page about the rest
  of the phone, as those for `display` link to `guides/display/`.

- **Apps are built for Android 16 (API 36), which Google Play asks for.**
  Since 31 August 2026 the store takes new apps and updates only at that
  level, and 1.12 built for 35: an app made with it could no longer be sent
  there. Nothing changes in an app's Python -- build again and upload. The
  build needs the Android 16 platform of the SDK: `apkpy setup` installs it,
  and an SDK that came with Android Studio downloads it on the first build.
  The oldest Android an app runs on is still 7.0.

  An app that targets Android 16 gets its new Back on a phone that has it:
  an Activity is no longer handed `onBackPressed()`, and a window is no
  longer sent the Back key. Four places counted on one or the other, and
  were moved to the forms Android still calls: the `drawer`, the camera
  screen, the page of `browser.show()` and the picture opened with
  `zoom=True`. Built the old way for 36 and put on a phone with Android 16,
  one of them broke: Back on the second page of `browser.show()` closed the
  page instead of going one page back. The picture closed without going
  home; the drawer and the camera still did what they should, through
  other code than ApkPy's. All four were seen doing the right thing on that
  phone with 1.13.0. On tablets and opened foldables Android 16 no longer
  lets an app lock its orientation; ApkPy apps lock nothing. A test now
  refuses any screen written the old way.

### Fixed

- **Installing ApkPy no longer writes over `click`.** The package carried its
  own copies of `click` and `colorama` beside `apkpy_lib`, so `pip install
  apkpy` replaced whatever `click` was already installed with ApkPy's copy --
  8.4.1, which needs Python 3.10, when ApkPy says 3.8 -- and `pip uninstall
  apkpy` took `click`'s files away with it. `click` was already a dependency
  and now comes only that way. Every release up to 1.12.1 has this.
- **In the Previewer, a label given more lines was drawn over what came
  next.** In a container that places its children itself -- one with an
  `align-self`, a `position` or a `flex-grow` among them -- `set_value()`
  with two lines where there had been one left the container at the height
  it had. It is measured again, as it is on the phone.
- **The error for `open()` and for `with` named calls that did not exist.**
  It said to use `files.read()` and `files.write()`. They exist now.
- **`native.manifest(xml=...)` wrote the element beside `<application>`.**
  The guide says it goes inside, and a `<service>`, a `<receiver>` or an
  `<activity>` written beside it is read by Android as nothing: the build
  passed and the component did not exist. It is written inside now; an
  element that does belong beside it (`<queries>`) stays there.
- **A permission asked for under its whole name could stop the build.**
  `native.manifest(permission="android.permission.INTERNET")` in an app that
  also made an `https` call declared the permission twice -- two lines in the
  manifest and two constants of the same name in every Activity, which
  `javac` refuses. One permission is asked for once.
- **`on_change=lambda ...` on a text field, a switch, a checkbox or a slider
  did nothing on a phone.** A named function got its listener; a lambda was
  dropped while the app was built, without a word. The Previewer runs the
  lambda as Python and did what was written, so it was only ever found on a
  phone -- and the lambda is the form the documentation of `inputs()` shows.
  It is now written as a function, as `chips()` and `segmented()` already
  did with theirs: `inputs("Name", on_change=lambda value:
  greeting.set_value("Hello, " + value))`. A lambda that does not take the
  value (`lambda: ...`) stops the build with `U2033`; at the desk it was
  called, failed, and showed nothing.
- **In the Previewer, `button.set_value()` did not change what the button
  said.** The phone has always set the caption -- a button is text -- and
  the Previewer drew it once and kept it: "Start" went on saying "Start",
  and `get_value()` answered `""`. The caption changes now, a button as
  wide as its text takes its new width, and `get_value()` answers the
  caption, as on the phone.
- **In the Previewer, `hide()` did not hide a container with rounded
  corners, and `show()` then broke it.** The box stayed where it was; shown
  again, its content came out of its shape, half as wide and in the middle.
  A container with square corners lost its content, kept its place, and
  came back as wide as its text. The phone has always taken the whole box
  away and put it back. The Previewer does now: it goes with its margin and
  the gap before it, what follows moves up, and it returns to the same
  place and size.

---

## [1.12.1] - 2026-10-06

One fix. Nothing else changed from 1.12.0: every example and showcase app
is built into the same files, byte for byte.

### Fixed

- **A comparison between two values compared the first with nothing.**
  `if a == b:` was built as `a.equals("")`. In an `if` or an `elif` -- in a
  function or at the top of the file -- the right side of a comparison
  reached the phone only when it was written out, `"abc"` or `3`. A name, a
  call, a sum, a number below zero or a name defined at the top of the file
  became empty text, without a word.
  `if password.get_value() == again.get_value():` asked whether the first
  field was empty. The Previewer runs Python and answered correctly, so the
  two disagreed only on a phone. It has been so since at least 1.8.0.
  Both sides now reach the Java. A `while`, `and` / `or`, `not` and
  `a if test else b` already read both.
- **Two numbers that were not written out were compared as text.**
  `while i < n:` with `n = 12` stopped at 2, because `"2"` sorts after
  `"12"`. When ApkPy knows either side is a number -- a number written in
  the source, `int(...)`, `float(...)`, a name assigned from one of those, a
  sum of them, a `range()` index -- the comparison is one of numbers.
  Between two values it does not know to be numbers it stays one of text,
  as Python compares two strings: what somebody typed in a field is text
  until `int(...)` makes it a number.

### Upgrading

- `python -m pip install --upgrade apkpy==1.12.1`, and build the app again.
  An app that only compared against values written in the source
  (`if name == "Ana":`, `if count > 3:`) is built exactly as before.
- An `if` between two values can now be true where it never was. Read what
  its branch does before you ship: it may be running for the first time.
- A number compared with a value that may not be one -- a field left empty
  -- reads that value as a number, as `if qty.get_value() > 5:` always did,
  and an empty field stops the app there. Test for `""` first.

Built by the installed package and used on a Xiaomi running Android 16: an
app that makes one sentence out of seven comparisons gave the sentence
Python gives, and two fields holding the same word were found equal.

---

## [1.12.0] - 2026-10-02

### Added

- **Charts: `chart(items, kind="bar" | "line" | "donut" | "ring")`.** Drawn
  natively -- ApkpyChart's Canvas on the phone, Pillow in the Previewer -- from
  the numbers in `apkpy_lib/chart_rules.py`: an axis that ends on a round
  number, labels thinned when they would not fit, `1.2K` and `3M`, slices
  clockwise from the top. ApkpyChart writes those functions again in Java, and
  a test compiles them and asks both languages the same questions. Items are
  dicts read by `x`/`y` or plain numbers (rows from `db.query()` work as they
  come); `fill=True` shades a line, a donut lists its slices and takes
  `center=`, a ring shows a `value` out of `max`. `set_items()`, `set_value()`
  and `on_click(item)`. New CSS: `track-color`, `label-color`, `grid-color`,
  `stroke-width`. An unknown `kind` stops the build with `U2041`.
- **Tabs that swipe: `pager()` and `tab()`.** A profile's Posts / Reels /
  Tagged, a chat app's Chats / Status / Calls -- ApkPy had `bottom_nav` for
  screens and nothing for tabs inside one. `tabs = pager(id=..., screen=...)`
  is the strip and the pages; each `tab("Posts", icon=..., parent=tabs)` is a
  page, and what it holds goes inside it with `parent=`. A tap on a tab or a
  swipe slides to its page (past a fifth of the width, or a flick), the
  indicator follows the finger, and `tabs.select(2)` does it from code.
  Without a height of its own the pager is as tall as the page on screen. On
  the phone the strip is Material's TabLayout over ApkpyPager, a class added
  only when a screen has a pager; the Previewer draws the same strip from the
  same colour rule (`theme.pager_colors`). A `tab()` outside a `pager()` stops
  the build with `U2040`.
- **A grid that scrolls with its screen: `height: auto` on a
  `virtual_collection`.** A profile is a header and a grid of photos under
  it, scrolling as one page. A collection scrolled inside its screen, at a
  fixed 480dp on the phone and 520px in the Previewer, so the grid was a
  window in the page. With `height: auto` it is as tall as its items:
  `wrap_content` without nested scrolling on the phone, every row drawn in
  the Previewer. Every item is laid out, so it is for tens of items, not
  thousands. `virtual_collection(photos, row=tile, layout="grid", columns=3)`
  with `<id>_row { padding: 1px; }` is a photo grid.
- **Rows that swipe and move.** `virtual_collection(..., swipe_right=swipe(
  "archive", "Archive", on_swipe=archive, undo="Archived"), swipe_left=swipe(
  "delete", "Delete", on_swipe=delete), on_reorder=moved)`. A swipe past 40%
  of the row takes it away and calls `on_swipe(item)`; with `undo=` a snackbar
  offers to bring it back and `on_swipe` only runs once it has gone unpressed;
  `keep=True` slides the row back (mark as read). A long press lifts a row and
  a drop calls `on_reorder(item, index)`, the index a number on both sides.
  On the phone it is `ItemTouchHelper` (ApkpyGestures, only in apps that use
  it), in the Previewer the mouse, both from `gesture_rules.py`. Every gesture
  is also an accessibility action on the row -- TalkBack offers Archive,
  Delete, Move up and Move down -- and a right-click opens the same list in the
  Previewer. A grid, or something that is not a `swipe()`, stops the build with
  `U2042`. With a gesture on, a tap on a row is taken when the button comes up
  in the Previewer, as Android takes it, so a swipe does not open the row.
  The replica has a mail inbox and a task list built on them.
- **`back()`: leave this screen for the one that opened it.** A back arrow
  was written `on_click_navigate(previous)`, which on the phone starts a new
  copy of the previous screen on top: the system's Back gesture then walked
  through the copies (settings, profile, settings again). `back()` is
  `finish()` -- the screen under it comes back as it was, with what other
  screens `set_value()`d on it -- and in the Previewer it pops the history
  Alt+Left already used. `command=back` works as it is. An app's own
  `def back():` still wins, and a background job refuses it (`J7004`). The
  photo replica's arrows, closes and Done use it.
- **`on_change` on a switch, a checkbox and a slider.** It was read for text
  fields only: a settings switch moved and nothing heard it, on the phone or
  in the Previewer, and no error said so. It gets what `get_value()` gives --
  `"true"`/`"false"`, or the slider's number as text -- whenever the value
  changes with the screen showing. The value a screen opens with (a saved
  preference put back with `set_value()`, a restored state) is not a change:
  the phone's listener waits for the window (`isShown()`), and the Previewer
  starts listening once the screen is built.
- **A picture that opens and zooms: `image(src, zoom=True)` and
  `view_image(src)`.** A photo on a screen was as large as the screen drew
  it, and that was that. With `zoom=True` a tap opens it over the whole
  window on black: two fingers zoom up to four times about the point between
  them, a double tap zooms in on the spot and back, a drag moves a zoomed
  picture and stops at its edges, and Back, the cross or a drag down closes
  it. The picture grows out of its thumbnail and goes back into it, and the
  whole picture shows, not the part a `cover` thumbnail kept.
  `view_image(src)` opens any picture from a function -- the row that was
  tapped, a photo just taken -- from a packaged file, a file on the phone or
  an address. `zoom=True` with `command=`, on an avatar or in a `row=`
  template stops the build with `U2046`. On the phone it is ApkpyZoom, which
  follows `apkpy_lib/zoom_rules.py` like the Previewer (the mouse wheel is
  the two fingers there); a test compiles its rules and compares the
  answers. `examples/photo_viewer/` is the app, seen on a phone.
- **A bottom sheet with components in it: `bottom_sheet(..., screen=home)`
  and `parent=<the sheet>`.** A sheet was a title, a line of text and a list
  of items; the filters of a shop, a share panel or a short form could not be
  one. Give it the screen it opens over and it holds whatever a container
  holds -- labels, chips, segmented buttons, fields with help and errors,
  rows, buttons -- in a column 24 from the sides with 12 between components,
  which CSS on the sheet's `id` changes along with its colour. `open()` and
  `close()` work from any function; `get_value()` and `set_value()` reach the
  components whether it is open or not, and what was typed is there the next
  time. `on_close=` (on a plain sheet too) is called whichever way it closed.
  On the phone it is still Material's BottomSheetDialog -- the drag, the
  scrim over the whole window, Back and the keyboard are the platform's --
  around a layout of its own (`res/layout/sheet_<screen>_<name>.xml`) that
  the Activity inflates once and answers `findViewById` from, so nothing
  that sets a component up or reads it knows it lives in a dialog. A
  component given to a sheet with no `screen=`, or `items=` on a sheet of
  components, stops the build with `U2045`. `examples/35_filter_sheet.py`
  is the sheet of filters, seen on a phone.
- **Previewer: bottom sheets drag.** A sheet -- plain or with components --
  now has round top corners and a handle, is as wide as the app, and can be
  dragged down by its handle or its title: let go past half way, or flung
  down, and it closes; otherwise it goes back. The scrim fades as it leaves.
  The numbers are `apkpy_lib/sheet_rules.py`, and where a drag ends is what
  Material's BottomSheetBehavior decides on the phone.
- **Fields with help and errors: `help=`, `error=`, `required=`,
  `set_error()` and `validate()`.** A sign-up form could not say what was
  wrong with a field: there was nowhere under it to say so. A text field now
  takes `help="We only use it to sign you in"` (supporting text under it),
  `required=True` or `required="Enter your email"`, and `error=` for a form
  that opens with one. `validate(name, email)` checks every field given,
  shows the message of each empty required one -- all at once -- puts the
  cursor in the first and returns whether they passed; `field.set_error(text)`
  shows a message of your own and `set_error("")` clears it. The error takes
  the place of the help in the theme's `error` colour, the field's outline or
  underline turns the same colour, and typing clears it. The line is a
  polite live region and the field carries the error for a screen reader;
  `hide()` takes the words with the field; `t("key")` works in all three
  texts. Text fields only (`text`, `password`,
  `search`, `number`, `textarea`); anything else stops the build with
  `U2044`. A field that uses none of it generates exactly what it did. On
  the phone it is ApkpyField, which follows `apkpy_lib/field_rules.py` like
  the Previewer; a test compiles its rules and compares the answers.
  `examples/34_sign_up_form.py` is the form, seen on a phone.
- **Chips and segmented buttons: `chips()` and `segmented()`.** Options that
  stay selected -- an inbox's All / Unread / Starred, a music app's genres,
  Day / Week / Month over a chart. The replicas faked them with rows of
  buttons that forgot which one was on. Chips select one at a time (a tap on
  the selected one clears it) or, with `multiple=True`, any number, and wrap
  onto more lines; a segmented button is two to five segments in one pill,
  one always selected. `on_change(value)` after each tap gets the word, or
  with `multiple=True` the list -- where `"Kotlin" in selected` asks the list
  on the phone too, not the JSON text. `get_value()`, `set_value()` (which
  does not call it), `icons=`, `check=False` for filters with no check
  mark (Spotify's, WhatsApp's), and `required=True` for a filter bar that
  always keeps one selected -- a tap on the selected chip does nothing and
  the first starts selected. Each option is 48dp to the finger, a screen
  reader reads it as a checkbox or a radio button with its state, the
  selection survives a rotation, and the build checks the contrast of both
  states (`U2035`). On the phone it is ApkpyChoice, which draws from
  `apkpy_lib/choice_rules.py` like the Previewer; a test compiles its rules
  and asks both languages the same questions. CSS: `color`,
  `background-color`, `border-color`, `active-color`, `indicator-color`,
  `border-radius`, `font-size`. Options not written out, a segmented button
  with one or six options, or a `selected=` that is not an option stop the
  build with `U2043`. The replicas' Chats, Music and Mail screens use them.

### Fixed

- **A modal, sheet or menu may be written below the function that opens
  it.** `filters.open()` in a function above `filters = bottom_sheet(...)`
  stopped the build (`U2033`, "top to bottom"). The names are now learnt from
  the top of the file before any function is read -- which a sheet with
  components needs, because its buttons name functions that close it.
- **On the phone, a container painted the page's colour.** A `container`
  with no `background-color` of its own took the `body` one, so inside a card
  or a sheet it drew a band of the page across the surface it sat on; the
  Previewer left it transparent. It is transparent on both now. On a plain
  screen nothing looks different: the page was behind it anyway.
- **Previewer: a password field showed its hint as asterisks.**
  `inputs("Password", type="password")` read `********` on the desktop and
  `Password` on the phone: the mask was applied to the hint too. It now goes
  on with the first character typed and comes off when the field is emptied.
- **On Android 15 and later, a plain screen lost its padding.** A screen
  with no scroll, no bottom bar and no mini player put its padding (the
  CSS `padding`, or the Theme's `spacing`) on the same view that fits the
  system bars -- and on an edge-to-edge window (targetSdk 35) Android
  replaces that view's padding with the bars' sizes. Chips, charts and
  anything else without a margin of its own touched the edge of the glass,
  while the Previewer and older phones showed the margin. The padding sits
  one level in now, as it already did on every other kind of screen. Seen on
  a Xiaomi with Android 15: the chips moved from 0 to 12dp, the music
  player of the replicas from 0 to its 18dp. Apps with a bottom bar (the
  four showcase apps) are unchanged.
- **On the phone, `for item in ITEMS:` inside a function did not compile**
  when `ITEMS` was a list written at the top of the file: the Java named it
  as a variable that does not exist (`cannot find symbol`). The loop walks
  the list now, as `x in ITEMS` already did. It surfaced with the first
  filter a chip called.
- **The accessibility report (`U2035`) never looked inside a row built from
  components.** A feed's heart with no `describe=`, or a grey caption on
  white, in a `virtual_collection(row=...)` went unreported: the row's
  components live in its template, beside the screen's children, and the
  audit only walked the children.
- **In the Previewer, a caption over a picture sat in the middle.** A label
  placed by the layout engine -- `position: absolute` with `left` and `right`,
  a growing child, a stretched column -- hugged its text in the centre of its
  box; the phone's TextView fills the box with its text at the start. It
  fills it now, and `text-align` still moves the text.
- **In the Previewer, a grid of component rows spaced its cells 10px
  apart** -- 5px each side that the phone's GridLayoutManager never adds. The
  row's own padding spaces them now, as on the phone.
- **In the Previewer, `flex-grow` on a button in a row did nothing:** two
  buttons meant to share a row were the width of their text. The phone
  stretched them; the Previewer does too now.
- **In the Previewer, an empty container with a `height` was 1px tall** -- a
  spacer, a colour bar, a tile. It has its height now, padding included, as
  `layout_height` gives it on the phone.
- **On the phone, a button with a small `height` cut the bottom off its
  words.** MaterialButton keeps 4dp of padding above and below the text, and
  a 34dp "Edit profile" button had no room left for its descenders. A height
  from the stylesheet now drops that padding and centres the words in the
  box, as the Previewer draws them; a button that sizes itself keeps it.
- **In the Previewer, a screen's `gap` did nothing.** The phone has always put
  it between the screen's own components -- `gap: 20px` on a screen, or the
  12px a `Theme` gives the body -- and the Previewer only spaced a
  container's children, so a profile's photo grid began 32px higher on the
  desktop than on the phone. It is between them now, as a margin that goes
  when the component is hidden, and a label drops the 2px above and below
  that stood in for the phone's 6dp when there is no gap.
- **In the Previewer, a screen with no padding was drawn with none at the
  sides and 12px on top**, and kept that 12px under `padding: 0px`. The phone
  gives it 5px above and below and 10px at the sides, and starts at the edge
  under `padding: 0px`; the Previewer does the same now.
- **In the Previewer, `grid()` covers were 150px squares** in the middle of
  each card. On the phone they are the card's width and 110dp tall, cropped
  in the middle, and now here too.
- **On the phone, a column with `align-items: center` centred its children
  on the widest one, against the left edge.** ApkpyLayout took the widest
  child as the column's width, so an avatar over "Edit picture or avatar"
  sat on the left of a full-width column. A column that does not wrap is as
  wide as its box, as `layout_engine.py` (the Previewer) has always said;
  `stretch` stretches to that width, and a child with a `width` of its own is
  not stretched, as in CSS.
- **On the phone, text that wrapped inside a flex container was centred.** A
  label in an ApkpyLayout was written with `gravity="center"`, which moves
  nothing while it hugs its words and centres every line once they wrap. It
  keeps them at the start now, as CSS and the Previewer do; `text-align`
  still moves them.
- **On the phone, a cropped photo in a flex container drew outside its
  box.** ApkpyLayout lets children draw outside (for shadows), and
  `object-fit: cover` scaled a portrait picture past a square: a 44dp
  thumbnail ran the height of its row. An image cropped with `cover` crops
  its own drawing now (`cropToPadding`), which leaves the shadow alone.
- **A checkbox's `get_value()` was the bool `True` in the Previewer** and the
  text `"true"` on the phone, so `agree.get_value() == "true"` only worked on
  the phone. It is `"true"`/`"false"` on both, as a switch already was.
- **In the Previewer, a switch had 16px more at each side** than the
  stylesheet's margins, which put its label out of line with the rest of a
  settings list. It has the phone's spacing now.
- The accessibility report (`U2035`) listed a button twice when one row
  function drew two lists.

---

## [1.11.0] - 2026-09-26

### Added

- **Functions that build UI, reused across screens.** A header, a card or a
  bar is written once and called once per screen -- `header("Home", home)`,
  `header("Profile", profile)` -- and `t = stat(...)` binds `t` to the
  component the function returns. The Previewer always ran this as Python;
  the compiler refused it (`U2033` on the `label()` inside the function), so a
  header on five screens was written five times. Now each module-level call is
  replaced by the function's body before anything is translated, with the
  arguments in place of the parameters and the function's own names made
  unique to the call -- the module you would have written by hand. A
  module-level `for` that builds UI is unrolled the same way, over a list
  written in the file or `range(N)`, and a UI function may live in a helper
  file. Called from a tap, a callback or a job, it stops the build with the new
  `U2038` instead: by then the screens exist. A test runs the same app through
  the Previewer and the compiler and compares every screen. On a phone, three
  screens built by two functions showed exactly what the Previewer showed,
  and the returned card answered to its name.

- **A background job can save what it fetched.** The data layer --
  `insert`, `insert_many`, `get`, `find`, `update`, `delete`, `count` and
  `db.transaction()` -- and `files.download()` now run inside a
  `background_job`, `service.every()` and `service.once()`. That is the
  offline queue most apps want: download or ask for something, keep it, and
  let the screen show it.

  Inside a job they answer **before the next line**. The Worker is already
  off the main thread, so it runs the operation where it is instead of
  handing it to the data thread; the Previewer keeps the same order inside a
  job. The callbacks are part of the body, and a screen observing the model
  still hears about the write and re-queries on its own side.

  Each operation is written once: the repository now builds a Task
  (`NoteRepository.insertTask(...)`) that a screen submits and a Worker runs
  here, and the download is one method (`_filesDownloadNow`) that a screen
  calls on a thread and a Worker calls directly -- no third copy of either.
  Verified on a phone: a job downloaded a page, saved it from the download's
  `on_result`, and the screen's observer counted it. The app is
  [`examples/32_offline_queue.py`](examples/32_offline_queue.py).

- **`AGENTS.md` in every new project, so AI assistants write ApkPy.** No
  language model knows ApkPy from its training: asked to add a screen, an
  assistant writes Kivy, or Python that ApkPy cannot translate. `apkpy start`,
  `apkpy init` and `apkpy examples` now put an `AGENTS.md` beside
  `writehere.py` -- the file coding assistants read before they work in a
  project -- with what ApkPy translates, the nine rules that stop a build and
  the API to reach for, plus a `CLAUDE.md` that points Claude Code at it.
  `apkpy agents` adds them to a project that already exists. A copy the
  person has edited is never replaced (`--force` does). A test builds the
  guide's own examples and checks every API name and error code it cites
  against the library, so the guide cannot drift from what builds.

  Tried on AI coding assistants that had never seen ApkPy and had no web
  access, all asked for the same habit tracker. With the first version of the
  guide the app built, but the assistant pre-built sixteen hidden buttons
  because nothing told it how to show rows that change, and its stats never
  reached the other screen on a phone. The guide now carries a list backed by
  SQLite, today's date, the icon names and the rule for values shown on
  another screen; the next assistant built a correct app on its first
  attempt, in a quarter of the time, and it ran in the Previewer as written.

- **`llms.txt` rewritten, and `llms-full.txt`.** The file an assistant with
  web access reads first still described 1.9.0 and quoted the 590 ms cold
  start that measured an empty list. It now says what ApkPy is and is not,
  its limits, its commands and where each answer lives. `llms-full.txt` is
  nineteen pages of the site in one plain file, built from the pages by
  `tools/build_llms_full.py`; a test fails when it falls behind them.

- **Native recipes.** Six ready-made `native.java` blocks for capabilities
  ApkPy has no API for — reading text aloud, opening a page, downloading a
  file, saving a text file, dialling a number and adding a calendar event.
  All six were built **and run on a phone**, which changed two of them:
  `DownloadManager.enqueue()` needs `INTERNET` and was crashing the app,
  and `resolveActivity()` answers `null` from Android 11 without a
  `<queries>` entry, so three recipes were refusing on a phone that had a
  browser, a dialer and a calendar. The guide says plainly which of the
  remaining gaps a block *cannot* close.

- **One set of database rules instead of two.** The data layer had its rules
  written twice -- once for the Previewer, once for the Java that goes on the
  phone -- and an audit found **nine** places where the two copies had drifted
  apart. Every one of them was silent: the app worked at the desk and answered
  something else in your hand. `db.in_("flag", [True])` found nothing on
  Android, `choices=[True, False]` refused every value it was declared to
  allow, an emoji broke `max_length=1` on the phone but not on the desk,
  `contains("%")` returned every row on both, and a blob read back as
  hexadecimal here and Base64 there -- under a comment claiming the two
  matched.

  Each rule now lives once, in `apkpy_lib/data_rules.py`, next to the modules
  that already ended this for icons, colours and the box shorthand. A test
  walks its table and asks both sides: the Previewer by calling the code it
  really runs, and the compiler by lifting the helper methods **verbatim out
  of the generated Java**, compiling them with `javac` and putting the same
  questions to both languages. Twenty-five of them, no disagreements. The day
  they drift again, that test goes red before anything leaves the house.

  **Five of these change what an app already does**, and all five were a
  divergence before:

  - Reading a `db.blob()` in the Previewer now gives Base64, like the phone
    always did, instead of hexadecimal.
  - `db.gt()`, `db.gte()`, `db.lt()` and `db.lte()` against `None` now stop
    with the new `D2014` instead of guessing -- the Previewer used to answer
    with nothing and Android with the opposite rows. `db.eq()` and `db.ne()`
    are unchanged; asking whether a value is there at all is a real question.
  - `NaN` and infinity in a `db.real()` are refused. They used to slip past
    `min_value` and `max_value`, because every comparison with `NaN` is false,
    and SQLite wrote NULL.
  - A whole number written with a decimal point -- `2.0`, which is the shape
    every number out of a JSON response has -- is now accepted by a
    `db.integer()` field. It was accepted on the phone and refused here.
  - `%` and `_` typed into `contains()`, `starts_with()` or `ends_with()` are
    now searched for literally, on both sides. They used to act as wildcards
    by accident, so searching for a per-cent sign returned everything.

- **Rows built from components: `virtual_collection(items, row=post_row)`.**
  A row had fixed slots (title, subtitle, image, meta, badge): a feed post,
  a comment or a product card could not be written, and the photo-feed
  replica built two posts by hand. `def post_row(row):` now builds one row
  from ordinary components with `parent=row`; `{field}` in a text, a
  picture's source or a `describe` is filled from each item, and a command
  that takes an argument receives the item. The Previewer draws a copy per
  visible item; the phone gets a layout of its own per row, inflated and
  recycled by a RecyclerView, its pictures loaded at their own size and
  cached, and the local ones the items name packaged. Checked on a phone:
  four posts from data, square photos, the like button names its post.

- **A row that changes.** `visible="{field}"` shows a component of a row only
  when the item's field is on, and a button's `active="{field}"` shows its
  `active_icon` in its `active-color`; `update_item(id, {...})` patches one
  item and draws its row again. What reads as off (`""`, `false`, `0`, `no`,
  `off`, `none`, `null`) is one tuple both runtimes read
  (`data_rules.FIELD_OFF`). Checked on a phone: the heart turns red and the
  count goes from 1284 to 1285 on that post alone, and back; a sponsored
  post shows "Sponsored", the others do not.

- **All 2,000+ Material Icons.** `icon=` took the 71 names ApkPy drew itself;
  any Material Icons name works now (`add_comment`, `cameraswitch`,
  `chat_bubble_outline`...), drawn from the same paths on both runtimes.
  `icons.search("heart")` finds one. Glyphs from Google's set (Apache 2.0),
  386 KB compressed in the package.

- **Chat bubbles.** A `virtual_collection` with `variant=` styles each kind of
  row with `id:kind`: `align-self` and `max-width` make a bubble that hugs its
  text on one side, `item-border-radius` rounds the rows and `gap` spaces them.

- **`badge-position: end`** draws a chat list as messengers do: the time level
  with the name, the unread count under it, round.

- **`image(..., command=)`, `avatar(..., command=)`** -- a picture you can tap
  -- and **`image.set_src(file_or_url)`**, which changes what it shows; the
  files it names are packaged.

- **Corners one by one:** `border-radius: 22px 22px 0px 0px`.

- **`mini_player(open=..., id=...)` has a stylesheet:** `background-color`,
  `color` (title and play icon) and `subtitle-color` (artist), on its id or on
  `mini_player { }`. It could only follow the theme -- a light bar over a dark
  player screen in a light app.

- **`title-color` and `subtitle-color` on `grid()` and `carousel()`**
  (`color` also sets the title).

- **A player drawn with icons.** An icon button bound to `audio.controls`
  swaps `play_arrow`/`pause` and lights shuffle and repeat in its
  `active-color`; `audio.like_button` swaps `favorite_border`/`favorite`; the
  mini-player's play/pause is an icon. The text defaults are English words --
  they were Portuguese with emoji ("⏸ Pausa", "❤️") that the Previewer drew as
  empty circles.

### Fixed

- **Four showcase apps had empty screens on the phone.** A module-level loop
  that unpacks -- `for page, title, copy in [(...), ...]:` -- was dropped by the
  compiler without a word. Afterglow Music lost its three tracks and the title
  and copy of three tabs; Lumen Finance, Northline Travel and Onda Wellness
  lost the title and copy of three tabs each. The Previewer showed all of it.
  The loops that build UI are now unrolled, so those screens are complete; a
  module-level loop that unpacks and builds nothing stops the build with
  `U2033` and says why. **The published showcase APKs were built without those
  components;** the rebuilt ones show every tab on a phone.

- **The bottom bar on a phone, without a `Theme()`.** The bar was painted with
  the dark fallback and its pill and labels with the light palette -- a lilac
  pill and dark-grey labels on a navy bar -- while the Previewer drew colours
  that belong to that bar. The four colours now come from one rule both
  runtimes read (`theme.nav_colors`). And the 32dp pill covered the top of the
  active label on the phone; the bar now leaves 4dp between them. Seen on a
  phone and fixed there.

- **The bottom bar was 56dp on a phone and 64 in the Previewer.** What the
  bar carries -- 6 above, the 32dp pill, 4 between pill and label, the label,
  6 below -- adds up to 64, and the Material 2 bar kept its own 56 and sat the
  label on its bottom edge. The phone's bar now has the Previewer's height
  (`android:minHeight`), and both read the numbers from one place
  (`theme.NAV_BAR_DP`). Measured on a phone: 56.0dp before, 64.0dp after.

- **Bold came out regular on phones with a font theme.** On a Xiaomi with a
  theme font installed, every weight of the system font links to one
  variable file and the system never turns its weight axis:
  `font-weight: bold`, a toolbar title, markdown `**bold**` and a button's
  medium all drew at regular weight -- in every app on that phone, not just
  ApkPy's. Each screen now measures once whether the system's bold reaches
  the weight the font's own axis reaches, and only where it does not, gives
  each text its weight through the axis, in the font the person chose. On a
  phone whose bold works nothing changes. The new `ApkpyWeight` class does it
  for every screen, the overlays the app builds, and bold inside a text.
  Seen on that phone: every bold, before and after.

  Finding it undid a decision. The active tab's label had been made regular
  in the Previewer because "on the phone only the tint changes" -- measured on
  this same phone, which had lost every bold. Material 1.11 draws the active
  label bold (`itemTextAppearanceActiveBoldEnabled`), and every phone whose
  bold works always showed it that way. The Previewer draws it bold again,
  and the compiler writes the rule down so a library upgrade cannot move it.

- **A black strip under the bottom bar.** On Android 15 and later an app is
  drawn under the gesture area, and the screen's root kept that area as
  padding -- so the page colour showed through beneath the bar, a dark band
  between the bar and the edge of the phone. The bar now takes that area
  itself: its colour runs to the edge and its items stay above the gesture
  handle. The top, where the app bar already did this, is unchanged. On older
  phones, which draw their own navigation bar, it is painted the bar's colour
  with icons that show on it. Checked on a phone in five apps, with light bars
  and dark ones: the bar's colour reaches the last row of the screen.

- **`x["key"]` handed back the whole value on a phone.** Unless the compiler
  knew `x` was a loop row, a key read on a screen assumed a `list_view` row's
  "title — subtitle" text: `x["title"]` cut that text, and every other key
  returned the entire value. `first["name"]` after `first = rows[0]`, a dict
  written in the source, a `json_get()` record and a tapped row's `"id"` all
  came back whole -- in the Previewer they read the key. A key now reads the
  key on every screen, as the background Worker already did.

  And a `list_view` row is the record it came from. `set_items(rows,
  title=, subtitle=)` kept only the text shown, so a tapped row's
  `item["id"]` was that text and `DELETE ... WHERE id = ?` matched nothing, on
  the phone only. The row now keeps every column, plus `title` and `subtitle`,
  and still shows "title — subtitle"; the Previewer keeps the whole row too.
  A real-time search on a `list_view` now finds its rows as well.

- **A component changed from another screen was dropped on the phone.** Each
  screen is its own Activity and only has its own views, so a function
  running on one screen that set a label or showed a button on another left
  no trace in the Java: the Previewer updated it, the phone did not. The
  value is now left for the screen that owns the component, which applies it
  when it comes to the front -- or at once, if it already is (an `https`
  answer arriving after the person moved on). The last value written wins,
  as in the Previewer. `set_value()`, `show()`, `hide()` and `set_items()`
  are covered -- a list's rows travel as that list would have stored them,
  normalised by the same code its own screen runs. Reading another screen's
  component, and the other list operations, still belong on its screen. The
  published
  `26_biometric_lock` was one of them: its vault screen's messages ("Could
  not confirm it was you.") never reached the home screen on a phone.

  Both were found by AI assistants writing a habit tracker from AGENTS.md,
  and checked on an Android 15 emulator: with the old compiler, tapping a
  habit did nothing and the stats screen stayed at 0; with this one, both
  work, and a stats screen brought back to the front shows the new count and
  the new rows of its two lists. Built with only the box switched off, the
  same app showed the old rows. The same two apps then passed on a phone
  (Xiaomi, Android 16).

- **A background job could compile, run, report `success` and do nothing.**
  The body of a `background_job` -- and of `service.every()` and
  `service.once()` -- is written into a WorkManager Worker, and the generator
  for it dropped every call it could not write, without a word.
  `if permissions.has("CAMERA"): ...` became an empty `try`. So did
  `note.insert(...)`, `files.download(...)`, `out.set_value(...)` -- and a
  plain call to one of your own functions, which is how most job bodies are
  written: the method was generated and never called.

  What a Worker can do, it now does: calls to your functions, however deep,
  `permissions.has()` (checked against the application's context, since only
  *asking* needs a screen), `files.delete()`, and -- see Added -- the data
  layer and `files.download()`. Everything else stops the build with the line
  it is on -- **`J7004`** when the call needs a screen, **`J7005`** when it
  could run in the background but is only written for screens so far
  (uploads, WebSockets, location) -- and the error follows your calls into
  helpers. The rule
  lives once, in `apkpy_lib/job_rules.py`, and the Previewer asks it too: a
  job body that reaches one of those calls stops with the same code and the
  same words, once, without a retry, instead of the desk running what the
  phone refuses. An observer setting a label is the screen, not the body, and
  stays open.

  **This can stop a build that went through before** -- and every such build
  was shipping a job with part of its body missing. None of the 71 example
  apps is affected: none had a job body the Worker was cutting short, and
  every one builds as before.

- **A finished job told the screen something else on the phone.** Seen on a
  phone, in the Job Bodies Lab: after a success the desk showed
  `success · done` and the phone `success` with no message and progress `0`
  -- WorkManager clears a finished job's progress, and the status was built
  from nothing else. It was not the only disagreement: a job waiting out its
  backoff was `retry` at the desk and `enqueued` on the phone; enqueuing while
  one ran flipped the desk to `enqueued` while the phone said `running`; and on
  the phone a failure still in WorkManager's history outranked the success that
  came after it.

  The status now has one rule, in `apkpy_lib/job_rules.py`, built from facts
  both sides have -- what is running, what is pending and with how many
  attempts used, and the last thing that finished. The Previewer reports
  through it; the generated `ApkpyJobs.status()` is its translation; and a test
  lifts that method out of the generated file, compiles it against
  WorkManager's own classes and gives both the same 18 situations. The Worker
  now leaves its last message where the status reads it, and the result of the
  last item survives a restart on both sides.

- **An `https` callback inside a job did not compile.** The Worker ignored
  the mark that says a callback's first argument is a boolean, so
  `def got(ok, body)` was declared `String ok` and called with a `boolean`,
  and `if ok:` became `ok.isEmpty()`. javac refused both, unless the
  parameter happened to be called `success`. The Worker now reads the same
  mark as the screens.

- **A transaction that returned a value did not compile, on any screen.**
  `def seed(tx): ... return total` -- the natural way to hand a result to
  `on_result` -- was followed by a `return "";` that javac refuses as
  unreachable. It is written only when the body can end without returning.

- **`service.every(sync, 15)` produced no Worker.** Only `run=` by name was
  read, so the positional form -- the order the Previewer's own signature
  gives -- ran at the desk and never on the phone, with nothing said. Both
  `service.every()` and `service.once()` now read their arguments by
  position or by name, and a `run=` that names no function in the file stops
  with `J7002` instead of being skipped.

- **A storage key that was never written answered `None` in the Previewer.**
  The phone always answered `""`, so `"Last: " + storage.get("step")` worked
  in your hand and raised a `TypeError` at the desk. An explicit default
  still wins.

- **A quick click left a button in its pressed colour.** The Previewer eases
  the fill towards the pressed colour over 90 ms, and releasing sooner --
  a fast click, or a tap on a touchpad -- let the remaining frames run after
  the button had redrawn itself. It stayed grey until the next redraw.

- **A declaration written inside `db.schema()` never reached Android.**
  The schema call collected *variable names* out of its `models=`,
  `relations=` and `migrations=` lists and dropped everything else, so a
  `db.model()`, `db.relation()` or `db.migration()` written inline -- ordinary
  Python, and accepted by the Previewer -- simply was not in the app. No
  table, no `FOREIGN KEY`, no `ALTER TABLE`, and not a word about any of it:
  deleting a parent row cleaned up on the desk and left orphans on the phone,
  and an app that upgraded its schema crashed on somebody else's device with
  "No migration from version 1".

  Refusing the inline form would only have moved the divergence to the end of
  the build, so it is read where it is written, by the same parser the named
  form uses. An entry that is neither a declaration nor the name of one now
  stops the build with the new `C4004` instead of disappearing.

- **A delete stopped short of the far end of a cascade.** With three models
  related A to B to C, deleting a row in A cascades all the way to C in
  SQLite, but the Previewer only told the observers of A and B, so a list
  watching C went on showing rows that were gone. It walked the relations once
  instead of repeating until nothing new appeared, which meant the answer
  depended on the order the relations happened to be declared in -- the same
  schema, written in the other order, was right. The rule joins the shared
  table, and the generated Java always did this correctly.

- **Denying a permission once denied it for ever in the Previewer.** The
  contacts simulator only offered the permission panel from its initial state,
  so after a plain Deny every later call answered `permission_denied` without
  asking. Android reopens the dialog after a plain deny; only "do not ask
  again" is final, which is what the generated Java checks. The effect was not
  a broken app -- it was that the recovery path, the one that breaks most
  often in real apps, could not be exercised at the desk at all.

- **A new NFC reader inherited the previous one's tag.** Starting a new
  session inside a write callback -- `nfc.start(on_tag=other)` -- delivered
  the finished session's tag to the new handler, with nobody having tapped
  anything. The checks after the callback only asked whether the reader was
  started and the screen current, and both survive a restart. The Previewer
  now holds a session number and compares it after running a callback, which
  is what the generated Java has always done.

- **A contacts call that ran here and stopped the build.**
  `contacts.pick("phone", picked)` matches the signature the library
  publishes -- `pick(kind="phone", on_result=None)` -- and it ran in the
  Previewer, but the compiler refused it with a `U2033` about too many
  positional arguments. Its table of contacts arguments listed the options and
  left the callback out, so it allowed exactly one argument fewer than the
  signature promised, on all six verbs. Nobody decided that; nfc, camera and
  flashlight already took a positional callback. The callback is now the last
  positional slot, the refusal for a genuinely wrong call says how many
  arguments there are and names them, and a test compares the two sides'
  arities directly so the next option added to a verb cannot drift again.

- **A cancelled camera was announced as a success.** Only the callback named
  in an API call was marked as taking a boolean first, so
  `on_result=lambda ok, value: result(ok, value)` marked the lambda and left
  `result` with a `String` parameter: `false` arrived as the text `"false"`,
  which is not empty, and `if ok:` ran the success branch. It said nothing,
  which is the part that matters. The mark now follows the boolean into every
  function it is handed to, however many hops. Found in an audit, reproduced,
  then fixed.
- **Keyword arguments were dropped from calls to your own functions.**
  `result(ok=False, value="denied")` declared two parameters and called with
  none, and there was no diagnostic: the build went on and `javac` failed on
  generated code nobody wrote by hand. Names are now lined up with the
  parameters, and a call that cannot be lined up stops the build with the new
  `U2037`.
- **Contrast was measured against the wrong background.** The style cascade
  starts at `body`, which carries the theme's page colour, so every component
  claimed to paint the page: a container's own background was computed, passed
  down and never used. White text on a dark card was reported at 1.14:1 when
  it is 13:1. A check that cries wolf gets switched off.
- **Four icon names that do not exist.** `battery_full`, `credit_card`,
  `payments`, `shopping_bag` and `train` are not in the 71-icon catalogue, so
  both runtimes drew a plain circle -- which reads as a design choice rather
  than a typo. Two of them were in showcase apps whose APKs are published, one
  was in the notifications guide people copy from. All replaced with names that
  exist, the showcase APKs rebuilt, and a test now fails if any example or
  guide names an icon the catalogue does not have.
- **A background job that ended in `return` did not compile.** The generated
  `doWork()` always got a closing `return Result.success();` after its
  try/catch, without asking whether the body already returned on every path,
  and in Java a statement that cannot be reached is a compile error. So
  `def task(): ... return "ok"` -- the most natural way to write a job --
  stopped the build, on generated code nobody wrote by hand. The published
  example escaped by accident: it ends in a call, not a return. The guard for
  exactly this already existed and the Worker simply never used it; it was
  also blind to `try`/`except`, which hit screen functions the same way.
  Reproduced, fixed, and both directions pinned by tests -- cutting the
  closing return where it *is* needed would only trade one compile error for
  another.
- **A number bigger than a Java `int` broke the build.** Python counts as high
  as memory allows; Java's `int` stops at 2,147,483,647. A timestamp in
  milliseconds written into the source came out as a plain `int` and `javac`
  refused, with an error about generated code nobody wrote by hand. Such a
  number now gets the `L` a Java long needs, and one past the long is refused
  with a reason instead of unreadable output.
- **A permission named any way but upper case did not build.**
  `permissions.has("camera")` wrote `Manifest.permission.camera`, and the
  form the native-features guide shows, `"android.permission.CAMERA"`, wrote
  `Manifest.permission.android.permission.CAMERA`; javac refused both. An app
  that asked with `permissions.request()` without `declare_permissions()` did
  not build either (`PERMISSION_REQ_CAMERA` was never declared). Every form
  now names the Android constant, asking declares the permission in the
  manifest, and the Previewer reads `"camera"` and `"CAMERA"` as one.
- **Closed from recents with the music paused, the player stayed** -- its
  notification, its media session and the media island of a Xiaomi phone,
  with the app gone. A paused player now goes with the app, a paused
  notification can be swiped away (which stops it), and music that is
  playing keeps playing, as in any music app. Checked on a phone: paused and
  closed, no session and no notification; playing and closed, still playing.
- **A music app with its own files played nothing on a phone.** Local
  tracks in `audio.play()` / `audio.play_playlist()` were never packaged and
  the media service opened the bare file name: the player stayed at 0:00.
  Local covers -- `arts=`, and the `image` of `grid()`, `carousel()` and rich
  `list_view()` items -- were not packaged either, and the phone looked for
  them as file paths: a shelf of blank cards, a mini-player without its
  cover. Audio now goes into `res/raw`, pictures into `res/drawable`, and the
  Activity and the media service find them by the name the compiler gives
  every picture. Checked on a phone: the replica's three tracks play, with
  their covers on the shelf, the player and the mini-player.
- **Shuffle and repeat did nothing when tapped** unless the app wrote
  `command=audio.shuffle` -- the media guide's own example did not.
  `audio.controls` wires them now, on both runtimes; a button with a command
  of its own keeps it.
- **Play did nothing after the last track.** The finished queue stopped the
  media service, and play reached a new one with nothing to play. The last
  queue is kept while the app runs, and play starts its last track again.
  Shuffle and repeat are read from what the buttons show, not from a new
  service's defaults.
- **When the queue ended, the progress bar stayed at the end** and the time
  read "0:00 / 0:00". It goes back to the start with the last track's length,
  on both runtimes. The Previewer also cleared the track at the end (its
  mini-player vanished) and play did nothing there: it keeps the last track
  on screen and plays it again, as the phone does.
- **The progress bar of `audio.now_playing` was always sky blue** and a
  `range` input ignored `accent-color` on the phone, while the Previewer
  drew both in it.
- **An avatar's `describe=` never reached the phone** (a story ring was a
  nameless button to TalkBack), and in a chat list with
  `badge-position: end` the time shrank to "2..." beside its badge.
- **English on the phone too:** `confirm()` said "Cancel" in the Previewer
  and "Cancelar" on the phone; a `radio` with no options offered "Opção 1".
- **`lambda t=target: ...` in a loop did nothing on a phone.** It is how
  Python gives each button of a loop its own value, and the Previewer ran it
  as Python. The compiler read the lambda's parameters and never its
  defaults: `on_click_navigate(t)` was dropped without a word -- a menu of six
  buttons built by a loop did nothing on the phone -- and `toast(c)` stopped
  the build with a Java error about generated code (B5005). Each default is
  now written into the lambda before translation, which is exact for a
  literal or a name bound once; a default the program changes later is
  refused with `U2039` instead of being translated into something Python
  would not do. Found rebuilding six well-known screens; checked on a phone:
  the six menu buttons open their screens and the loop's toast shows its own
  value.
- **`position: absolute` on a screen's own component was laid out in the
  column** with everything else, on the phone and in the Previewer: no
  floating button, no composer or player bar pinned to the bottom. It is on
  a layer over the content now, fixed while the content scrolls, above the
  bottom bar if there is one; taps that miss its components reach the
  content. Every view keeps its id.
- **A sheet at `bottom: 0` stopped above the navigation bar,** leaving a strip
  of map under it. It reaches the bottom of the screen now, as a bottom sheet
  does.
- **A scrolling screen without a bottom bar drew its title under the
  clock** on Android 15 and later: with targetSdk 35 the window is
  edge-to-edge, and that was the only screen root that did not fit the
  system windows. Six of the published examples had it, the Knowledge Vault
  tutorial among them.
- **The clock was dark on a dark screen** in a light app -- a chat, a player,
  a story. On a screen without an app bar the status icons now follow the
  colour behind them, read at run time (tokens and night mode included).
- **An icon-only button's icon sat left of centre** (the like on a post, the
  send button): MaterialButton kept its 8dp icon padding. Centred now, and
  a button that is only an icon, with no size in the stylesheet, is a 48dp
  square -- the touch target Android asks for and what the Previewer draws.
  Checked on a phone: Onda's profile button.
- **An avatar's ring was cut at the sides** and drawn over the picture: the
  stroke is inside the view now.
- **`margin: 4px 14px 0px 14px` on a label wrote `layout_marginTop` twice,**
  which AAPT refuses: the app did not build. The shorthand is written out as
  its four sides first; a label's indent also sees its left side now.
- **Grid and carousel cards were white on the phone whatever the stylesheet
  said.**
- **An absolute box with no width was as wide as the screen,** so
  `right: 12px` did nothing -- a column of buttons sat on the left edge. It
  is as wide as its content, as in CSS; with `left` and `right` it
  stretches between them. Same in the Previewer.
- **`align-self` on a screen's own component did nothing,** and `max-width`
  centred every chat bubble, the reply that belongs on the right included.
- **A label with `flex-grow` had its text centred on the phone** ("Thursday
  plan" in the published Northline) while the Previewer and CSS keep it at
  the start.

### Previewer

- **Rounded shapes are antialiased.** Tk fills a polygon without smoothing
  on Windows, so every rounded button, card, field and ring had stepped
  edges -- people trying ApkPy took that for what Android would show. Shapes
  are drawn as images: the flat interior at its own size and the corners at
  4x, scaled down (1-2 ms at any size). The press tint and the theme fade
  still reach them. `APKPY_PREVIEW_AA=0` draws the old polygons.
- **See-through over a picture.** A transparent button, label or row over an
  image or the camera was a black square; it shows the picture now, and a
  glass colour darkens it as on the phone.
- **Soft shadows.** `box-shadow` was two near-black layers offset down and to
  the right, a hard dark edge on light screens. It is a blurred shadow now,
  and a card's content no longer pokes out of its rounded corners.
- **The screen starts below the status strip,** as on the phone; content was
  laid out from the top of the window, half a row of chips under the clock.
  `height: 100%` is what is left below it.
- **Rows as the phone lays them out:** a label in a flex row or column has no
  padding of its own (8px each side and a doubled top margin before); a
  label with `margin-left` is measured from the edge, as on the phone; a
  growing box in a row fills its slot (a composer's pill left a hole before
  the send button); a container that grows taller tells the one holding it
  (the pill stayed 19px tall, its text height, and vanished); a chip's width
  is rounded up ("Music" wrapped to "Musi / c").
- **A field with a background has no underline,** as the phone's shape
  drawable has none.
- **A button has the size the stylesheet gives it.** `width`/`height` never
  reached the code that draws a button, so a 76x76 ring came out as a pill
  the width of its text, while the phone drew the circle.
- **Glass colours.** `#AARRGGBB` lost its alpha: a `#33FFFFFF` button was an
  opaque white disc hiding its white icon.
- **A square transparent button took the Previewer down** (Tcl rejects
  `#00000000`); it draws no body now.
- **Round images keep round borders**, and badges are round as on the phone.
- **`height: 100%`** fills the parent for `image`, `map_view` and
  `camera_view`, as `match_parent` does on the phone. The map read it as
  100 pixels.

### Known limits

- The Previewer sees through a transparent component to a picture under it,
  not yet to another component; a label's text over a picture is centred on it.
- A `display: flex` row with no `justify-content` centres its children, as
  ApkPy always has, where CSS starts them. Write `justify-content: flex-start`;
  changing the default would move existing apps.

---

## [1.10.0] - 2026-09-19

### Added

- **More than one file.** `writehere.py` can `import` plain Python modules
  beside it and share their functions and constants across screens. The helper
  is merged before anything is translated, so its functions become ordinary
  methods of the generated Activity and the Previewer needs nothing special.
  Only the whole-module form is accepted; `from helpers import x` and a name
  defined in two files stop the build with the new `U2036`.
- **Numbers that stay numbers.** A function parameter every call site fills
  with a number now counts as one inside the body, so `cents / 100` is
  arithmetic instead of a refusal. Numbers written at module level are emitted
  as fields, and a function whose every `return` is a number lets one helper
  feed another. Anything ApkPy cannot prove is a number stays text.
- **What it reaches.** A page naming every Android capability ApkPy covers
  and every one it is missing, with the numbers measured against
  `android.jar` rather than estimated.

### Fixed

- **`margin` with more than one value.** Both renderers stripped the
  non-digits out of the whole string and read the rest as one number, so
  `margin: 24px 16px 0px 16px` became a margin of 2,416,016: the Previewer
  screen went blank and the phone layout was pushed off it, with nothing
  said on either side. The CSS shorthand is now read once, in the module
  both renderers share.

---

## [1.9.0] - 2026-09-19

Read the [complete 1.9.0 notes](https://repo-apkpy.pages.dev/version-1.9.0/).

### Added

- `contacts.pick`, `list`, `get`, `create`, `edit` and `settings`, with
  two-argument UI-thread callbacks and explicit reason strings.
- Scoped phone/email selection without broad contact access; paginated
  display-name search and detail reads with runtime `READ_CONTACTS` permission.
- User-mediated native create/edit forms. No `WRITE_CONTACTS` or direct delete
  API; editor return is not save confirmation.
- Fictional, theme-aware Contacts Previewer with picker, editor and permission
  simulation. No desktop address book is read or written.
- [Contacts guide](https://repo-apkpy.pages.dev/guides/contacts/) and complete
  [People Desk app](examples/30_contacts.py), plus reference, permission,
  troubleshooting, compatibility and 1.9.0 documentation.

- `native.java()` and `native.java_async()`: declare a Java block with the
  arguments it takes, the `imports=` it needs and a `preview=` that answers
  on the desktop, then call it like any function. An async block answers
  `(ok, value)` through `done` from any thread; ApkPy moves it to the UI
  thread. `native.gradle()`, `native.manifest()` and `native.keep()` add the
  dependency, manifest entry and R8 rule around it.
- Blocks that would be silent are refused with `U2035`: no `preview=`, code
  computed at run time, a `java` block with no `return`, a `java_async`
  block that never calls `done`, a call with the wrong arguments, or a
  block called from a background job.
- [Your own Java guide](https://repo-apkpy.pages.dev/guides/native/) and
  [example](examples/31_native_java.py).

- `nfc.status`, `start`, `stop`, `write(text=... / url=...)`, `cancel_write`
  and `settings`: foreground NDEF reading and one-shot writes, shared error
  vocabulary and UI-thread callbacks.
- Theme-aware in-frame NFC simulator with six tag types, write failures,
  cancellation and tag-loss simulation. No desktop radio is implied.
- Optional manifest permission/feature, lifecycle cleanup and stale-callback
  rejection. Apps that do not use NFC receive no NFC runtime.
- [NFC guide](https://repo-apkpy.pages.dev/guides/nfc/), API reference and
  `examples/29_nfc_tags.py`, including the formatable-tag read-back limitation.
- NFC documentation across README/package-description draft, home page, guide
  hub, API overview, compatibility, Previewer comparison, troubleshooting,
  example index and [1.9.0 notes](https://repo-apkpy.pages.dev/version-1.9.0/).

This work is not published. Package version and release metadata are unchanged.

## [1.8.0] - 2026-09-12

Read the [complete 1.8.0 notes](https://repo-apkpy.pages.dev/version-1.8.0/).

**Upgrading:** several fixes below turn silence into build errors. Code that
relied on `%` formatting, arithmetic on text, unpacking, item or attribute
assignment, `for ... else` or a comprehension outside the search callback
quietly doing nothing will now stop the build, naming a form that compiles.

### Added

- An in-app camera: `camera.open()`, `capture()`, `record()` and
  `capabilities()` with photo and video, both lenses, zoom, focus, exposure,
  flash and torch, a timer, pause and resume, a review step, manual ISO,
  shutter, white balance and focus, and a customisable interface.
  `camera.capture()` keeps its 1.7.0 callback.
- `camera_view()`, a live viewfinder embedded in your own layout.
- `in` and `not in` inside `and`, `or` and `not`, `x not in y` on its own, and
  `in` in a ternary condition. Membership for lists, tuples, sets and dicts
  written in the source or kept at module level; a text search otherwise.

### Changed

- `apkpy release` shrinks with R8 (`minifyEnabled`, `shrinkResources`) and keeps
  names readable with `-dontobfuscate`: a measured release went from 4,496 KB
  to 1,536 KB. Release builds take longer; `apkpy run` is unchanged.

### Fixed

- An `if` whose condition ApkPy could not write no longer disappears, body and
  all: it stops the build with U2033. That covers `is`, chained comparisons and
  any other shape without a translation, at module level and in functions.
- A ternary whose condition could not be written no longer becomes empty text.
- A comparison with a side ApkPy could not write -- inside `and`, `not` or a
  ternary -- no longer compiles to `Double.parseDouble("")`, which crashed the
  app when that code ran. Calls into
  the other runtime of a background job (`job.input()`, `job.attempt()`) stay
  exempt, as before, and so does `get_value()` of a component in a callback
  that is also written into a screen without that component.
- A list comprehension at module level no longer creates an empty list.
- An f-string format other than `.Nf` no longer prints the unformatted value on
  the phone while the Previewer formats it.
- `x in some_list` now asks the list instead of searching its JSON text, which
  answered `True` for `"a" in ["ab"]`.
- `text.split()` compiled to Java's array: a `for` loop over it ran no times,
  `len()` counted the characters of its address, and a label showed
  `[Ljava.lang.String;@…`. It is now a list with Python's rules -- the separator
  is text rather than a regular expression, empty parts are kept, `maxsplit` is
  honoured, and with no separator it splits on whitespace. `x in
  text.split(",")` is membership. Checked against `str.split` on 628 cases.
- A `range()` index is a number. `i + 1` showed `01` on the phone and `1` in the
  Previewer, `n += i` joined text, and `i % 2` had no translation.
- Arithmetic ApkPy cannot write -- `"n=%s" % n`, `price * 2` on text from an
  input, `"-" * 20`, `-n` on text -- no longer becomes empty text. It stops the
  build with U2033 and a form that compiles. `-x` of a number is translated.
- Assignments that left the app without a word now stop the build with U2033:
  unpacking, `a = b = 0`, assigning to an item or an attribute, and a
  comprehension, a condition, a tuple or a set used as a value. `x = -1`,
  `x = a if test else b` and `x = math.pi` now translate instead.
- `for` loops that were left out, or ran over nothing, now stop the build with
  U2033: unpacking, `for ... else`, and looping over text, a dict or a set. A
  tuple written in the source is looped like a list.
- `not x` used as a value no longer becomes empty text.

## [1.7.0] - 2026-09-08

Native device updates, portable text processing and actionable notifications.
Read the [complete 1.7.0 notes](https://repo-apkpy.pages.dev/version-1.7.0/).

### Added

- Accelerometer, gyroscope and pressure streams, plus complete documentation for
  all existing sensors and battery snapshots. Hardware availability is explicit.
- Static home/lock/both wallpapers, with preview and mandatory user confirmation.
- A portable subset of `re.match`, `re.search`, `re.findall` and `re.sub`, including
  Match captures and constant flags; unsupported patterns stop generation clearly.
- Extended `notify()` with channels/importance, monochrome native icons,
  big-text, picture and inbox styles, up to three actions, tap/dismiss callbacks,
  grouping, ongoing/progress state and displayed timestamps. Existing calls
  with title, message and ID remain supported; timestamps do not schedule delivery.
- `notifications.channel()`, `allowed()`, `ask()`, `cancel()` and `cancel_all()`.
  Activity permission requests, workers and ApkPy-handled Firebase messages use
  the shared native publisher. Projects without the feature get no notification
  helper or Activity notification hooks.
- Persistent Previewer cards in the device window; high-importance heads-up
  banners expire without deleting their cards. No notification Toplevel.
- A complete [notification guide](https://repo-apkpy.pages.dev/guides/notifications/), four checked
  Python examples, real Previewer screenshots, callback signatures, a demo
  control checklist and an app-only Order Desk download.

### Changed

- Redesigned Previewer drawer: fixed header, scrollable rounded cards, improved
  title/body hierarchy, soft icon backgrounds, full-area action pills, wrapping
  labels, progress tracks, and clearer permission/empty states in both themes.
  Wide windows center the content; redraws preserve scroll where possible.
  This does not restyle Android's system-controlled notification shade.
- Order Desk's View action opens details and cancels the card. Later cancels
  and confirms; it intentionally does not schedule a reminder.

### Fixed

- Values written with `set_value()` survive Android Activity recreation without
  disabling orientation changes. Screen-local values remain isolated.
- The demo/guide background callback now uses `task()`, not `task(job, payload)`.
- Conflicting button drawables from different screens receive separate names
  instead of overwriting one another and making labels invisible.
- Generated worker helpers use application Context, not Activity-only methods.
- Bundled big pictures are copied into Android assets. Cancelled/superseded
  image loads cannot publish stale cards.
- Notification permission queuing survives Activity recreation; callbacks work
  with warm and newly created Activities. Dismissal never forces an app launch.

### Verification and limits

- 970 feature tests (including 21 focused notification tests), 258 transpiler
  checks, both Previewer scripts and the four guide examples passed.
- Notification Lab and Firebase integration projects compiled with Gradle.
  The lab passed 39 instrumentation checkpoints on Android 16 / API 36;
  direct system-drawer View/Later taps were also checked on that device.
- The Previewer simulates permission and does not reproduce sound, vibration,
  lock-screen policy or process survival. Android 14+ can allow dismissal of
  ongoing cards. Actual FCM remote delivery and other device versions were not
  validated. Test counts cover the recorded scenarios, not every device.

## [1.6.1] - 2026-09

Three fixes that landed just after 1.6.0 was published. A version on PyPI
cannot be replaced, so they arrive here.

### Fixed

- **Google Play rejected builds made with 1.6.0.** Projects were generated with
  `targetSdk 34`, below the minimum Google requires for a new app or an update.
  1.6.1 targets API 35.
- **Every screen root now declares `fitsSystemWindows`.** From API 35 Android
  draws the app behind the status and navigation bars, so without this the
  first line of a screen without an app bar would sit under the clock. On the
  root deliberately: it consumes the insets, so the toolbar's own listener
  stops growing and the top is not padded twice. Checked on Android 16 across
  all five screen shapes.
- **`background-color` on a label did nothing on the phone.** The `TextView`
  never carried a background, so dark text on a light band came out invisible
  on the device while looking right in the Previewer. The accessibility report
  was measuring contrast against that unpainted background; the number now
  describes what is on screen.


## [1.6.0] - 2026-09

Almost everything here began the same way: something did not work, and nothing
said so. Full notes in [Version 1.6.0](https://repo-apkpy.pages.dev/version-1.6.0/).

### Added -- the app now says what it could not do

- **`U2033`** -- Python with no translation stops the build and names the
  construct, instead of compiling to the empty string. Separates a gap ApkPy
  has not filled (`re`, `json.dumps`, `base64`) from a wall that cannot exist
  on a phone (`requests`, `numpy`, `os`), and points at the ApkPy API that
  covers the same ground. Also catches a mistyped helper, `print()`, and a
  modal opened above the line that creates it.
- **`try` / `except` / `finally`** -- the body used to be dropped whole. One
  handler, deliberately: Python's exception types have no equivalent where
  every value is text, so a second one is refused with its reason rather than
  half-honoured. `except ... as e` binds a String.
- **`items.append(x)`**, plus reading a list back: indexing with Python's
  negative indices, `len()`, and `for`. A module-level list the app appends to
  is now one list for the whole app, as it is in Python.
- **`math`**, with `abs`, `min`, `max` and `sum`. Only names where Java's
  answer is Python's; `log2` and `inf` are left out with their reasons.
- **The list of translated Python** now exists, on Compatibility and limits.

### Added -- hardware, money and business

- **`bluetooth` and `ble`** -- both radios, the same four verbs and the same
  result contract. Classic declares no location permission at all; BLE defaults
  to the Nordic UART Service. Ten reasons, never an empty string. Verified
  against a real device.
- **`billing`** -- one-time unlocks and subscriptions, acknowledged before
  success is reported, with purchases completed while the app was closed
  settled on the next launch. Compiled and reviewed; never sold.
- **`translations()` / `t()` / `language`** -- each language becomes its own
  `res/values-<tag>/` folder, the phone picks by locale, and `language.set()`
  switches while the app runs.
- **`crash.last()` / `crash.clear()`** -- the previous crash, kept where the
  next launch can read it. No vendor chosen, no endpoint invented.
- **`scan.code()`** -- barcodes and QR codes with **no CAMERA permission**.
- **`app.version_code()` / `version_name()` / `open_store()`** and
  `modal(dismissable=False)`, which together are a forced update without a
  protocol imposed on you.
- **`https.pin()`** -- certificate pinning as configuration, with two pins
  required. The Previewer opens a real handshake and prints the live pin when
  it does not match.
- **`describe=`** on components, and a `U2035` accessibility report during the
  build: undescribed images, unlabelled icon buttons, text below WCAG contrast,
  tap targets under 48dp.
- **Encryption that travels** (`crypto.encrypt(password=)`, a standard
  PBKDF2 + AES-GCM format), `crypto.totp()` verified against RFC 6238's
  vectors, plus `token()`, `hash()`, `hash_file()` and `secure_screen()`.

### Fixed

- **Auto-backup was emptying people's data.** Values are encrypted with a key
  in the old phone's Keystore, which does not travel, so a restored app read
  every one of them as empty and reported it as never saved. The encrypted
  store and login token are now excluded from cloud backup and device transfer.
- **`round(2.5)`** gave 2 in the Previewer and 3 on the phone. Over 4001
  values the old rule disagreed with Python on 1000 of them.
- **Decimals printed differently on the two sides** -- `math.pow(10, 8)` was
  `1.0E8` on the phone and `100000000.0` on the desktop. Proven against
  `repr()` across 90 022 values.
- **`math.floor(2.7)` printed `2.0`**; floor, ceil and trunc return an int.
- **`math.sqrt(-1)` returned NaN** and put that word on screen, where Python
  raises. Both sides now raise.
- **Indexing a list generated invalid Java** (`(x)[Integer.parseInt(...)]`).
- **`set_items()` inlined the original list**, so the screen kept showing the
  starting items after the list had grown.
- **`label(MSG)` and `label("a" + "b")` produced an empty attribute** -- the
  text showed in the Previewer and nothing on the phone.
- **Two shipped examples were broken**: `22_chat_composer.py` appended to a
  list, which did nothing, and `23_settings_rows.py` opened a modal declared
  below its own button.


### Added

- **`bluetooth` and `ble`** -- talking to hardware over both Bluetooth radios,
  with the same four verbs and the same result contract: `devices()`/`scan()`,
  `connect()`, `send()`, `disconnect()`. Lines of text out, lines of text back.
- **Classic declares no location permission at all.** `devices()` lists paired
  devices rather than scanning, because an RFCOMM socket needs a bonded device
  anyway and pairing belongs to system Settings. An app that only talks to a
  printer should never have to ask where its user is. BLE has no such choice --
  devices advertise -- so its scan grant is capped at API 30 and carries
  `neverForLocation` above it.
- **`ble` defaults to the Nordic UART Service**, which is what an ESP32, a
  micro:bit or an HM-10 exposes, so the common case names no UUIDs. Others are
  named in 16-bit shorthand or in full, expanded identically on both runtimes.
- **The permission and the radio are asked for, not assumed.** If the
  permission is missing the app asks and resumes what you called; if Bluetooth
  is off it offers Android's own prompt to turn it on. Either refusal is
  remembered, so a second tap reports `denied` or `off` instead of reopening
  the dialog.
- **Ten reasons, never an empty string** -- `off`, `unsupported`, `denied`,
  `not_paired`, `not_found`, `unreachable`, `no_service`, `not_connected`,
  `lost`, `failed`. Both runtimes read one table, and the generated Java's
  `switch` is emitted *from* it.
- `terminator=` on `send()`: `newline`, `return`, `crlf`, `none`, or the
  characters. Sending the wrong line ending is the usual reason a board never
  answers.
- BLE writes are queued, so several `send()` calls in a row arrive in order
  instead of the second being refused -- GATT allows one operation at a time.
  A connect that never answers times out with `unreachable` rather than
  hanging forever.
- `bluetooth`, `link`, `fingerprint`, `lock` and `lock_open` in the icon
  catalogue. **70 names.**
- The Previewer offers one openly simulated device and a monitor you drive by
  hand: what the app sends appears in it, what you type arrives at `on_line`.
- **The link outlives the screen.** It lives in a generated
  `ApkpyBluetooth` / `ApkpyBle` class rather than on an Activity, so
  connecting on one screen and talking on the next works. A screen that
  wants the lines calls `connect()` again -- already-open is free, and it
  simply adopts the new callback. A screen owns only its callback: being
  destroyed stops it receiving, it does not close the radio.

- **`billing`** -- Google Play in-app purchases and subscriptions.
  `prices()`, `buy()`, `subscribe()`, `owned()` and `consume()`, with the same
  `(ok, value)` contract as everything else.
- **Every purchase is acknowledged before your callback is told it worked**,
  including one that completed while the app was closed: that case never
  reaches the live listener, so `owned()` settles anything it finds
  unacknowledged.
  Google refunds anything an app leaves unacknowledged for three days, so this
  is not a call you can forget: `consumable=True` consumes instead, which
  settles the same clock and is what lets something be bought again.
- `pending` is its own word, not a success and not an error: a slow payment
  method has started and nothing should be unlocked yet. So is `owned`, which
  means they already paid.
- Prices are asked of Play rather than written down, so they arrive in the
  person's own currency and locale. A subscription reports the offer that
  `subscribe()` will actually launch.
- `owned()` reports every purchase with its `token`, because on-device state
  can be faked and a server checking that token is the only real proof.

### Fixed

- A permission whose name carries a package -- `com.android.vending.BILLING` --
  was written as `android.permission.com.android.vending.BILLING`, and turned
  into a Java identifier with dots in it. The namespace is only added to a
  bare name now, and the identifier uses the last segment.
- `AndroidManifest.xml` could only write a permission's name. Bluetooth needs
  `maxSdkVersion` and `usesPermissionFlags`, so an entry may now carry
  attributes -- and everything that builds a Java identifier from one reads the
  bare name, which a real build caught after brace-counting did not.

### Known limits

- **Checked on a phone, up to the point a peer is needed.** An Android
  emulator has no Bluetooth radio, so this was exercised on a real device
  against a smartwatch: the permission and enable prompts appear, a scan finds
  real devices, connecting establishes the link and discovers services, and
  every failure word comes back correctly -- including `unreachable` after the
  fifteen-second timeout. **Not yet proven:** lines arriving through
  `on_line`, `send()` reaching a peer, and the write queue under real timing.
  Those need a board that speaks back.
- Line-oriented text only, one device at a time, client only, and pairing stays
  in system Settings.

---

## [1.5.0] — 2026-08-31

Two things, and they turned out to be the same thing.

The first is **the fingerprint check**: `biometrics.unlock(...)`, one call with
one result. The second is **the two renderers agreeing** — a shared vocabulary
for sizes and surfaces, and the places where the Previewer and the Android
generator had quietly picked different numbers for the same idea.

They belong together because the biometric prompt is the sharpest case of the
same problem. Android draws that dialog itself, so an app supplies three
strings and the platform does the rest — and the only thing the two runtimes
*can* agree on is the words and the result. Getting that right meant giving the
seven possible outcomes one shared table, which is exactly what the type ramp
and the surface planes do for sizes and colours.

A value with no shared name is a value each side is free to guess at. Both
sides guessed reasonably. That is precisely why nobody noticed.

### Added

- **`biometrics.unlock(...)`** -- the fingerprint or face check, as one call
  with one result. Android draws this dialog itself, so the API is the three
  strings it lets an app choose: `title`, `subtitle` and `cancel_text`. Plus
  `allow_pin=True` for the device PIN, pattern or password, which drops the
  cancel button because `PromptInfo.Builder` refuses a negative button
  alongside `DEVICE_CREDENTIAL`.
- `on_result` receives `(success, reason)`, and `reason` is one of seven
  words -- `ok`, `cancelled`, `no_hardware`, `not_enrolled`, `unavailable`,
  `lockout`, `failed` -- **never an empty string**. Both runtimes resolve them
  from one table, so an app that says "try again" for a missing sensor is a
  bug you can write, not one the library hands you. A scan that simply does
  not match is not a result: the prompt stays open on both sides.
- The Previewer draws a **replica** of the system dialog from the same three
  strings. Click the fingerprint to scan, right-click it for a bad scan,
  Escape to cancel. The desktop hint sits on the scrim, outside the card, so
  the card stays a copy of what the phone shows.
- `fingerprint`, `lock` and `lock_open` in the icon catalogue, with
  `biometrics`, `touch_id` and `unlock` as aliases. **68 names.**
- `USE_BIOMETRIC` is declared automatically, and
  `androidx.biometric:biometric:1.1.0` is added only to an app that asks for
  the prompt. An app that never mentions it generates the project it generated
  before -- no interface, no runtime, no permission, no dependency.

- **A type ramp.** `--text-xs`, `--text-sm`, `--text-base`, `--text-lg`,
  `--text-xl`, `--text-2xl` and `--text-3xl`, resolving to **11, 12, 14, 16,
  20, 24 and 32** at the default `Theme(font_size=14)` and scaling with it.
  The steps are Material's own sp values, **not** a geometric series: one
  ratio produces 29.3 where the platform says 32, and each renderer rounds it
  differently. Across the 25 shipped examples there were **17 distinct font
  sizes**, with 13px, 14px and 15px accounting for 32 uses between them --
  the same intent written three ways.
- **`--leading-tight`, `--leading-normal` and `--leading-loose`** (1.2, 1.45,
  1.7). `line-height` already read a bare number as a multiple of the font
  size on both sides, so these ride on machinery that was already correct.
- **Three planes: `--surface-low`, `--surface-high` and `--border-subtle`.**
  A card that has to sit on a surface, a well that has to sit under one, and a
  divider that should not shout. When the app declared its own
  `surface`/`background`/`border`, all three are **derived from those
  colours** rather than falling back to Material's palette -- otherwise a warm
  theme grows a cold grey plane it never asked for. `--surface-high` is the
  surface 6% toward the text, `--surface-low` is 55% of the way to the
  background, and `--border-subtle` sits 35% from the surface toward the
  border, which is where Material puts `outlineVariant` in both modes.
- Like every other theme token, the three new colours are written into layouts
  and drawables as **resource references**, so `values-night/` answers them
  and `appearance.set()` moves them.
- `U2031`: a token used in a slot of the wrong kind. `--text` is a colour and
  `--text-lg` is a size, three characters apart. A size in a colour slot dies
  in `parseColor` when the screen opens; a colour in a size slot is worse --
  `#211F26` silently becomes 21px and the app just looks wrong. A composite
  value like `0 3px 8px var(--border)` is left alone.
- `U2029`: a stylesheet property no renderer reads is reported by name, with
  the closest match and a link to the table. `frobnicate: 3px` used to
  transpile clean, and so did `elevation`, `transform`, `overflow` and
  `background` -- four names a person reaches for out of browser habit, all of
  them dropped when the layout was written. That looks like the *value* not
  working rather than the *name* not existing, which is why it goes unnoticed:
  designing is a loop -- try, look, adjust -- and half the loop returning
  nothing with no message turns it into guessing. It is a warning, not a
  failure, the way an unknown icon name is.
- The full stylesheet vocabulary is now a table in the docs, generated from
  the same set the two renderers read, so it cannot drift from what actually
  works. **87 properties.**

### Fixed

- The prompt reached for `ui._app.root` to find its window. `ui._app` is a
  lazy proxy, so *asking* it builds the Previewer -- which would have opened
  an empty window from `apkpy build` alone. It now checks whether one was
  constructed before touching it, the same guard the motion work needed.

- **`label("...")` with no stylesheet at all was 14px in the Previewer and
  16sp on Android.** Two literals written into two files at different times,
  each defensible on its own, and invisible because "body text" had no shared
  name for the two sides to disagree about. It is the most used component in
  the library, so the gap was in every app ever built with it. Both sides now
  read the same step of the ramp; **the phone's number wins**, so no compiled
  app changes.
- **The active tab's label in the bottom bar was bold in the Previewer and not
  on the phone.** Material's `Widget.MaterialComponents.BottomNavigationView`
  points `itemTextAppearanceActive` *and* `itemTextAppearanceInactive` at the
  same `textAppearanceCaption` -- 12sp, weight normal -- so on the device only
  the tint changes, and the state is carried by the pill and the filled icon.
  The desktop was adding a third signal the phone does not have. The same line
  also asked Tk for ten *points*, which is 13.3px at 96dpi, where the phone
  renders 12sp. Previewer-only: the generated XML is unchanged.
- `box-shadow` on a `container` drew a shadow in the Previewer and nothing on
  the phone. The container branch never asked for `android:elevation` -- the
  card and the image did -- so the same declaration meant two different things
  depending on which runtime read it.
- And asking was only half of it: a `ViewGroup` clips its children to its
  padding box, so a shadow was drawn and then cut off exactly where it starts.
  The parents of anything that asks for a shadow, and the screen root, stop
  clipping. **Cards have carried `box-shadow` in the theme defaults since the
  beginning and have been having their shadow clipped away all along**, so an
  app that uses `card` will look slightly different -- it now gets the shadow
  it always asked for. An app with no shadow anywhere generates the XML it
  always generated.
- `padding` with three or four values reached the Previewer whole and the
  compiler truncated it to two: `padding: 0 20 24 20` came out as
  `0 20 0 20` on the phone, and the bottom silently disappeared. Both sides
  now read one, two, three and four values the way CSS reads them.
- `padding-top`, `padding-right`, `padding-bottom` and `padding-left` were
  read by neither renderer, despite appearing in the shipped examples. They
  are read by both now, and overlay the shorthand.

---

## [1.4.0] — 2026-08-27

Two batches that turned out to be one. An app that can hold a conversation
with an API -- a request body that keeps its types, a timeout long enough for
something that thinks first, an answer rendered as Markdown in a row that
takes the height it needs -- and an app that stops looking like every other
app built with the same tool: a drawer, a settings row, a typeface of your
own, and control over tracking, leading and alignment.

They are one release because they are the same problem seen twice. An
assistant app is not hard to build; it is hard to make look right, and every
shape it needed was missing.

And an app that looks like yours has to keep looking like yours in the other
mode, so the release ends where it had to: colours that stop being literals
in a compiled layout, and a switch that changes them while the app runs.

### Added

- `appearance.set("dark" | "light" | "system")` and `appearance.get()`: the
  app changes its colours while it runs, and opens the way it was left.
  Android reads `values/` or `values-night/` and `AppCompatDelegate` picks;
  the Previewer swaps the theme and re-renders. Different machinery, and the
  same two palettes, because both are built from the one `Theme` the app
  declared.
- A colour that came from a theme token is written into layouts, drawables and
  the generated Java as a **resource reference** rather than as a literal. A
  two-screen app went from 472 literal colours to 98, and what is left is what
  should be left: mixed shades, transparents, and the colours the author wrote
  by hand.
- `Theme.counterpart()`: the same theme in the other mode. The accent carries
  over and the surfaces flip -- a background chosen at `#1B1B19` was chosen
  *because* the mode was dark, so carrying it into light would produce a light
  mode that is still dark, which is a switch that appears to do nothing.
- The status bar's clock and battery follow the mode. They are drawn by the
  system over whatever the app puts behind them, and deciding light-on-dark at
  build time left them invisible the moment the app switched. The answer comes
  from the same resource qualifier the colours do.
- `dark_mode`, `light_mode` and `contrast` in the icon catalogue -- an
  appearance screen needs a moon, a sun and a half-filled circle, and the
  catalogue had none of the three. **65 names, 96 with aliases.**

- `U2028`: a stylesheet asking for a theme token that does not exist is
  reported by name, with the closest match and the full list of tokens. It
  used to resolve to *itself* -- the literal text `var(--muted)` travelled
  into the layout XML and surfaced forty seconds later as an AAPT link failure
  whose stated cause is about stale generated files. Raised in the one module
  both runtimes read, so whichever you run first is the one that tells you.
- `scroll_to_end()`, `scroll_to_top()` and `scroll_to_item(id, key="id")` on a
  virtual collection. Adding a row never moved the viewport, which is right for
  a feed and wrong for a conversation: you send a question and end up looking
  at your own question while the answer grows below the fold. The scroll is
  animated over the duration the theme's `motion` preset gives the `nav`
  moment, out of the table both runtimes read, so `motion="none"` makes it a
  jump on the desktop and on the phone alike.
- An `avatar` slot in a collection's `template` draws a circle with up to two
  initials taken from its value, over a colour that value picks. It is what
  separates a list of paragraphs from a conversation: two speakers you tell
  apart at a glance. One palette decides the colour -- read directly by the
  Previewer, written into the generated Java as a literal by the compiler --
  so the same name cannot be orange on one side and green on the other. An
  empty value hides the circle rather than leaving a coloured hole.
- CSS `code-copy: button` puts a tappable **Copy** under every fenced code
  block, in a `markdown()` component and in a collection's `markdown` slot. It
  copies that block and nothing else -- not the paragraph above it, not the
  whole message. A block of code you cannot copy is a block of code you retype
  by hand. On Android 13 and later the system shows its own confirmation for
  every copy, so the app stays quiet rather than talking over it.
- CSS `max-rows` on a `type="textarea"`: `rows` is where the field starts and
  `max-rows` is where it stops growing, and between the two it follows the
  text. One line is the right start for a reply box; two fixed lines are half
  an empty composer waiting. Without `max-rows` the ceiling is what it always
  was.
- `virtual_collection(item_height="auto")`: each row wraps its own content
  instead of every row taking the same measured-out height. A conversation
  needs it -- one fixed height gives "yes" the same space as a twenty-line
  answer, so one floats in a void and the other is cut off mid-sentence. Text
  also stops being clipped to a single line unless the stylesheet says
  otherwise. A number still fixes every row, exactly as before.
- A `markdown` slot in a collection's `template` renders that field as
  Markdown -- headings, emphasis, links, lists, quotes and fenced code blocks
  -- rather than as plain text. It is the same renderer the `markdown()`
  component uses, extracted rather than copied, so a fenced block looks the
  same in a row as it does on a page. Both runtimes read the same styles for
  the same reason.
- A dict passed as `data=` to `https.post` / `put` / `patch` is sent as JSON,
  with the types of the literal intact: `{"max_tokens": 1024}` arrives as the
  number and not as `"1024"`, which is the difference between an API accepting
  a request and rejecting it. Nested lists and objects nest. Because the
  serialiser writes the body, a quote or a newline in text the user typed is
  escaped properly rather than breaking the JSON, which is what building the
  body by concatenation does the first time somebody presses the wrong key.
- `Content-Type: application/json; charset=utf-8` is set on a body that starts
  with `{` or `[`, unless the caller chose the header themselves. A string
  body is still sent exactly as written, so form-encoded and XML bodies are
  unaffected.
- `timeout=` on every `https` verb, in seconds, defaulting to 60 and capped at
  600. It replaces a fixed 10 seconds that no request to anything slow could
  survive.
- A module-level constant written by joining text -- `URL = BASE + MODEL +
  ":generate"`, which is how a URL is naturally written -- is folded into one
  literal and reaches the app. It used to produce nothing at all, and the name
  was then used in the generated Java without ever having been declared. A
  piece it cannot resolve, because the name is declared further down the file,
  is now `U2027` rather than a `cannot find symbol` from the Android build.
- `list_row.set_trailing()` and `.set_subtitle()`: a settings row
  shows three texts, so it needs three ways to change one. The slot has to
  have been declared -- pass `trailing=""` for one you intend to fill
  later -- and the lookup is guarded rather than assumed.
- `flex-grow: 1` on a stacked column child takes whatever its siblings leave,
  and `justify-content` / `align-items` place the children along and across the
  column. Together they are the empty state every assistant app opens on: the
  greeting in the middle, the composer pinned under it. A column that names
  neither still centres horizontally, which it always did.
- `label.stream(text, speed=)` and `collection.stream_item(id, field, text)`:
  text arriving a few characters at a time, the way an answer does. The rate
  lives in one table both runtimes read, so the phone and the desktop type at
  the same speed; `instant`, and a theme with `motion="none"`, put the whole
  thing there at once. The Android side is a Handler on the main looper and the
  Previewer a Tk `after` -- a few characters per tick rather than one every few
  milliseconds, because neither clock is accurate below about 10ms.
- The streaming helpers are emitted only for screens that carry the widget they
  touch. Commands come from the whole module, so a collection helper on a
  screen with no collection is a "cannot find symbol" at build time.
- `drawer(screens, labels=, icons=, header=, subtitle=)`: the navigation panel
  that slides in from the leading edge, and the last shape on the list that was
  outright impossible rather than merely unstyled. Declared once for the whole
  app the way `bottom_nav` is; each item starts the screen it names, the open
  screen stays checked, and `menu.open()` from an app bar's leading icon is
  what finally gives the hamburger something to open. Back closes the panel
  before it leaves the screen, which DrawerLayout does not do on its own.
- The compiler looks for the drawer before it reads any function body, because
  a drawer needs every screen to exist and the app bars that open it are
  written above it. Parsing strictly top to bottom would have met `menu.open()`
  before `menu` was anything and dropped it in silence.
- `list_row(text, subtitle, icon, trailing, trailing_icon, command)`: the
  settings row, and the one shape a button could never be. Its label starts at
  the leading edge with the icon beside it, it carries a second line, and it
  keeps room on the right for a value, a plan or a chevron. The text block
  takes what the icon and the trailing pieces leave, so a long label is cut
  with an ellipsis instead of pushing the chevron off the screen. Tapped like
  a button -- same `command=`, same navigation.
- `divider-color` on a container groups rows with hairlines, drawn between
  them and never at the edges (`android:showDividers="middle"`).
  `divider-width` sets the thickness and `divider-inset` starts the line past
  the icon column. Opt-in, so no container already written changes shape, and
  it works on any container rather than only ones holding rows.
- Rows stacked in a container sit flush against each other. The 6dp baseline
  gap between stacked children would have lifted every hairline off the seam
  it belongs on -- visible only once the APK was on a phone.
- `text-align: left | center | right` on labels and buttons. A button centred
  its label and nothing could move it, so three stacked rows read as three fat
  pills instead of a settings list. Written to Android as `start` / `center` /
  `end` so a right-to-left locale mirrors for free, and an aligned button pins
  its icon to the leading edge (`app:iconGravity="start"`) rather than grouping
  it with the label. `justify` is reported as `U2022` instead of half-done: it
  needs `android:justificationMode`, which arrived at API 26 while the
  generated app targets 24.
- `text-align: center` on an app bar centres its title
  (`app:titleCentered`). Android centres it in the whole toolbar and the
  Previewer does the same -- packing centred it in the gap the actions left
  over, which drifted left as soon as one appeared.
- `letter-spacing` and `line-height`, in `px`, `em` or -- for `line-height` --
  a bare multiple, the way CSS reads them. Both resolve through one shared
  module, so the em Android is handed and the pixels the Previewer measures
  come from the same arithmetic. `letter-spacing: 0px` is written out even
  though it is zero, because a MaterialButton tracks its label at ~0.089em on
  its own and silence would have left the phone spaced out while the Previewer
  sat tight.
- `font(family, regular=, bold=, italic=, bold_italic=)`: your own typeface,
  from `.ttf` or `.otf` files beside your code. The Android build copies them
  into `res/font`, writes the `<font-family>` that maps weights onto them, and
  reaches them through `app:fontFamily` -- the AppCompat attribute, because the
  framework one only learned to take a font resource at API 26 and ApkPy
  targets 24. The Previewer loads the same files into the session without
  installing anything. `Theme(font_family="Tiempos")` or
  `font-family: "Tiempos"` in CSS then reaches them, and the app bar title
  carries it too, through a generated text appearance.
- Four font slots and no more, because four is what both sides can address: Tk
  has a family plus `bold` and `italic`, Android expresses the same four as
  `fontWeight`/`fontStyle` pairs. A `medium` would render on the phone and not
  on the desktop, so it is reported as `U2024` rather than half-done. A slot
  you leave out is synthesised by both renderers alike.
- A missing font file or a web font format is reported at build time (`U2025`,
  `U2026`) and that slot is dropped. The family still ships with whatever
  survived, and a family left with nothing is never named by a layout --
  referencing a resource that was never written is an AAPT link failure, which
  is a much worse way to find out.
- `chevron_right` and `chevron_left` in the icon catalogue, with
  `navigate_next`, `navigate_before` and `disclosure` as aliases. The
  catalogue had no sideways chevron at all, and a right chevron is what tells
  a row that tapping it opens something. **62 names, 93 with aliases.**
- An app that mentions none of these generates byte-identical XML.

### Fixed

- An app bar's back arrow did nothing in the Previewer. `action("arrow_back")`
  with no `command=` of its own compiles to `finish()` on Android, so the same
  screen was one tap from leaving on a phone and a dead end on the desktop --
  a settings screen you could open and not get out of. The Previewer keeps a
  history now and the arrow walks it back, on exactly the icon name the
  generator tests for, so neither side can start answering differently.
- The Previewer had no equivalent of the system Back gesture at all, so a
  screen that draws no arrow of its own was a dead end even after the fix
  above. **Alt+Left** is that equivalent, and it follows Android's order: an
  open drawer closes first, and only then does Back leave the screen. Escape
  is deliberately left alone -- overlays bind it themselves, and a modal that
  both closed and navigated would be worse than no shortcut.
- A screen already open behind you is brought forward rather than stacked
  twice, which is what `FLAG_ACTIVITY_REORDER_TO_FRONT` does for a
  `bottom_nav`. Without it, hopping between two tabs grew the history for as
  long as you kept tapping.
- The Previewer's signal, wifi and battery symbols were the string
  `▮▮▮  ▲  ▮▮▮` -- three block characters, an arrowhead, three more --
  borrowed from whatever the system font happened to carry. At 24px that read
  as a row of dashes, and nothing in it said "battery". They are vectors now,
  on the icon catalogue's 24x24 grid and through the same antialiasing
  rasteriser every icon goes through, and they follow the app bar's palette
  the way the clock beside them always did.
- `?attr/...` in a colour position was reported as an unreadable colour. It
  is a reference to whatever the theme in force says, which is exactly right
  for a ripple, and it now passes through like `@color/...` always did.

- `var(--primary)` resolved to `#6750A4` in an app that declared a `Theme` and
  to the literal text `var(--primary)` in an app that did not, which failed the
  Android build. The generated `apkpy_theme.xml` is written from that same
  default palette either way, so the token was never wrong -- only unresolved,
  and whether it worked came down to a keyword the stylesheet has nothing to do
  with. An app that never names a theme now reads the same tokens as one that
  does. No theme stylesheet is merged into it, so nothing else about its output
  moves.
- A `type="textarea"` grew with its text on Android and never grew in the
  Previewer, so the same composer was one line on the desktop and three on the
  phone. Both now start at `rows` and stop at the same ceiling.
- A dict as the body of an `https` request compiled to an empty string. The
  request went out with nothing in it, in silence, and `body = {...}` on a line
  of its own generated no Java at all -- the name was then used without ever
  having been declared, so the build failed somewhere else entirely. The
  Previewer, which runs the Python, saw the whole dictionary: the divergence
  this compiler pays the most for.
- A list of objects became a list of strings. `[{"role": "user"}]` was written
  as `["{\"role\":\"user\"}"]`, so `{"messages": msgs}` handed the far end a
  quoted blob where an array belonged.
- An `https` body was read back with `readLine()` into a `StringBuilder`, which
  dropped every line break in the response, and both the body and the answer
  used the platform charset instead of UTF-8.
- The read timeout was 10 seconds on both sides, hard-coded. Anything that
  takes longer to answer than an ordinary endpoint -- a model, a report, a cold
  start -- died before replying, and the error that surfaced was a bare timeout
  that said nothing about why.
- The Previewer form-encoded a dict body while Android sent nothing at all, and
  disabled TLS certificate verification for every request. It now sends JSON
  like the phone does, verifies certificates by default, and only falls back to
  an unverified context when the system has no CA store -- saying so once, in
  the console, rather than quietly downgrading a request carrying an API key.
- `label.stream()` written inside a named function referred to the view by its
  local name, which only exists inside `onCreate`: a `cannot find symbol` at
  build time. It reaches the view through `findViewById` now, like every other
  setter does.
- `Theme(primary=...)` left `on_primary` at the Material baseline dark purple,
  so a filled button on any custom primary carried a label nobody could read.
  It is now derived from the primary's luminance unless you set it yourself.
- `storage.get(key, default)` used **inside** an expression -- as an argument
  rather than on a line of its own -- compiled to an empty string in silence.
  The Previewer read the stored value and the phone read nothing, which is the
  failure this compiler's own notes call class number one. It now reaches
  `_apkpyStorageGet` from both copies of the expression translator.
- `set_value()` on a `list_row` emitted `setText` on the row itself, which is a
  LinearLayout: a `cannot find symbol` at build time. It targets the row's
  label now, and `set_trailing()` / `set_subtitle()` reach the other two slots.
- The Previewer's app bar read its stylesheet for two colours and nothing
  else, so a custom typeface or size reached the title on the phone and not on
  the desktop.
- `item-background-color: #00000000` on a collection took the Previewer down
  with an `E1999` at startup. Tk has no per-widget alpha, so every colour a
  collection reads now resolves to whatever sits behind it -- which is how a
  chat turn asks to be text on the page rather than a card.
- A collection drew a scrollbar down the Previewer even with one item in it. A
  RecyclerView draws none until you drag it, so the rail is now shown only when
  there is something to scroll.

### Note on existing apps

- An app that declares `Theme(mode="dark")` still opens dark on a phone set to
  light, and the other way round: the declared mode is pinned at startup.
  Without that, `values-night/` would have made every existing app follow the
  system, which is a behaviour change nobody asked for.
- The generated XML *does* change: colours that came from tokens are now
  references. The app looks the same, and the project is easier to read and to
  edit by hand, which the generator has always aimed for.

### Verified, not changed

- A field at the bottom of a screen stays above the soft keyboard. Three
  shapes were checked on a Pixel 9 Pro (API 36) -- a plain `LinearLayout` with
  no scrolling view, a screen with an `app_bar()`, and a column with a
  composer pinned by `flex-grow` -- and Android resized the window correctly
  in all three without ApkPy declaring `windowSoftInputMode`. The attribute
  was not added: it would change the manifest of every app to no observable
  effect. What Android does, and the two things it does not promise, are in
  [Previewer versus Android](https://repo-apkpy.pages.dev/preview-android/).

### Known limits

- A collection row with a `markdown` slot renders the whole answer, but the
  Markdown it understands is the same subset the `markdown()` component
  understands: no tables and no images inside a row. A fenced block is
  monospace on a tinted background with a Copy under it, not a widget.
- Row heights in the Previewer are measured after a row is drawn, so a long
  row is estimated once before it settles into its real height. The phone has
  no such pass -- RecyclerView measures as it lays out -- which is the usual
  trade: the shape matches, the first frame may not.
- `scroll_to_end()` moves once, when it is called. It does not follow text
  that keeps arriving, so a long streamed answer still grows past the bottom
  edge after the jump. On Android a very long jump also takes longer than the
  stated duration: the RecyclerView re-aims as it goes, because it cannot know
  a row's height before laying it out.
- `https` still delivers the whole answer at once. There is no server-sent
  events reader yet, so an API that streams its reply token by token is read to
  the end before the callback fires. `label.stream()` types text that has
  already arrived; it is not the same thing.
- Every row in a collection has the same shape. The adapter has one view type,
  so a row cannot change its alignment, its surface or its width based on its
  own data. A chat where your turn is an inset bubble and the reply is
  full-width text is not expressible yet -- which is what still separates a
  thread built with ApkPy from the assistant apps it is modelled on.
- Nothing keeps the conversation for you. Sending the history back with each
  turn is your `data=` dict to build.
- An `on_response=` callback must be a named function, and it cannot see
  variables from the function that started the request -- the compiler reads
  your module rather than running it. Hand the value over through `storage`.
- Tk has no tracking and no line spacing on a label, so the Previewer shows the
  right words at the right size without the gaps between them.
  `letter-spacing` still changes where a button's label wraps and how wide it
  asks to be, and `line-height` still adds the leading above and below, so one
  line takes the height it takes on the phone. A paragraph that wraps comes out
  shorter in the Previewer, by the leading of each line after the first.
- Loading a font file into Tk is platform-specific. Windows and Linux work;
  macOS declines, falls back to the nearest system family and says so once in
  the console. The APK is unaffected.
- Text Android draws rather than your layout does not pick a custom family up
  yet: `bottom_nav` labels and `virtual_collection` rows stay on the system
  font. The app bar title does carry it.

## [1.3.2] — 2026-08-21

### Added

- One shared icon table: 60 names (88 with aliases) that the Previewer and the
  Android compiler both read, replacing two unrelated systems that agreed on
  only 29 of their 48 names. `person` used to render as a ring with a dot on
  the desktop; `skip_next` as a solid disc on the phone.
- The Previewer rasterises the shared vector with antialiasing instead of
  redrawing every icon by hand with canvas primitives Tk cannot smooth.
- `icon="assets/logo.svg"` accepts your own artwork. Read at build time and
  turned into an Android vector drawable, with `viewBox`, nested `transform=`,
  arcs and the common shape elements handled. Shapes painted in a second colour
  are cut out rather than merged, which is how designers fake a hole.
- Thirteen navigation names ship an outlined variant. `bottom_nav` fills the
  active item: a pill lights up behind the icon and the icon goes from outline
  to solid. `indicator="pill" | "line" | "none"` and `icons_active=`.
- `Theme(motion=...)`: `none`, `subtle`, `standard`, `expressive`. Four moments
  scale from one base, and both runtimes resolve every duration from the same
  module.
- CSS `transition:` on appearing and disappearing, and `press:` for touch
  feedback.
- `on_click_navigate(transition="slide" | "slide_up")`, using
  `overrideActivityTransition` on API 34+ and `overridePendingTransition`
  below, because the older call is deprecated at the generated `targetSdk`.
- Animations honour Android's *Remove animations* accessibility setting.
- Five diagnostic codes for icons: an unknown name (`U2015`, a warning with the
  closest match), a missing file, a stroke-only export, an unconvertible
  element and an unreadable file.
- `subtitle-lines` and `title-lines` on a list or collection: one line is
  still the default, and a chat message needs more than one to be readable at
  all. Both runtimes read the same two numbers.
- Composer controls in the catalogue: `mic`, `send`, `stop`, `bolt`,
  `expand_more`, `expand_less` and `content_copy` — the set a chat-style input
  bar needs.
- `text-transform: none` on a button label. Material shouts them and ApkPy
  always has, so the default is unchanged and an app that never mentions the
  property generates byte-identical XML; `none` is the opt-out a chip or a pill
  wants. `uppercase` and `none` are the two values offered, because they are
  the two Android expresses as `android:textAllCaps`; anything else is reported
  as `U2021` rather than half-done.
- `U2020` reports a colour Android cannot parse, at build time instead of as an
  `IllegalArgumentException` while the screen is created.

### Fixed

- `background-color: #00000000` on an input took the whole Previewer down with
  an `E1999` at startup. Tk has no per-widget alpha, so a transparent surface
  now resolves to whatever sits behind it — which is what transparency means on
  screen — everywhere a CSS colour can reach a Tk option.
- `border-width: 0px` drew a hairline anyway on an input with a radius, and
  focus grew it to 2px. Android emitted no `<stroke>` for the resting state but
  did for the focused one. Both sides now draw nothing, in both states.
- A variable first assigned inside an `if` branch was declared inside that
  branch in Java, so the next line could not see it. Python has no block
  scope; the app failed to compile with "cannot find symbol" after running
  fine in the Previewer.
- `merge_items([{...}])` accepted only fully literal rows. A row built from
  what the user just typed — the normal case for a chat — was dropped in
  silence, and the generated Java compiled, ran and added nothing.
- A `rich=True` list row with no image still reserved its thumbnail, which
  showed as an empty blue square on the phone and nowhere else.
- A child of a flex row asked the Previewer for the full row width instead of
  its own content width, so a row only looked right because `flex-shrink`
  squeezed it back. `flex-shrink: 0` then pushed the last controls off the
  edge. Children now measure like Android's `wrap_content`.
- A hidden child still reserved its box in a Previewer flex row, a gap the
  phone never had — `ApkpyLayout` has always skipped a `GONE` view.
- `popup_menu(anchor=...)` and `context_menu(target=...)` written as bare
  statements — the natural way to write them, since they attach to another
  component — were parsed only in their assigned form, so the menu opened in
  the Previewer and the button did nothing on the phone.
- `component.hide()` at module level set the starting state in the Previewer
  and was dropped entirely for Android, which showed every control at launch.
  It is now emitted as an instant `setVisibility`, not an animated one.
- Emptying a textarea with `set_value("")` left it blank instead of bringing
  the placeholder back; the single-line field already did the right thing, and
  `android:hint` does it by itself.
- `button(text=...)`, `label(text=...)` and `inputs(placeholder=...)` passed by
  name never reached the generated XML — the parser read only the positional
  argument, so the label or hint showed in the Previewer and came out empty on
  the phone.
- `#111` reached `Color.parseColor`, which accepts only `#RRGGBB` and
  `#AARRGGBB`, and closed the app the moment it opened. The `#RGB` and `#ARGB`
  shorthands are expanded; four digits are the shorthand of eight, matching the
  `#AARRGGBB` convention the rest of the project uses.

- `files.pick(on_result=, types=)` picks any file type through the Storage
  Access Framework and reports `(success, path, name, size, mime)` — five
  strings in both runtimes. No storage permission is declared.
- `upload_button(...)` picks and uploads in a single call. It is expanded at
  parse time into an ordinary button plus two callbacks, so the generated Java
  is identical to the hand-written form; a regression test asserts that.
- `types=` accepts extensions, complete MIME types and families, resolved in
  Python at build time so the two runtimes cannot disagree.
- Diagnostics expanded to 64 codes across eight families, each with a
  "Why this happened" explanation and a documentation link. 166 of the 167
  messages the library raises are matched by a specific rule.
- Gradle failures are diagnosed: eight recognised signatures, and an
  unrecognised failure still reports Gradle's own reason and the project path.
- Compiler diagnostics point at the line in `writehere.py` instead of ApkPy's
  own source, and never report a location inside the library.
- A search filter that cannot become a `TextWatcher` is reported as `C4002`
  instead of a one-line note; a background job body that raises is reported
  with the job name, attempt number and payload keys.

### Added

- `background_job()` declares persistent work that survives backgrounding,
  network loss, process death and a reboot. Android generates a WorkManager
  `OneTimeWorkRequest` pipeline; the Previewer runs the same contract against
  an on-disk queue in `~/.apkpy/jobs`.
- Constraints `requires_network`, `requires_unmetered`, `requires_charging`
  and `requires_battery_not_low`, generated as an `androidx.work.Constraints`
  object.
- Automatic retries with `retry="exponential"` or `"linear"` and
  `retry_seconds=`, generated as `setBackoffCriteria` with WorkManager's
  ten-second floor.
- Unique work through `unique=True` and `on_conflict="append" | "keep" |
  "replace"`, generated as `ExistingWorkPolicy`. `"append"` maps to
  `APPEND_OR_REPLACE` so a queue is not silently cancelled after one failure.
- `job.enqueue(data)`, `job.cancel()` and `job.observe(on_change=, screen=)`.
- Inside the job body: `job.input(key)`, `job.attempt()`,
  `job.progress(percent, message)`, `job.retry()` and `job.fail()`.
- One JSON status document — `state`, `progress`, `message`, `pending`,
  `running`, `attempt` — delivered identically by both runtimes.
- The English **Offline Outbox** demonstration in `playground/writehere.py`,
  covering queueing, offline hold, drain on reconnection, restart recovery,
  a deliberate failure with backoff and queue cancellation.

### Android and Previewer

- Conditional `ApkpyJobs.java` runtime with one `enqueue_<job>` entry point
  per declared job, plus `cancel` and a `status` collector that folds a list of
  `WorkInfo` into the JSON document.
- One generated `<Job>JobWorker.java` per job, reusing the existing worker
  generator rather than duplicating it, extended with `getInputData()`,
  `setProgressAsync()` and the attempt result.
- `observe()` attaches to `getWorkInfosByTagLiveData(...)`, so progress
  survives rotation and resumes with the Activity without polling.
- Job declarations are collected in a pass that runs before the module is
  visited. Python requires the run function to be written above the
  declaration, and without that pass its job calls were dropped in silence.
- The `androidx.work:work-runtime` dependency, the runtime class and the
  worker are emitted only when a job is declared.
- Worker helpers `_jobInput` and `_jobProgress`, and the attempt-result field,
  are emitted only when the job body uses them.

### Fixed

- `animation-duration: 0.5s` was parsed as 0.5 ms in the Previewer and 5 ms on
  Android; neither understood seconds. The default duration also differed,
  600 ms against 1000 ms, and the two easing curves were different.
- A `@keyframes` fade interpolated towards a hard-coded `#ffffff`, so every
  fade in a dark app flashed white.
- `scale` and `margin-left` animated on Android and did nothing in the
  Previewer.
- `inputs.set_value("")` cleared the field without restoring its placeholder,
  so a form that clears itself after submitting went blank and stayed blank.
- CSS `placeholder-color` was honoured on Android and ignored by the Previewer.
- Rounded containers re-measured after the first paint, so a freshly rendered
  screen showed clipped cards for about 250 ms before settling.
- The bottom bar's active pill used the same colour as the icon behind it,
  hiding the icon on a device.
- `render_diagnostic` printed an empty *Technical details* heading.
- `db.text(choices=[...])` generated `new JSONArray(String)`, whose checked
  `JSONException` the field initialiser neither caught nor declared, so any
  model using `choices=` failed the build with *unreported exception
  JSONException*.
- Upload progress delivered integers in the Previewer and strings on Android,
  so `"Uploading " + percent + "%"` worked on the phone and raised `TypeError`
  on the desktop. Both runtimes now deliver strings.
- Upload lambdas could shadow a parameter of the enclosing method, producing
  Java that did not compile.
- Diagnostic output is normalised to ASCII for legacy Windows code pages.
- A `return` inside a generated `Worker` emitted `return;` from `doWork()`,
  which returns `Result` and therefore did not compile. Early returns now
  produce the correct result. This also affected `service.every` workers and
  is covered by a regression test.
- Previewer connectivity for `requires_network` is decided by a route check
  combined with a reachability check on port 443. A reachability check alone
  reported offline on machines that block outbound port 53, and a route check
  alone reported online with the Wi-Fi switched off on machines with Hyper-V,
  WSL, VirtualBox or VPN adapters.
- Previewer job status values are strings, matching the generated `_jsonGet`
  accessor. Numeric keys previously returned integers, so string concatenation
  worked on Android and raised `TypeError` on the desktop.
- Observer notifications raised on a worker thread are delivered through an
  interface-thread pump. Scheduling them directly stalled the worker and left
  the queue frozen.

### Documentation

- New [Background jobs and offline queue](https://repo-apkpy.pages.dev/background-jobs/)
  page and [Version 1.3.2](https://repo-apkpy.pages.dev/version-1.3.2/) notes.

---

## [1.3.1] — 2026-08-20

### Added

- Friendly diagnostics shared by Previewer callbacks, application startup,
  Data Core, the Android compiler and build-toolchain checks. Reports include
  stable codes, the relevant application line, the original cause and an
  ordered correction, with `APKPY_DEBUG=1` retaining the full traceback.
- `apkpy preview` and `apkpy preview --debug` for startup and syntax failures
  that occur before the normal Previewer lifecycle begins.
- Controlled one-to-many `db.relation()` declarations with validated parent
  keys, foreign-key types, unique aliases and `restrict`, `cascade` or
  `set_null` delete behavior.
- `relations=[...]` in `db.schema()` and real SQLite foreign-key constraints
  with foreign-key enforcement enabled in Previewer and Android.
- `include=[...]` for typed `find()` and `get()`, loading each relation with
  one batched bound query instead of one query per record.
- Lifecycle-safe `model.observe()` queries with `refresh()`,
  `update_query()` and `close()`.
- The English **Knowledge Vault Live** demo with folders, related notes,
  dynamic observed search, CRUD, favorites, cascade and live update counts.

### Android and Previewer

- Added a conditional shared `ApkpyDataInvalidationTracker` and
  `ApkpyQuerySubscription` runtime.
- Successful writes invalidate only affected model dependencies after commit;
  transactions publish one combined invalidation and rollback publishes none.
- In-flight invalidations are coalesced, stale query generations are ignored
  and repeated visible snapshots are deduplicated.
- Activity observers resume, pause and close with their owning screen.
- Projects without relations or observation do not receive the corresponding
  metadata, hydration or subscription code.

### Validation

- Added relation validation, foreign-key policy, include hydration, observer
  lifecycle, dynamic-query and rollback tests.
- 21 focused Data Core/Reactive Data tests, 8 focused diagnostic tests and 167
  transpiler checks pass.
- Compiled the generated Knowledge Vault Live Java with Gradle; this caught
  and fixed SQL-identifier escaping and cross-screen observer-handle errors.

### Documentation

- Added the complete Reactive Data contract, migration guidance, lifecycle
  behavior, deliberate limits and a runnable Knowledge Vault Live example.
- Documented the project's current proprietary status and the commitment to
  release the core source as open source if active development is permanently
  discontinued.

### Deliberate limits

- Only one-to-many and one-level eager includes are supported. This version
  does not add many-to-many, recursive relations, lazy loading, polling,
  offline synchronization or external SQLite change detection.

---

## [1.3.0] — 2026-08-17

### Added

- Declarative `db.model()` and `db.schema()` definitions with typed integer,
  real, text, boolean, datetime, JSON and blob fields.
- Required/optional/default values, keys, uniqueness, numeric and text bounds,
  choices, and simple or composite indexes.
- Asynchronous `insert`, `insert_many`, `get`, `find`, `update`, `delete` and
  `count`, with callbacks delivered on the interface thread.
- Parameterized comparisons, text matching, null checks, logical groups,
  ordering and `limit`/`offset` pagination.
- Atomic `db.transaction()` operations and optimized prepared batch insertion.
- Explicit migration operations, schema hash/version metadata, downgrade
  refusal and private backup/restore for destructive migration paths.
- The English two-screen **Knowledge Vault** application covering indexed
  search, filters, paging, CRUD, batch work, errors and a v1-to-v2 migration.

### Android and Previewer

- Android generation emits `ApkpyDatabase.java`, one shared single-threaded
  data executor and one repository per model.
- Generated repositories use `SQLiteStatement`, bound arguments and
  main-thread callbacks; they never execute queries on the UI thread.
- The Previewer uses Python `sqlite3` and a single ordered worker with the same
  validation and migration contract.
- Data Core files are conditional; applications without `db.model()` receive
  no repository, executor, metadata or migration output.
- The previous `db.execute`, `db.query`, `begin`, `commit` and `rollback` API
  remains compatible.

### Validation

- Added focused tests for declarations, CRUD, JSON, order, pagination,
  compound indexes, atomic batches and transaction rollback.
- Verified v1-to-v2 preservation, missing paths, schema hash mismatches,
  downgrade refusal and restore after a failed destructive migration.
- Verified existing feed, rich-content and Gradle-generation tests and built
  the generated Knowledge Vault Android project successfully.
- Added the reproducible Benchmark Notes comparison with four application
  sources, transparent line counts, raw device samples and APK hashes. The
  benchmark is documented as a scoped debug-app measurement, not a universal
  framework ranking.

### Deliberate limits

- Relations, observable queries, offline-first synchronization, conflict
  resolution and persistent background jobs are not included in 1.3.0.

---

## [1.2.2] — Unreleased

### Added

- `prepend_items(items)` for stable top insertion without moving the visible
  record.
- `update_item(item_id, changes, key="id", optimistic=False)` and
  `remove_item(item_id, key="id", optimistic=False)` for keyed record changes.
- `merge_items(items, key="id")` for in-place live reconciliation without
  duplicate stable IDs.
- `commit(mutation_id=None)` and `rollback(mutation_id=None)` with first-state
  snapshots for optimistic transactions.

### Android and Previewer

- Generated RecyclerViews use targeted range/change/remove notifications.
- Multi-record merges and rollbacks dispatch a native `DiffUtil` result.
- Mutation helpers are conditionally emitted only when the new API is used.
- The Previewer preserves virtual scroll position and follows the same keyed
  transaction rules.

### Validation

- Added runtime tests for keyed merge, removal, commit, rollback and repeated
  changes in one optimistic transaction.
- Added generated-source tests for targeted adapter notifications,
  conditional `DiffUtil` output and optimistic history.

---

## [1.2.1] — Unreleased

### Added

- **Incremental virtual collections**: `virtual_collection()` now accepts
  `on_end_reached`, `on_refresh` and `prefetch`.
- **Efficient page insertion**: `append_items(items, has_more=True)` preserves
  the current records and scroll position while Android uses
  `notifyItemRangeInserted()`.
- **Explicit request completion**: `finish_load()` releases the loading latch
  after an empty response or recoverable error, and `refresh()` starts the same
  guarded callback as the top pull gesture.
- **End-of-results state**: `has_more=False` prevents new page requests until a
  refresh begins a new pagination generation.
- **Native Android refresh**: generated projects use
  `RecyclerView.OnScrollListener`; `SwipeRefreshLayout 1.2.0` is emitted only
  for collections with `on_refresh`.
- **Production Feeds demo**: the English `playground/writehere.py` example
  includes a list, grid, prefetch, refresh, deliberate failure, retry and
  no-more-results path.

### Changed

- The generated Android toolchain baseline is now AGP 8.6.1, Gradle 8.7 and
  compile SDK 35 so the stable SwipeRefreshLayout 1.2.0 artifact can compile.
  Projects without refresh keep their dependency graph free of
  SwipeRefreshLayout.

### Validation

- Added focused feed-state, generated-code and conditional-dependency tests.
- Verified the generated Java contains the native listener, duplicate-request
  latch and range insertion.
- Built the generated Android demo with Gradle successfully.

---

## [1.2.0] — 2026-07-27

### Added and documented

- **Native audio capability baseline**: consolidated the music features that
  already exist in ApkPy so evaluations do not mistake the player for a
  foreground-only demo. The current Android output includes a foreground media
  service, `MediaSession`, notification and lock-screen metadata and transport
  controls, audio-focus handling, queue navigation, shuffle/repeat, seeking,
  synchronized full-player bindings, a persistent mini-player, favourites,
  editable playlists and explicit offline downloads.
- **Player reliability behaviour**: documented guarded duration/position
  polling while `MediaPlayer` is unprepared, buffering state, one controlled
  retry of the same source after a preparation failure and the rule that an
  error must not trigger a skip storm through the queue.
- **Clear support boundary**: documented that image/artwork caching and explicit
  offline file downloads exist, while transparent audio caching, adaptive
  quality selection, guaranteed gapless playback, crossfade, DRM and resumable
  downloads with progress do not yet exist. Stream bitrate and quality are
  determined by the supplied source; ApkPy does not transcode audio.
- **New 1.2.0 release guide**: `releases/1.2.0.md` begins with a complete
  native-player example and an implementation-oriented capability matrix.
- **Native documents without a WebView**: added `rich_text()` for exact inline
  spans, `markdown()` for headings, emphasis, links, code, quotes, lists,
  checkboxes and dividers, and `tree_view()` for recursive expandable data.
  Android emits selectable `Spannable` text and a `RecyclerView` containing
  only visible hierarchy rows; plain projects do not ship these helpers.
- **Runnable structured-content applications**:
  `examples/16_knowledge_base.py` combines rich spans, Markdown and a workspace
  hierarchy, while `examples/17_discussion_tree.py` demonstrates a formatted
  article and nested social discussion.

---

## [1.1.0] — 2026-07-16

### Added
- **1/9 — Global themes and reusable design tokens**: `Theme(...)` now supplies light/dark mode, primary and secondary colours, background, surface, text, border, error/success colours, radius, spacing and typography to the Previewer and generated Android resources. CSS can reuse the normalized values through `var(--primary)`, `var(--surface)`, `var(--text)`, and the other theme tokens. The cascade is deterministic: Theme → component selector → semantic variant → component ID.
- **2/9 — Material button variants and vector icons**: `button(..., variant=...)` supports `filled`, `outlined`, `tonal`, `text`, `danger` and `icon`. `icon=` uses matching font-independent geometry in the Previewer and generated Android vector drawables, avoiding missing emoji glyphs. Variant selectors such as `button:outlined` remain customizable through CSS.
- **3/9 — Responsive layouts**: `responsive(mobile=..., tablet=..., landscape=..., breakpoint=...)`, `row(...)` and `column(...)` arrange one component tree for each viewport. Builds generate native `layout`, `layout-land`, `layout-sw600dp` and `layout-sw600dp-land` resources. Preview presets include phones, tablets, landscape and a freely resizable responsive window.
- **4/9 — Advanced flex, grid and layered composition**: added `flex-wrap`, grow/shrink/basis, `align-self`, fractional grid tracks, `repeat()`, row/column spans, aspect ratios, absolute offsets and z-index. Simple screens remain ordinary native layouts; the optimized `ApkpyLayout` helper is emitted only for projects that require advanced geometry.
- **5/9 — Material cards and semantic surfaces**: `card()` supports `elevated`, `filled` and `outlined` surfaces, a ready-made title/subtitle/image/content/actions form, or arbitrary child composition. `card_action()` creates compact card actions, and semantic label variants include title, subtitle, body and overline. Android uses native `MaterialCardView`.
- **6/9 — Native app bars and collapsible media headers**: `app_bar()`, `sliver_app_bar()` and `action()` generate fixed Material toolbars, menus and collapsible image headers without placing toolbar Views in scrollable content. Android output uses `MaterialToolbar`, `AppBarLayout` and `CollapsingToolbarLayout`.
- **7/9 — Overlays, menus and pickers**: added `bottom_sheet`, `modal`, `menu`/`popup_menu`, `context_menu`, `snackbar`, `tooltip`, `date_picker` and `time_picker`. Definitions are lightweight until opened, expose callbacks and programmatic close methods, and map to native Material dialogs/menus on Android.
- **8/9 — Content states**: `skeleton`, `empty_state` and `error_state` share a screen region and switch through `show()`/`hide()` without rebuilding the component tree. Skeleton variants include music card, list, card and text. Animation helpers are generated only for Activities that use them.
- **9/9 — Smart images and avatars**: `image()` and `avatar()` now support local placeholders, network fallbacks, bounded caching, fade-in, aspect ratio, blur, tint and runtime source changes. Avatars add a circular crop and online/away/busy/offline badge. Network work runs away from the UI thread and stale responses are ignored.
- **Four English showcase applications**: Lumen (finance), Onda (wellbeing), Northline (travel) and Afterglow (music) demonstrate distinct visual systems rather than template recolours. Together they generate sixteen Android Activities.
- **Complete 1.1.0 release guide**: `releases/1.1.0.md` documents all nine plan items with executable Python/CSS examples, explains native output and shows how the design system works with SQLite, REST, encryption and background audio.

### Fixed
- Kept Material button height, padding, corner radius, border, colour, pressed state and narrow-screen wrapping consistent between Previewer and Android.
- Replaced fragile emoji/font icons with Previewer vector geometry and generated Android vector drawables, including bottom navigation, toolbars and buttons.
- Prevented card and toolbar Activities from crashing during layout inflation by generating `Theme.App` from `Theme.MaterialComponents.DayNight.NoActionBar`, mapping the ApkPy palette to Material attributes and applying the theme in `AndroidManifest.xml`.
- Preserved Previewer input state while rebuilding bottom navigation and made tab changes persist correctly across separate Android Activities.
- Matched rounded corners for cards, containers, inputs, selects and switches across both renderers.
- Fixed the Previewer bottom sheet replacing the entire window with a black screen; the sheet now appears above the existing content.
- Reworked Previewer toasts into a compact Material capsule with vector status icon, responsive width and non-blocking placement.
- Corrected image crop, avatar clipping, aspect ratio, blur/tint handling and fallback behaviour, including the Android colour filter path that previously produced a solid purple block.
- Matched Android text wrapping for constrained buttons instead of keeping labels on one overflowing Previewer line.
- Kept generated Material helpers conditional so ordinary projects do not gain unused layout engines, image loaders, overlay helpers or skeleton animation code.

### Validation
- Installed the 1.1.0 wheel into clean Python environments and verified that `apkpy_lib` was loaded from `site-packages` rather than the development checkout.
- Generated and compiled four complete projects with JDK 21, Gradle 8.6 and Android SDK 34.
- Parsed 108 generated XML files, inspected 24 Java files and verified the expected Material theme, application ids, launcher Activities and version metadata.
- Installed the four APKs on a Pixel 9 Android emulator and opened all 16 Activities through their real bottom navigation without an AndroidRuntime fatal exception.
- Passed the complete transpiler suite: 146 tests passed, 0 failed.

---

## [1.0.0] — 2026-06-09

### Added
- **Native audio and background playback — `audio`**: build music and podcast experiences with `audio.play`, `pause`, `resume`, `stop`, `seek`, and `play_background`. Background playback uses an Android foreground `Service` + `MediaSession`, continues outside the Activity, publishes title/artist/artwork and transport controls to the notification and lock screen, and handles audio focus natively.
- **Playback queues and synchronized player UI**: `audio.play_playlist(sources, titles=..., artists=..., arts=..., start=...)` creates a queue with `next()`, `previous()`, `shuffle()` and `repeat()`. `audio.now_playing(progress=..., time=..., cover=..., title=..., artist=...)` binds normal ApkPy components to the active track and enables seeking; `audio.controls(...)` keeps ordinary buttons synchronized with playback state.
- **Persistent `mini_player(open=...)`**: add a now-playing bar above `bottom_nav` across the app. It follows the foreground media service and opens the chosen full-player screen when tapped.
- **Music favourites and playlists**: `audio.like_button`, `audio.liked_list`, `audio.add_to_playlist`, `audio.play_saved_playlist`, `audio.playlists_list`, `audio.edit_playlist`, `audio.playlist_editor`, `audio.remove_from_playlist`, and `audio.delete_playlist` provide persistent favourites and user-created playlists without requiring an app-specific database schema.
- **Rich media collections — `list_view(..., rich=True)`, `carousel`, and `grid`**: render native cards with remote artwork, title, subtitle and an optional `src` payload. Rich lists generate custom Android rows, carousels generate horizontal shelves, and grids generate an N-column `GridLayout`. The complete item is delivered to `on_click`; `set_items(..., image="field")` maps dynamic API/database artwork into rich rows.
- **Private file downloads — `files`**: `files.download(url, name, on_result=...)`, `files.exists(name)`, `files.path(name)`, and `files.delete(name)` support offline media and other downloaded assets. Downloads are asynchronous and stored in the Android app-private files directory.
- **OAuth 2.0 + PKCE — `auth`**: browser-based sign-in with provider defaults for Google, Spotify and GitHub or custom OAuth endpoints. `auth.login`, `is_logged_in`, `token`, `user`, and `logout` cover authorization, token persistence and normalized profile data. Android uses a generated deep-link Activity; the Previewer uses a localhost loopback redirect. No client secret is embedded in the APK.
- **SQLite transactions — `db.begin()`, `db.commit()`, `db.rollback()`**: group several `db.execute()` calls into one atomic, all-or-nothing unit. Everything between `db.begin()` and `db.commit()` is written to disk together; `db.rollback()` undoes everything since `db.begin()`, leaving the database exactly as it was. The classic use case is a transfer (debit one account *and* credit another — never just one), but it's also the right tool for any multi-row write that must not be left half-done, and it's much faster than committing each insert separately (SQLite flushes to disk once). Inside a transaction every `db.execute()`/`db.query()` shares a single connection, so atomicity is real. On Android this transpiles to native `SQLiteDatabase.beginTransaction()` → `setTransactionSuccessful()` → `endTransaction()`; a `rollback()` ends the transaction without marking it successful. In the Hot Previewer it uses a shared Python `sqlite3` connection with `commit()`/`rollback()`. Works in callbacks, at module level (`onCreate`), and in background `service` workers.
- **`db.last_insert_id()`**: returns the `rowid` (auto-increment id) of the row just inserted with `db.execute(...)`, with no extra `SELECT`. Use it right after an `INSERT` to learn the id the database generated (e.g. to reference the new row, or feed it as a `?` parameter to the next query). Works in any expression — f-strings, `set_value()`, query params. In the Hot Previewer it returns Python's `cursor.lastrowid`; on Android it transpiles to `SELECT last_insert_rowid()` on the same connection, giving the same value on both platforms. New example shipped in `writehere.py`: an atomic bank-transfer demo (RESET / TRANSFER / ROLLBACK) that shows balances staying consistent and the rolled-back movement never being persisted.
- **`for` loops — real Python iteration compiled to native Java**: plain `for` loops now work on Android. Three forms: `for x in ["a", "b"]:` (list literals and list variables), `for i in range(n):` (also `range(a, b)`), and `for row in rows:` where `rows` is the JSON returned by `db.query()` or an `https` response — `row["column"]` reads each field (a real dict in the Hot Previewer; safe `_jsonGet` access in the generated Java). Loops work inside callbacks, at module level (they run in `onCreate`), nested, and combined with `if`/`else`. `break` and `continue` are supported (they compile to native Java `break;`/`continue;`). Non-array/invalid JSON makes the loop run zero times on both platforms instead of crashing. Not yet supported: iterating dicts.
- **`crypto` — password hashing and encryption built in**: Protect sensitive data stored via `storage` (SharedPreferences) or `db` (SQLite) — both are readable by anyone who decompiles the APK or steals the files. No `hashlib`/crypto imports needed — the module is built into ApkPy, with zero external dependencies and no new permissions.
  - `crypto.hash_password(password, algo="sha256", iterations=200000)`: salted **PBKDF2** hash (`"pbkdf2-algo$iterations$salt$hash"`). Key stretching makes every brute-force guess cost 200,000 hashes instead of 1 — GPU cracking becomes ~200,000× slower. `crypto.verify_password(password, stored)` checks it with a constant-time comparison and returns a real boolean (safe in `if ok:`); it also accepts the legacy single-SHA format. On Android, PBKDF2 is generated as a manual `javax.crypto.Mac` loop (works on minSdk 24, bit-for-bit identical to Python's `hashlib.pbkdf2_hmac` — a hash created in the Previewer verifies on Android and vice-versa). `hash_password` works inside any expression (`storage.set(...)`, `db.execute(...)`, assignments, f-strings).
  - `crypto.encrypt(text)` / `crypto.decrypt(stored)`: two-way encryption for data you need to read back (notes, tokens, db fields). On Android, **AES-256-GCM with the key in the Android Keystore** — hardware-backed and non-extractable, even with root; decompiling the APK reveals no key. In the Hot Previewer, an equivalent authenticated stream cipher with a local device-key file. Values are per-device by design: a stolen database cannot be decrypted elsewhere. `decrypt` returns `""` for tampered, malformed or foreign-device values.
- **Automatic storage encryption**: `storage.set()` now encrypts every value before it touches the disk and `storage.get()` decrypts transparently — no code changes needed. The SharedPreferences XML (Android) / `apkpy_storage.json` (Previewer) only ever contains `enc1$…` ciphertext. Values saved in plain text by older versions are still read normally (automatic fallback).
- **Parameterized SQL queries — SQL injection protection**: `db.execute(sql, [values])` and `db.query(sql, [values])` now accept an optional list of parameters that fills the `?` placeholders with safe binding (also accepted as `params=[...]`). The values are bound by the SQLite engine itself instead of being concatenated into the SQL string — making SQL injection impossible and fixing queries that broke on apostrophes (`O'Brien`, `don't`). Works identically in the Hot Previewer (Python `sqlite3` placeholders) and on Android (`SQLiteDatabase.execSQL(sql, args)` / `rawQuery(sql, args)`). Calls without parameters keep working unchanged.
- **Full REST client — `https.put`, `https.patch`, `https.delete`**: the `https` API now covers all five HTTP methods, enabling full CRUD against any REST backend (Supabase, Firebase, Django, FastAPI...). `put`/`patch` take a body like `post`; `delete` takes none, like `get`. On a 4xx/5xx response the callback now receives the server's **error body** (instead of just an error message), in both environments. PATCH on Android falls back to `POST` + `X-HTTP-Method-Override: PATCH` (Android's `HttpURLConnection` doesn't accept PATCH natively); the Hot Previewer sends native PATCH. Works in callbacks and in background `service` workers. New example: `apkpy examples` -> [10] REST Client / `examples/13_rest_client.py`.
- **`set_items` accepts JSON — feed a `list_view` straight from SQLite or an API**: `my_list.set_items(json_rows, title="field", subtitle="field")` takes the JSON string returned by `db.query()` (or an `https` response body) and renders every row, mapping the chosen fields to the item's title and subtitle. Plain-value arrays also work; invalid JSON yields an empty list instead of crashing. Plain Python lists keep working as before. Also new: module-level calls to your own functions (e.g. `refresh()` at the bottom of the file) now compile into `onCreate`, so initial data loads when the app starts. Closes the data->UI loop (fetch rows -> show list -> tap -> detail). New example: `apkpy examples` -> [11] DB Notes List / `examples/14_db_notes_list.py`.
- **`spinner(id=..., screen=..., visible=True)`**: Native circular loading indicator — ideal for showing while `https.get()`, `db.query()`, or background work is in progress. Toggle it with `.show()` / `.hide()`. On Android, compiles to an indeterminate `ProgressBar` (color via CSS `color` → `indeterminateTint`; size via `width`/`height`); `.show()`/`.hide()` compile to `setVisibility(View.VISIBLE / View.GONE)`. Pass `visible=False` to start hidden. In the Hot Previewer, renders an animated rotating arc on a Canvas that starts/stops with `.show()`/`.hide()`.
- **`location.get_current(on_result=callback)`**: Read the device's GPS position. The callback receives `(success, lat, lng, city)` — latitude and longitude as strings, plus the resolved city name via reverse geocoding. On Android, compiles to `LocationManager.getLastKnownLocation()` (GPS, falling back to network) followed by `android.location.Geocoder` on a background thread; `ACCESS_FINE_LOCATION` and `INTERNET` are declared automatically and location is requested at runtime. In the Hot Previewer, a dialog asks for coordinates to simulate (defaults to Lisbon) and resolves the city via OpenStreetMap (Nominatim) in a background thread. Same Python code in both environments.
- **Remote images — `image("https://...")`**: `image()` now accepts a full URL. ApkPy detects the `http://` / `https://` prefix and loads the image at runtime in a background thread, so the UI never freezes. On Android, compiles to a background `Thread` + `HttpURLConnection` + `BitmapFactory.decodeStream(...)` → `setImageBitmap(...)` on the UI thread (the `INTERNET` permission is declared automatically; no Glide/Picasso dependency). In the Hot Previewer, the image is downloaded with `urllib` and a "loading…" placeholder shows until it arrives. All the same CSS (`width`, `height`, `border-radius`, `object-fit`, `opacity`, `box-shadow`, animations) applies to remote images.
- **`on_click_navigate(screen, data={})`**: Pass data when navigating between screens. Call `on_click_navigate(target, data={"key": value})` from a button command lambda or a `list_view` `on_click` lambda. On Android, compiles to `Intent.putExtra("key", String.valueOf(value))` + `startActivity(intent)`. In the Hot Previewer, stores the values in `screen._params` before rendering the screen.
- **`screen.get_param(key, default="")`**: Read a value that was passed via `data=`. On Android, compiles to `getIntent().getStringExtra("key")` (with a null-check ternary when a default is provided). In the Hot Previewer, reads from `screen._params`.
- **Module-level `set_value` for screen load**: Calling `lbl.set_value(screen.get_param("key"))` at module level (outside any function) causes the compiler to generate `setText(getIntent().getStringExtra("key"))` in the correct Activity's `onCreate` — so labels are populated automatically when the screen opens.
- **`bottom_nav(screens, labels=[], icons=[])`**: Native bottom navigation bar that links multiple screens. Pass a list of `Screen` objects, optional tab labels, and optional icon names (`"home"`, `"person"`, `"settings"`, `"search"`, `"list"`, `"add"`, `"star"`, `"bell"`, `"chart"`, `"message"`, `"heart"`, `"camera"`, `"info"`, `"circle"`). On Android, compiles to a `BottomNavigationView` with a `RelativeLayout` wrapper — each tab starts the corresponding Activity with `FLAG_ACTIVITY_REORDER_TO_FRONT` (no re-creation, no animation flash). Vector drawables and menu XML are auto-generated — no icon font or image assets needed. Bar background is `#1E293B`; active icon/label is white, inactive is grey; all tabs always visible (`labelVisibilityMode="labeled"`). Each Activity overrides `onResume()` with a guard flag to restore the correct selected tab on return. In the Hot Previewer, renders a styled dark bottom bar with an active-tab indicator line and label highlight; clicking any tab navigates instantly.
- **`Screen(scroll=True)`**: Makes the entire screen vertically scrollable. All components — labels, inputs, buttons, and lists — scroll together as a single page. In the Hot Previewer, the screen becomes a scrollable canvas; scroll with the mouse wheel from anywhere (no need to hover a specific widget). On Android, compiles to a `NestedScrollView` wrapping a `LinearLayout` with `fillViewport="true"`. The scrollbar is intentionally hidden in the Previewer to match Android's default behaviour.
- **`list_view(items, id=..., screen=..., on_click=...)`**: Native list component with full cross-platform support. Accepts a list of strings or dicts with `"title"` and `"subtitle"` keys. In the Hot Previewer, renders as a styled scrollable canvas with title + subtitle rows and mouse-wheel scroll support. On Android, compiles to a native `ListView` backed by an `ArrayAdapter` (when `scroll=False`) or to `TextViews` inside a `LinearLayout` container (when `scroll=True` — avoids nested scroll conflict). CSS properties `color`, `background-color`, `border-color`, and `height` are all applied. Items can be updated at runtime with `list_view_var.set_items(new_list)`.
- **`list_view` lambda `on_click`**: `on_click` callbacks can now be written as inline lambdas — `on_click=lambda item: toast(item["title"] + ": " + item["subtitle"])`. The lambda is compiled to a `pythonCallback_*` method on Android. `item["title"]` and `item["subtitle"]` correctly extract their respective parts from the stored string by splitting on the ` — ` separator, matching the Python preview exactly.
- **Variable reference in `list_view` items**: Passing a module-level list variable as items (`list_view(my_items, ...)`) is now fully resolved at compile time — the static items from that variable are correctly emitted as `lst_items.add(...)` calls in `onCreate`, instead of producing an empty list.

### Fixed
- Fixed the app crashing on launch when a `db.query()` referenced a column or table that doesn't exist (e.g. after reinstalling a demo that left an older table with a different schema in `apkpy_app.db`). The generated `_sqliteQuery` helper compiled the SQL outside its try/catch, so an invalid query threw `SQLiteException` instead of failing gracefully. The whole query now runs inside the try/catch and returns an empty result (`[]`) on error — the app keeps running and the error is logged to Logcat.
- Fixed a Java compilation error (`cannot find symbol`) when a function used `component.get_value()` on a component that belongs to a different screen. Callback methods are emitted into every Activity; on screens that don't own the component, the variable assignment was silently dropped while later uses of the variable remained. The variable is now declared as an empty string on those screens (the callback is never invoked there).
- Fixed `list_view` rendering as a large white box on Android when no `background-color` or `height` was set. The list now defaults to a transparent background (inheriting the screen, matching the Previewer) instead of white, and to `wrap_content` height (sizing to its items) instead of a fixed 300dp — eliminating the empty white area below the items.
- Fixed `label` alignment parity between the Hot Previewer and Android. On screens without `display: flex`, labels were centered on Android but left-aligned in the Previewer; they are now left-aligned (with a 16dp indent) on both. Labels on a `display: flex` screen stay centered.
- Fixed components appearing "glued together" / overlapping on Android when no CSS `gap` was set. The Hot Previewer always renders a few pixels of breathing room between stacked components, but the Android generator only added spacing when a `gap` was explicitly defined — so on screens without `gap`, buttons and labels were rendered with zero margin and could overlap. Vertically-stacked siblings now get a 6dp baseline `margin-top` when no `gap` is set (the `gap` value still takes precedence when present), matching the Previewer's spacing.
- Fixed the loading `spinner` jumping to the bottom of the screen in the Hot Previewer after a `.hide()` / `.show()` cycle. Root cause: re-showing re-packed the spinner's container, which Tkinter appends at the end of the parent's layout order. The container is now packed once in its correct position and `.show()` / `.hide()` only toggle the inner canvas, so the spinner always reappears exactly where it was declared (matching Android).
- Fixed `bottom_nav` tab bar appearing white on Android — added `android:background="#1E293B"` and a `res/color/nav_item_color.xml` color-state-list so active icons/labels are white and inactive are grey.
- Fixed `bottom_nav` tabs other than the selected one appearing to disappear or shrink on Android — added `app:labelVisibilityMode="labeled"` to keep all tabs the same size at all times (Material Design's default `auto` mode hides labels for non-selected items with 3+ tabs).
- Fixed `bottom_nav` requiring two taps to navigate: the first tap briefly showed the target screen then reverted. Root cause: when an Activity came back to the foreground the `BottomNavigationView` still showed the previously-selected (wrong) tab; tapping the same tab again triggered the correct navigation. Fix: each Activity now overrides `onResume()` to restore the correct selected tab, guarded by a `_navReady` boolean flag so the `setOnItemSelectedListener` does not accidentally trigger a new navigation during the restore.
- Fixed `bottom_nav` not placing `res/menu/bottom_nav_menu.xml` and `res/color/nav_item_color.xml` in the correct folders when running `apkpy build` — the build command now creates `app/src/main/res/menu/` and `app/src/main/res/color/` automatically.
- Fixed `list_view` inside a scrollable screen not scrolling on Android. The previous `ListView`-inside-`NestedScrollView` approach is fundamentally broken on Android (the inner `ListView` intercepts all touch events). The fix replaces `ListView` with a `LinearLayout` container whose items are added as `TextView`s at runtime — an `updateXxxList()` helper method is generated for this. This is the same approach recommended by Google for list-in-scroll layouts.
- Fixed `inputs(type="range")` (`SeekBar`) generating `setText()` in `set_value()` and `getText()` in `get_value()`, causing Gradle build errors. It now uses `setProgress(Integer.parseInt(...))` and `String.valueOf(getProgress())` respectively.
- Fixed `list_view` `on_click` lambda being silently dropped — only named function callbacks worked before. Now any lambda is compiled to an inline `pythonCallback_*` method and the `setOnItemClickListener` / `setOnClickListener` is always generated.
- Fixed `list_view` items always appearing with black text on Android regardless of the CSS `color` property. A custom `ArrayAdapter` subclass with `getView()` override is generated to apply `tv.setTextColor(...)` and `tv.setBackgroundColor(...)` per item (non-scroll mode), and the `updateXxxList()` method applies both directly to each `TextView` (scroll mode).
- Fixed `list_view` `on_click` toast showing the item string duplicated (e.g. `"08/06/2026 — ...: 08/06/2026 — ..."`) when the lambda used `item["title"]` and `item["subtitle"]`. Both now correctly extract title and subtitle from the stored `"title — subtitle"` string.
- Fixed class-level instance field scoping for `list_view` internals (`lst_items`, `lstAdapter`) — these were generated as `final` local variables inside `onCreate`, making them inaccessible from `pythonCallback_*` methods. They are now declared as `private` instance fields on the `Activity` class.
- Fixed `on_click_navigate(screen, data={...})` inside a `list_view` `on_click` lambda generating an empty `pythonCallback_*` method on Android. Root cause: `_gen_cmds_local` (the code generator for callback methods with parameters) was missing the `navigate` case that `_gen_cmds` already handled. Fix: added the `navigate` case to `_gen_cmds_local`.
- Fixed `screen.get_param()` values not appearing in labels in the Hot Previewer. Root cause: `lbl.set_value(screen.get_param("key"))` runs at module load time when `screen._params` is still empty, so labels were always set to `""`. Fix: `get_param()` now returns a lazy `_ParamRef` object; `set_value` stores the binding, and `render_screen` re-evaluates all bindings before drawing so labels always reflect the current params.
- Fixed `list_view` with a `height` CSS property (e.g. `height: 400px`) showing a large empty colored box on Android when the number of items is smaller than the fixed height. Root cause: the `ListView` respects the fixed `android:layout_height`, leaving visible empty space filled with the list's `background-color`. Fix: remove the fixed `height` from the list style and let the `ListView` use `wrap_content` so it sizes to its content.

---

## [0.9.9] — 2026-06-09

### Added
- **`type="date"`**: Opens the native Android `DatePickerDialog`. `get_value()` returns `"DD/MM/YYYY"` after the user picks a date, or `""` if not picked yet. In the Hot Previewer, opens a spinbox dialog (Day / Month / Year) so you can test without a device.
- **`type="time"`**: Opens the native Android `TimePickerDialog`. `get_value()` returns `"HH:MM"` after the user picks a time, or `""` if not picked yet. In the Hot Previewer, opens a spinbox dialog (Hour / Minute).
- **`type="number"`**: Shows the numeric keyboard on Android automatically. In the Hot Previewer, rejects non-numeric characters as you type. Supports integers, decimals, and negatives. `get_value()` always returns a string — use `int()` or `float()` in your Python code.
- **`type="switch"`**: Native Android `SwitchCompat` toggle switch. CSS `background-color` sets the track color when the switch is ON (defaults to `#4CAF50`). `get_value()` returns `"true"` or `"false"`.
- **`type="select"`**: Native Android `Spinner` dropdown. Pass options as `"A|B|C"`. `get_value()` returns the selected option text. CSS supports `color`, `background-color`, `border-*`, and `border-radius`.
- **`type="textarea"`**: Multi-line `EditText`. Control height with CSS `rows` (e.g. `rows: 6;`). Supports all standard input CSS properties.
- **`apkpy examples`**: New CLI command that lets you pick one of 5 complete, ready-made apps (`Hello World`, `Calculator`, `Notes`, `Settings`, `Login Screen`) and drop it straight into any folder. Each example can be previewed immediately with `python writehere.py` and built for Android with `apkpy build`.

### Fixed
- Fixed `AndroidManifest.xml` template using the wrong XML namespace (`schemas.microsoft.com` instead of `schemas.android.com`), which could cause build failures in Android Studio.
- Removed hardcoded `android:icon="@mipmap/ic_launcher"` and `android:label="Meu App ApkPy"` from the template manifest; the label is now set to a generic `"ApkPy App"` placeholder and `android:supportsRtl="true"` is added.

---

## [0.9.8] — 2026-06-08

### Added
- **`service` (Background Services API)**: Run code in the background, even when the app is closed. `service.every(run=fn, minutes=N, id="...", only_on_wifi=True, only_when_charging=True)` schedules a recurring task; `service.once(run=fn, after_minutes=N, id="...")` schedules a one-time delayed task; `service.cancel(id="...")` stops a scheduled task. In the Hot Previewer, runs on a background thread on a timer. On Android, compiles to native `WorkManager` (`PeriodicWorkRequest` / `OneTimeWorkRequest`) with real `setInitialDelay`, `NetworkType`, and `requiresCharging` constraints — background functions can use `storage`, `db`, `https`, `toast` and `notify`, just like in the Preview, with **100% identical code**.
- **`notify(title, message, id=...)`**: Show native system notifications in the phone's notification bar — unlike `toast()`, these are visible even when the app isn't open, making them the natural companion to background services. Compiles to a real `NotificationCompat.Builder` + `NotificationManager` on Android, and to a native OS toast/banner-style popup in the Hot Previewer.
- **`share(text, title=None)`**: Open the system's native share sheet to send text to other apps (WhatsApp, Email, SMS, Bluetooth, etc.). Compiles to `Intent.ACTION_SEND` + `Intent.createChooser(...)` on Android (works from both screens and background services via `FLAG_ACTIVITY_NEW_TASK`), and shows a Preview popup that mimics the Android share sheet with a list of common apps.
- **`clipboard.copy(text)`**: Copy text to the system clipboard — handy for sharing links, codes or generated results. Compiles to native `ClipboardManager`/`ClipData` on Android. In the Hot Previewer it writes to the **real OS clipboard** via Tkinter, so `Ctrl+V` outside the app pastes the actual copied text.
- **`camera.capture(on_result=callback)`**: Opens the device's native camera app to take a photo, delivering `(success, path)` to an async callback — the same pattern as `https.get/post`. Compiles to `ActivityResultContracts.TakePicture()` with automatic `CAMERA` runtime-permission requests and a `FileProvider`/`content://` setup (manifest `<provider>` entry + `res/xml/file_paths.xml` generated automatically — zero manual configuration). Since a desktop computer has no camera app, the Hot Previewer simulates the flow by opening the OS file picker filtered to images; the callback receives the real path of whatever file is chosen, keeping the Python code 100% identical between Preview and Android.
- **`gallery.pick(on_result=callback)`**: Opens the system's native image picker and delivers `(success, path)` to an async callback. Compiles to `ActivityResultContracts.GetContent()`, which is scoped-storage compliant and requires **no storage permissions** on modern Android. In the Hot Previewer it simulates the picker with the OS file explorer filtered to images, for the same reason and with the same 100%-identical-code guarantee as `camera.capture`.
- **`alert(title, message)`**: Show a native informational dialog with an OK button. Fire-and-forget — no callback needed. Compiles to `AlertDialog.Builder` on Android. In the Hot Previewer, opens a custom dialog with English button text regardless of OS language.
- **`confirm(title, message, on_result=callback)`**: Show a native confirmation dialog with OK and Cancel buttons. Calls `on_result(True)` if the user confirms, `on_result(False)` if they cancel — the same async `on_result` pattern as `camera.capture` / `gallery.pick`. Compiles to `AlertDialog.Builder` with positive/negative buttons on Android.

### Fixed
- Fixed a bug where running `apkpy build` opened a blank, empty Hot Previewer window that the user had to manually close every time — the preview window is now created lazily, only the first time the app actually runs the Previewer (`run()`), not on a simple `import`.
- Fixed `toast(f"...")` (and any other f-string passed to `toast`) generating an empty string in the compiled app — the message is now correctly compiled as a Java string concatenation, exactly like `notify`, `share` and `clipboard.copy` already did.
- Fixed `notify()` declaring the `POST_NOTIFICATIONS` permission in the manifest but never requesting it at runtime on Android 13+, which silently prevented notifications from showing on newer devices.
- Fixed `service.cancel()` and `service.once()` calls being silently dropped when used inside nested/indirect button-handler code paths (calls routed through `pythonCallback_X`), so they now generate correctly in every codegen path.
- Fixed `apkpy build` crashing with `FileNotFoundError: ... 'res/xml/file_paths.xml'` whenever an app used `camera.capture()` — the build command didn't know how to place files generated under `res/xml/` (the `FileProvider` paths file). It now creates `app/src/main/res/xml/` and writes the file there, just like it already did for `res/values/`.

---

## [0.9.7.1] — 2026-06-04

### Added
- **`https` (Network API)**: Make async HTTP requests to any REST API on the internet. Supports `https.get(url, headers={}, on_response=callback)` and `https.post(url, data={}, headers={}, on_response=callback)`. In the Hot Previewer, uses `urllib.request` on a daemon thread. On Android, compiles to native `HttpURLConnection` running in a background thread — the UI **never freezes**.
- **Custom `headers` support**: Pass any HTTP header as a Python dictionary (e.g. `{"Authorization": "Bearer TOKEN", "Content-Type": "application/json"}`). Works in both GET and POST requests, compiles cleanly to Java `setRequestProperty()` calls.
- **`db` (SQLite API)**: Brand new database module for native local storage. Use `db.execute(sql)` for write operations (`INSERT`, `UPDATE`, `DELETE`, `CREATE TABLE`) and `db.query(sql)` for read operations (`SELECT`). In the Hot Previewer, uses Python's built-in `sqlite3`. On Android, compiles to the native `android.database.sqlite.SQLiteDatabase` API — no Java knowledge required.
- **`json_get(json_string, path)` helper**: Safely read values from JSON strings (from `https` responses or `db.query()`) using dot-notation paths. Supports nested objects (`"main.temp"`) and list index access (`"weather.0.description"`). Returns `""` safely on any error.
- **`input_field()` component alias**: New alias for `inputs()` with cleaner semantics for single-line text fields.

### Changed
- `db.query()` always returns results as a **JSON string array** to ensure seamless cross-platform compatibility between Python and Java.

### Fixed
- Fixed issue where UI labels would not update after database writes — callers must now explicitly call their UI refresh function after a `db.execute()` call.
- Fixed Java compilation error caused by `__name__ == "__main__"` blocks being incorrectly included in the generated Activity class.

---

## [0.9.3] — 2025-05-29

### Added
- **Named builds**: `apkpy build` now asks for your app name interactively, so the generated `.zip` file uses your chosen name instead of a generic one.
- **`image()` component**: Display `.png` and `.jpg` files natively as Android `ImageView`. ApkPy automatically copies assets into the correct `res/drawable` folder.
- **`storage` API**: Persist data across app sessions with `storage.set()`, `storage.get()`, `storage.delete()`, and `storage.clear()`. Compiles to native Android `SharedPreferences`.
- **`toast()` notifications**: Trigger native Android Toast messages from any function.
- **Radio button inputs**: `inputs("A|B|C", type="radio")` now generates a full native radio button group.
- **`box-shadow` in CSS**: Adds drop shadows to components.

### Changed
- **XML Layout Engine**: Completely rewritten from programmatic Java UI to native Android XML layouts. This resolves 99% of layout and alignment inconsistencies.
- **Hot Previewer calibration**: Now matches the exact screen dimensions of a Pixel 9 Pro for a more accurate preview.
- **`@keyframes` stability**: Fixed `margin-top` animation glitches during transitions.

### Fixed
- `justify-content` and `align-items` now correctly map to native Android `gravity` attributes.
- `border-radius` no longer causes layout crashes on certain Android API levels.

---

## [0.9.0] — 2025-04-10

### Added
- **Declarative CSS animations** with `@keyframes` syntax.
- Supported animation properties: `opacity`, `scale`, `margin-top`, `margin-left`.
- Animation cross-platform support: works in Tkinter Previewer and compiles to native Android XML.
- `container()` component for nesting and grouping UI elements.
- `parent=` parameter on all components for nested layouts.

### Changed
- Improved error messages when `writehere.py` is missing or contains syntax errors.

---

## [0.8.5] — 2025-03-01

### Added
- Multi-screen support with `Screen()` and `on_click_navigate()`.
- `declare_permissions()` for static AndroidManifest permissions.
- Runtime permission requests with `permissions.request()` and callback support.
- `type="password"`, `type="search"`, `type="checkbox"`, `type="range"` input types.

### Fixed
- Initial release of the Hot Previewer (Tkinter-based live preview).

---

## [0.1.0] — 2025-01-15

### Added
- Initial release of ApkPy.
- Basic `Screen`, `label`, `button`, `inputs` components.
- Single-Activity Android project generation.
- `apkpy start` and `apkpy build` CLI commands.
