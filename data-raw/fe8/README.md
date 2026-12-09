# The Sacred Stones (FE8) game files

Read from the user's own cartridge image: `Fire Emblem - The Sacred Stones (U).gba` (GBA, North American, 16 MB, CRC32 A47246AE). The
image stays on the user's PC (default path in `scripts/gba_rom.py`, or set `FE8_ROM`) and is never committed; only data built from it
is. The game is in English, so every name and title is its own text.

Offsets are file offsets; the game addresses them as 0x08000000 + offset. Data is little-endian. Items, classes, characters, text and
maps are laid out as in The Blazing Blade (`data-raw/fe7/README.md`) and read by the same `scripts/gba_rom.py`. The event engine is a
different one (below). Names for the event commands and for some structures are the FE8 decompilation project's
([FireEmblemUniverse/fireemblem8u](https://github.com/FireEmblemUniverse/fireemblem8u)), used as a map; what the generators rely on was
checked in the ROM's own code at the addresses given.

## Text, items, classes, characters (`scripts/gba_rom.py`)

Text at 0x15D48C, characters at 0x803D30, classes at 0x807110, items at 0x809B10 (206), terrain names at 0x80D374, healing at
0x80C744, the affinity rows at 0x8B05F8: the same formats as The Blazing Blade's.

## Weapons (`scripts/build-gba-items.py` -> `src/data/fe8/fe8Weapons.ts`)

- The item attribute bits and weapon effects are The Blazing Blade's, plus effect 5 (petrifies). The magic swords work as The Blazing
  Blade's (the weapon setup 0x0802A872, half Str and no crits 0x0802ADD2, the target's defence 0x0802AA44, the triangle reading the
  battle's type at 0x0802C7D2); the Wind Sword is 0xA1.
- **Effectiveness triples Mt** (with the triangle's +1 or −1, the attack routine at 0x0802AABC), but **doubles it** for the eight items
  0x3E, 0x85, 0x87, 0x8E, 0x91-0x94 (the legendary weapons: their `effectiveMultiplier`). The Stone tome's attack is set to 0
  (0x0802AB5E).
- Monster weapons (claws, fangs, breath) are their own category (type 11); they're outside the triangle. The Mogalls' eyes and the
  Gorgons' tomes are type 7, dark magic, in the triangle like any dark tome (the table at 0x0859BA90, read at 0x0802C7D0).
- **The audit's marks (2026-12-05)**, all read in the code:
  - **Unsellable** (attribute 0x10: the Rapier, Reginleif, the sacred weapons, Latona, the Dragonstone): the shop's sell check
    (0x080B527C) refuses it, so it has no price and says "Can't be sold".
  - **Locks** (CanUnitUseWeapon 0x08016574, against the class ability): 0x1000 against 0x20000, which the Myrmidons, Swordmasters,
    Assassins, Eirika's Lord and Great Lord (classes 2 and 4, not Ephraim's) and the sword Bonewalker and Wight have; 0x400 against
    0x40000 (the Manaketes, Revenants, Entombed, Baels, Elder Baels, Mauthe Doogs, Gwyllgis, Mogalls, Arch Mogalls, Gorgons, Draco
    Zombies and the Demon King; not the Bonewalkers, Wights, Cyclopes, Tarvos, Maelduins, Gargoyles or Deathgoyles), and a weapon
    with it is usable at once, before the rank check (0x080166C8), so it needs no rank (Wretched Air's A has no effect). The wording
    leaves out the foe-only monster classes of 0x1000 and the final boss of 0x400.
  - **Effectiveness by each list**: the bows' (0x088ADF2A, the Wind Sword's, Alacalibur's and the ballistae's too) names the pegasi,
    the wyverns, the Gargoyle, the Deathgoyle, the Manakete and the Draco Zombie, no other monster; the sacred weapons' (0x088ADF39)
    every monster class, the Manakete and the Phantom; Nidhogg's and the Beacon Bow's (0x088ADEF1) the same with the pegasi and
    wyverns; the Swordslayer's (0x088ADED7) the Myrmidons, Swordmasters, Mercenaries and Heroes.
  - **Eclipse** (effect 3) gets crit 0 (0x0802AE3E); the follow-up check refuses effect 3 and the Stone tome (0x0802AFF6). **No weapon
    EXP** while a magic sword's 0x40 is set (0x0802C108): the Light Brand and the Wind Sword from 2 tiles, the Runesword always. **Stat
    bonuses** come only from the equipped weapon (0x08019150-0x080192A4, through 0x08016B28, which returns weapons alone), so
    Nightmare's Def +5 and Res +5 never apply: its datasheet has no stat line and says so.
  - **The healing staves** by the amount routine (0x08016FB8): Heal and Physic Mag + 10, Mend Mag + 20, Recover 80, Fortify Mag + 10 to
    each target of the area heal (0x0802F196), held at 80, in place of the help text ("Restores all HP" for Fortify). HP is held at
    60 for your units and 120 for foes (0x080181C8).
- **Items the game gives one name** (`gba_rom.SAME_NAME`, read by both generators): the Torch staff (0x56) is "Torch (staff)", apart
  from the one-use Torch (0x70) the Chapter 5 village (0x089F2234) and the vendors give (the staff: the Serafew vendor, Ephraim's
  Chapter 10 village, Eirika's Chapter 10 Priest's drop, L'Arachel's gear); the five-use Chest Key (0x79) is "Chest Key (5 uses)".
- **Hit:** two numbers 0-99, each (16-bit random x 100) >> 16 (0x08000C64), averaged and rounded down, a hit when that's below the hit
  (0x08000CB8, the battle's roll at 0x0802A570): the true hit page's 2RN. Crit is one such number.

## Items (the Items tab: `build-gba-items.py`'s `build_items_fe8` -> `src/data/fe8/fe8Items.ts`)

Every item that isn't a weapon or a staff, by what its code does (the comment over `FE8_BOOSTERS` has each routine):
- **Stat boosters** (use effects 0x10-0x18): the item's bonus list added, held at the class's caps (0x080181C8). **Metis's Tome** sets
  the unit's state bit 0x2000 (0x0802F820): 5 more to every growth, HP to Lck, at each level-up after (0x0802BA8A); Chapter 15's
  misc event gives it on both routes.
- **Promotion items** (the use check 0x080291B0): a class in the item's list (the table at 0x0802921C, by item - 0x64) and Lv 10 or
  more (0x080291F6): the Hero Crest Mercenaries, Myrmidons, Fighters and Journeymen (2); the Knight Crest Cavaliers, Knights and
  Recruits (2); Orion's Bolt Archers; the Elysian Whip Pegasus Knights and Wyvern Riders; the Guiding Ring Priests, Clerics, Mages,
  Monks, Shamans, Troubadours and Pupils (2); the Ocean Seal Brigands, Pirates and Thieves; the Master Seal every class with
  promotions (0x0895DFA4) but the Lords' and the monsters'. The Lunar Brace promotes Eirika (character 1, her Lord, class 2) and the
  Solar Brace Ephraim (0x0F, class 1) at any level. The trainees' classes go by stage, as the Roster names them.
- **Healing**: the Vulnerary 10 HP, the Elixir 80 (the heal amount routine, 0x08016FB8); Pure Water the barrier to 7 (0x0802F468),
  offered while it isn't 7 (0x080290A0); the Torch the light to 4 (0x0802F48C), offered only in fog and while it isn't 4 (0x080290B8);
  the Antitoxin cures poison.
- **No use**: the Fili Shield (the target's items' attributes, ORed: 0x4000 cancels the effectiveness of a weapon whose list is the
  bows' 0x088ADF2A, the bows, ballistae, Wind Sword and Alacalibur, or Nidhogg's and the Beacon Bow's 0x088ADEF1: 0x08016C36); the
  Hoplon Guard (0x8000: the crit routine sets an attacker's crit to 0 against a unit holding it, 0x0802AC90); the Member Card (the
  secret shop checks for it, 0x08083A59); the Silver Card (the buy price routine halves for a unit holding item 0x73, 0x080B5220);
  the gems.
- **Left out**: Gold and the gold items, Dance, the unused 'Dummy' items, the three 60-use Vulneraries and the Juna Fruit, which
  nothing gives.
- **The common items** (the Vulnerary, Elixir, Door Key, Chest Keys, Torch, Antitoxin, Pure Water) are listed only at their shops
  (the world map towns' too), fixed places (chests, villages and hidden spots) and the story's gifts (the user's rule, 2026-12-09:
  `src/logic/commonItems.ts`); no drop, carrier, starting item or random chest. Past 10 lines on the tab otherwise (each a row: all of
  one kind in one route one row; the world map's towns each their own): the Hero Crest (16), the Knight Crest and the Guiding Ring
  (14), Orion's Bolt and the Elysian Whip (11), told to the user.

## Terrain

- FE7's 65 terrain ids. Terrain 35 is a gate with 30 Avoid where terrain 11 has 20, so it has its own code, `bv` (FE7's two gates are
  the same). Houses and inns are `ot`, as in FE6 and FE7.
- 14 movement types (`MOVE_NAMES` in the maps generator). The Gorgon Eggs have no movement row at all and never move, so they're no
  movement type.

- **Barrels and bones** (terrain 57 and 58) work as cliffs do (fliers only) but are codes of their own (`o1`, `o2`), drawn as
  themselves; a cliff (38) is its map's own colour (`fills.wb`), darker where the art's is within reach of ground units walk on.
- **Ground by map** (`scripts/gba_ground.py`, shared by the three GBA games): plain (1), road (2), floor (23), flat (42), glacier
  (47) and deck (62) have the same stats but are codes of their own (`t0`, `tl`, `t1`, `t7`, `t6`, `t3`), and each map gives its own
  colour for its ground and water codes (`fills`): the blend of the five colours its tiles' pixels show most in the chapter's palette
  (a pixel of colour 0 shows bank 0's colour 0), water its blue pixels' average, softened (saturation × 0.75, value × 0.85); water
  within 40 (RGB) of the map's plains is drawn stronger and lighter or darker away from them (The Sacred Stones' River of Regrets: a dry
  yellow riverbed in green grass). Checked against Fire
  Emblem Wiki's screenshot of The Sacred Stones' Chapter 2 (its grass the same teal green, #68c8a0).
- **Buildings drawn whole** (`gba_walls.place_pieces`): each run of village walls (46) and each castle building (44 entered by a
  gate or a throne) is a building, its tiles its pieces by place (`va`-`vi`, `ca`-`ci`: top, middle and front rows, left to
  right), from which sides the building goes on past each; a run three columns per building with an entrance under each middle
  one is several (The Sacred Stones' Chapter 2's two villages). Across the three games villages are mostly 3 x 3 or 3 x 2 and
  castles 3 x 3 or 3 x 2, their entrance or gate in the front's middle.
- **Walls by kind** (`scripts/gba_walls.py`, shared by the three GBA games): the walls no unit enters are drawn by what they are on
  the map, by look at the real art of every wall tile each tileset puts on a map (the chapter record's graphics, palette, tile config
  and map, drawn the way the game builds the map): castle, ruins, temple, sandstone, snow, wood; a roof (34), the void around some maps
  (0, unnamed); a village's houses and walls (46, unnamed) and a ship's sides (61), which fliers cross, have codes of their own. A
  wall (26, 27, 63) takes its tileset's kind, or its chapter's where the chapter's palette makes the same tiles another kind; a
  building of 44 (unnamed, rare: a castle on an outdoor map) takes its entrance's kind, a gate or throne a castle's, a village, house
  or shop a village's, through the village's 46 around it. Only snags stay plain walls (fallen trees until broken).
  The Sacred Stones' tilesets (+4): 1, 14, 24, 46, 60, 80, 121 castle (the outdoor sets' walls and the castle halls), 66 sandstone
  (Scorched Sand), 95 temple (the Final Chapter), 108 ruins (Lagdou, Ephraim's Chapter 10), 136 ruins (the Tower of Valni); Chapter 14
  (Jehanna's Hall, tileset 60) sandstone.

## Chapters: 0x8B0890, 0x94 bytes each (`scripts/build-fe8-maps.py`)

- +0 the internal name ("L00", "E09", "I10x", "T01", "R01"); +8 the map; +0xB map changes; +0xC the fog vision (the map's `vision`: what the army sees from its starting tiles); +0x14 / +0x15 the
  difficulty level changes (nibbles: Easy's, Hard's, Normal's; below); +0x70 the title (text id, no chapter number); +0x74 the event
  data; +0x88 the goal; +0x8E the character to protect. The +0xD preparations flag is 0 in every chapter: the openings call the
  preparations screen themselves.
- Entries 0-9 are the shared chapters (5 is Ephraim's Chapter 5x, played between 5 and 6, entry 6); 10-22 and 61 Eirika's route
  (61 "Creeping Darkness" is her Chapter 11), 23-35 and 62 Ephraim's (62 "Phantom Ship" is his 11); 21 / 22 and 34 / 35 the two parts of
  the Final Chapter; 36-43 the Tower of Valni's floors; 46-55 the Lagdou Ruins'. The order is the end scripts' (each one's "go to
  chapter", 0x2A); the Chapter 11 maps come in through the world map. 56 (Castle Frelia, after Chapter 1) and 57 (Melkaen Coast) hold no
  battle of the story; 58-60 and 63-78 are empty or the world map's.
- **Difficulty:** as an enemy whose character id is above 0x3B is made, it loses the chapter's Easy or Normal number of levels, or gains
  its Hard number, its stats grown or shrunk with them (0x0800F80A -> 0x080180CC). Named characters (ids 0x01-0x3B) and the Gorgon Egg
  classes (0x34, 0x62) keep theirs. The maps give each generic foe's level on Normal, with Easy's and Hard's beside it. Hard is the play
  state's bit 0x40; bit 5 of its byte 0x42 picks the other two nibbles: clear, +0x14's low one, set, +0x15's. The new-game menu
  (0x080A9250, its choices top to bottom: Easy, Normal, Hard) sets that bit for its second and third choices through 0x08030CF4, so
  the clear one is Easy's.
- **Hard's growth the level doesn't show:** the game levels a unit that isn't yours, where its record's byte 3 has bit 0 set (0x08017C8C),
  from its class's growths in HP, Str, Skl, Spd, Def, Res and Lck (0x08017FC4); a generic in a promoted class (character above 0x3F, no
  boss: 0x08017C36 levels the others another way) gets 19 extra levels' worth on Hard, 9 on Easy and Normal (0x08037B44). The maps
  that have one say so on Hard. A random monster's class is picked as it's made, so the Tower's and the Ruins' say nothing.

## Events (`scripts/fe8_events.py`)

The event data has 20 pointers: turn, talk, location and misc events; four lists for selection and tutorial events; traps, and the
extra traps on Hard; your army's deploy tiles on Normal and on Hard (the same group in every chapter); three choices of your army and
three of the enemies for a skirmish on the chapter's map; the opening and ending scenes.

- **Map changes** (the chapter record's +0xB; `scripts/gba_doors.py`): 0x2720 makes one, 0x2721 undoes it (0xFFFF: the one at the
  tile in s11), counted only while the chapter's own map is loaded (0x25 loads a scene's map). A door (type 8) opens the change
  under its tile. The opening's are made before the battle: Chapter 2's razed village, Chapter 8's flooded path, Ephraim's Chapter
  11's phantom ship (put down after the map reloads, 0x25 0x3E); a change only beside a village (its 0 tiles) doesn't close it,
  so Eirika's Chapter 9 keeps its Dragonshield village. Rooms under their roofs (Eirika's Chapter 14) are closed until a door
  opens them.
- **Turns' changes, in turn order** (`gba_doors.in_turn_order`): a change a turn's script makes (`turn` on it) is made on the map
  as the turns before left it, its patch the tiles it changes from that, so the app steps through the map's states. An undo of a
  change an earlier script made puts the map's own tiles back over its rectangle: Ephraim's Chapter 11's turn 2 undoes the
  opening's ship (change 0) and draws it alongside yours (change 1), its turn 3 lowers the gangplanks (2), its turn 5 sails
  L'Arachel's ship in (3), Dozla and L'Arachel arriving on its deck.
- **Cracked walls and snags** (0x0802E3D2): as The Blazing Blade's, the wall HP at the chapter record's +0x2C, a snag 20.
- **Traps** (the event data's traps, and the extra traps on Hard; loader 0x08037840, the record The Blazing Blade's): 1 a ballista;
  4 a fire tile (0x0802E314, 10 damage: the decompilation's fire tile applies -10); 5 a gas vent (0x0802E330: facing, and a 3); 7
  an arrow launcher (0x0802E350: a column, its countdown and interval, and a 10); 8, 9 and 11 other traps; 12 a Gorgon egg's
  hatching (0x08037928, Chapter 18's 24 eggs, which are on the map as units). The countdown runs down once a turn (0x0802E9A8) and
  the trap goes off when it runs out, then reloads from its interval (0x0802E9D0). Ruins 9's Hard list adds 20 fire tiles. Not
  traced: which phase a countdown ticks on, what a gas vent's gas and an arrow launcher's arrows do. The arrow launcher's case in
  the loader runs on into the egg's (no break), with its own bytes: what that makes wasn't traced either.
- **End scenes:** a script that goes to a chapter (0x2A) stages the end; whoever it places (Chapter 4's Eirika, Seth, L'Arachel, Dozla
  and Rennac; Lyon in Chapter 18 and the Final) is that scene's cast, so the maps leave it out.
- **Defeat quotes** (0x089ECD4C, read at 0x0808472C; `scripts/gba_bosses.py`): 12 bytes, character (u16), route, chapter (0xFF any), the
  flag the death sets (u16), text, event. 31 set flag 2, each in its own chapter, which names the map's boss: Beran (not Selena) in
  Ephraim's Chapter 10, Aias (not the Pablo who arrives) in Eirika's 13, a Cyclops in Ephraim's 12 (a "defeat the boss" map:
  Caellach passes through). A seize map has none; its tie goes to the unit on the seize tile (Morva over Riev in Chapter 20).
- **Army names:** 'Monster' (27 characters), 'Enemy' (103) and Chapter 5's 'Bandit' are shared by characters without portraits, so their
  units go by class, bosses too (the Tower's and the Ruins' bosses: an Entombed, a Gorgon, a Draco Zombie).
- **Event lists:** entries as long as their type says (the game's own table at 0x089E84F4: check routine, size in words), ended by a 0
  type. 1 a flag is set; 2 a turn (from byte 8 to byte 9, 0xFF every turn; the phase at +0xA: 0 yours, 0x40 the other army's, 0x80 the
  enemy's; no difficulty condition: the scripts check that); 3 a talk (+0xC: 0 always, 3 once the flag at +0xE is set); 4 a talk with a
  check routine; 5 a tile (command 0x10 a house, 0x11 seize, 0x20 a village's gate); 6 a village (0x10); 7 a chest (the item at +4,
  gold as item 0x77 with the amount in the high half); 8 a door; 10 a shop (0x16 armory, 0x17 vendor, 0x18 secret shop, which checks for
  a Member Card, 0x08083A59); 11 an area; 14 a check routine; 15 / 16 one flag set and another clear. An event runs only while its own
  flag (+2) is clear, so one whose flag the opening sets waits for the event that clears it (Chapter 4's Revenants: an area).
- **Scripts:** a command is a u16 (the command in the high byte, its length in u16s in bits 4-7, a variant in bits 0-3; 0x0800CED0,
  handlers at 0x08591B28); slots s0-s13 hold values, checks answer in s12, branches compare two slots, labels are searched from the
  script's start. The commands followed are listed at the top of `fe8_events.py`.
- **Units:** 20-byte records (character, class, leader, level / side / auto-level, the tile with three flags, the REDA steps the unit
  walks once loaded, items, AI). Bit 12 of the tile makes a random monster in the record's place (0x08017ACC: its class, level and items
  are picked then); bit 13 makes it drop its last item (0x08017CC4: unit state 0x1000); bit 14 lets the loader leave it out at random
  (0x0800F914). The loader leaves out your characters who have died unless the load says otherwise (0x0800F528).
- **A chapter's start:** the opening scene (cutscenes load other chapters' maps, 0x25, and clear everyone afterwards, 0x34 variants
  A-C); where it calls the preparations screen (0x3E), your army goes to the deploy group's tiles (after the lord's, its characters are
  placeholders), and the units of yours the opening places after the screen stay where it leaves them, forced (Tana in Ephraim's
  Chapter 9; Eirika, Innes and Saleh in Ephraim's 15, 0x089FC890). Then every turn-1 event on your phase runs. A forced unit the
  difficulties place apart says which (Chapter 3 has no preparations, and Easy's opening moves Neimi: CHECK.7, then MOVE at
  0x089F12E0).
- **Who an opening brings:** its loads for your side, but not a load's variant 1 (0x2C's low nibble; the cutscenes', as the Roster's
  join finder reads it: Ewan, Cormag and Myrrh in the routes' Chapters 10 and 11), nor a unit the same run deletes (0x34 variants
  13-15, ClearUnit 0x080177F4) without placing it again (Chapter 19's 'Rausten' Knight, struck down in its opening scene), nor a
  character an army's name stands for. An end scene's load made while it has another map up (0x25) still makes the unit yours (Knoll
  at the end of Ephraim's Chapter 14, 0x089FC414 on map 0x46): what it carries counts from the next chapter.
- **Rewards on a condition:** an end scene is played twice, once as things stand and once with everyone it asks about alive and every
  unit of the other army left; what only the second gives is said with the condition read from its checks (the characters whose death
  loses it, each tried dead in turn; how many of the other army it needs left). Chapter 6's Orion's Bolt, Ephraim's Chapter 10's Knight
  Crest, Chapter 17's Rescue, Chapter 19's Light Brand.
- **The drop** is the foe's last item when it falls (0x0803292E, through 0x08018D34: items[count - 1]). The AI moves the item it uses
  to the first slot (EquipUnitItemSlot 0x08016BC0, called at 0x0803A0CA and 0x0803A332), so a dropping foe whose last item is a
  weapon or staff it can use (its character's or class's rank in it) drops the item before it once it has used the last: Chapter
  15's Berserker its Dragon Axe once it has thrown its Hand Axe, Ephraim's Chapter 14 Bishop its Sleep after Shine, Eirika's
  Chapter 15 Troubadour, Eirika's Chapter 14 Priest and Ephraim's Chapter 15 Troubadour their Sleep or Berserk after Mend (Fire
  Emblem Wiki lists exactly these). A line says so ("Dropped by a foe Berserker, once it has used its Hand Axe"), and the unit's note.
- **A gift to a unit the script checks**: an end script that asks whether its unit is alive (0x33 variant 2) and gives the gift to
  another otherwise says so: Eirika's Chapter 14, Audhulma and Excalibur to Joshua, else to Eirika (0x089F5FB8).
- **Chests under roofs**: a location event on a tile no unit enters is left out only where every one of the chapter's map changes
  leaves it a wall (Tower of Valni 1's armory and vendor at (0, 17) and (1, 17)); Eirika's Chapter 14's six chests stand on roof
  tiles (terrain 34) its doors' changes lift (Hammerne, Dragonspear, Spear, Energy Ring, Guiding Ring, 10,000 gold).
- **Buried items** (Chapter 15's desert): area events that call a shared script (0x089EE61C): a Thief or a Rogue always finds the item,
  anyone else when a random number from 0 to 99 is at most their Luck; only your units (0x089EE1B8).
- **The Tower of Valni and the Lagdou Ruins** are mostly random monsters: shown where they stand, as "Random monster".
- **When their floors open** (the user's note on the audit: the actual unlocks): every visit starts on floor 1 (the node's chapter,
  +4 / +5: 0x24, 0x2E; 0x080BB5B0), and each floor's end asks "Proceed to next floor?" (0x089EE920; text 0x8FD): yes goes on (0x2A
  variant 3), no back to the world map. A Tower floor's end first checks a flag (0x089EE8F0, the flag in s2): until it's set, the army
  goes back to the world map without asking. The story's end scripts set them on both routes: 0x71 at Chapter 9's end, 0x72 at 10's,
  0x73 at 11's, 0x74 at 12's, 0x75 at 13's, 0x76 at 14's (0x089F6190, just before it goes to Chapter 15), 0x77 at 15's; floor N's end
  checks 0x70 + N. So floor 2 opens once Chapter 9 is cleared, a floor a chapter, floor 7 once Chapter 14 is (Fire Emblem Wiki: 15)
  and floor 8 once Chapter 15 is. The Ruins' floors check nothing. When the two nodes appear isn't read (the world map's own
  scripts): Fire Emblem Wiki's, the Tower once Chapter 8 is cleared, the Ruins once Chapter 19 is. Each floor says so in its notes,
  and its `opensAfter` opens it under the spoiler block.
- **Random chests** (the Tower's floors 5 and 6, the Ruins' 3, 4, 5, 7, 8 and 10): location events of type 5 with the chest command
  0x14, whose pointer is a u16 list, the item in the low byte and its chance in the high byte, summing to 100, ended by 0; the
  chest opener rolls 0-99 against the running total (0x08084246). Lines "Sometimes in a chest (40%)", marked random.
- **The random monsters' items** (LoadUnit 0x08017AC4): the record's class (+1) is a pool (0x08078324: 12 bytes at 0x088D2060, five
  classes and their weights), its level the record's give or take 2 (0x080782EC, weights at 0x088D2058, held at 1-20). Its two items
  come from its class's record (0x08078350: 0x20 bytes at 0x088D2440 up to class 0xFF: the class; five first-item sets, five second-item
  sets; their weights; each set's row of item chances at 0x088D22C7), each set five items at 0x088D21C8. A weighted pick is a random
  0-99 against the running total (0x080782A8): none where the weights fall short; a second set of 0 is none. It drops its second item
  unless it has none or its first is a poison weapon (0x08017B28-0x08017B4C). Every item a monster of the pool may drop is a line
  "Potential drop from a repeatable map" (the user's words) on its floor or skirmish, marked random; the Final Chapter's every-turn
  monsters' are "Potential drop from a random monster". A skirmish's short name is "Skirmish", so a row names the skirmishes once.
- **The postgame's recruits**: once the game is complete (the play state's +0x14 bit 4), a routine (0x08037D68) walks a table
  (0x080D8018: a flag, then a one-unit group) and loads each unit whose flag is set, with its items (LoadUnit), unless it's already
  yours. Six flags come from the floors' end scripts (0x089EE184, set while the play state's +0x14 bit 0x20 is, after the story):
  Caellach Tower 3 (0x67), Orson Tower 6 (0x69), Ismaire Tower 8 (0x6E), Glen Ruins 5 (0x68), Valter Ruins 7 (0x6A), Fado Ruins 10
  (0x6D). No script sets the other four, so their conditions are Serenes Forest's: Riev (0x6B) 200 foes in one run of the Ruins,
  Hayden (0x6C) of the Tower, Selena (0x6F) the Tower's 8th floor three times, Lyon (0x70) the Ruins' 10th three times. Their gear
  (the Wind Sword, Naglfar and the rest) is a line on the floor, `afterStory`: under the block it counts from the story's last chapter.

## The world map (`world_map_shops` in `scripts/build-fe8-maps.py`)

29 nodes of 0x20 bytes at 0x2060B0 (the decompilation's `GMapNodeData`): the chapter played there on Eirika's and Ephraim's routes (+4,
+5), u16 item lists for an armory, a vendor and a secret shop (+0xC, +0x10, +0x14), the name (+0x1C). A town's shops are a source from
the chapter after its own, on each route that passes through it, for the rest of the game (kind `town-shop-later`).

- **Skirmishes** (`skirmish_maps`): the world map's monsters fight at a node whose chapter's event data has line-ups (+0x30, +0x34,
  +0x38 your deploy tiles; +0x3C, +0x40, +0x44 the enemies): Za'ha Woods, Adlas Plains, Teraz Plateau, Hamill Canyon, Bethroen,
  Za'albul Marsh, Narube River and Neleras Peak (a chapter, and line-ups, on each route) and Melkaen Coast (chapter 57, a map no story
  chapter uses). One index the world map keeps (0x03005280 + 0xC9, by its +0xCC) picks both the deploy tiles (0x08083348) and the
  enemies (0x080833B0), so each line-up is a map of its own. In a skirmish 0x080BD068 gives 2 (the node's battle isn't its story's):
  no village, chest, door or shop event runs (0x080840C4 skips them); fog comes half the time, vision 3 (0x08030E54); and one
  opening and one ending play at every location in place of the chapter's (0x089FFC30 for +0x48, 0x080153FC; 0x089FFD64 for +0x4C,
  0x080832A8). The opening (`skirmish_setup`) queues each location's chapter with a script and calls a lookup (0x089FFC0C) that
  runs this chapter's: it calls 0x089EE84C with five weights on the queue (50, 25, 15, 5, 5), which picks a share by them from a
  random 0-99 (0, 40, 60, 80 or 100%) for the unit loader (0x2B variant 1), then queues the map changes to make. Back in the
  opening, 0x27 with 0xFFFD makes the queued changes in order (0x0800F2D4) and 0x2C variant 3 loads the line-up: of its units with
  bit 14 it places (their number × the share + 50) / 100, picked at random (0x0800F914), so a line-up's other units always come
  (three at most locations; Melkaen Coast's seven; Neleras Peak's 15, and all 37 of its first). The changes made are the
  destroying ones, which the story never makes for houses and shops (`destroyed`): villages, houses, shops and the arena to Ruins
  (terrain 37), snags to bridges, doors open; a village's closed gate, under its ruins, isn't made (Chapter 4's 0-2 of 0-5, 7's 0
  of 0-1, 24's 0-3, 6 and 7, 26's 0, 1 and 4; all of 11's and 17's / 30's). Hamill Canyon, Neleras Peak and Melkaen Coast have no changes; Neleras Peak's script also turns the fog off
  (0x29 with 0). The ending only sets s2 to a chapter for 0x2A. They're side maps, listed after the Tower and the Ruins, and the
  story chapter played on the same map says so. Each opens with its location (the chapter played there cleared; at the route's
  end where the route plays no chapter there, Melkaen Coast's on both; when the world map starts sending monsters isn't read). The
  other chapter records past the story (56, 58-60, 63-78) are scene maps, mostly one screen (15 by 10).

- **A recruit for gold:** a talk that calls the shared script at 0x089EEAAC with a character in s3 and a price in s4 offers that
  character for gold: it asks, compares your gold (0x19 variant 8) with the price, makes the character yours (0x34 variant 2) and
  takes the price (0x37 variant 2, 0x080105F8). Rennac in Chapter 14: free with L'Arachel, 9,980 gold with Eirika or Ephraim (s4 =
  0x26FC).
- **When gifts and gear count** (the weapon page's spoiler block): an end scene's gift is yours from the next chapter (kind
  `event-later`), as are a talk's gift mid-battle (`talk-later`) and what a foe a talk recruits carries (`kit-later`); an opening's
  gift (`gift`) from its own chapter. The Prologue's opening gives Eirika her Rapier (0x37 in the script at 0x089EF060), so it's hers
  on both routes; on Easy the opening makes the tutorial's script the chapter's tutorial step (0x0B variant 1, 0x08083DD8) and ends,
  and the tutorial's scripts reach the same script, so Easy has Normal's gift (hands_to_tutorial).
- **Groups and when they come** (`gba_maps.one_per_arrival`, shared with the other two games): what one event places on each
  difficulty is one group, a unit only some difficulties have marked; the same units on the same tiles from events of their own are
  one group whose time lists each, per difficulty ('Turns 4, 6 and 8'); groups that come at the same moment, set off the same way, are
  one; the same units placed twice at once stay two. An area is checked after each unit's action (0x08084330, from your units' and the
  AI's code) against that unit's tile alone (0x08083AA4); its script may call SIDE_CHECK (0x089EE1B8: the acting unit's side, 0x33
  variant 5, against s2) or CHAR_CHECK (0x089EE19C: its character, 0x2E variant 1) and otherwise clear its own flag: one of your
  units, or one character (Eirika in Chapter 1), else a unit of any army. Command 0x02's variant bit 3 sets, its low bits pick a
  script's own bits (0) or event flags (1): only variants 1 and 9 touch flags (0x0800D670). A flag's group names the events that set
  it (calls followed); an event waiting on no flag whose script checks that a character is gone (0x33 variant 0) unlocks the Tower's
  floor 7 spawns: 'once the Elder Bael and 3 random monsters are defeated'.
- **Looters and leavers** (`scripts/gba_ai.py`, the same engine in all three games): a unit's second AI byte (record +0x11, copied to
  the unit at 0x0803C266; scripts from 0x085A9138) picks a movement script; command 0x10 goes for the nearest village it can reach
  (terrain 3, 0x24 and 0x37) and, for a unit holding a Chest Key, or a Lockpick with its class's lockpick ability (bit 2), a chest
  (0x21); 0x17 makes for the nearest of the chapter's escape points (0x085A8188 / 0x085A828C: foes', then other armies', per chapter)
  and leaves the map. Second AI byte 0x04 loots, then attacks; 0x05 loots, then leaves; 0x0C only leaves; 0x11 waits a turn, then
  becomes 0x04. A random monster's AI isn't said. A looter gets the torch badge and says what it goes for (only what the map has); one
  that leaves names its exits (`goesTo`, staircases among them); a village names the looters on the map at the start that can raze it.
  A unit the script takes off the map isn't given the AI's exit as well.
- **Stealing and the gem badge** (`gba_maps.mark_steals`): a thief takes only items. Every steal routine tests an item with one
  check, type (item record +7) == 9 (0x08017054): the target list (0x08025BA0, an enemy-army unit, +0xB & 0xC0 == 0x80, whose Speed,
  +0x16, is no higher than the thief's), the Steal menu (0x08024304, which reads the target's items from +0x1E and greys out the rest)
  and the steal itself (0x08024348); never a weapon, staff or monster weapon. A foe holding a rare one it doesn't drop gets the gem
  badge and a "Steal:" line: an item kept for something lasting (its use, item record +0x1E, isn't 0x1E-0x28 or 0x33-0x35: the keys,
  the Lockpick, healing and curing, the Torch) that no armory or vendor sells, the world map towns' included (a secret shop's stock
  still counts as rare). A recruit (Amelia) brings its items along: not marked.

Checked against outside sources in `src/logic/__tests__/fe8.test.ts`: every story map's starting enemy count, per route and difficulty,
against the Fire Emblem Wiki's chapter data (all match but Chapter 5, where the wiki's 16 leaves out Joshua).

Not confirmed:
- Who the defeat condition names: the route's lord, the other twin where the chapter puts them on its map as yours, and the character
  the chapter record says to protect. The game-over check wasn't traced.
- That a world map town's shops open once its chapter is cleared.
- When the Tower's and the Ruins' nodes first appear on the world map (Fire Emblem Wiki's), and the four postgame recruits whose flags
  no script sets (Serenes Forest's).
- Shadowkiller, Bright Lance, Fiendcleaver and Beacon Bow (only a Japanese transfer-data event gives them, Fire Emblem Wiki) and Stone
  Shard and Alacalibur turn up in no shop, chest, random chest, monster table, gift or unit, so they're not listed.
