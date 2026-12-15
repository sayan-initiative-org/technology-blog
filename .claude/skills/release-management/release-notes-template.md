# Release vX.Y.Z — YYYY-MM-DD

## Highlights (user-facing)
- <What users can now do> (#issue)

## Changes
### Features
### Fixes
### Performance / internal

## Operational notes
| Item | Detail |
|---|---|
| Migrations | <names>; expand/contract step; expected duration |
| Feature flags | `ff_x`: dev ON / staging ON / prod OFF |
| New config / secrets | |
| Dependencies upgraded | |

## Risks and monitoring
What could go wrong, which dashboard/alert to watch for the first hour.

## Rollback
1. `helm -n app-prod rollback app <revision>` (revision before this release: <n>)
2. Flags to turn off:
3. Data considerations:

## Included issues
#…
