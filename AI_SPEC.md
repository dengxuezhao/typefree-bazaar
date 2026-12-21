# TypeFree Theme & Layout AI Authoring Specification (`AI_SPEC.md`)

This document is the authoritative, self-contained machine specification for AI assistants and Coding Agents authoring TypeFree IME visual themes (`typefree.theme.v1`) and custom keyboard layouts (`typefree.layout.v1`).

- **Pure declarative data only**: Never output HTML tags (`<script>`, `<img>`, `<svg>`) or `javascript:` URLs in any string field. Maximum file size is `384 KB`.
- **Decoupled architecture**: Visual themes (`.tftheme.json`) never alter key positions; layouts (`.tflayout.json`) never hardcode colors.
- **Unified cross-platform skin architecture (Mobile + macOS / Windows Desktop)**: Mobile (Android / iOS) and desktop (macOS / Windows) share **ONE** `.tftheme.json` / `.tfpack` format and **ONE** designer skill (`typefree-theme-designer`). Core tokens (`colors`, `darkColors`, `candidate*`, `fontKind`, `candidateStyle`, `candidateCornerDp`, `candidateBorderWidthDp`, `soundPackId`) automatically drive both mobile keyboards and desktop candidate windows, while platform-specific extensions layer cleanly without breaking the other platform: `keyAccents` / 32-key sprite atlas (`keyAtlasImage`, `keyImages`, `overhang*Image`) target mobile, and the optional `desktop` block (`DesktopCandidateThemeSpec`) + `packAssets.desktopBackdropImage` / `desktopBadgeImage` refine macOS & Windows candidate popups.

---

## 1. Visual & Acoustic Theme Schema (`typefree.theme.v1`)

### 1.1 Top-Level Fields

| Field | Type | Required | Allowed Values / Range | Description |
| :--- | :--- | :---: | :--- | :--- |
| `schema` | string | Yes | `"typefree.theme.v1"` or `"typefree.theme.v2"` | Schema identifier (`v1` and `v2` are both accepted seamlessly) |
| `id` | string | Yes | `^[a-z0-9][a-z0-9_-]{2,48}$` | Unique kebab-case or snake_case ID |
| `name` | string | Yes | 2–24 chars | Chinese / primary display name |
| `nameEn` | string | No | 2–36 chars | English display name |
| `author` | string | Yes | 2–32 chars | Creator or studio name |
| `version` | string | Yes | SemVer, e.g. `"1.0.0"` | Theme version |
| `updatedAt` | string | No | `"YYYY-MM-DD"` | Release / update date used for "Recently Updated" market sorting |
| `description` | string | Yes | 4–100 chars | Concise aesthetic & switch description |
| `tags` | string[] | Yes | 1–6 short strings | Filter/search tags (e.g. `["机甲", "段落轴"]`) |
| `shapeKind` | string | Yes | `"rounded"` \| `"chamfered_mecha"` \| `"retro_round"` \| `"pill_capsule"` \| `"pixel_step"` \| `"cat_ear"` \| `"keyless_borderless"` | Vector keycap silhouette |
| `cornerRadiusDp` | float | No | `0.0` .. `22.0` (default `6.5`) | Alpha key corner radius |
| `funcCornerRadiusDp` | float | No | `0.0` .. `22.0` (default `7.5`) | Function key corner radius |
| `bottomRimDp` | float | No | `0.0` .. `4.0` (default `1.25`) | 3D physical keycap bottom shadow rim thickness |
| `borderWidthDp` | float | No | `0.0` .. `2.5` (default `0.65`) | Keycap outline stroke width |
| `pressDepthDp` | float | No | `0.0` .. `3.0` (default `1.0`) | Keypress downward travel distance |
| `cornerSticker` | string | No | `"none"` \| `"paw"` \| `"star"` \| `"mecha_crosshair"` \| `"leaf"` \| `"relic_spiral"` \| `"heart"` \| `"sparkle"` | Built-in vector micro-badge inside keycaps |
| `customStickerPath` | string | No | Safe SVG Path `d` (`<= 280` chars, `24×24` viewBox) | Custom AI-drawn keycap corner badge (overrides `cornerSticker`; only `M/L/H/V/C/S/Q/T/A/Z` + coords, 2..36 cmds) |
| `customStickerFill` | boolean | No | `false` (stroke, default) \| `true` (solid fill) | Whether `customStickerPath` renders as filled silhouette or crisp line art |
| `fontKind` | string | No | `"default"` \| `"monospace"` \| `"serif"` \| `"rounded"` | Keycap & candidate typography |
| `badgeAlpha` | float | No | `0.30` .. `1.0` (default `0.85`) | Opacity of swipe-up / sub-legend badges |
| `candidateStyle` | string | No | `"chip_all"` \| `"first_only"` \| `"borderless"` \| `"underline"` | Candidate bar framing mode |
| `candidateCornerDp` | float | No | `0.0` .. `20.0` (default `8.0`) | Candidate frame corner radius |
| `candidateBorderWidthDp` | float | No | `0.0` .. `3.0` (default `1.0`) | Candidate frame border width (`0` = borderless fill) |
| `keyCapAlpha` | float | No | `0.0` .. `1.0` (default `1.0`) | Keycap surface opacity (`< 1.0` for glass/floating styles) |
| `backdropPattern` | string | No | `"none"` \| `"zonai_rings"` \| `"mecha_hex"` \| `"dot_matrix"` \| `"ink_waves"` \| `"star_constellation"` \| `"comic_slash"` \| `"argyle_plaid"` \| `"topo_contour"` | Built-in procedural vector canvas engraving |
| `backdropPatternColor` | hex | No | `#RRGGBB` | Primary engraving tint (defaults to `accentKeyBg`) |
| `backdropPatternAlpha` | float | No | `0.03` .. `0.60` (default `0.22`) | Engraving stroke/fill opacity |
| `customBackdropPath` | string | No | Safe SVG Path `d` (`<= 640` chars) | Custom AI-drawn vector backdrop engraving (overrides `backdropPattern`; only `M/L/H/V/C/S/Q/T/A/Z` + coords, 2..72 cmds) |
| `customBackdropMode` | string | No | `"tile"` (`32×32` seamless tile, default) \| `"cover"` (`100×60` full-canvas emblem) | Coordinate space & layout mode for `customBackdropPath` |
| `customBackdropFill` | boolean | No | `false` (stroke, default) \| `true` (solid fill) | Whether `customBackdropPath` uses fill or stroke |
| `particleEffect` | string | No | `"none"` \| `"ripple_ring"` \| `"star_sparks"` \| `"pixel_blocks"` \| `"sakura_petals"` \| `"ink_drop"` | Touch particle burst |
| `particleColor` | hex | No | `#RRGGBB` or `#AARRGGBB` | Particle tint (defaults to `accentKeyBg`) |
| `maxParticles` | int | No | `0` .. `64` (default `36`, JSON codec default `32`) | Particle pool cap |
| `overhangMascot` | string | No | `"none"` \| `"pixel_cat"` \| `"cyber_combo"` \| `"zen_woodfish"` \| `"zonai_pulse"` | Interactive spacebar mascot / ticker |
| `hideSpaceBarText` | boolean | No | `false` (default) \| `true` | Hides the default scheme/language label (`"中文"` / `"English"`), leaving a minimalist blank spacebar (or showing only `overhangMascot` / `spaceBarLabel`) |
| `spaceBarLabel` | string | No | `<= 56` plain chars (supports `\n` up to 3 lines) | Custom spacebar legend inscription that **replaces** the default scheme label (e.g. `"TAKE YOUR HEART\n★ PHANTOM THIEVES"`, `"KUROMI ♡"`) |
| `spaceBarTicker` | string | No | `<= 14` plain chars | Custom mini ticker badge during active typing (e.g. `"★ PHANTOM"`, `"◈ NERV"`) |
| `spaceBarFontSizeSp` | float | No | `0.0` (auto, default) or `7.5` .. `16.0` | Explicit spacebar text font size in `sp` |
| `spaceBarMaxLines` | int | No | `1` .. `3` (default `1`, auto-expands on `\n`) | Maximum lines on spacebar (enables multi-line wrap without `...` truncation) |
| `keyAccents` | object | No | Up to `48` entries `{ "<target>": { "bg": "#RRGGBB", "fg": "#RRGGBB", ... } }` | Per-key novelty keycaps (built-in 26-key QWERTY matches `"q"`..`"m"`, `"comma"`, `"period"`, `"shift"`, `"backspace"`, or whole-row `"row0"`..`"row3"`; Spacebar & Enter use `colors.spaceBarBg`+`spaceBarLayers` and `colors.accentKeyBg`+`enterKeyLayers`). **Every entry MUST include `"bg"`** (set `"bg"` equal to `colors.keyCapBg` when keeping the base keycap color); keep `contrast(fg, bg) >= 3.2:1`. |
| `soundPackId` | string | No | `"system"` \| `"hifi_thocky"` \| `"cherry_blue"` \| `"topre_silent"` \| `"retro_typewriter"` \| `"water_drop"` | Synthesized mechanical switch audio |
| `hapticScale` | float | No | `0.4` .. `1.6` (default `1.0`) | Haptic crispness multiplier |
| `colors` | object | Yes | Palette object (see §1.2) | Primary color tokens (shared by mobile keyboard & desktop candidate window) |
| `darkColors` | object | No | Palette object (see §1.2) | Optional dark-mode companion palette for dual-polarity themes |
| `desktop` | object | No | Desktop candidate styling object (alias `desktopCandidate`; see §1.4) | Optional macOS & Windows candidate window refinements (material, opacity, shadow, padding, highlight gradient, index/comment styling, font, badge placement, preedit header toggle); safely ignored by mobile IME |

