import { FE11_SUPPORTS } from '../data/fe11/fe11Supports'
import { DsSupports } from './DsSupports'

/** Shadow Dragon's hidden supports (scripts/build-fe11-supports.py): the same routine as New Mystery's, without the Geosphere's crit. */
export function Fe11Supports() {
  return <DsSupports data={FE11_SUPPORTS} />
}
