import { FE10_MAP_SET } from '../data/fe10/fe10MapSet'
import { FE10_WEAPONS } from '../data/fe10/fe10Weapons'
import { fe10ItemSources } from '../data/fe10/fe10ItemSources'
import { Fe10Forge } from './Fe10Forge'
import { TelliusWeapons } from './TelliusWeapons'
import type { TelliusWeaponsConfig } from './TelliusWeapons'

const CONFIG: TelliusWeaponsConfig = {
  weapons: FE10_WEAPONS,
  story: FE10_MAP_SET.story!,
  categories: ['Sword', 'Lance', 'Axe', 'Bow', 'Crossbow', 'Knife', 'Fire', 'Thunder', 'Wind', 'Light', 'Dark', 'Staff', 'Card', 'Strike'],
  /** Against a unit it's effective on, the weapon's Mt triples (main.dol 0x8002f37c: x << 2, minus x). */
  effectiveMultiplier: 3,
  mapSources: fe10ItemSources,
  forge: (w) => <Fe10Forge weapon={w} />,
  // The targets by the classes' attributes (main.dol 0x8012bf70 against class +0xee; the audit, 2026-12-05): SFXC_DRAGON is on the
  // Dracoknight, Dragonmaster and Dragonlord too, SFXC_BEAST only on the transformed beast classes, SFXC_FLY on no wyvern class.
  targetLabels: {
    dragon: 'wyvern riders and transformed dragon laguz',
    beast: 'transformed beast laguz',
    flying: 'pegasus riders, herons and bird laguz (not wyvern riders)',
  },
}

/** Radiant Dawn's weapons, read from the game's own item table. */
export function Fe10Weapons() {
  return <TelliusWeapons config={CONFIG} />
}