### 1.2 Palette Object (`colors` / `darkColors`) & Mandatory Contrast Rules

All colors use `#RRGGBB` (recommended) or `#AARRGGBB`. Every **required** color must have alpha `>= 204` (`#CC......` or opaque `#RRGGBB`); use top-level `keyCapAlpha` instead of low-alpha hex codes when designing translucent keys.

**Required palette keys:**
- `isDark` (boolean): `true` for dark themes, `false` for light themes.
- `keyboardCanvas`: Keyboard backdrop top color.
- `keyCapBg`: Main letter/digit keycap face color (`eff_bg`; note: when `shapeKind == "keyless_borderless"`, `eff_bg` is `keyboardCanvas`).
- `keyCapSecondaryBg`: Function keycap face color (`Shift`, `123`, `Backspace`).
- `accentKeyBg`: Enter / primary action & voice button color.
- `accentKeyText`: Label color on `accentKeyBg`.
- `keyBorder`: Keycap stroke & divider color.
- `keyShadow`: Bottom 3D rim color under each keycap.
- `keyTextPrimary`: Primary letter & candidate label color.
- `keyTextMuted`: Secondary swipe-up / Shuangpin hint & inactive icon color.

**Optional palette keys (recommended for polished themes):**
- `keyCapSecondaryText` (independent glyph color on `keyCapSecondaryBg` modifier keys — enables high-contrast 4-color keycap blocking such as ivory alpha keys with dark emerald modifier keys!), `keyboardCanvasBottom` (bottom gradient stop), `keyCapPressedBg`, `spaceBarBg`, `spaceBarText`, `keyTopHighlight` (1px top bevel on dark themes), `keyPopupBg`, `capsuleTrackBg`, `capsuleSelectedBg`, `pulseHaloColor`, `cardElevatedBg`.
- Candidate overrides: `candidateChipBg`, `candidateChipBorder`, `candidateHighlightBg` (1st candidate background), `candidateHighlightBorder` (1st candidate border or underline bar), `candidateText`, `candidateHighlightText`.

**Hard WCAG Relative Luminance Contrast Gates (enforced by `tf-theme lint` & client auditor):**
1. `contrast(keyTextPrimary, eff_bg) >= 4.2:1` (**ERROR** if below `4.2`).
2. `contrast(accentKeyText, accentKeyBg) >= 3.2:1` (**ERROR** if below `3.2`; when `shapeKind == "keyless_borderless"`, `contrast(accentKeyText, keyboardCanvas) >= 3.2:1` is also required because the Enter key floats directly on the canvas).
3. `contrast(keyCapSecondaryText ?? keyTextPrimary, keyCapSecondaryBg) >= 3.2:1` when `shapeKind != "keyless_borderless"` (**ERROR** if below `3.2` — set an explicit `keyCapSecondaryText` whenever modifier keys `keyCapSecondaryBg` have dark/contrasting fill!).
4. `contrast(keyTextMuted, eff_bg) >= 2.4:1` (**WARNING** if below `2.4`).
5. `contrast(keyTextPrimary, keyboardCanvas) >= 3.0:1` (**WARNING** if below `3.0`).
6. **Dark theme depth rule**: On dark canvases (`#0A0D14`..`#1A1F2B`), make `keyCapBg` noticeably lighter than `keyboardCanvas` and set `keyTopHighlight` + `keyBorder` so keys do not muddy into the background.

### 1.3 Minimal Valid Theme Example (`.tftheme.json`)

