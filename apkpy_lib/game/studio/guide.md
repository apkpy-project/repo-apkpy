# The Studio

The Studio is one window to make your game. Open it in your project's folder:

```
apkpy game studio
```

It reads and writes only your project's own files, so you can also change them by hand, in any editor, and build with
plain ApkPy. Nothing in your game depends on the Studio. What you change here is written into your game's Python as
you would write it, and only that line: open `game/main.py` to see it.

## The sections

- **Play**: your game, inside the window, with the same engine as on the phone. Pick the scene it starts from. Click
  the game first; then the arrow keys and space play, Esc is the phone's Back button, and the mouse is a finger.
  To test it: **Pause**, then **Step** moves it on by one step (1/60 of a second). **Speed** plays it at half or a
  quarter of its speed, or twice as fast. **Show colliders** draws the bodies and the solid tiles over it: yellow is
  solid, cyan a trigger, green the others (not in a 2.5D view). On the right, **Now** says the scene and the step, and
  **Variables** shows the game's variables as they change: double-click a value to change it while the game runs.
  With **Start again when saved**, each time a file of the game is saved, here or in another editor, the game is
  built again and starts again from the same scene.
- **My game**: the name under the icon, the app id, the version, and the icon; then the game's size, orientation,
  scaling, background, and its variables (score, lives...): a text shows one as `{score}`.
- **Objects**: the things of your game, each a `@prefab` in your code. Each part (a picture, a body, a controller,
  what happens on a touch...) is a card: change its settings, add one from "Add a component", or take it away. Your
  own `Script` classes are there too, as behaviours. An `Animator` plays each animation beside its line.
  "Add a ready behaviour" gives an object a whole behaviour in one click: it runs and jumps, chases the player,
  shoots, is a coin, a key, a door, a checkpoint, a character that talks... Only what it lacks is added, and the
  page says what was written. "New ready object" makes a new one from a behaviour, with a picture and sounds to
  start from. Ctrl+Z takes it back in one go. For the phone: a `Joystick` for the thumb, `OnSwipe` for a swipe,
  `TopDownController` with input "tilt" to roll by tilting it, and the actions `shake`, `flash`, `slow_motion` and
  `vibrate` in any list of actions (a hit that you feel).
- **Scenes**: the places of your game. **Layout** shows the scene as the phone shows it when it opens, drawn by
  the same engine. Drag a thing to move it; pink lines show where it lines up with the others. Drag an object from
  the list on the right onto the picture to add it (tick "On the screen" for a button or a text that stays on the
  screen). The arrow keys move the chosen thing one step, Shift one square of the grid; Delete takes it out.
  "Screen" is a phone of the shape you pick (tall, 16:9, tablet); "World" is the whole world: the wheel zooms, the
  right button pans, "All" shows everything. A thing placed by a sum in the code (`WIDTH // 2`) and a level's objects
  are not moved here: the panel says where to change them.
  **Settings** has the rest: the scene's settings, its camera, its rules ("when lives <= 0, the game ends"), and
  each thing in it. On the screen, "anchor" is the corner a button keeps to when a longer phone shows more of the
  game (scaling "expand"); a `Parallax` is a background that moves slower than the camera.
- **Levels**: maps of tiles, the files Tiled makes (`.tmj`): paint tiles (left button) and erase (right button), fill,
  pick a tile from the level, place objects on an object layer and drag them, mark a layer solid. New level makes one,
  with a starter set of tiles if you have none.
- **Sounds**: listen to each sound, bring one in, or make one: pick a kind (jump, coin, laser...), Play, "Another
  one" until you like it, then "Keep it". "Make a tune" does the same for music.
- **Data**: one section for each data table of your game, if it has any. A table is a `@dataclass` and a
  `table("data/enemies", Enemy)` line in your code; the comment at the end of a field's line is its help here.
- **Art**: every picture in `assets/`. Draw pixel by pixel (P pencil, E eraser, G fill, I pick a colour), import a
  picture, flip, copy and paste a frame. A picture your code cuts in frames, `assets.sheet("assets/hero.png",
  frame=(16, 16))`, shows its frames, and its preview plays them.
- **Publish**: a test version, a signed version, a file for the Play Store, and your phone: install, open, read
  what the game says.
- **Copies**: a copy of your project is made when the Studio opens, before the first save, and before anything big.
  Go back to one at any time.

## At the bottom

The line at the bottom says what the build says about your saved files. Click it to see each problem, and click a
problem to go where it is.

## Another game

**New game...**, at the bottom of the side bar, makes another game in a folder beside this one: choose the kind from
its picture (a platformer, a shooter, a runner, a brick breaker, an adventure, a tap game, a puzzle, a 2.5D world,
the monster RPG, or an empty one), give it a name, and it opens in a Studio of its own. This one stays open.
`apkpy game studio` in a folder with no project starts the same way.

## Keys

Ctrl+S saves everything. Ctrl+Z and Ctrl+Y undo and redo in the section you are in.
