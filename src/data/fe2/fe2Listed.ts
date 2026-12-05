import type { ChapterWeapon } from '../../components/ChapterWeapons'
import { FE2_ITEM_SOURCES } from './fe2ItemSources'
import { FE2_RULES_FROM } from './fe2RulesFrom'
import { FE2_WEAPONS } from './fe2Weapons'

/**
 * The weapons, shields and rings the weapon page lists: those something in the game hands out or a unit carries. Gaiden has no shops
 * and no stealing; a defeated foe drops what it holds to the unit that beats it (6:$AA4B), so only a weapon nothing gives (Duma's
 * Tentacle, the attack the battle code picks for him) is marked foe-only. A rule about units waits under the spoiler block until
 * they're all yours (`FE2_RULES_FROM`, from the maps' joins: the Javelin's triangle attack).
 */
export const FE2_LISTED: ChapterWeapon[] = FE2_WEAPONS.filter((w) => FE2_ITEM_SOURCES[w.name]?.length).map((w) => {
  const listed = FE2_RULES_FROM[w.name] ? { ...w, rulesFrom: FE2_RULES_FROM[w.name] } : w
  return FE2_ITEM_SOURCES[w.name].every((s) => s.kind.startsWith('foe')) ? { ...listed, foeOnly: true } : listed
})