```json
{
  "schema": "typefree.theme.v1",
  "id": "amber-terminal-crt",
  "name": "琥珀终端 CRT",
  "nameEn": "Amber Terminal CRT",
  "author": "TypeFree Studio",
  "version": "1.0.0",
  "description": "复古单色琥珀荧光屏终端配色，搭配段落青轴声效与底栏高亮候选条",
  "tags": ["复古", "终端", "青轴", "极客"],
  "shapeKind": "chamfered_mecha",
  "cornerRadiusDp": 4.0,
  "funcCornerRadiusDp": 4.0,
  "bottomRimDp": 1.6,
  "borderWidthDp": 0.9,
  "cornerSticker": "mecha_crosshair",
  "fontKind": "monospace",
  "candidateStyle": "underline",
  "candidateCornerDp": 4.0,
  "candidateBorderWidthDp": 1.2,
  "particleEffect": "pixel_blocks",
  "particleColor": "#FFB000",
  "maxParticles": 24,
  "overhangMascot": "cyber_combo",
  "soundPackId": "cherry_blue",
  "hapticScale": 1.15,
  "colors": {
    "isDark": true,
    "keyboardCanvas": "#110D06",
    "keyboardCanvasBottom": "#090703",
    "keyCapBg": "#1F170A",
    "keyCapPressedBg": "#33250F",
    "keyCapSecondaryBg": "#181208",
    "accentKeyBg": "#FFB000",
    "accentKeyText": "#1A1100",
    "keyBorder": "#664600",
    "keyTopHighlight": "#805800",
    "keyShadow": "#050300",
    "keyPopupBg": "#291E0C",
    "keyTextPrimary": "#FFC94D",
    "keyTextMuted": "#BA8624",
    "capsuleTrackBg": "#1A1308",
    "capsuleSelectedBg": "#2E210D",
    "pulseHaloColor": "#FFB000",
    "cardElevatedBg": "#1A1308",
    "candidateHighlightBorder": "#FFB000",
    "candidateHighlightText": "#FFD875"
  }
}
```

### 1.4 Unified Cross-Platform Desktop Candidate Window Extension (`desktop`)

Mobile and desktop share **one** theme file (`.tftheme.json` / `.tfpack`) and **one** skill (`typefree-theme-designer`). When `"desktop"` (or legacy alias `"desktopCandidate"`) is omitted, macOS and Windows automatically derive a balanced candidate window from shared core tokens (`colors` / `darkColors`, `candidateStyle`, `candidateCornerDp`, `candidateBorderWidthDp`, `fontKind`). Add `"desktop"` whenever you want finer desktop polish — mobile clients safely ignore it, and all 16 fields encode losslessly inside offline `TF2:` QR codes (`v2Flags` bit `0x0800`):

| Field | Type | Default | Allowed Values / Range | Description |
| :--- | :--- | :---: | :--- | :--- |
| `backdropMaterial` | string | `"gradient"` | `"gradient"` \| `"solid"` \| `"vibrancy"` | Candidate panel surface (`vibrancy` enables macOS `NSVisualEffectView` / Win11 Acrylic tint) |
| `panelOpacity` | float | `1.0` | `0.55` .. `1.0` | Overall desktop candidate window fill opacity |
| `shadowStyle` | string | `"soft"` | `"soft"` \| `"hard"` \| `"none"` | Window drop-shadow style (`hard` pairs well with pixel/retro/comic skins) |
| `paddingH` | float | `10.0` | `4.0` .. `24.0` | Horizontal panel content padding in `dp`/`pt` |
| `paddingV` | float | `8.0` | `4.0` .. `20.0` | Vertical panel content padding in `dp`/`pt` |
| `itemSpacing` | float | `6.0` | `2.0` .. `16.0` | Spacing between candidate items in `dp`/`pt` |
| `highlightCornerDp` | float | `-1.0` | `-1` (inherit `candidateCornerDp`) or `0.0` .. `20.0` | Highlighted candidate pill corner radius |
| `highlightBgBottom` | hex | unset | `#RRGGBB` or `#AARRGGBB` | Optional bottom stop for vertical gradient on the highlighted candidate pill (top stop = `candidateHighlightBg` / `capsuleSelectedBg`) |
| `showHeaderDivider` | boolean | `true` | `true` \| `false` | Draws hairline divider between preedit header row and candidates |
| `indexNumberStyle` | string | `"normal"` | `"normal"` \| `"muted"` \| `"hidden"` | Candidate selection number display mode (`1.` `2.` `3.`...) |
| `indexColor` | hex | unset | `#RRGGBB` or `#AARRGGBB` | Optional override color for candidate index numbers |
| `commentColor` | hex | unset | `#RRGGBB` or `#AARRGGBB` | Optional override color for auxiliary code / comment hints (defaults to `keyTextMuted`) |
| `fontFamily` | string | `""` | Safe OS font name `<= 48` chars (`[\p{L}\p{N} ._-]`) | Optional native desktop font family (e.g. `"LXGW WenKai"`, `"PingFang SC"`); blank falls back to `fontKind` |
| `badgePlacement` | string | `"none"` | `"none"` \| `"top_right"` \| `"bottom_right"` \| `"top_left"` | Optional corner placement for desktop badge/emblem (pairs with `packAssets.desktopBadgeImage`) |
| `backdropImageAlpha` | float | `0.28` | `0.05` .. `1.0` | Opacity of `packAssets.desktopBackdropImage` overlay inside the candidate window |
| `hidePreeditHeader` | boolean | unset | `true` \| `false` | Optional per-theme preference to collapse the preedit header row when inline preedit is active |

**Desktop Contrast & Graceful Degradation Rules**:
- **Contrast Gates (`tf-theme lint`)**: When custom desktop colors are provided, keep `contrast(highlightText, desktop.highlightBgBottom) >= 3.2:1` (**ERROR** below `3.2`), `contrast(desktop.indexColor, effCandidateBg) >= 2.2:1` when `indexNumberStyle != "hidden"` (**ERROR** below `2.2`, **WARNING** below `3.0`), and `contrast(desktop.commentColor, effCandidateBg) >= 2.0:1` (**ERROR** below `2.0`, **WARNING** below `2.4`).
- **Windows TSF In-Process Popup Graceful Degradation**: Inside Windows TSF in-process candidate popups, all color tokens, `highlightBgBottom` vertical gradients, panel/highlight corners, borders, `paddingH`/`paddingV`, `itemSpacing`, `fontFamily`, `indexNumberStyle`/`indexColor`, `commentColor`, `showHeaderDivider`, and `hidePreeditHeader` apply faithfully; `backdropMaterial: "vibrancy"` and `.tfpack` raster overlays (`packAssets.desktopBackdropImage` / `packAssets.desktopBadgeImage`) gracefully fall back to high-contrast solid/gradient card rendering (while macOS AppKit `NSVisualEffectView` and Windows companion/WPF windows render full vibrancy and raster overlays).

```json
"desktop": {
  "backdropMaterial": "vibrancy",
  "panelOpacity": 0.9,
  "shadowStyle": "soft",
  "paddingH": 12.0,
  "paddingV": 9.0,
  "itemSpacing": 7.0,
  "highlightCornerDp": 10.0,
  "highlightBgBottom": "#047857",
  "showHeaderDivider": false,
  "indexNumberStyle": "muted",
  "indexColor": "#94A3B8",
  "commentColor": "#CBD5E1",
  "fontFamily": "LXGW WenKai",
  "badgePlacement": "top_right",
  "backdropImageAlpha": 0.25,
  "hidePreeditHeader": false
},
"packAssets": {
  "desktopBackdropImage": "assets/desktop_backdrop.webp",
  "desktopBadgeImage": "assets/desktop_badge.webp"
}
```

