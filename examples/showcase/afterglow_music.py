"""Afterglow -- a music player written in Python with ApkPy."""

from apkpy_lib import *

font(google="Inter")

theme = Theme(
    mode="dark",
    primary="#FF6A88",
    secondary="#FFB38A",
    background="#0C0A12",
    surface="#17131F",
    text="#FFFFFF",
    text_secondary="#A9A1B8",
    border="#2A2236",
    radius=20,
    font_family="Inter",
)

home = Screen(id="home", scroll=True)
search = Screen(id="search", scroll=True)
library = Screen(id="library", scroll=True)
playing = Screen(id="playing", scroll=True)


# Home

top = container(id="top", screen=home)
label("Good evening", id="top_title", parent=top)
container(id="spacer", parent=top)
button("", id="top_icon", icon="notifications", describe="What's new", parent=top, command=lambda: toast("Nothing new"))
button("", id="top_icon", icon="settings", describe="Settings", parent=top, command=lambda: toast("Settings"))

chips(["All", "Music", "Podcasts", "Live"], selected="All", check=False, id="kinds", screen=home)

for left, right in [
    (("art/cover_liked.jpg", "Liked songs"), ("art/cover_neon_tides.jpg", "Neon Tides")),
    (("art/cover_low_orbit.jpg", "Low Orbit"), ("art/cover_after_rain.jpg", "After Rain")),
]:
    pair = container(id="quick_pair", screen=home)
    for art, name in (left, right):
        quick = container(id="quick", parent=pair)
        image(art, id="quick_art", parent=quick, describe="")
        label(name, id="quick_name", parent=quick)

label("Made for you", id="heading", screen=home)
mixes = container(id="mixes", screen=home)
for art, name, note in [("art/cover_city_lights.jpg", "Late Night Drive", "Mara Vale and more"), ("art/cover_velvet_hour.jpg", "Velvet Hour", "Slow songs, low light")]:
    mix = container(id="mix", parent=mixes)
    image(art, id="mix_art", parent=mix, describe="")
    label(name, id="mix_name", parent=mix)
    label(note, id="mix_note", parent=mix)

live = container(id="live", screen=home)
live_words = container(id="live_words", parent=live)
label("LIVE TONIGHT · 21:00", id="live_kicker", parent=live_words)
label("Soft Static at the Lighthouse", id="live_title", parent=live_words)
label("12,480 waiting", id="live_note", parent=live_words)
container(id="spacer", parent=live)
button("", id="live_bell", icon="notifications_active", describe="Remind me", parent=live, command=lambda: toast("We'll remind you"))

label("Recently played", id="heading", screen=home)

RECENT = [
    {"id": "1", "art": "art/cover_paper_moon.jpg", "title": "Paper Moon", "meta": "Album · Iris Hale"},
    {"id": "2", "art": "art/cover_soft_static.jpg", "title": "Static Bloom", "meta": "Single · Soft Static"},
    {"id": "3", "art": "art/cover_glass_garden.jpg", "title": "Glass Garden", "meta": "Album · Paper Moon"},
]


def recent(row):
    image("{art}", id="recent_art", parent=row, describe="")
    texts = container(id="recent_words", parent=row)
    label("{title}", id="recent_title", parent=texts)
    label("{meta}", id="recent_meta", parent=texts)


virtual_collection(RECENT, row=recent, id="recents", appear="rise", stagger=40, screen=home, on_click=lambda item: toast(item["title"]))
container(id="bottom_room", screen=home)


# Search

label("Search", id="page_title", screen=search)
inputs("What do you want to hear?", type="search", id="find", screen=search)
label("Browse all", id="heading", screen=search)
for left, right in [(("Chill", "art/genre_chill.jpg"), ("Focus", "art/genre_focus.jpg")), (("Indie", "art/genre_indie.jpg"), ("Workout", "art/genre_workout.jpg")), (("Jazz", "art/genre_jazz.jpg"), ("Podcasts", "art/genre_podcasts.jpg"))]:
    row = container(id="genres", screen=search)
    for name, art in (left, right):
        tile = container(id="genre", parent=row)
        image(art, id="genre_art", parent=tile, describe="")
        label(name, id="genre_name", parent=tile)

