# Bawwab brand

**Bawwab (بوّاب)** means *gatekeeper*. Every cryptographic operation passes the gate, which
allows, denies or audits it according to a regulator profile.

## The mark
- **Pointed arch:** the gate, drawn from Arabic architecture. The bottom is open, because a
  gate lets the right things through.
- **Keyhole:** the policy. Its colour is the decision.
- **Gold dot:** the dot of **ب**, the first letter of بوّاب.

![mark](../../assets/brand/bawwab-mark.svg)

## Files (`assets/brand/`)

| File | Use |
|---|---|
| `bawwab-mark.svg`, `-mono`, `-reverse` | Icon alone: colour, single colour, on navy |
| `bawwab-horizontal.svg`, `-reverse`, `-mono` | Main lockup: README headers, docs, slides |
| `bawwab-horizontal-ar.svg` | Arabic-first (RTL) lockup |
| `bawwab-stacked.svg` | Square spaces, title slides |
| `bawwab-app-icon.svg`, `favicon.svg` | Apps, browser tabs, GitHub org avatar |
| `bawwab-state-{allow,deny,audit}.svg` | Dashboards, audit UI, status badges |
| `badge-{bawwab-provider,bawwabctl,bawwab-auditd,bawwab-agent}.svg` | One per component, for repo and docs headers |
| `social-preview.svg` | GitHub social preview (1280×640) |

All text is converted to paths, so the files render without the fonts installed.
Regenerate with `tools/brand/build.py`, which needs `fonttools` and `uharfbuzz`.

## Colour

| Role | Hex |
|---|---|
| Ink (primary, navy) | `#0F2A43` |
| Allow / accent (emerald) | `#12A37F` |
| ب dot / premium (gold) | `#C8A24A` |
| Deny (red) | `#D2453B` |
| Audit (amber) | `#E3A21A` |
| Paper | `#F6F4EE` |

Red and amber are used **only** for decision states, never as decoration.

## Type
- **Latin:** Noto Sans Bold (OFL).
- **Arabic:** Droid Arabic Kufi Bold (Apache-2.0). Kufi is the geometric Arabic script and
  matches the arch.

## Rules
- **Clear space:** at least the width of the keyhole circle on every side.
- **Minimum size:** 24 px high for the mark; 120 px wide for the horizontal lockup.
- **Below 24 px,** use `favicon.svg`. At 16 px the ب dot is barely visible, which is
  acceptable there.
- **Don't** recolour the arch with the state colours, add gradients or shadows, or rotate
  the mark.