---

## 2. Custom Keyboard Layout Schema (`typefree.layout.v1`)

A layout defines key geometry in **one** of two modes:
- **Mode A — Weighted N-Row (`rows`)**: 3 to 7 rows; each row has `rowWeight` and `keys[]` (`role`, `text`, `label`, `swipeUpText`, `longPressText`, `widthWeight`, `isAccent`). Insert `{"role": "spacer", "widthWeight": 1.0}` to create split ergonomic gaps.
- **Mode B — Arbitrary 2D Grid (`gridCols`, `gridRows`, `positionedKeys`)**: Exact `(colX, rowY, colSpan, rowSpan)` coordinates inside `[0, gridCols] x [0, gridRows]` (`gridCols` in `3..24`, `gridRows` in `2..8`). Supports multi-row vertical keys (such as a `rowSpan: 2.0` tall Enter or center thumb backspace).

### 2.1 Allowed Key `role` Values (21 Roles)

- `char`: Commits `text` (must set `"text": "q"` etc.; supports `swipeUpText` and `longPressText`).
- `shift_or_clear`: Shift in English / clear composing code in Chinese.
- `backspace`: Repeating delete + swipe-up undo/clear (**MANDATORY — every layout must have at least one `backspace`**).
- `space_smart`: Commits 1st candidate / inserts space + horizontal cursor slide + hold-to-voice.
- `enter_smart`: Context-aware Send / Search / Done / Return (`"isAccent": true` recommended).
- `comma_smart` / `period_smart`: Chinese/English smart punctuation + 2nd/3rd candidate quick-select.
- `layer_symbol_emoji`: Combined Symbol & Emoji key — taps switch to 3×4 Nine-Grid Number Pad / 123 symbols, swipe-up opens Emoji (default label `"123"`).
- `layer_symbol`: Dedicated Symbol / 123 layer key for split bottom rows (default label `"符"`, wire index `19` in `TFL2:`).
- `layer_emoji`: Dedicated Emoji panel key for split bottom rows (default label `"表情"` / vector smiley icon, wire index `20` in `TFL2:`).
- `language_toggle`: Toggles Chinese / English (long-press opens system IME picker).
- `tab`, `escape`, `arrow_left`, `arrow_right`, `arrow_up`, `arrow_down`: Developer navigation keys.
- `clipboard_open`, `voice_panel_open`, `undo_action`: One-tap productivity action keys.
- `spacer`: Invisible layout gap (consumes space without rendering a key).

**Quick WeChat-Style Split Symbol + Emoji Bottom Row Example** (full reference: `layouts/wechat-split-symbol-emoji.tflayout.json`):
```json
{
  "rowWeight": 1.04,
  "keys": [
    {"role": "layer_symbol", "widthWeight": 1.15},
    {"role": "layer_emoji", "widthWeight": 1.0},
    {"role": "comma_smart", "widthWeight": 0.95},
    {"role": "space_smart", "widthWeight": 3.35},
    {"role": "period_smart", "widthWeight": 0.95},
    {"role": "language_toggle", "widthWeight": 1.0},
    {"role": "enter_smart", "widthWeight": 1.6, "isAccent": true}
  ]
}
```

### 2.2 Hard Layout Safety Gates (enforced by `tf-theme lint` & `LayoutTopologyValidator`)

1. **Mandatory keys**: At least `1` key with `"role": "backspace"` and at least `5` keys with `"role": "char"` (**ERROR** otherwise). Including `"space_smart"` and `"enter_smart"` is strongly recommended.
2. **Bounds check**: Every 2D key must satisfy `colX >= 0`, `rowY >= 0`, `colSpan > 0.05`, `rowSpan > 0.05`, `colX + colSpan <= gridCols`, `rowY + rowSpan <= gridRows` (**ERROR** if out of bounds).
3. **Zero hitbox collision**: No two non-spacer keys may overlap by more than `6%` of the smaller key's area (`interArea / min(areaA, areaB) <= 0.06`, **ERROR** on collision).
4. **Ergonomic hit-target floor**: Keep individual key width `>= 4.5%` of keyboard width (e.g. `colSpan >= 0.55` on a 12-col grid, or `>= 0.8` on a 10-col grid) and height `>= 11%` (`rowSpan >= 0.6` on a 5-row grid) to avoid `[WARNING]` tiny-hitbox flags.

### 2.3 Minimal Valid 2D Layout Example (`.tflayout.json`)

```json
{
  "schema": "typefree.layout.v1",
  "id": "ergo-center-backspace-2d",
  "name": "中置退格双空格分裂配列",
  "nameEn": "Split Dual-Space Center BS (2D)",
  "author": "TypeFree Studio",
  "version": "1.0.0",
  "description": "借鉴客制化分体机械键盘，左右对称双空格，拇指中心直触跨行退格与回车",
  "tags": ["分体", "双空格", "2D自由坐标", "人体工学"],
  "gridCols": 11.0,
  "gridRows": 4.0,
  "positionedKeys": [
    {"role": "char", "text": "q", "swipeUpText": "1", "colX": 0.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "w", "swipeUpText": "2", "colX": 1.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "e", "swipeUpText": "3", "colX": 2.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "r", "swipeUpText": "4", "colX": 3.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "t", "swipeUpText": "5", "colX": 4.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "backspace", "label": "⌫", "colX": 5.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 2.0},
    {"role": "char", "text": "y", "swipeUpText": "6", "colX": 6.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "u", "swipeUpText": "7", "colX": 7.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "i", "swipeUpText": "8", "colX": 8.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "o", "swipeUpText": "9", "colX": 9.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "p", "swipeUpText": "0", "colX": 10.0, "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "a", "colX": 0.25, "rowY": 1.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "s", "colX": 1.25, "rowY": 1.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "d", "colX": 2.25, "rowY": 1.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "f", "colX": 3.25, "rowY": 1.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "g", "colX": 4.25, "rowY": 1.0, "colSpan": 0.75, "rowSpan": 1.0},
    {"role": "char", "text": "h", "colX": 6.0, "rowY": 1.0, "colSpan": 0.9, "rowSpan": 1.0},
    {"role": "char", "text": "j", "colX": 6.9, "rowY": 1.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "k", "colX": 7.9, "rowY": 1.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "l", "colX": 8.9, "rowY": 1.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "shift_or_clear", "label": "⇧", "colX": 0.0, "rowY": 2.0, "colSpan": 1.5, "rowSpan": 1.0},
    {"role": "char", "text": "z", "colX": 1.5, "rowY": 2.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "x", "colX": 2.5, "rowY": 2.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "c", "colX": 3.5, "rowY": 2.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "undo_action", "label": "撤回", "colX": 4.5, "rowY": 2.0, "colSpan": 2.0, "rowSpan": 1.0},
    {"role": "char", "text": "v", "colX": 6.5, "rowY": 2.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "b", "colX": 7.5, "rowY": 2.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "n", "colX": 8.5, "rowY": 2.0, "colSpan": 1.0, "rowSpan": 1.0},
    {"role": "char", "text": "m", "colX": 9.5, "rowY": 2.0, "colSpan": 1.5, "rowSpan": 1.0},
    {"role": "layer_symbol_emoji", "label": "123", "colX": 0.0, "rowY": 3.0, "colSpan": 1.4, "rowSpan": 1.0},
    {"role": "language_toggle", "label": "中/英", "colX": 1.4, "rowY": 3.0, "colSpan": 1.1, "rowSpan": 1.0},
    {"role": "space_smart", "label": "空格", "colX": 2.5, "rowY": 3.0, "colSpan": 2.6, "rowSpan": 1.0},
    {"role": "comma_smart", "label": "，", "colX": 5.1, "rowY": 3.0, "colSpan": 0.9, "rowSpan": 1.0},
    {"role": "space_smart", "label": "空格", "colX": 6.0, "rowY": 3.0, "colSpan": 2.5, "rowSpan": 1.0},
    {"role": "period_smart", "label": "。", "colX": 8.5, "rowY": 3.0, "colSpan": 0.9, "rowSpan": 1.0},
    {"role": "enter_smart", "label": "↵", "colX": 9.4, "rowY": 3.0, "colSpan": 1.6, "rowSpan": 1.0, "isAccent": true}
  ]
}
```

