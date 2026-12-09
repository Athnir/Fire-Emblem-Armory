# The final pass: maps to check in the game

Maps the review can't settle from the files and the pictures to hand, which the user will load in the game. Their games are frozen
until then (CLAUDE.md, "Frozen so far"): once a map here is checked, unfreeze it with the user's OK, fix it, and freeze the game again.

| Game | Map | What to check | The user's note |
| --- | --- | --- | --- |
| Awakening | Rogues & Redeemers 1 and 2 (`fe13-dlc13`, `fe13-dlc14`) | The same: the villages' look; but its map has no villages (a ruined stone maze in a forest): the user asked what their note meant there (2026-11-26) | "same note as 3" |

## Checked in the game

| Game | Map | What the user saw | Done |
| --- | --- | --- | --- |
| Radiant Dawn | Part 3 Ch.1, Laguz and Beorc (`fe10-3-1`) | "ch.1 plains are cobble" (2026-11-26, through a chapter jump: `scripts/fe10_jump.py`) | Its plain paving (`PLAIN_AS`); "the torches should be on cobble not stone bricks": every Radiant Dawn torch on the ground round it (`standOn`) |
| Radiant Dawn | Part 3 Ch.7, Rivals Collide (`fe10-3-7`) | "7 is all dirt", "just make sure that you can see the difference between the river and the dirt tiles" (2026-11-26) | Its plain dirt (`PLAIN_AS`), its river a muddy riverbed a clear step darker (`FILL_FIXES`) |
| Awakening | Champions of Yore 1-3 and Lost Bloodlines 1-3 (`fe13-dlc1` to `fe13-dlc3`, `fe13-dlc7` to `fe13-dlc9`) | "yeah they're the zoomed out type, redraw them", "lost bloodlines is also zoomed out" (2026-11-26, from the Outrealm Gate) | Their villages' buildings drawn as Shadow Dragon's and New Mystery's walled compounds ("you can use the ones from 11 and 12": `walledVillages`, `va`-`vi`, `fliers_buildings`), and Paralogues 2, 3, 13, 18 and 20's, the same building |
| Awakening | Paralogue 14, Shadow in the Sands (`fe13-par14`) | "it really is only one tile for the villages" (2026-11-26, through a Citra mod putting its files under Chapter 5's: the heights stayed Chapter 5's) | Nothing to change: its villages are single tiles, as drawn |
| Fates | Paralogue 16 and its challenge (`fe14-x16`, `fe14-x16-challenge`) | "all of the partition tiles are candlesticks and lighting" (2026-11-26) | Its partitions candlesticks (`PARTITION_DECOR`); its stairs and the rest unremarked |
| Fates | Paralogue 22 and its challenge (`fe14-x22`, `fe14-x22-challenge`) | "from (11, 23) to (17, 12), all partitions are candles. the remaining partition groups are all 1x3 tables holding vases" (2026-11-26) | Candles in that box, tables holding vases the rest (`vaseTable`; the lone one at (17, 3), under a chest, a table too) |
| Fates | Museum Melee (`fe14-dlc-6b`) | "all partitions on this map and the wooden boxes connected to each other ... are wooden fences like in fe 10 3-2, the single wooden boxes are however still wooden boxes. all the breakable tiles are all stone bricks" (2026-11-26) | Fences bold, the two single boxes crates, its breakable walls stone bricks in its walls' grey (`FENCE_MAPS`) |
| Three Houses | Crimson Flower 37, The Fight for Fhirdiad (`fe16-37-cf`) | "the houses are standing but all are in ruins, was thinking of making a ruined house structure for them" (2026-11-26, through Battle in the Mountains pointed at its stage in Eden) | Every house a ruined house over its box, its slate roof caved in, the charred rafters showing (`RUINED_HOUSES`, decor `ruin-slate`), in place of the rubble |
| Three Houses | Chapter 9, Salvation at the Chapel (`fe16-9`; the Chapel Ruins' other maps the same stage: `fe16-90-cs`, `fe16-a74`, `fe16-a75`) | "the ruins are also destroyed houses" (2026-11-27) | Every building a destroyed house over its box, roofless as its photos show them: the ring of its stone walls round the fallen roof's heaps (`RUINED_HOUSES`, decor `shell`), in place of the rubble |
| Gaiden | Its forts, every map (the fort tile, $DA: 103 tiles on 43 of the app's maps) | "lets make a supply tile variant for the fort that we can use for 2 and 15, will replace them in 2 in the final run but they are not really fort tiles" (done 2026-11-27, "lets do the gaiden forts next") | Every fort the supply tile (`nd`: named Supplies, as Shadows of Valentia names its, with a fort's numbers, Avo 40 and 5 HP a turn), small forts drawn whole round it as Echoes' are; Gaiden watched again |
| Three Houses | Silver Snow 26, Stand Strong at Shambhala (`fe16-26-ss`; Verdant Wind 26 the same stage) | "the odd items on the map are basically walls and the voids in lines are walls, the voids in blocks by doors are rooms that are able to be opened but only with the story scripts which are missing on this type of load" (2026-11-27, through an Eden mod: the update's scenario table with Battle in the Mountains pointed at the stage, as the debugger redirect left the game at 3-4 FPS) | Its walls and the game's Odd Items walls in its dark stone, not the void (`APART`); its unknown terrain (???) three closed rooms, each opened with its door as the grid lays it after (`script_rooms`: the central one's ring of Odd Items round its healing tile and stairs) |
| Engage | Chapter 7, Dark Emblem (`fe17-m007`, and its skirmish) | "the main difference is that the cliff tiles in that map are actually holes", "build them as the bridge holes in the radiant games" (2026-11-27, through a skirmish pointed at its map) | Its collapsed floor (崩れた床) holes, drawn as the Tellius games' bridge holes (`wallLooks` 'pit'); Fell Xenologue 3 and the Divine Paralogue The Lonely Heir, the same tiles, too |
| Engage | Paralogue, The Connector (`fe17-s015`, and its skirmish) | "the connector matches" (2026-11-27, its own encounter at the Garden of Memories) | Nothing to change |
| Engage | Chapter 18, The Cold Voyage (`fe17-m018`, and its skirmish) | "please have all tiles that are ship (impassable) as wood wall tiles" (2026-11-27, through an Eden mod pointing the world map's encounters at its map) | Every Ship tile the ship's wooden wall, the crates its scene stands on some of them gone (`ship_wood`), the crates only its decks' obstacles; Chapter 19's and the Caring Princess's Ship tiles the same (both still to check) |
| Engage | Chapter 19, The Dead Town (`fe17-m019`, and its skirmish) | "main issue i have it seems with this is you have way to many tiles for villages together, insted of where they should be split to different houses" (2026-11-27, through the Eden mod) | Its town's blocks parted into the houses its scene stands there, each house model's own tiles (`fe17_buildings.py --houses`), the crates between them crates; its Ship tiles wooden walls since Chapter 18's note |
| Engage | Paralogue, The Caring Princess (`fe17-s013`, and its skirmish) | "the caring princess matches" (2026-11-27, through the Eden mod) | Nothing to change (its Ship tiles wooden walls since Chapter 18's note) |
| Engage | Divine Paralogue, The Doting Sister, and its skirmish (`fe17-g005`, `fe17-g005-sk`) | "we dont really have anything for his map, the boxes are almsot compleatly bricks, the market stands are boxes actually, the white bricks are the same as the bricks that should replace most of the current boxes" (2026-11-27, through the Eden mod; its bridges unremarked) | Its blocks of crates bare stone bricks like its other buildings, the thin stacks along its canals (the market stands among them) crates (`CANAL_TOWNS`) |
| Engage | Divine Paralogue, The Shepherd Exalt (`fe17-g006`, and its skirmish) | "there is no dark barrier on this map, rest looks good", "lets make the 3 crystals as breakable alters then" (2026-11-27, its encounter through the Eden mod) | Its encounter without the barrier (its script's TerrainFill, now read); the paralogue's barrier lifted when its crystals break; the three crystals altars, breakable in the paralogue (each leaving its pedestal), pedestals in the encounter (`crystal_altars`). TerrainFill also opens The Ancestor's barriers whole and Fell Xenologue 5's encounter's two wall runs |
| Engage | Fell Xenologue 5, The Fell Heir (`fe17-e005`, and its encounter) | "lets just have the various ruin tiles into bricks and the rubble stays rubble, also 25-4 is a staircase, all staircases are not down staircases on this map" (2026-11-27, its encounter through the Eden mod) | Its walls the scene builds of brick models (the game's plain structures, 建造物, which a ruin's names matched) its walls' blocks, not ruins, and its rubble rubble wherever it lies, none a ruin's walls (`BRICK_WALLS`, `plainRubble`); its stairs all staircases, none going down (`NO_STAIRWELLS`), and (25, 4), miasma over the middle of its bottom flight, the stairs under the miasma's badge (Chapter 19's (9, 19) the same) |
| Engage | Fell Xenologue 6, Seven Bracelets (`fe17-e006`) | "most of the ground tiles are actually stone. we can replace the 3x3 ground structures with the sigils from the early games", then "lets get the pebbles to match the background correctly" (2026-11-27, through the Eden mod: its map with Budding Talent's skirmish units) | Its ground stone as its scene paves it (the rock models its battle map hides left out, checked against its photos): its islands' paving stone slabs, its plaza's small pavers in their lighter stone, the rest broken earth, colours off the photos (`STONE_GROUND`); its trees and rubble on the ground round them; its seven Fell sigils Thracia 776's sigil pattern |
| Engage | Tempest Trials, final stage, maps 1 to 6 (`fe17-c000-1-1` to `fe17-c000-6-1`) | Each "matches" (2026-11-27, one at a time through the Eden mod, the encounter running the map's own battle script, whose MapDispos takes its islands and bridges away: the photo run had shown the whole field for all six) | Nothing to change: each map's grid already its own, as its opening leaves it |
| Engage | Tempest Trial, Verdant Plain, map 4 (`fe17-c001-4-1`) | "it matches, tho the only time we should have a round stone is when its a pushable one, all other single stone tiles should be stone rubble or the multi tiles for large ones", "this is for all maps in all games" (2026-11-27, through the Eden mod, the encounter running its own battle script) | Every game's lone rocks and stones a heap of a few stones, the round boulder only for rocks units push (Awakening's Chapter 9 and its skirmish, the Hot-Spring Scramble, Conquest 24 and Engage's lone outcrops redrawn; Awakening and Fates watched again) |

## The look-over's checks (2026-11-26)

What the look-over's fixes read from the files and code but couldn't play: each is in the apps as the files say it, to check in the
game when the chapter comes up.

| Game | Where | What to check |
| --- | --- | --- |
| Shadow Dragon and the Blade of Light | Chapter 16's villages | Whether a first recruit who has died still blocks the other village (3:$8D6D passes over a record whose +0x12 is 0xFF) |
| Shadow Dragon and the Blade of Light | The enemy-phase recruits (Minerva, Catria, Palla, Est) | That a recruit that attacks fights before it joins (traced in code) |
| Mystery of the Emblem | Book 1 Chapter 3, Navarre | His HP after Caeda's talk: the swap copies max HP too, so likely 19/19, not "out of 20" (the Roster's note and its test's override) |
| Genealogy | Chapter 9, Altena | With Finn dead, Leif's talk with Altena isn't offered (read from the opening script only) |
| Genealogy | Chapter 2, Chulainn | Whether he joins right after the arena win or at the next castle entry |
| Genealogy | Chapter 6, Iuchar and Iucharba | That the second brother's talk is gone once the first has joined (one shared flag) |
| The Blazing Blade | Cog of Destiny | The timing of its area-held reinforcements, pass by pass |
| The Blazing Blade | Hector's 31x, Karla | What happens when one of the duel's two falls |
| The Sacred Stones | Ephraim's Chapter 15 | Whether the chapter is lost if Eirika falls (unconfirmed, as before) |
| New Mystery | Chapter 1, Gordin or Draug | That a deployment slot with flag 0x80 brings its unit in (answer Yes at Prologue III and look for Gordin) |
| Awakening | Paralogue 10, Severa | Whether she walks to Holland from the start (her AI) or only after Chrom's or Cordelia's talk (the wiki) |

## The second audit's checks (2026-11-29)

What the audit's findings couldn't settle from the files and code; each stays in the apps as it is until the user looks in the game.

| Game | Where | What to check |
| --- | --- | --- |
| Shadow Dragon and the Blade of Light | A Ballistician | Whether a ballista ever attacks twice: Serenes Forest says never, but the follow-up check (15:$CB04) reads only attack speed (the user: "we can check this later") |
| Gaiden | The Dragon Tower's Falchion and Gradivus chests (rooms 40, 36) | Which army reaches them, and from which chapter (the user hasn't played that far: "mark this to check later") |
| Mystery of the Emblem | Fortify, Silence, Aum, Unlock, Thief, Watch, Again | Their ranges: the game works them out in each staff's own code (range code 0); the app shows Serenes Forest's until then |
| Genealogy | A Meteor, Bolting, Blizzard or Fenrir foe (Chapters 5, 8, the Final Chapter) | Whether its wielder ever moves: the reach display draws only its 3-10 ring ($87:BA0B), the Mov routine has no check ($84:9D61) |
| Genealogy | Chapter 7 and 8's home castle | Whether it sells the Second generation's own copies besides the recruits' (Ch.7 Iron Sword, two Iron Blades, Slim Sword, Slim Lance; Ch.8 with Hawk: his Lightning and the shop's) |
| Genealogy | Chapter 7, Leif | Whether he joins with an Iron Sword (instance 2 has no holder the files show) |
| The Blazing Blade | Victory or Death (Eliwood 30, Hector 32), the village at (12, 21) | Whether it can still be visited for Set's Litany: the opening lays rubble over it (map change 1) but sets no flag (data-raw/fe7/README.md) |
| The Blazing Blade | A dropping foe holding two usable items | Whether it drops the one before its last once it has used the last (the AI moves the item it uses to the first slot, 0x080352E2): if so, list both drops |
| The Blazing Blade | Lyn's Chapter 7, its first turn | Nils's level: the opening loads him at Lv 3 (0x08CC69C0); the wikis say Lv 1 (the user: "lets check this") |
| Radiant Dawn | A Smite between two partners | Whether Smite gives 2 support points and Shove 1: break at main.dol 0x8004725c and read r30+0xc (0x14 = Smite's 2); the app shows one row of 1 (the user: "we can check") |
| Radiant Dawn (Roster) | Changes of army: Micaiah's group in Part 3 Ch.6 and Ch.13, the three Part 4 armies, Jill's and Zihark's talk-back chapters | Whether the Roster's 'In your army' lists match the game (the user: "we can check this") |

The Navarre row above: the second audit read the swap in the code ($87:87F0, $87:881D), so the Roster now says 19/19.