label("Recent searches", id="heading", screen=search)

SEARCHED = [
    {"id": "1", "art": "art/cover_neon_tides.jpg", "title": "Neon Tides", "meta": "Song · Mara Vale"},
    {"id": "2", "art": "art/cover_low_orbit.jpg", "title": "Low Orbit Radio", "meta": "Station · 24 h"},
]
virtual_collection(SEARCHED, row=recent, id="searched", screen=search, on_click=lambda item: toast(item["title"]))
container(id="bottom_room", screen=search)


# Library

head = container(id="top", screen=library)
label("Your library", id="top_title", parent=head)
container(id="spacer", parent=head)
button("", id="top_icon", icon="add", describe="New playlist", parent=head, command=lambda: toast("New playlist"))
segmented(["Playlists", "Albums", "Artists"], selected="Playlists", check=False, id="shelf", screen=library)

SHELF = [
    {"id": "1", "art": "art/cover_liked.jpg", "title": "Liked songs", "meta": "Playlist · 412 songs"},
    {"id": "2", "art": "art/cover_city_lights.jpg", "title": "Late Night Drive", "meta": "Playlist · 48 songs"},
    {"id": "3", "art": "art/cover_after_rain.jpg", "title": "After Rain", "meta": "Album · Mara Vale"},
    {"id": "4", "art": "art/cover_velvet_hour.jpg", "title": "Velvet Hour", "meta": "Playlist · 31 songs"},
    {"id": "5", "art": "art/cover_glass_garden.jpg", "title": "Glass Garden", "meta": "Album · Paper Moon"},
    {"id": "6", "art": "art/cover_soft_static.jpg", "title": "Soft Static", "meta": "Artist"},
]


def shelf_item(row):
    image("{art}", id="shelf_art", parent=row, describe="")
    texts = container(id="shelf_words", parent=row)
    label("{title}", id="shelf_title", parent=texts)
    label("{meta}", id="shelf_meta", parent=texts)


virtual_collection(SHELF, row=shelf_item, id="shelf_list", appear="rise", stagger=40, screen=library, on_click=lambda item: toast(item["title"]))
container(id="bottom_room", screen=library)


# Now playing

bar = container(id="top", screen=playing)
button("", id="top_icon", icon="expand_more", describe="Close", parent=bar, command=lambda: toast("Minimised"))
container(id="spacer", parent=bar)
source = container(id="source", parent=bar)
label("PLAYING FROM PLAYLIST", id="source_kicker", parent=source)
label("Late Night Drive", id="source_name", parent=source)
container(id="spacer", parent=bar)
button("", id="top_icon", icon="more_vert", describe="More", parent=bar, command=lambda: toast("More"))

image("art/cover_neon_tides.jpg", id="cover", screen=playing, describe="Neon Tides cover")

song = container(id="song", screen=playing)
song_words = container(id="song_words", parent=song)
label("Neon Tides", id="song_title", parent=song_words)
label("Mara Vale", id="song_artist", parent=song_words)
container(id="spacer", parent=song)
button("", id="song_like", icon="favorite", describe="Liked", parent=song, command=lambda: toast("Removed from Liked songs"))

position = inputs("", type="range", id="position", screen=playing)
position.set_value("43")
times = container(id="times", screen=playing)
label("1:42", id="time", parent=times)
container(id="spacer", parent=times)
label("3:58", id="time", parent=times)

controls = container(id="controls", screen=playing)
button("", id="control", icon="shuffle", describe="Shuffle", parent=controls, command=lambda: toast("Shuffle on"))
button("", id="control", icon="skip_previous", describe="Previous", parent=controls, command=lambda: toast("Previous"))
button("", id="play", icon="pause", describe="Pause", parent=controls, command=lambda: toast("Paused"))
button("", id="control", icon="skip_next", describe="Next", parent=controls, command=lambda: toast("Next"))
button("", id="control", icon="repeat", describe="Repeat", parent=controls, command=lambda: toast("Repeat on"))