### 2.4 Minimal Valid Weighted N-Row Example (`rows` Mode A)

```json
{
  "schema": "typefree.layout.v1",
  "id": "compact-weighted-rows-demo",
  "name": "权重行模式示例",
  "nameEn": "Weighted Rows Demo",
  "author": "TypeFree Studio",
  "version": "1.0.0",
  "description": "使用 rows 与 widthWeight 定义按行自适应比例配列",
  "tags": ["多行权重", "基础示例"],
  "rows": [
    {"rowWeight": 1.0, "keys": [{"role": "char", "text": "q", "widthWeight": 1.0}, {"role": "char", "text": "w", "widthWeight": 1.0}, {"role": "char", "text": "e", "widthWeight": 1.0}, {"role": "char", "text": "r", "widthWeight": 1.0}, {"role": "char", "text": "t", "widthWeight": 1.0}, {"role": "backspace", "label": "⌫", "widthWeight": 1.4}]},
    {"rowWeight": 1.05, "keys": [{"role": "layer_symbol_emoji", "label": "123", "widthWeight": 1.3}, {"role": "language_toggle", "label": "中/英", "widthWeight": 1.0}, {"role": "space_smart", "label": "空格", "widthWeight": 4.0}, {"role": "enter_smart", "label": "↵", "widthWeight": 1.7, "isAccent": true}]}
  ]
}
```

---

## 3. Phone Delivery, Lossless Offline QR (`TF2:` / `TFL2:`) & Unified Import

When delivering a completed `.tftheme.json` or `.tflayout.json` to a human user, provide clean, accurate loading instructions:

1. **Zero-Server Lossless QR Scan (Desktop -> Phone) & Unified Preview**:
   - If you have shell access to `./tools/tf-theme`, run `./tools/tf-theme render <file> --out previews/<id>.svg` (which renders **both** Mobile Panels 1–4 with an embedded `TF2:`/`TFL2:` QR code **and** Panel 5 showing macOS/Windows Horizontal + Vertical desktop candidate windows) AND `./tools/tf-theme qr <file> --size 720 --out previews/<id>-qr.svg` (standalone auto-upscaled QR SVG with `>= 5px` per module — always deliver the standalone QR image when QR version exceeds v15 / `~758` chars so phone cameras focus instantly).
   - The `TF2:` (theme) and `TFL2:` (layout) offline payloads losslessly encode all color, geometry, multi-layer SVG vector, audio synthesis, corner-label styling, `desktop` candidate window extension (`0x0800`), 2D coordinate & split `layer_symbol`/`layer_emoji` roles, `#AARRGGBB` alpha, `darkColors`, and metadata (`id`, `name`, `author`, `tags`, `description`) fields with zero server relay (excluding `.tfpack` raster/audio `packAssets` and device-local `wallpaperLocalPath`; see §4.3 wire matrix).
   - Instruct the user: *"Open **TypeFree → 键盘 → 外观集市 → 📷 扫码/导入** and choose Camera Scan or Pick Photo QR to auto-fill the live sandbox."*
2. **Phone Clipboard 1-Tap Auto-Detect vs Full Paste (`4,000`-char Clipboard Window)**:
   - When the user copies a compact `TF2:`/`TFL2:` string or JSON (`<= 4,000` chars) on their phone and pops up the TypeFree keyboard, the keyboard top bar automatically shows **`🎨 发现皮肤「Name」· [一键试戴]`** (or **`⌨️ 发现配列「Name」· [一键启用]`**) for 1-tap activation.
   - **Important**: If the JSON exceeds `~3,800` chars (e.g. multi-layer SVG + `darkColors`), top-bar auto-detect truncates at `4,000` chars — instruct the user either to copy the compact `TF2:` string OR open **TypeFree → 键盘 → 外观集市 → `📷 扫码/导入` → 「粘贴剪贴板口令 / JSON 一键填入」** (which reads the raw clipboard up to `256,000` chars without truncation).
3. **Unified Clipboard Paste & Deep-Link (`📷 扫码/导入`)**:
   - In **TypeFree → 键盘 → 外观集市 → `📷 扫码/导入`**, tapping **Paste Clipboard Code / JSON** (or expanding manual input) accepts **BOTH `.tftheme.json` themes and `.tflayout.json` layouts**, as well as `TF2:`/`TFL2:`/`TFPACK:` strings and `typefree://theme-preview?t=...` / `typefree://theme-preview?l=...` URIs.

---

## 4. Theme Engine v2.0 Multi-Layer Vector Extensions & `.tfpack` 32-Key Pop-Out Packs (`v4.0.1+`)

### 4.1 Theme Engine v2.0 Pure-Vector Fields (Zero Bitmap, `TF2:` `0x40` Offline QR Compatible)
- **Vertical Keycap Micro-Gradients** (inside `colors` / `darkColors`): `keyCapBgBottom`, `keyCapSecondaryBgBottom`, `spaceBarBgBottom`, `accentKeyBgBottom`.
- **Per-Key `keyAccents` v2 Overrides** (`<= 48` entries; keep `<= 12–28` concise SVG keys when targeting crisp `TF2:` QR scan):
  - **Mandatory `"bg"` rule**: Every `keyAccents["<keyId>"]` object **MUST** specify `"bg": "#RRGGBB"` (entries missing `"bg"` are ignored by the client; set `"bg"` equal to `colors.keyCapBg` if you only want to customize `"fg"`, `"iconLayers"`, or `"cornerLabel"`).
  - **Target `keyId`s on built-in 26-key QWERTY**: `"q"`..`"m"`, `"comma"`, `"period"`, `"shift"`, `"backspace"`, or whole-row `"row0"`..`"row3"` (**never attach `iconLayers` to `"row0"`..`"row3"`**, as row-level icons replace every letter in that row!). For **Spacebar** and **Enter**, always use `colors.spaceBarBg` / `colors.spaceBarBgBottom` / `spaceBarText` + `spaceBarLayers` and `colors.accentKeyBg` / `accentKeyBgBottom` / `accentKeyText` + `enterKeyLayers` (not `keyAccents["space"]` or `keyAccents["enter"]`).
  - **Fields**: `bg`, `fg`, `bgBottom`, `border`, `shadow` (auto-derives a hue-matched dark rim when omitted), `subFg` (auto-derives a readable sub-legend when omitted), `cornerLabel` (`<= 4` chars), `iconLayers` (`<= 3` SVG layers in **`24×24`** viewBox, `<= 320` chars/layer, `2..48` cmds), `iconReplaceLegend` (`true` [default] hides centered letter and renders `iconLayers` + `cornerLabel`; **on alpha keys in pure-vector themes, either explicitly set `"cornerLabel": "Q"` OR set `"iconReplaceLegend": false` so the letter never disappears!**).
