import { useSideStories } from '../logic/sideStories'
import type { ChapterWeapon, WeaponModifier } from './ChapterWeapons'
import { Fe17Refine } from './Fe17Refine'

/** What Engage adds under a weapon's or an item's sources: its Weapon or Item Surge (the Enchanter's command, the Expansion Pass's
 * class: item.xml's AddHelp where AddTarget is 3, the game's own help text), shown while the pass's switch is on, and a weapon's refine
 * table. */
export function Fe17Extra({ weapon: w, engraving, item }: { weapon: ChapterWeapon; engraving?: WeaponModifier; item?: boolean }) {
  const pass = useSideStories()['fe17']
  const surge = (w as ChapterWeapon & { surge?: string }).surge
  return (
    <>
      {pass && surge && !w.foeOnly && (
        <p className="text-neutral-300">
          <span className="text-neutral-500">{item ? 'Item Surge' : 'Weapon Surge'} (an Enchanter's, with the Expansion Pass): </span>
          {surge}
        </p>
      )}
      {!item && <Fe17Refine weapon={w} engraving={engraving} />}
    </>
  )
}
