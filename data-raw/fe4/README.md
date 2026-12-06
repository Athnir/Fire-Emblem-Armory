# Genealogy of the Holy War (FE4) game files

Read from the user's own cartridge image: `Fire Emblem - Seisen no Keifu (J).smc` (SNES, Japanese, HiROM, 4 MB, no copier
header, CRC32 DC0D8CF9). The image stays on the user's PC (default path in `scripts/fe4_rom.py`, or set `FE4_ROM`) and is never
committed; only data built from it is. Read the clean file only, never a fan-translated one.

The SNES address `$XX:YYYY` is file offset `(XX & 0x3F) * 0x10000 + YYYY`. Data is little-endian. The fuller breakdown (text
encoding, classes, movement costs, what isn't found yet) is in `FE Games\notes\FE4 Genealogy - notes.md`, next to the ROM.

## Items: pointer table 0x3E9D0

One u16 per item id (0x00-0x88), an offset counted from 0x3E9D0 itself. Weapons and staves are 19 bytes:

| Offset | Field |
| --- | --- |
| +0 | Item id |
| +1 | Kind: 0 weapon, 1 staff, 2 ring |
| +2 | Uses |
| +3 | Price (u16; 65535 = not for sale) |
| +5 | Holy weapon id (0 = not a holy weapon) |
| +6 | Staff effect id |
| +7 | Rank: 0 A, 1 B, 2 C, 0xFF holy |
| +8 | Skills it grants while equipped ($87:A280): 0x01 Steal, 0x08 Miracle, 0x10 Critical, 0x20 Renewal, 0x40 Paragon (the patch's names) |
| +0xA | Type: 0 sword, 1 lance, 2 axe, 3 bow, 4 staff, 5 fire, 6 thunder, 7 wind, 8 light, 9 dark |
| +0xB | Mt (255 on Hell) |
| +0xC, +0xD | Hit, Wt |
| +0xE, +0xF | Range, min and max |
| +0x10 | Effective against: 0x01 horseback, 0x02 fliers (every bow), 0x08 armour |
| +0x11, +0x12 | Special effect and its argument: 1 a spell from 2 tiles away (its item id), 2 drains HP and the spell, 3 drains HP, 4 brave, 5 siege (can't be countered), 6 status (4 silence, 5 sleep, 6 berserk), 7 halves the foe's attack (Loptous), 8 negates it (Naga), 9 Hel, 0x0A women only |

Rings are 10 bytes (ids 0x6A-0x79) and aren't in the weapon list: they're the Items tab's (`build-fe4-items.py` ->
`src/data/fe4/fe4Items.ts`, the game's only items that are neither weapons nor staves). A ring works from anywhere in its holder's
items: its +5 (1-7) picks a stat, which `$84:F1E8` turns into a bit of the unit's ring mask (+0x0A, set by `$84:97CD` as the ring is
taken, cleared by `$84:97E5` as it goes), and each stat's routine adds 5 for its bit once the base is held at 30 (`$84:9B2B` Str,
`$84:9B86` Mag, `$84:9BE1` Skl, `$84:9C3C` Spd, `$84:9CA8` Def, `$84:9D14` Mdef), the Move routine 3 for the Leg Ring's (`$84:9D71`); one
bit a stat, so a second ring of a kind adds nothing. Its +8 and +9 are skill bits (`$87:A2EF`, the table at `$87:A280`): +8 0x01 Steal,
0x08 Miracle, 0x10 Critical, 0x20 Renewal, 0x40 Paragon; +9 0x01 Recover, 0x02 Bargain, 0x04 Return, 0x08 Pursuit, 0x10 Canto (the
patch's names). The Recover Ring is Travant's alone in Chapter 5 (a foe's: Steal takes gold only), so the tab marks it foe-only.

## English names: `scripts/fe4_names.py`

Every English name is Lil' Nordion's (1.01, the translation patch Serenes Forest hosts): items, classes, characters, castles,
chapter titles (its turn record, $69:9192: "Prologue: Birth of a Holy Knight" ... "Endgame: End of the Holy War"), terrain (its drawn
terrain window) and skills (its spellings, checked in its text). The patch zip sits next to the ROM
(`Documents\FE Games\Lil-Nordion 1.01.zip`, or set `FE4_PATCH`); `scripts/bps.py` applies it in memory to the clean ROM (it checks
both checksums) and only its name tables are read. Nothing patched is written or committed; every number still comes from the
clean ROM.

- The patch keeps the ROM's pointer tables and moves the strings to bank $50: items at $8D:9402 (by item id), classes at $8D:9892
  (by class id), playable characters at $8D:920D (by the character record's name index, 63 names). Text: A-Z from 0x10, a-z from
  0x2A, 0xBF space, 0x44-0x49 `. , ? ! ' -`, 0x89 á, 0x9B ó, 0x9E ö, 0xA3 ü.
- Castles: the patch's labels at $50:4A00; `PLACES` pairs each with the ROM's kana name (the ROM's own place-name list), and the
  build checks each spelling is in the patch.
- Bosses and other foes have no name table in either version. They're named from Serenes' boss and NPC tables (see Units), then
  spelt as the patch's dialogue spells them: the official name or Serenes' own where the dialogue uses it (in the patch's
  capitalisation: DiMaggio), or `BOSS_SPELLINGS` in the maps generator, each read in context ("You and Gerald are in charge",
  "Banba! Fódla! Ériu!", "My apologies, Canut, but I'd like you to take charge of defending the castle") and checked to be in the
  text the game shows. Names the dialogue never uses stay Serenes'.
- **Only the text the game shows counts** (`fe4_names.shown`): the patch keeps older drafts of much of its script beside the text it
  uses, and no pointer leads to them: Chapter 7's scene reads "Aed's fallen... Fort Mergen... Javarro" ($62:6E45, pointed to by the
  scene's `14` command at file 0x328B8F), its draft "Yied's fallen... Fort Melgen... Jabarro" ($63:FA54, nothing points there). So
  the page has Javarro, Raisa, Eliot, Pisear, Canut, Mousa, Díthorba, Fódla and Ériu, not the drafts' Jabarro, Liza, Elliot, Pizare,
  Kanatz, Musar, Dithorba, Fotla and Eriu (and Serenes' Vampa and Juda are the shown Banba and "Bishop Judas"). A string is shown
  when one of the patch's own pointers leads to its first byte: a 3-byte value into its banks in bytes it changed in the original
  4 MB (the scenes' text commands 0x0C and 0x14, the death quotes' table at $8E:F67A) or in its code bank $50 (the epilogue's
  pointers at $50:9010); values in bytes it left alone are the clean ROM's code and art and match only by chance. A string runs from
  a 0x01 that ends the one before (after `[08]`, `[02]`, `00 1D xx` and the like); a 0x01 is no end as a control code's operand:
  `00 3F` takes two (a portrait, 0x1B8 in Fisher's scene), `00 82` three (the map tour's camera on a unit: Sigurd's `01 00`), `00 12`
  and `00 86` one. What's left unshown is drafts of shown lines, some reworded since (the drafts' "Alster", "Blume", "Johan").
- Accented letters keep ISO-8859-1's order: capitals 0x56 below it (0x6B Á, 0x73 É), small letters 0x58 below (0x89 á, 0x95 í,
  0x97 ï, 0x9B ó, 0x9E ö), ü at 0xA3 (÷ left out).

## `scripts/build-fe4-items.py` -> `src/data/fe4/fe4Weapons.ts`

Read from the ROM alone (no network): the item table, the holy weapons' records and the code that uses them.

- **Left out:** rings, items with no uses (the broken stubs and drained tomes a weapon becomes, and the Charm and Thief Staves no one
  has) and the ballistae's arches (uses 255: Ballisticians never move, Mov 0 and movement type 13). The weapon page lists only what
  something gives or a foe carries (`fe4Listed.ts`), so the Silence Edge, which nothing has, isn't shown.
- **Holy weapons:** the records at $83:89E3, 16 bytes per holy id (the item's +5, 1-13): +0 the weapon type, +1 the weapon itself (the
  build checks it), +2..+9 the blood's growth bonuses, +10..+15 Str, Mag, Skl, Spd, Def and Res while it's equipped ($84:A6B6, through
  the offsets at $83:89C9). Holy ids past 13 aren't records ($84:A6CC): the Def and Res routines add 7 for the Safeguard (0x0E) and the
  Barrier Blade (0x0F) themselves ($84:9C8B, $84:9CF7). Rank 0xFF goes to $84:F66E, which allows the weapon only to a unit with its
  Major blood (the record's +1 is the weapon) and some rank in its type; the Valkyrie Staff, holy id 0, is record 11's. Selling refuses
  rank 0xFF ($84:B2DF), so a holy weapon has no price on the page.
- **Effectiveness:** $84:E27F sets the crit rate to 100 when the weapon's +0x10 bits meet the defender's class bits ($83:8016: 0x01 15
  mounted classes, 0x02 pegasi and every wyvern, 0x08 the armours, Baron and Emperor), and a crit doubles the whole attack (Mt + Str or
  Mag) before Def or Res comes off ($84:E6A9-E6C3). No crit lands on a defender with Nihil (skill 0x0E, $84:E699).
- **Effects:** a magic sword from 2 tiles away is swapped for its spell whole ($84:DB25): Mt, Hit, Wt and type are the spell's, Mag
  against Res, in the magic triangle. A status sword, after a hit, has a (30 - the foe's Res)% chance ($84:E8C0-E8CE). Brave doubles
  the strikes ($84:E2FD). A siege weapon can't be countered ($84:D9CF clears the target's weapon); that its user can't move after is
  in no effect-5 check read (unconfirmed, so not said: the reach display draws only the 3-10 ring for a unit holding one, $87:BA0B, and
  the Mov routine has no check, $84:9D61; on the user's in-game list, data-raw/final-pass.md). A status sword's chance, 30 - Mdef, is
  worked out as a 16-bit number ($84:E8C7) and compared unsigned with the 0-99 roll ($84:EF9C), so past 30 Mdef it always lands (base
  stats stop at 30; holy weapon and ring bonuses go on top, $84:9CED). The drain handler for effects 2 and 3 ($84:EC80, by the table at
  $84:E49F) skips the defender's Pavise roll ($84:E5ED) the plain, magic sword and status sword handlers make, and Hel's ($84:E904)
  skips it and the crit roll. The weapon page calls the sixth stat Mdef, as the game does (the user's call, 2026-11-29). In the Final
  Chapter, scene 0x195 (army 5's phase after Friege is seized, flag 2) calls $86:C6A2 (scene op 0x45): Julia (unit 0x2B) with no
  weapon she can attack with ($84:FE8F) is given instance 94, a Lightning ($84:F1F0). Talk triggers 0x15 and 0x16 take a child and its
  substitute as one ($86:8864, $86:9C95), so their gifts name both. Loptous halves the foe's attack unless it wields Naga ($84:DAF0-DB21); Hel
  sets HP to 1 ($84:E904); the Lands Sword and Nosferatu drain ($84:EC80); the Prayer Sword is women's ($84:A3E5 = 1, $84:F61E).
  Weapons give skills only while equipped ($87:A2EF, $84:F42A). The skill names are the patch's spellings, checked in its text.
- **Staves:** $87:E86A heals 10 + the caster's Mag (Heal, Physic, Fortify), twice that (Mend), or 80 (Recover: no unit has more HP).
  Status staves land when the caster's Mag beats the target's Res, with no roll ($84:EE51). A cast earns price / uses / 20 + 10
  experience, at most 100 ($84:F99D). The Valkyrie Staff's range is 0-0: it's used in the home castle.
- **Repairs and kills:** repairing costs price x uses spent / uses ($87:E25D), halved with Bargain like a price ($84:B295, $84:B3C3).
  Each copy counts its kills (+5, up to 100: $87:E13D, $87:E163); from 50, a playable unit's weapon (kind < 2, $84:9461) gives crit
  Skl + kills - 50, Critical or not ($84:FD98), as the weapon page says.

## Chapter maps: `scripts/build-fe4-maps.py` -> `src/data/fe4/fe4Maps.ts`, `fe4Terrain.ts`

The ROM keeps maps compressed with the game's own routine ($80:AA02, an LZ and run-length scheme that also unpacks graphics). It was
found by tracing a chapter load in Mesen 2 (`--testrunner` with a Lua script that presses buttons to reach the Prologue, then logs
which ROM and work-RAM addresses the load touches). `scripts/fe4_cpu.py` is a small 65816 interpreter that runs that routine on the
ROM, so the generator reads the data itself; its output was checked byte for byte against Mesen's work RAM. `scripts/fe4_asm.py`
disassembles the program code.

- **Chapter records:** twelve 3-byte pointers at $88:9FC3 (file 0x89FC3) lead to 27-byte records (Prologue, Chapters 1-10, the Final
  Chapter). A record holds: +0 the compressed map, +3 the metatile graphics, +6 the tile graphics, +21 the width and +23 the height
  (each in units of 16 tiles), +24 the compressed terrain table. Chapters 2 and 8 share Chapter 0's graphics, and the Final Chapter
  shares Chapter 5's.
- **Map:** 64 x 64 u16, one per 16 x 16 tile. The low 10 bits index a metatile; the higher bits are flags not read yet. The Prologue
  uses only its first 32 rows (the rest repeat one tile). The terrain table is one byte per metatile.
- **The playable grid** is inside a one-tile border: every movement search starts at $86:AE80, which fills columns 0 and 63 and the top
  and bottom rows (row 31 in the Prologue) with 0xFF, so no unit stands there. The page shows the 62 x 62 grid inside it (the
  Prologue's 62 x 30): X = x and Y = H - 1 - y from the game's 0-based x and y (H = 64, the Prologue's 32). A joiner who walks in
  from the border is shown entering from the edge tile it steps onto.
- **Map changes:** the chapter data's second u16 (its pointer at $86:C760, read by $81:B4A6) leads to 7-byte entries
  `[u16 chapter][flag][x][y][u16 patch]`, the patch `[w][h]` and w x h metatiles (0x8000: left as it is). Event command 0x5C
  ($86:9435 -> $86:C575) puts every entry whose flag is set; what sets the flag says when (the Prologue's bridge goes on turn 1's
  enemy phase and comes back; ramparts open as groups arrive). An opening that sets flags and runs 0x5C makes its changes before
  the battle (Chapter 7 starts with six gates on its plain and road, which flag 0x37 takes away).
- **Razed villages** (said in each village's note, never previewed: the user's call): a foe on a village's door raids 500 gold ($84:CF33); $87:F030 redraws the village by stage (gold - 1) / 500
  from the patches at $87:F0A4 (four variants, the village's id & 3, nine stages each). At the last stage five of its six tiles are
  Ruins (terrain 19: a plain's costs, Avo 0) and at 0 gold only the door is redrawn ($87:F096, still a Village). Each village has a
  change showing it emptied.
- **Castles and villages are entered from one tile:** after a move $84:C983 sets the unit's location only when it stands on the
  location's entrance, (x + rec[6], y + rec[7]) from the kind's record at $87:F453: a castle's gate two rows below its tile (all 59
  castles have it there), a village's own (bottom-middle) tile. Visits ($84:CDD6) and raids ($84:CF0F) read it. So the seize
  objective is the castle's gate, and a village is one object, on its door.
- **Terrain ids**, named as Lil' Nordion's terrain window draws them: the patch replaces the game's own names ($84:8EFB, Shift-JIS
  through $83:837B) with pictures (`JSL $51:0800`): per id 16 bytes at $50:3000 (+0 the width in tiles) and the name drawn at
  $58:0000 + id x 0x200, 2bpp (colour 2 the letters' ink, 3 their outline). `fe4_names.terrain_names()` checks the list against the
  drawing: each name cut at the columns with no ink, every letter one shape wherever it's drawn, letters that touch read as the
  two side by side. 0 Peak, 1 Thicket, 2 Cliff, 3 Plain, 4 Forest, 5 Sea, 6 River, 7 Mountain, 8 Desert, 9 Castle, 10 Fort, 11 House,
  12 Gate, 13 Rampart, 14 Sand, 15 Bridge, 16 Swamp, 17 Gate (Chapter 7's opening only), 18 Village, 19 Ruins (a razed village's),
  20 Depository, 21 Ruins, 22 Church, 23 Temple, 24 Bragi Tower, 25 Road. Ids 10, 11, 16, 20, 21 and 23 are on no map. Where a code
  joins several names, each map says which tiles have which (`tileNames`).
- **Codes:** by how the game plays them. The river is waded by pirates at the sea's cost (`tg`, as Thracia's); the castle gate is
  where a castle is entered (`o0`, its own code); terrain 17 has a plain's numbers and nothing else, so it's plain; Bragi Tower is a
  peak's (fliers only); Ruins are `tm`.
- **Costs:** $83:987D, 15 movement types x 26 ids (0x80 = no entry); fifteen types fall into eleven columns. A table cost c costs
  the c-th entry of $86:A91A in tenths of a move ([7, 10, 20, 30, 40, 50, 60, 70], read by $86:A8C5; a unit's move is Mov x 10 + 1,
  $84:9D61), so the 0 that road and bridge hold for walkers is 0.7. Avoid is the signed byte at 0x39A25 + id ($83:9A25, the walkers' table); fliers use the
  table at $83:9A3F (picked by the class record's +0x1B through $83:9A21), 0 for every id but the Temple's, so a tile only fliers
  enter (Peak, Cliff, Bragi Tower) gives no one any Avoid.
- **Classes:** the class table starts at $83:8FC5 (pointers at $83:8F35, through $87:A49D), a byte past where the reader counts its
  31-byte slots, so its offsets are one more than they look: bases at +1, the movement type at +0x1A ($87:A689), the Avoid table at
  +0x1B ($87:A6A1). The page's class examples pair the movement type with Serenes' rows, in the ROM's order.
- **Church:** a unit standing on one is healed to full as the turn starts ($84:B094): your units pay 5 gold per HP and heal as far as
  their gold goes (it needs 5, $84:B0F0); other armies pay nothing. Castle healing ($84:AFC9's chain) isn't traced.
- **No Def from terrain:** the battle reads the tile only for Avoid ($84:D843 -> $84:FD4C); Def and Res come from $84:9E23 and
  $84:9E73 with no terrain term.

Unconfirmed: what the map's high bits mean beyond the AI's lock regions (bits 10-15).

## Units: `scripts/build-fe4-maps.py`

- **Unit lists:** 57 u16 offsets at $81:C000 (file 0x1C000) lead to lists of 8-byte records, each list ended by 0xFFFF:
  `[unit id u16][x][y][flag][group][army][order]`, with x counted from the left and y from the top (tile (1, 1) is the bottom left
  in the app, inside the border: X = x, Y = H - 1 - y). Checked: placed on the maps, 1,168 of 1,232 generic foes stand on tiles their class can
  enter, and the rest are bosses on the Castle defence tile and ballistae.
- **Which chapter a list belongs to:** each chapter's opening loads its first lists (`4A nn` in the opening script, or in a scene
  it runs). The build reads them from the scripts and checks them against what the game was seen loading (`OPENING_LISTS`, from
  `python scripts/fe4_mesen.py lists 0 11`, which forces each chapter through the chapter number at $7E:0D6A). A chapter owns its
  opening lists and every list up to the next chapter's first; the others arrive later (see Events).
- **Chapter scripts:** every chapter has an 8-byte header `[chapter u16][opening script][event table]` (3-byte pointers; the opening
  script follows the header; found by scanning for that shape). `scripts/fe4_cpu.py` can step through a script with the interpreter's
  own skip entry ($86:83F0), which every command handler answers by moving past its operands. `4B [army] [def]` creates an army
  ($84:BBD2; one that already exists is made anew: the Final Chapter makes army 1 again for Arion's men) and `4D [relation] [a] [b]`
  sets how two armies stand, both ways round ($84:C1A5): relation 1 is hostile, 2 friendly, 3 neutral (it clears both bits,
  $84:C1DD). A unit's army is its record's byte 6. The opening sets the first armies; an army a later event creates takes that event's
  own `4D` (neutral if none), and the build carries the relations through the turn and flag blocks in the table's order, so each
  arriving list is drawn as its army stands when it comes (Chapter 5's Travant: made neutral in the block before his wyverns land).
- **The unit id** indexes the character table (u16 count*2 at 0x3AE00-ish: `0x38000 + [0x38002]`, then u16 offsets from there, id 1 upward).
  Four kinds, by their first byte: 3 is a generic foe (13 bytes: id, previous id, class at +5, level at +7, three item ids at +10),
  0 and 2 are named characters (38 bytes: class at +9, level at +10; 0 are the ones you recruit, 2 the named foes and NPCs), 1 is
  the second generation's children (12 bytes, 17 of them). Item ids are the weapon table's.
- **Names:** playable characters (kind 0, and kind 1: the second generation's children, name index at +5) by the patch's name
  table. The game keeps no name for anyone else: its name table ($8D:920D) covers the 63 playable characters, and the text code
  that prints a name holds the index under 0x3F ($91:8D56). So a foe is named from Serenes Forest's boss and NPC tables, by what
  the game ties to a unit:
  - the opening narration's pointer at it (`82 nn [unit u16] 00` after the name: Chapter 1's Kinbois is unit 0x48, not Genoa's
    leader 0x5C);
  - its class and level matching a row, when it's a leader (flag 1, 254 or 255), a named record (kind 2), a castle's holder, a unit
    with its own battle quote (trigger 0x0D [0][talker][FFFF][unit]) or one a scripted talk names;
  - where more units fit than names: the flagged leaders, then the one with its own battle quote (Chapter 2's Eliot, 0x66; the
    other Level 15 Duke Knight has none), then the one holding a castle;
  - a named record or talk partner whose level isn't Serenes' takes the chapter's one row of its class left (Eldigan: a Level 25
    Paladin in Chapter 3, 23 on Serenes; Chapter 10's Polemarch).
  Everyone else is their class. The match uses Serenes' class names (kept from its class table); the page shows the patch's.
  Where several bosses share a class and level (Chapter 5's two Level 30 Barons), the one carrying an item Serenes' item table
  lists for a name takes it (Lombard's Helswath); the Final Chapter's three Dark Bishops and three Falcon Knights carry the same
  items and have a battle quote each, so they keep a shared name.
- **Skulls:** every castle a foe holds (the unit on its castle tile, the home castle aside) gives its holder the skull, named or
  not ("Holds Genoa"): the user's call, as Genealogy is won by seizing. A playable character never has one.
- **Children and substitutes:** the game's table at $86:9CA5 gives, from unit id 0x19 on, the id each counts as in a talk check
  ($86:9C95): the children (0x32-0x3F) map to the 14 substitutes the scripts place when a child doesn't exist.
- **Your army:** the units the opening places on your side (its walks, 0x50 tiles and army-0 records) are the forced ones; the rest
  start in the home castle, the lord's start where the opening doesn't place the lord. Not read yet: the named characters' holy
  blood. Gerald is the Level 20 Axe Fighter on Evans' castle tile, as Serenes lists (the dialogue leaves him Evans to hold).

## Events: `scripts/fe4_events.py`, used by `scripts/build-fe4-maps.py`

- **Chapter header:** `[chapter u16][opening script][event table]` (3-byte pointers), found by its self-reference.
- **Event table:** commands of the event interpreter ($86:83D8). First, pairs of `[condition][action]` up to `20 66 66`. A condition
  is `[opcode][flag][args]`; each opcode stands for a trigger kind the game raises with its values ($0EBC, then $0EBD-$0EC3; found at
  each `STA $0EBC`): 0x02 an army seizes a castle (army, location), 0x04 / 0x15 / 0x16 a talk (from, to; 0xFFFF anyone), 0x07 a unit
  enters a castle (unit, location), 0x0A a unit visits a village or castle, 0x0B a unit reaches an area (unit, x1 y1 x2 y2), 0x0C a
  unit stops within n tiles of another (unit, unit, n; both answer the raised kind 3, its check at $86:8A2F), 0x0D a battle between
  two units, 0x0F a unit is defeated, 0x1E a unit wins an arena match (fighter, castle, opponent: kind 0x1C, raised at $84:B5C3 after
  a win; its handler $86:8BEF). The flag byte: 0xFF none; below 0x80 the entry fires once and sets that flag;
  0x80 + n needs flag n. Once one entry fires the rest are skipped.
- **Blocks** after `20 66 66`: `21 turn phase a b` (0xFF any; the phase is an army's number) opens a block closed by `25 66 66`;
  `29 n` (flag set), `2A n` (clear), `2C ... FF` (all set), `2D ... FF` (any set) open one closed by `2E 66 66`; `27 n` sets a flag
  and `28 n` clears one ($86:99D6, $86:9A13). In an opening, `46 [unit u16]` opens a block (closed by `2E 66 66`) it leaves unless
  the unit is in play (found in the unit table, $84:84B4) with its status bit 0x200 clear ($86:909B): Chapter 9's `46 1D00 46 2200`
  (Leif and Finn).
- **Actions:** `30 [flag] [u16 n]` runs scene n (3-byte pointers at $8F:E8BF, 562 scenes); `31` / `32` show text.
- **Scenes** run on their own interpreter ($91:A5E2, handlers at $91:A50A). `FD` ends a step, `FFFF` the scene; 0x01 ends, 0x02
  jumps, 0x03-0x06 jump conditionally, 0x4B sets a flag of the chapter (`4B [chapter] [flag]`: `4B 00 16` in the Prologue) and 0x4C
  clears one ($91:CBA2: Chapter 9's `4C 09 2A`). Scene opcodes 0x4A and 0x4D run one event command inline:
  `4A nn` loads unit list nn, `49 id` puts a unit on the map, `53 id army` moves a unit to an army (army 0: it joins you),
  `61 id location` puts a unit inside a castle ($86:9559 -> $84:CCB4: Chapter 9's Altena withdraws into Thracia),
  `57` / `58 [unit] [instance]` hands over an item. Command lengths come from running each handler on `scripts/fe4_cpu.py`
  (calls into other banks stepped over, the four move slots at $7E:17C4 read as free); the walk follows jumps. Every scene the
  tables use walks to its end. Two event commands step past fewer bytes in their skip entry than when run (0x34; 0x5F when its
  fifth operand byte is 0x0B), which the walker corrects.
- **Item instances:** the game tracks every physical item; scripts hand out instance numbers, counted from 1, whose item type is
  the byte at 0x3F489 + n - 1 (140 of them). Checked against Serenes' item-locations page: the Prologue's village gives the Speed
  Ring, Chapter 2's the Bargain Ring and Armour Cutter (the patch's Bargain Bracelet and Ironbane Sword).
- **Chapter data** (3-byte pointers at $86:C760, `fe4_events.chapter_data`): u16 offsets in its bank to the locations (+0), the
  map changes (+2), the arena's opponents (+4, read by $81:B4C5) and the talk table (+6, $81:B4E4); 0 where a chapter has none.
- **Locations:** each chapter's data leads to its castles and villages: `[id][name][kind][x][y]`, kind
  0 a castle (on the castle tile; location 0 is your home castle), 2 a village. A village holds 5000 gold (the per-kind record at
  $87:F453, which also gives the village's footprint, x - 1 to x + 1 and the row above, and the entrance: its own tile).
- **The talk table** (`fe4_events.talk_table`): 8-byte entries `[u16 chapter][flag][u16 talker][u16 target][type]` up to 0xFFFF,
  which $87:9E42 checks when a unit stands beside another: Talk is offered while the entry's flag (the chapter's) is clear
  ($86:8294), talker 0xFFFF being anyone; type 1 also needs the talker to hold 10,000 gold ($87:9EDC: Beowolf). Each entry shares its
  flag with the event trigger that answers the talk, which sets it as it fires, so the talk closes once held (checked for every
  chapter: the build asserts it). Chapter 4 has no table. A talk with no entry (its trigger's flag 0xFF) is offered only through a
  one-off link the scripts set with event commands 0x68-0x6A ($87:9EE7: Julia and Seliph in Chapter 6). So:
  - **a talk the opening closes** (`27 f`) opens with whatever clears f again: the opening itself under `46` checks (Chapter 9:
    Leif's talk with Altena only if Leif and Finn are both in your army as the chapter starts), or an event later (`4C` in a scene,
    `28` in a block: Chapter 1's Ayra once Genoa is seized, scene 0x23; Chapter 9's Seliph and Altena once Travant is defeated after
    Leif's talk, scene 0x14D at the start of Thracia's phase; the Final Chapter's Julia once Manfroy is defeated). The page says it
    after the talker ("Recruit: talk with Sigurd, once you seize Genoa").
  - **talks that share a flag close together**: Chapter 6's four (Larcei or Creidne, with Iuchar or Iucharba) all wait on flag 0x1D,
    which either brother's talk sets (`16 [1D] 2900 3100`, `16 [1D] 2900 1E00`), so only one brother joins; the other's talk is never
    offered again. His join scene (0xDE, 0xDF) makes his army your ally and the other brother's army, and Danann's, hostile to it
    (`4D 01 03 02` / `4D 01 02 03`); nothing else brings either brother in, in any chapter. The page says so on each, and each
    one's items count as either-or ("Carried by Iuchar or Iucharba on joining, whichever joins").
- **The arena** (`fe4_events.arena`): two lists of opponents' unit ids up to 0xFFFF, the first for a unit fighting with a weapon whose
  minimum range is under 2, the second for 2 or more ($87:A082, the range from the item's +0x0E through $87:E543): of the copies a unit
  of yours can own, only bows. A unit's n-th match is entry n (its count at $84:96A0, 0-6: seven matches), and an opponent already in
  play gives way to the entry after it ($84:84B4). Chapter 2's first list ends with Chulainn, seventh, then the Forester who takes his
  place once he's in play; the second has a Sniper there. A win raises trigger kind 0x1C: Chapter 2's `1E [1A] FFFF FFFF 0900` sets
  flag 0x1A, whose block's once-only castle triggers (`07 [17] FFFF castle`) put him in your army in whichever castle the winner
  enters (scenes 0x4F, 0x5D-0x60): "Chulainn joins your army once one of your units beats him in the arena: he's the seventh and
  last match for a unit fighting with anything but a bow." No other chapter's lists hold a recruit. Not read: the arena's prizes.
- **What the page says:** each later group's arrival (the block or trigger whose scene loads it, its flags traced back to what sets
  them: a seize, a talk, a defeat, another group's arrival, a unit reaching an area, whose rectangle is drawn), a phase named by how
  its army stands at that point; the castle whose seizing runs the chapter's ending scene (event command 0x78) as the win, and any
  other scene that ends the chapter ("The chapter also ends after Sigurd talks to Ida"); castles, villages and their items; hidden
  finds (area triggers that hand over an item); talks that give items or recruit; who joins and when (`49` in turn blocks, `53` on
  a block or trigger). Units of an army hostile to yours are a group; friendly ones arrive green, neutral ones yellow (they neither
  fight you nor help you), and each unit says when its army turns (a `4D` for it in a later event of the same creation of the army).
- **A scene that ends the chapter** (0x78) only stages its scene: the units it loads or places are its cast, no group on the map,
  and the flags it sets cause nothing on the battle map. A unit a scene places and removes again (0x65) is a cast too (Chapter 8's
  Julius).
- **Talks:** a talk that does something is on the unit talked to (and on the talker when it's someone else's unit): when it opens
  (the talk table, above), who joins, for how much gold (Beowolf's scene takes 10,000 from the talker with `55 FFFF 2710`), what's
  handed over, an army that turns (`4D`), who withdraws into a castle (`61`), who leaves the map, the chapter ending. 0x15 takes the
  talker's child or substitute as one ($86:8828), 0x16 both sides ($86:8876), so a talk's words name both ("when Larcei or Creidne
  talks to Iuchar"). A talk between two of your own units stays a note.
- **Departures:** event commands 0x65 and 0x66 take a unit off the map (its own defeat, a scene's cast and an ending aside: a
  block's reaches only the units on the map by then, a trigger's any); trigger 0x1A (A fights B: kind 0x18, raised as a battle
  starts at $84:B981) running command 0x74 withdraws A ("Withdraws after a battle").
- **Lose conditions** (the lord defeated, or the home castle seized): the code has both. A player unit the game marks as the lord
  ($84:A358 = 1) dying ends the game ($81:B0A0-B0AC, reason 0: scenes 0x22E/0x230), and so does army 0 losing its castle
  ($84:BCEC-BCF3, reason 1: scenes 0x22F/0x231).
- A trigger's action can set a flag itself (`27 n`): Chapter 5's ambush waits on Sigurd talking to Ida.
- **`4F [list] [n] [id u16] [id u16]`** loads and places a list, swapping the first unit id for the second when the game's check on n
  holds: Chapter 8's list 40 (Asaello, or Febail) on turn 3 and the refugees' list 39 (Hawk, or Ced). The child is drawn, the
  substitute (the list's own record) their stand-in.
- **Where units are put:** scene op 0x24 walks a unit `[unit u16][mode][x1][y1][x2][y2]...`, mode 1 walking it onto the map from
  off it (Chapter 8's Ishtar on turn 5, one of the army whose phase she comes in); the inline event command 0x50 sets its
  tile `[unit u16][FF][x][y]` ((0, 0): none given); a unit in a list loaded with the scene on your side (army 0) stands where its
  record says. Joiners are the playable units a block's scene puts on the map (event command 0x49), walking in from where 0x24
  starts them; the starting units are those the opening places (the rest start in the home castle). A child and the substitute the
  game places when the child wasn't born share a tile: the child is drawn, the substitute is their stand-in (the map's stand-in
  toggle), and their items are one line ("Carried by Larcei or Creidne on joining"). The second generation's openings also move
  Sigurd's id, which is left out from Chapter 6 on. A unit one event places more than once (alternative scenes: Chulainn out of
  whichever castle) has no one tile, so it isn't drawn.

## Looters and the AI (traced so far; not on the maps yet)

- **The raid** is AI action 5: the action handlers' table at $86:B315 (dispatched by $86:B307 from $0879) sends 5 to $86:B38F, which
  calls the raid ($84:CF0F). The planner writes 5 at $86:BA23 ($86:B9E8: a target location of kind 2, a village not yet razed, whose
  entrance becomes the goal), and $86:B9E8 is AI mode 2 in the behaviour table at $86:B1E6 (indexed by the mode, $7E:201A).
- **The modes** come from each unit's AI script: an interpreter at $87:CD12 reads commands from $0E90 (bank $0E92) until 0xFF through a
  36-entry table at $87:CD38; commands set the mode ($7E:201A) and its goal. Mode 2 is set by command 8 (a village named in the script)
  and by command 24 ($87:D190, the nearest village not yet razed), which also runs before the script for a unit whose AI flags
  ($7E:2000) have bit 0x08, set at $87:D87A for a unit of the acting army whose status has bits 0x200 and 0x100. The scripts come from
  the tables at $87:DAB0 and $87:DC74 by the script id at $7E:2006.
- **Not yet read:** which units' scripts raid (the placement records don't say: their flag byte is 0, 1, 254 or 255 and their group
  byte isn't the mode), so no unit has a looter badge yet; army orders (event command 0x5F); and the AI lock regions (the map words'
  bits 10-15, regions 1-6, opened by event 0x71 and closed by 0x72: $86:988A -> $81:B43F; the AI's searches skip a closed region's
  tiles, $87:AFB6, $87:B8FE, while your units' don't).
- **Not checked yet:** each map's enemy count against an outside source.

## True hit

One roll, read in the game's code: the hit routine ($84:E564) takes the attacker's accuracy less the defender's avoid, clamps it to
0-100 and calls $84:EF9C once, which draws one number 0-99 from the random table ($80:A73A) and hits when it's lower. Skill activations
use the same roll. So the displayed hit is the true hit (`hitSystem: '1rn'`), with two exceptions the page names (`hitNote`): a
defender's Miracle at 10 HP or less adds 10 x (11 - HP) avoid in the roll ($84:E575-E5B2) but not to the displayed hit ($84:DA53),
and a Luna or Sol activation skips the roll and hits ($84:E564).

## Weapon triangle and leadership: `scripts/build-fe4-bonuses.py` -> `src/data/fe4/fe4Bonuses.ts`

The game has no support levels, so it has no Supports tab (the user's call: what stands in for them belongs to a unit, so the Unit
Planner). The weapon triangle tab shows the triangle and leadership. All of it is read from the battle code (addresses in the script):
units of the same army within 3 tiles give +10 hit and avoid for each one with Charm (skill 0x0C: Lachesis, its only holder in
Serenes' base-stats page, has that bit alone at +0x1C of her record), +10 for a lover, and the commander's leadership by stars
(0, 0, 10, 20, 30, 40). The bonus loop skips only units of an army hostile to the commander's ($84:DB9F, through $84:C15F), so
allied and neutral armies' units in reach count, and every army's commander (unit flag 0x100, $84:D990) gets their own. The weapon triangle gives the advantaged side +20 hit and avoid. Accuracy itself is
weapon Hit + 2 x Skl; avoid is terrain + Luck + 2 x attack speed ($84:FD00, $84:FD4C). Not read yet: the critical bonuses Serenes
lists for an adjacent lover or sibling (+20 crit).

## Where items turn up: `src/data/fe4/fe4ItemSources.ts` (from `scripts/build-fe4-maps.py`)

Each item's sources by chapter, for the weapon page and the spoiler block (a weapon is listed from the first chapter it turns up in):
- **Shop:** the home castle's location record ends in a pointer to its stock, item instances up to 0xFF (`shop_stock`). Checked
  against every "Vendor" entry on Serenes' item-locations page. Chapters 0, 5 and 11 have none. One line, "Sold at the home castle",
  with how many copies the chapter's list holds (`limited`): the game sells copies, one each. The second generation's lists offer
  first-generation copies too, some a unit may still hold (IN-GAME CHECK: whether a held copy is for sale).
- **Generations:** the weapon page groups its rows by generation (Chapter 6 starts the second afresh), so a line reads "Sold at the
  home castle (First generation): ..." and a child's own copy, shared with their substitute, is one line ("Carried by Larcei or Creidne
  on joining"). Inheritance and the pawn shop only move copies that already exist, so they add no sources.
- **Drops and what foes carry:** a foe's record holds two carried item *types* and one dropped item *instance*: at +10 in a
  generic record (kind 3), at +0x23 in a named one (kind 2). Every drop matches Serenes' list (Philip's Return Ring, Jacoban's
  Thunder Sword, Hilda's Bolganone, Ishtar's Life Ring...). Every unit of an army hostile to yours counts, generic or named, and so
  does one of an allied or neutral army that later turns on yours (it can be fought then). A foe standing on the map at the start
  counts in its chapter, one that arrives mid-chapter from the next (`drop-later`, `foe-later`). A unit the scripts take off the map
  on turn 1 that none of your starting tiles is within the longest move (+0x10 of a class record) plus 2 of gives nothing: the
  Prologue's Gandolf leaves on its enemy phase about 40 tiles away, so his Skill Ring is his Chapter 1 drop.
- **Foe-only:** the player only ever owns one of the 140 instances; a foe holds types, and Steal takes only gold ($84:EAD9). So a
  weapon type no instance has never reaches you: Gungnir, Helswath, Valflame, Meteor, Mjölnir, Bolting, Blizzard, Jörmungandr,
  Fenrir, Hel and Loptous (`fe4Listed.ts` marks them). What a foe carries is only said for these (`foe`, `foe-later`).
- **Visits, castles, hidden finds:** the scenes behind the event triggers (`57` / `58` hand an instance to a unit), in their chapter.
- **Talks and events:** a talk's gift (`talk-later`), and one a block or an end scene hands over (`event-later`), count from the next
  chapter, the last chapter's in it. Blocks give three: Chapter 2's Knight Ring at its end (behind flags whose 0x46 checks aren't
  put into words), Chapter 9's Berserk Staff once Galatia is seized and Charlot has spoken to Hannibal (trigger 0x0C: Charlot
  stops next to him), Chapter 10's Heal Bracelet. A gift behind a flag test (scene op 0x08 [chapter][flag], then 0x03 jumping when
  it's set or 0x04 when it's clear) says the condition: Julia's Aura before Isaach is seized, her Nosferatu after (scene 0x1EA).
- **Kit:** what a playable unit carries when it joins (event command `49` or `53 ... 00`, or a list's record on your side, Arden's
  in the Prologue): item instances at +0x23 in a kind 0 record, +9 in a child's (kind 1), counted once, in the first chapter it
  joins. Those the opening places count there; a recruit a trigger or block brings, from the next chapter (`kit-later`).
  Inherited items aren't modelled: a child's own record is used.
- Not read: the arena's prizes, and whether the pawn shop or inheritance adds sources.

## Map art (`scripts/fe4_art.py`)

Traced in Mesen and read in the code (`$88:9268`, `$88:9305`, `$88:80C9`), checked against Mesen's VRAM, metatile table, map RAM and
palettes in all 12 chapters. The chapter record (pointers at `$88:9FC3`): +0 the map, compressed (a cell's low 10 bits its metatile);
+3 metatiles 0-255, compressed ($800 bytes, to `$7F:0000`), 256-1023 every chapter's at `$D9:5000`; +6 BG tiles 640-767, compressed
($1000 bytes, to VRAM $2800), tiles 0-639 every chapter's at `$D9:0000` (160-191 and 192-255 animated: 32 frames at `$DC:0000`, 16 at
`$DB:0000`); +9 BG palettes 1-7, uncompressed ($E0 bytes, to CGRAM $20; map tiles use 1-5). A metatile is 4 BG map entries in column
order (top left, bottom left, top right, bottom right). No map palette cycles. As a chapter loads, `$87:EF61` draws each castle's owner
shield (blue, red, green or yellow by the owner's relation to your army) and a closed village's door: both on plain ground. The
Prologue and Chapter 2 share tiles and metatiles, as do Chapter 5 and the Final Chapter (whose palette is Chapter 1's); every other
chapter has its own (Chapter 8 doesn't share the Prologue's).

Each map's colours (`fills`): the median of each code's tiles, softened as the Tellius minimaps' are, so Silesse (Chapter 4) is snow
and its peaks snowy; its peaks and cliffs, drawn on wooded slopes, keep the app's rock colour. Plains are `t0` and the ramparts castle
walls (`w0`).