- **Global Corner Bubble Label Styling** (also encoded in `TF2:` `0x0200` and applied to `keyAccents[*].cornerLabel` in pure-vector themes):
  - `cornerLabelAlign`: `"top_start"` (default) | `"top_end"` | `"bottom_start"` | `"bottom_end"`.
  - `cornerLabelFg` (`#RRGGBB`, e.g. `"#FFFDF0"`), `cornerLabelOutlineColor` (`#RRGGBB` / `#AARRGGBB`, e.g. `"#4A2511"`), `cornerLabelOutlineWidthDp` (`0.0..3.5`, e.g. `2.3` for dual-pass `Stroke + Fill` rounded bubble letters).
- **Multi-Color Vector Layers (`SvgVectorLayer`: `{ "path", "color", "fill", "strokeWidth", "alpha" }`)**:
  - `backdropLayers` (`<= 4` layers, `<= 640` chars/layer, `2..72` cmds): uses **`32×32`** seamless tile viewBox when `customBackdropMode == "tile"` (default), or **`100×60`** full-keyboard viewBox when `customBackdropMode == "cover"`.
  - `spaceBarLayers` (`<= 5` layers, **`280×46`** viewBox, `<= 640` chars/layer, `2..72` cmds; pair with `"hideSpaceBarText": true` for unobstructed spacebar art).
  - `enterKeyLayers` (`<= 4` layers, **`64×44`** viewBox, `<= 480` chars/layer, `2..56` cmds).
  - `topOverhangLayers` (`<= 4` layers, **`360×28`** viewBox, `<= 640` chars/layer, `2..72` cmds — mounted inside the `28.dp` non-touch-intercepting overhang above the top keyboard divider; automatically clips left `144.dp` during preedit composing so composing capsules are never occluded).
- **Tactile, Acoustic & Sticker Controls**:
  - `shadowStyle`: `"hard_rim"` (default) | `"soft_elevation"` (ambient drop shadow without hard bottom block).
  - `aspectMode`: `"meet"` (default, uniform centered fit) | `"slice"` | `"stretch"`.
  - `shaderEffect`: `"none"` | `"frosted_refraction"` (`O(1)` pre-blurred backdrop refraction per keycap) | `"gyro_holo_foil"` (event-driven AGSL holographic foil on Space/Enter/art keys, `0` redraw at rest).
  - `soundPitch` (`0.75..1.35`, default `1.0`), `soundBrightness` (`0.60..1.40`, default `1.0`).
  - `stickerColor` (`#RRGGBB` / `#AARRGGBB`), `stickerTargets` (`<= 48` lowercase key IDs, e.g. `["q","p","a","l"]`; when omitted/empty, corner stickers render on all eligible keys).
- **Typography Scales & Day-Level Dynamic Progress (`v4.0.3+`, `TF2:` `0x0400` Wire Extension, Zero Timers / Zero Idle Redraws)**:
  - `keyFontScale` (`0.80..1.25`, default `1.0`), `subFontScale` (`0.80..1.25`, default `1.0`).
  - `dynamicSlots` (`<= 4` declarative day-level progress widgets evaluated once per `epochDay`; keep static `spaceBarLayers` / `topOverhangLayers` as fallback for older clients):
    - `target`: `"space_bar"` (default, `280×46`) | `"top_overhang"` (`360×28`) | `"enter"` (`64×44`) | `"backdrop"` (`100×60`).
    - `kind`: `"weekday_progress"` (`count` in `2..14`, default `7`, `startMonday`: `true` [default]) | `"month_progress"` (`count`: `0` for continuous bar, or `2..14` discrete segments).
    - `shape`: `"dot"` | `"pill"` | `"bar"` | `"check_dot"` | `"star"` | `"heart"` | `"custom"` (with `activePath` / `inactivePath`, `<= 220` chars & `<= 24` cmds each).
    - Styling & placement: `activeColor`, `inactiveColor`, `todayColor` (optional `#RRGGBB` / `#AARRGGBB` bookmark accent highlighting the current weekday in `weekday_progress`), `inactiveAlpha` (`0.08..0.90`, default `0.28`), `strokeWidth` (`0.4..6.0`, default `1.5`), optional bounding box `x` / `y` / `width` / `height` inside the target viewBox, and `replaceStaticLayers` (`true` [default] or `false` to overlay onto static layers).
  - `spaceBarLabel` (`<= 140` chars) & `spaceBarTicker` (`<= 32` chars) day-level text placeholders: `{weekday_zh}`, `{weekday_en}`, `{weekday_mood}`, `{weekday_mood_en}`, `{weekday:Mon|Tue|Wed|Thu|Fri|Sat|Sun}` (or 2-part `{weekday:Workday|Weekend}`), `{month_day}`, `{week_progress}`, `{days_until:YYYY-MM-DD}`, `{days_since:YYYY-MM-DD}`.
- **QR Density Tip**: `./tools/tf-theme qr` encodes ISO/IEC 18004 Versions 1..40 (`<= 4,296` Base32 chars; aim for `<= 1,852` chars / Version 25 for effortless phone camera scanning). Reuse shared relative SVG sub-paths (`c`, `s`, `q`, `l`, `a`) across repeated motifs so `zlib` LZ77 deduplicates multi-layer art tightly.