lyrics = container(id="lyrics", screen=playing)
label("Lyrics", id="lyrics_title", parent=lyrics)
label("Streetlights in the water,", id="lyric_past", parent=lyrics)
label("we drive until the city hums", id="lyric_now", parent=lyrics)
label("a song we only half remember", id="lyric_next", parent=lyrics)
container(id="bottom_room", screen=playing)


bottom_nav([home, search, library, playing], labels=["Home", "Search", "Library", "Playing"], icons=["home", "search", "library_music", "graphic_eq"])

style = """
home, search, library {
    background-color: var(--background);
    padding: 20px;
}
playing {
    background: linear-gradient(180deg, #3A1450 0%, #1A0B26 45%, #0C0A12 80%);
    padding: 20px;
}
spacer {
    flex-grow: 1;
    background-color: #00000000;
    padding: 0px;
}
bottom_room {
    height: 96px;
    background-color: #00000000;
}

top {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: 4px;
    background-color: #00000000;
    padding: 4px 0px 14px 0px;
}
top_title {
    font-size: 28px;
    font-weight: 700;
    color: #FFFFFF;
}
top_icon {
    width: 48px;
    height: 48px;
    border-radius: 24px;
    background-color: #00000000;
    icon-color: #D9D3E3;
}
kinds {
    color: #D9D3E3;
    background-color: #1E1828;
    border-color: transparent;
    indicator-color: var(--primary);
    active-color: #1A0F17;
    border-radius: 16px;
    margin-bottom: 16px;
}

quick_pair {
    display: flex;
    flex-direction: row;
    gap: 10px;
    background-color: #00000000;
    padding: 0px;
    margin-bottom: 10px;
}
quick {
    flex-grow: 1;
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: 12px;
    background-color: #1E1828;
    border-radius: 14px;
    padding: 0px 10px 0px 0px;
    press: scale;
}
quick_art {
    width: 56px;
    height: 56px;
    object-fit: cover;
    border-radius: 14px;
}
quick_name {
    font-size: 14px;
    font-weight: 600;
    color: #FFFFFF;
}

heading {
    padding: 24px 0px 12px 0px;
    font-size: 21px;
    font-weight: 700;
    color: #FFFFFF;
}
mixes {
    display: flex;
    flex-direction: row;
    gap: 14px;
    background-color: #00000000;
    padding: 0px;
}
mix {
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
    background-color: #00000000;
    padding: 0px;
    press: scale;
}
mix_art {
    width: 100%;
    height: 170px;
    object-fit: cover;
    border-radius: 18px;
    margin-bottom: 10px;
}
mix_name {
    font-size: 15px;
    font-weight: 600;
    color: #FFFFFF;
}
mix_note {
    font-size: 13px;
    color: var(--text-secondary);
}

live {
    display: flex;
    flex-direction: row;
    align-items: center;
    background: linear-gradient(135deg, #FF4F7B 0%, #FF6A88 45%, #FFA36B 100%);
    border-radius: 24px;
    padding: 20px;
    margin-top: 24px;
    box-shadow: 0 14px 30px rgba(255, 106, 136, 0.30);
}
live_words {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
    background-color: #00000000;
    padding: 0px;
}
live_kicker {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: #3A0A1E;
}
live_title {
    font-size: 18px;
    font-weight: 700;
    color: #1A0610;
}
live_note {
    font-size: 13px;
    color: #4A1226;
}
live_bell {
    width: 48px;
    height: 48px;
    border-radius: 24px;
    background-color: rgba(26, 6, 16, 0.16);
    icon-color: #1A0610;
}

recents, searched, shelf_list {
    height: auto;
    background-color: #00000000;
    padding: 0px;
}
recents_row, searched_row, shelf_list_row {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: 14px;
    padding: 8px 0px;
    background-color: #00000000;
}
recent_art, shelf_art {
    width: 60px;
    height: 60px;
    object-fit: cover;
    border-radius: 12px;
}
recent_words, shelf_words {
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
    background-color: #00000000;
    padding: 0px;
}
recent_title, shelf_title {
    font-size: 16px;
    font-weight: 600;
    color: #FFFFFF;
}
recent_meta, shelf_meta {
    font-size: 13px;
    color: var(--text-secondary);
}

page_title {
    padding: 0px;
    font-size: 30px;
    font-weight: 700;
    color: #FFFFFF;
    margin: 8px 0px 14px 0px;
}
find {
    background-color: #1E1828;
    color: #FFFFFF;
    placeholder-color: #8E86A0;
    border-color: #1E1828;
    border-radius: 16px;
}
genres {
    display: flex;
    flex-direction: row;
    gap: 12px;
    background-color: #00000000;
    padding: 0px;
    margin-bottom: 12px;
}
genre {
    flex-grow: 1;
    position: relative;
    height: 104px;
    background-color: #00000000;
    padding: 0px;
    press: scale;
}
genre_art {
    width: 100%;
    height: 100%;
    object-fit: cover;
    border-radius: 18px;
}
genre_name {
    position: absolute;
    left: 16px;
    top: 14px;
    font-size: 18px;
    font-weight: 700;
    color: #FFFFFF;
}

shelf {
    color: #D9D3E3;
    border-color: #2A2236;
    indicator-color: var(--primary);
    active-color: #1A0F17;
    margin-bottom: 12px;
}

source {
    display: flex;
    flex-direction: column;
    align-items: center;
    background-color: #00000000;
    padding: 0px;
}
source_kicker {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1.5px;
    color: #CBB8DA;
}
source_name {
    font-size: 14px;
    font-weight: 700;
    color: #FFFFFF;
}
cover {
    width: 100%;
    height: 350px;
    object-fit: cover;
    border-radius: 24px;
    margin: 12px 0px 26px 0px;
    box-shadow: 0 24px 48px rgba(255, 79, 139, 0.35);
}
song {
    display: flex;
    flex-direction: row;
    align-items: center;
    background-color: #00000000;
    padding: 0px;
}
song_words {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
    background-color: #00000000;
    padding: 0px;
}
song_title {
    font-size: 26px;
    font-weight: 700;
    color: #FFFFFF;
}
song_artist {
    font-size: 15px;
    color: #CBB8DA;
}
song_like {
    width: 48px;
    height: 48px;
    border-radius: 24px;
    background-color: #00000000;
    icon-color: var(--primary);
}
position {
    accent-color: var(--primary);
    margin-top: 14px;
}
times {
    display: flex;
    flex-direction: row;
    background-color: #00000000;
    padding: 0px;
}
time {
    font-size: 12px;
    color: #A9A1B8;
}
controls {
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    background-color: #00000000;
    padding: 10px 0px;
}
control {
    width: 48px;
    height: 48px;
    border-radius: 24px;
    background-color: #00000000;
    icon-color: #FFFFFF;
    icon-size: 28px;
}
play {
    width: 72px;
    height: 72px;
    border-radius: 36px;
    background-color: #FFFFFF;
    icon-color: #0C0A12;
    icon-size: 36px;
    press: scale;
}
lyrics {
    background: linear-gradient(160deg, #FF5C8A 0%, #B8306F 55%, #3A1260 100%);
    border-radius: 24px;
    padding: 20px;
    margin-top: 16px;
}
lyrics_title {
    padding: 0px;
    font-size: 15px;
    font-weight: 700;
    color: #FFFFFF;
    margin-bottom: 10px;
}
lyric_past, lyric_next {
    padding: 0px;
    font-size: 21px;
    font-weight: 700;
    color: rgba(255, 255, 255, 0.7);
}
lyric_now {
    padding: 0px;
    font-size: 21px;
    font-weight: 700;
    color: #FFFFFF;
}

bottom_nav {
    glass: liquid;
    margin: 16px;
    border-radius: 32px;
    background-color: rgba(30, 24, 40, 0.45);
    color: #CFC8DA;
    active-color: #FFFFFF;
    indicator-color: rgba(255, 255, 255, 0.16);
}
"""

run(start_screen=home, theme=theme)
