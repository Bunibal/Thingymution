# Thingymution

An ecosystem game: draft cards, release animals onto a living island, and watch food chains, population waves and new subspecies emerge. The most diverse, balanced ecosystem wins, not the biggest herd of snails.

## Run

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python client.py
```

The main menu (the game itself is in German):

- **Weiterspielen**: continues the last solo match. It is saved at the start of every turn (`spielstand.pickle`).
- **Neues Spiel**: small, big or random island, 0 (sandbox: time runs freely, cards come at the press of a button, and you can trigger disasters and remove herds) to 3 computer opponents, four strengths or a mix.
- **Herausforderungen**: eight solo scenarios with three stars each. *Erste Schritte* is a guided tutorial (also in the main menu until you have played it): one new thing per round, and an arrow shows where to click. Normal matches explain each thing once, the first time it comes up; Optionen can show those hints again (`einfuehrung.py`).
- **Artenbuch**: every subspecies you ever evolved, 180 to discover (saved in `artenbuch.json`).
- **Mehrspieler**: two to four players on the same Wi-Fi or cable network, with the full rules. One person picks *Spiel eröffnen*, the others see the game in the list and type in the four digits shown on the host's screen. See [Multiplayer](#multiplayer).
- **Anleitung** (rules, 8 pages) and **Optionen** (volume, speed, scroll wheel; saved in `einstellungen.json`).

| Key / mouse | Action |
|---|---|
| left drag, arrow keys, two-finger scroll / mouse wheel | move the map |
| round + / − buttons, Cmd/Ctrl + scroll, `+` / `-`, `i` / `o` (hold) | zoom |
| left or right click | use the active card on a herd or place |
| click a herd | its genes, mutations and wellbeing |
| `Space`, `1` `2` `3` | pause, game speed |
| `n`, `p` | food web, population curves (point at a species to see only its prey and hunters) |
| `s`, `c` | statistics, player markers |
| `Q` `W` `E` | interventions while time runs: lure your herds, rain, scare predators |
| `Z` | take back the animal you just placed |
| click a name in the ranking | show only that player's herds |
| `Enter` | end your turn |
| `Esc` | close a window, pause menu |

## Multiplayer

Everyone needs the same version of the game and must be on the same network. *Mehrspieler* → *Spiel eröffnen* starts a small server in the background and closes it again with the game. Computer opponents can fill free seats.

- **Not listed?** Pick *Adresse eingeben* and type the address shown under the code. macOS and Windows ask once whether Python may accept connections or reach the local network: allow it (private networks only). Guest Wi-Fis often keep devices apart; use the normal one.
- **Turns** are played by everyone at the same time. Once the first player is done, the others have 150 seconds left. Anyone can pause, the host sets the speed.
- **Lost connection:** the game reconnects by itself. The others wait 20 seconds for you, then play on, and you can still come back.
- **Without a player as host:** `python server.py --karte 1 --gegner Mittel Schwer` (`0` = big island, `1` = small) prints address and code.

It stays inside your network: the server only talks to private addresses, its packets expire at the first router, joining needs the code (five wrong tries lock an address for a minute), and messages are plain data that is checked, never code. The traffic is not encrypted, so others in the same network could in theory read along; it contains only names, the code and the game. Details: `network.py`, `server.py` (the only real island), `mehrspieler.py` (menus and mirror of the island in each player's game).

## How the ecosystem works

All rules live in `oekologie.py` (genes, index, epidemics), `animals.py` (behaviour) and `gameclass.py` (the island).

- **18 species in five roles**: herbivores, hunters, apex predators, scavengers (vulture, crab) and engineers (bees pollinate, beavers dam rivers into wetlands).
- **Plants grow logistically.** Overgrazed ground turns bare and recovers slowly, so herds migrate. Carcasses fertilise the soil, but rotting ones spread disease.
- **Predators follow scent.** Small herds are hard to find and clever prey digs burrows, and a species down to its last animals is harder to find and breeds faster. Only well-fed animals raise young, and hunters starve fast, so there are always far fewer predators than prey, and their numbers follow each other in waves; when a species does collapse, the round report says why.
- **Genes**: every herd carries five (climate, size, speed, camouflage, immunity). They drift when herds split and shift by natural selection: cold favours cold-loving animals, famine small ones, attacks camouflaged ones. Each has a cost.
- **Subspecies**: when a gene drifts far enough, a new subspecies appears (*Schneekaninchen*, *Riesenkrabbe*, *Schattenmaus* ...), with its own look.
- **Mutation tree**: five paths, each ending in a choice of two special forms: many young or giants, wings or poison, lightning hunters or packs, amphibians or omnivores, symbiosis or glowing guards. A herd can carry only one, you can see it on the animals, and it changes how they behave. The card *Mutiere* offers three of your unlocked mutations per herd; offspring inherit them and mating slowly spreads them through nearby herds. *Evolutionsschub* fast-forwards evolution, *Genfluss* spreads traits to neighbours.
- **Epidemics** break out in crowded populations; survivors become more resistant.
- **Ecosystem index** (0 to 100): diversity 32 (13 species), food web 33, balance 19, subspecies and special forms 16. A species counts fully only once it has lived for two rounds and grown beyond a few animals, and a predator-prey link only as far as your prey can feed your predators. All points are multiplied by up to 3 (steeper the higher the index), and whatever one species earns beyond 22 % of your total counts only 15 %, so mass never beats diversity.
- **Evolved herds are worth more**: every mutation adds 20 % to the points of an animal, a special form another 50 % (giants 90 %).
- **Interventions** (`eingriffe.py`): between turns you spend sparks of power (one per 30 game seconds) to lure herds, bring rain or scare off predators. When one of your herds starts to starve or is under attack, the game points at it and at the help that fits. The stronger opponents intervene too.
- **Decisions** (`entscheidungen.py`): every second round something happens that depends on the state of your ecosystem, such as the last animals of a species, an epidemic, overcrowding or castaways, and you choose between two answers.
- **Paths** (`wege.py`): in round 3 every player commits to one of three drawn paths (sea, sky, hunters, plant eaters or special forms). Its animals are worth 35 to 60 % more until the end, so there is more than one good plan, but the index still asks for diversity.
- **Limits**: every species has a territory. Where it is too dense, or once the whole island is full of it, it stops growing, and hunters immigrate to feed on the glut.
- **Island events** (`ereignisse.py`): drought, frost, volcano, wolf pack, bird migration and rain hit everyone, announced one round ahead.
- **Seasons, day and night**, secret missions (choose one of three in round 2; up to +12 %, paid for each of the last 8 rounds you hold it), wild animals that keep immigrating, and cards that change weather and terrain.

## Playing against the AI

A match has 15 rounds of 90 game seconds, about 6 real minutes plus your turns. The opponents follow the same rules as you (5 stones, 6 cards, play 3) and have characters: Flora loves bees and forests, Rex predators, Marina the sea, Darwin evolution, Aria everything that flies.

| Strength | What it does |
|---|---|
| Leicht | random stones and cards, drops animals almost anywhere |
| Mittel | knows what a food web needs but misjudges cards a lot, tries few spots, and never intervenes |
| Schwer | builds a broad food web and evolves it later, follows its path, finds every herd its own place, puts predators next to *your* prey, but often misjudges cards and misses many good moments to intervene |
| Experte | Schwer without the misjudgements, times every intervention, plus a learned value network (`ki_netz.py`, numpy only) that predicts how well a herd will do at any spot |

14 matches with one opponent of each strength on the small island:

| | wins | average share of all points |
|---|---|---|
| Experte | 12 | 38 % |
| Schwer | 2 | 29 % |
| Mittel | 0 | 24 % |
| Leicht | 0 | 9 % |

Bots only compared with each other can all be bad, so there is a yardstick outside the game: `Faustregel` plays nothing but animals, always the species it has least of. One against one, Experte beat it in 46 of 50 matches (48 % more points) and Schwer in 16 of 22 (15 % more). Single matches vary a lot (a drought or a wolf pack can turn them), so compare over many.

Diversity is meant to win, and it does: in 12 matches between three equal Experte bots, the one with the highest average ecosystem index won 11 times.

Train the expert again after changing species or rules (about 20 minutes on four cores):

```bash
.venv/bin/python trainieren.py --partien 120 --experte
```

Let bots play each other without a window, e.g. to balance a change:

```bash
.venv/bin/python bots.py Faustregel Experte --spiele 10 --map 1
```

## Tests

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest tests
```

## Art and music

Everything in `resources/` (island maps + Tiled `.tmx` terrain, animal sprites, cards, buttons, menu background) is generated by code; the music is real CC0 / OGA-BY music from OpenGameArt, see `resources/MUSIC_CREDITS.txt`:

```bash
.venv/bin/python tools/generate_assets.py            # everything (~20 s)
.venv/bin/python tools/generate_assets.py --no-maps  # keep the current islands
```

Sound effects (`resources/sfx/`) are synthesized too: `.venv/bin/python tools/sfx.py`. Change the `seed` in `tools/generate_assets.py` for different islands. Any extra `.mp3`/`.ogg`/`.wav` you drop into `resources/` is added to the music playlist.

The music follows the seasons (`musik.py`): two pieces per season (`resources/musik/`, composed in `tools/lieder.py`) plus the general ones. No piece comes back before all others that fit have played, and between two pieces you only hear the island (`resources/natur/`). **M** skips to another piece; music and nature sounds have their own volume in Optionen.