### 4.2 `.tfpack` Rich Theme Archive & 32-Key Pop-Out Pedestal System (`<= 1.5 MB` ZIP)
- **Archive Guardrails**: Standard `.zip` renamed `.tfpack`; `<= 1.5 MB` compressed, `<= 4.0 MB` uncompressed, `<= 48` entries; allowed extensions: `.json`, `.webp`, `.png`, `.ogg`, `.wav` (`<= 48 KB` per audio sample); relative asset paths must match `^[a-zA-Z0-9._/-]{3,96}$` (ASCII only, no `..` or leading `/`); decoded GPU/RAM bitmap cache strictly bounded `<= 16 MB`.
- **Root Manifest** (`theme.json` or `manifest.tftheme.json`, `"schema": "typefree.theme.v1"` or `"typefree.theme.v2"`):
  - **Pop-Out Half-Height Pedestal & Auto Corner Legend** (activates on keys that resolve a `.tfpack` sprite via `keyImages` or `keyAtlasImage`, across both 26-key QWERTY and 9-key T9):
    - `keyBaseHeightRatio` (`0.45..1.0`, default `1.0`; e.g. `0.62` renders the rounded keycap frame across the bottom `62%` of the cell while the `.tfpack` character sprite rises unclipped above it).
    - `keyArtOverflowTopDp` (`0.0..10.0`, default `0.0`; extra upward unclipped headroom in `dp`, e.g. `5.5`).
    - `autoCornerLegend` (`boolean`, default `false`; when `true`, keys with `.tfpack` sprite art automatically hide the large center glyph and render their dynamic letter/symbol as a corner bubble label styled by `cornerLabelAlign` / `cornerLabelFg` / `cornerLabelOutlineColor` / `cornerLabelOutlineWidthDp` in `0.0..3.5`).
  - **`packAssets` Object**:
    - `keyAtlasImage` (recommended for 32-key full-board character skins, e.g. `"assets/key_atlas.webp"`, decoded up to `1280×720`): single sprite sheet sliced on-device by `keyAtlasCols` (`1..12`, default `8`) × `keyAtlasRows` (`1..8`, default `4`) following `keyAtlasOrder` (defaults to the 32-key order `["q","w","e","r","t","y","u","i","o","p", "a","s","d","f","g","h","j","k","l", "z","x","c","v","b","n","m", "shift","backspace","sym_123","lang","space","enter"]`, with automatic 9-key T9 & 3×4 numpad fallback mapping).
    - `backdropImage` (`"assets/backdrop.webp"`), `spaceBarImage` (`"assets/spacebar.webp"`), `spaceBarPressedImage`, `enterKeyImage` (`"assets/enter.webp"`), `keyImages` (`{ "<keyId>": "assets/keys/<id>.webp" }`, up to `48` per-key overrides).
    - `overhangIdleImage`, `overhangLeftImage`, `overhangRightImage` (event-driven left/right paw swap on keystrokes inside the `28.dp` top overhang, `0` redraw at rest).
    - `desktopBackdropImage` (`"assets/desktop_backdrop.webp"` or `"assets/desktop_bg.webp"`, blended at `desktop.backdropImageAlpha`) & `desktopBadgeImage` (`"assets/desktop_badge.webp"`, placed at `desktop.badgePlacement`) — optional macOS & Windows desktop candidate window raster overlays (same `.webp`/`.png` extension, path, and size rules as mobile pack images; gracefully degrade to solid/gradient card in Windows TSF in-process popups).
    - `audioTap1`, `audioTap2`, `audioSpace`, `audioEnter` (`"audio/tap_1.ogg"` / `.wav`, `<= 48 KB` each).
- **CLI Packaging & Verification**:
  ```bash
  python3 tools/tf_theme.py pack my-pack-dir/ --out my-pack.tfpack --qr-out previews/my-pack-qr.svg --bazaar-json-out themes/my-pack.tftheme.json
  python3 tools/tf_theme.py lint my-pack.tfpack themes/my-pack.tftheme.json
  ```
- **QR & Bazaar Hybrid Distribution (`v4.1.0+`)**:
  - `TFPACK:<theme_id_or_https_url>#<sha256_prefix16>` resolves via GitHub Releases (`tfpacks-v1`) + CDN mirrors (`ghfast.top` / `gh-proxy.com`), never consuming official website bandwidth.
  - **1-Click Bazaar Marketplace Install**: Submitting a hybrid `themes/<id>.tftheme.json` (generated via `--bazaar-json-out`, containing pure-vector fallback tokens plus `packAssets.packSha256Prefix16` and optional GitHub `packAssets.packDownloadUrl`) alongside uploading `<id>.tfpack` to the `tfpacks-v1` Release allows Android, macOS, and Windows `v4.1.0+` clients to automatically download, SHA-256 verify, and hot-apply the full `.tfpack` raster/audio assets straight from the Bazaar list, while older or iOS clients gracefully render the pure-vector fallback. Public Bazaar submissions must use original, public-domain, or creator-authorized artwork/audio.

### 4.3 `TF2:` Offline QR vs `.tfpack` Coverage & Runtime Activation Matrix

| Field Group | Encoded in `TF2:` QR? | Runtime Effect in Pure-Vector Theme (`.tftheme.json` / `TF2:`) | Runtime Effect in `.tfpack` Rich Archive |
| :--- | :---: | :--- | :--- |
| `colors` / `darkColors` (`*BgBottom`), `shapeKind`, `shadowStyle`, `aspectMode`, `shaderEffect`, `soundPitch`, `soundBrightness`, `stickerColor`, `stickerTargets`, `backdropLayers`, `spaceBarLayers`, `enterKeyLayers`, `topOverhangLayers`, `keyAccents` (`iconLayers`, `cornerLabel`) | Yes (`0x40` / `0x0001..0x0100`) | Active immediately | Active immediately |
| `cornerLabelAlign`, `cornerLabelFg`, `cornerLabelOutlineColor`, `cornerLabelOutlineWidthDp` (`0.0..3.5`) | Yes (`0x40` / `0x0200`) | Styles `keyAccents[*].cornerLabel` bubble badges | Styles both `autoCornerLegend` dynamic labels and `keyAccents[*].cornerLabel` |
| `keyBaseHeightRatio` (`0.45..1.0`), `keyArtOverflowTopDp` (`0.0..10.0`), `autoCornerLegend` | Yes (`0x40` / `0x0200`) | Stored losslessly; visual pop-out pedestal activates only when key has raster sprite art (`hasKeyArt`) | Active on all keys backed by `keyAtlasImage` or `keyImages` |
| `keyFontScale` (`0.80..1.25`), `subFontScale` (`0.80..1.25`), `dynamicSlots` (`weekday_progress` + `todayColor`, `month_progress`), `spaceBarLabel` (`<= 140` chars) weekday/date placeholders | Yes (`0x40` / `0x0400` + `ext_flags 0x04`) | Active immediately (`0` timers / `0` idle redraws; static layers remain backward-compatible fallback) | Active immediately |
| `desktop` (`backdropMaterial`, `panelOpacity`, `shadowStyle`, `paddingH/V`, `itemSpacing`, `highlightCornerDp`, `highlightBgBottom`, `showHeaderDivider`, `indexNumberStyle`, `indexColor`, `commentColor`, `fontFamily`, `badgePlacement`, `backdropImageAlpha`, `hidePreeditHeader`) | Yes (`0x40` / `0x0800`) | Stored losslessly; safely ignored on mobile IME, applied on macOS & Windows desktop candidate windows | Active on macOS & Windows desktop (pairs with `desktopBackdropImage` / `desktopBadgeImage`; Win TSF in-process popup gracefully falls back on vibrancy & raster images) |
| `packAssets` (`keyAtlasImage`, `keyImages`, `backdropImage`, `spaceBarImage`, `enterKeyImage`, `overhang*Image`, `desktopBackdropImage`, `desktopBadgeImage`, `audio*`) | No (use `TFPACK:` QR or `.tfpack` file) | Ignored (no archive assets present) | Loaded from `.tfpack` ZIP (`<= 16 MB` bounded bitmap cache) |
| `wallpaperLocalPath` | No (device-local only) | Ignored in Bazaar / QR | Ignored in Bazaar / QR |

### 4.4 Complete v2.0 Pure-Vector & `.tfpack` Reference Examples

#### Example A — Theme Engine v2.0 Multi-Layer Vector Theme (`TF2:` Offline QR Ready)
```json
{
  "schema": "typefree.theme.v2",
  "id": "salt-blue-puppy-v2",
  "name": "海盐奶白小狗 v2",
  "nameEn": "Salt Blue Puppy v2",
  "author": "TypeFree Studio",
  "version": "1.0.0",
  "description": "灰蓝米白球帽微渐变，空格双小狗探头插画与暖橘星火水滴音",
  "tags": ["萌宠", "奶油风", "水滴音", "v2矢量"],
  "shapeKind": "rounded",
  "cornerRadiusDp": 10.5,
  "funcCornerRadiusDp": 11.5,
  "bottomRimDp": 1.8,
  "shadowStyle": "hard_rim",
  "fontKind": "rounded",
  "cornerLabelAlign": "bottom_end",
  "cornerLabelFg": "#FFFDF5",
  "cornerLabelOutlineColor": "#3A4E63",
  "cornerLabelOutlineWidthDp": 2.1,
  "customBackdropMode": "tile",
  "backdropLayers": [
    {"path": "M 6 6 m -1.4 0 a 1.4 1.4 0 1 0 2.8 0 a 1.4 1.4 0 1 0 -2.8 0 M 22 18 m -1.1 0 a 1.1 1.1 0 1 0 2.2 0 a 1.1 1.1 0 1 0 -2.2 0", "color": "#B8C4D0", "fill": true, "alpha": 0.45}
  ],
  "hideSpaceBarText": true,
  "spaceBarLayers": [
    {"path": "M 108 44 C 108 30 132 30 132 44 Z M 148 44 C 148 30 172 30 172 44 Z", "color": "#FFFDF9", "fill": true},
    {"path": "M 108 44 C 108 30 132 30 132 44 M 148 44 C 148 30 172 30 172 44", "color": "#2E4257", "fill": false, "strokeWidth": 1.6}
  ],
  "enterKeyLayers": [
    {"path": "M 42 16 L 42 26 L 22 26 M 28 20 L 22 26 L 28 32", "color": "#FFFFFF", "fill": false, "strokeWidth": 2.2}
  ],
  "topOverhangLayers": [
    {"path": "M 278 28 C 278 12 306 12 306 28 Z", "color": "#FFFDF9", "fill": true},
    {"path": "M 278 28 C 278 12 306 12 306 28", "color": "#2E4257", "fill": false, "strokeWidth": 1.5}
  ],
  "keyAccents": {
    "q": {
      "bg": "#FFFDF9",
      "bgBottom": "#EFEAE0",
      "fg": "#2E4257",
      "cornerLabel": "Q",
      "iconReplaceLegend": true,
      "iconLayers": [
        {"path": "M 6 19 C 6 10 18 10 18 19 Z", "color": "#E8C396", "fill": true},
        {"path": "M 6 19 C 6 10 18 10 18 19", "color": "#4A3525", "fill": false, "strokeWidth": 1.4}
      ]
    },
    "a": {"bg": "#FFFDF9", "bgBottom": "#EFEAE0", "fg": "#8A6A1E"}
  },
  "particleEffect": "star_sparks",
  "particleColor": "#E0A05C",
  "soundPackId": "water_drop",
  "soundPitch": 1.08,
  "soundBrightness": 1.12,
  "colors": {
    "isDark": false,
    "keyboardCanvas": "#E6ECEF",
    "keyboardCanvasBottom": "#DCE4E9",
    "keyCapBg": "#FFFDF9",
    "keyCapBgBottom": "#EFEAE0",
    "keyCapPressedBg": "#E2E8EE",
    "keyCapSecondaryBg": "#D5DFE7",
    "keyCapSecondaryBgBottom": "#C5D2DC",
    "keyCapSecondaryText": "#2E4257",
    "spaceBarBg": "#FFFDF9",
    "spaceBarBgBottom": "#EFEAE0",
    "accentKeyBg": "#4A6580",
    "accentKeyBgBottom": "#395068",
    "accentKeyText": "#FFFFFF",
    "keyBorder": "#BFCBD6",
    "keyShadow": "#9EB0C0",
    "keyPopupBg": "#FFFFFF",
    "keyTextPrimary": "#2E4257",
    "keyTextMuted": "#5F6B78",
    "capsuleTrackBg": "#DCE4EA",
    "capsuleSelectedBg": "#FFFFFF",
    "pulseHaloColor": "#4A6580",
    "cardElevatedBg": "#F7F9FB"
  }
}
```

#### Example B — `.tfpack` 32-Key Pop-Out Pedestal Root `theme.json` Snippet
```json
{
  "schema": "typefree.theme.v2",
  "id": "meadow-puppies-pack",
  "name": "牧场小狗探头包",
  "author": "Creator Name",
  "version": "1.0.0",
  "description": "32 键独立插画探头破框键帽，右下描边圆体角标与清脆水滴采样音",
  "tags": ["tfpack", "全异画", "破框键帽"],
  "shapeKind": "rounded",
  "cornerRadiusDp": 11.0,
  "keyBaseHeightRatio": 0.62,
  "keyArtOverflowTopDp": 5.5,
  "autoCornerLegend": true,
  "cornerLabelAlign": "bottom_end",
  "cornerLabelFg": "#FFFDF0",
  "cornerLabelOutlineColor": "#4A2511",
  "cornerLabelOutlineWidthDp": 2.3,
  "packAssets": {
    "backdropImage": "assets/backdrop.webp",
    "keyAtlasImage": "assets/key_atlas.webp",
    "keyAtlasCols": 8,
    "keyAtlasRows": 4,
    "audioTap1": "audio/tap_1.ogg",
    "audioSpace": "audio/space.ogg",
    "audioEnter": "audio/enter.ogg"
  },
  "colors": {
    "isDark": false,
    "keyboardCanvas": "#F8EFEA",
    "keyCapBg": "#FFE5EC",
    "keyCapSecondaryBg": "#F6D5DF",
    "accentKeyBg": "#8A5038",
    "accentKeyText": "#FFFDF5",
    "keyBorder": "#C99AA8",
    "keyShadow": "#B88493",
    "keyTextPrimary": "#4A2511",
    "keyTextMuted": "#7A5240"
  }
}
```
