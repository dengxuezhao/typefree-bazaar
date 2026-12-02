# TypeFree Theme & Layout AI Authoring Specification (`AI_SPEC.md`)

This document is the authoritative, self-contained machine specification for AI assistants and Coding Agents authoring TypeFree IME visual themes (`typefree.theme.v1`) and custom keyboard layouts (`typefree.layout.v1`).

- **Pure declarative data only**: Never output HTML tags (`<script>`, `<img>`, `<svg>`) or `javascript:` URLs in any string field. Maximum file size is `384 KB`.
- **Decoupled architecture**: Visual themes (`.tftheme.json`) never alter key positions; layouts (`.tflayout.json`) never hardcode colors.

---

## 1. Visual & Acoustic Theme Schema (`typefree.theme.v1`)

### 1.1 Top-Level Fields

| Field | Type | Required | Allowed Values / Range | Description |
| :--- | :--- | :---: | :--- | :--- |
| `schema` | string | Yes | `"typefree.theme.v1"` | Fixed schema identifier |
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
| `badgeAlpha` | float | No | `0.35` .. `1.0` (default `0.85`) | Opacity of swipe-up / sub-legend badges |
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
| `maxParticles` | int | No | `0` .. `64` (default `28`) | Particle pool cap |
| `overhangMascot` | string | No | `"none"` \| `"pixel_cat"` \| `"cyber_combo"` \| `"zen_woodfish"` \| `"zonai_pulse"` | Interactive spacebar mascot / ticker |
| `hideSpaceBarText` | boolean | No | `false` (default) \| `true` | Hides the default scheme/language label (`"中文"` / `"English"`), leaving a minimalist blank spacebar (or showing only `overhangMascot` / `spaceBarLabel`) |
| `spaceBarLabel` | string | No | `<= 56` plain chars (supports `\n` up to 3 lines) | Custom spacebar legend inscription that **replaces** the default scheme label (e.g. `"TAKE YOUR HEART\n★ PHANTOM THIEVES"`, `"KUROMI ♡"`) |
| `spaceBarTicker` | string | No | `<= 14` plain chars | Custom mini ticker badge during active typing (e.g. `"★ PHANTOM"`, `"◈ NERV"`) |
| `spaceBarFontSizeSp` | float | No | `0.0` (auto, default) or `7.5` .. `16.0` | Explicit spacebar text font size in `sp` |
| `spaceBarMaxLines` | int | No | `1` .. `3` (default `1`, auto-expands on `\n`) | Maximum lines on spacebar (enables multi-line wrap without `...` truncation) |
| `keyAccents` | object | No | Up to `12` entries `{ "<target>": { "bg": "#RRGGBB", "fg": "#RRGGBB" } }` | Per-key novelty keycaps (`"q"`, `"w"`, `"a"`, `"s"`, `"d"`, `"esc"`, `"shift"`, `"backspace"`, `"123"`) or per-row gradient overrides (`"row0"`..`"row3"`). Must keep `contrast(fg, bg) >= 3.2:1`. |
| `soundPackId` | string | No | `"system"` \| `"hifi_thocky"` \| `"cherry_blue"` \| `"topre_silent"` \| `"retro_typewriter"` \| `"water_drop"` | Synthesized mechanical switch audio |
| `hapticScale` | float | No | `0.5` .. `1.5` (default `1.0`) | Haptic crispness multiplier |
| `colors` | object | Yes | Palette object (see §1.2) | Primary color tokens |
| `darkColors` | object | No | Palette object (see §1.2) | Optional dark-mode companion palette for dual-polarity themes |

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
3. `contrast(keyTextMuted, eff_bg) >= 2.4:1` (**WARNING** if below `2.4`).
4. `contrast(keyTextPrimary, keyboardCanvas) >= 3.0:1` (**WARNING** if below `3.0`).
5. **Dark theme depth rule**: On dark canvases (`#0A0D14`..`#1A1F2B`), make `keyCapBg` noticeably lighter than `keyboardCanvas` and set `keyTopHighlight` + `keyBorder` so keys do not muddy into the background.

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

---

## 2. Custom Keyboard Layout Schema (`typefree.layout.v1`)

A layout defines key geometry in **one** of two modes:
- **Mode A — Weighted N-Row (`rows`)**: 3 to 7 rows; each row has `rowWeight` and `keys[]` (`role`, `text`, `label`, `swipeUpText`, `longPressText`, `widthWeight`, `isAccent`). Insert `{"role": "spacer", "widthWeight": 1.0}` to create split ergonomic gaps.
- **Mode B — Arbitrary 2D Grid (`gridCols`, `gridRows`, `positionedKeys`)**: Exact `(colX, rowY, colSpan, rowSpan)` coordinates inside `[0, gridCols] x [0, gridRows]` (`gridCols` in `3..24`, `gridRows` in `2..8`). Supports multi-row vertical keys (such as a `rowSpan: 2.0` tall Enter or center thumb backspace).

### 2.1 Allowed Key `role` Values (19 Roles)

- `char`: Commits `text` (must set `"text": "q"` etc.; supports `swipeUpText` and `longPressText`).
- `shift_or_clear`: Shift in English / clear composing code in Chinese.
- `backspace`: Repeating delete + swipe-up undo/clear (**MANDATORY — every layout must have at least one `backspace`**).
- `space_smart`: Commits 1st candidate / inserts space + horizontal cursor slide + hold-to-voice.
- `enter_smart`: Context-aware Send / Search / Done / Return (`"isAccent": true` recommended).
- `comma_smart` / `period_smart`: Chinese/English smart punctuation + 2nd/3rd candidate quick-select.
- `layer_symbol_emoji`: Switches to 3×4 Nine-Grid Number Pad / 123 symbols (swipe-up opens Emoji).
- `language_toggle`: Toggles Chinese / English (long-press opens system IME picker).
- `tab`, `escape`, `arrow_left`, `arrow_right`, `arrow_up`, `arrow_down`: Developer navigation keys.
- `clipboard_open`, `voice_panel_open`, `undo_action`: One-tap productivity action keys.
- `spacer`: Invisible layout gap (consumes space without rendering a key).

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
  "nameEn": "Split Dual-Space Center Backspace (2D)",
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

1. **Zero-Server Lossless QR Scan (Desktop -> Phone)**:
   - If you have shell access to `./tools/tf-theme`, run `./tools/tf-theme render <file> --out previews/<id>.svg` (which embeds a scannable `TF2:`/`TFL2:` QR code directly in Panel 4) or `./tools/tf-theme qr <file> --out previews/<id>-qr.svg`.
   - The `TF2:` (theme) and `TFL2:` (layout) offline payloads preserve **100% of visual, audio, coordinate, `#AARRGGBB` alpha, `darkColors`, and metadata (`id`, `name`, `author`, `tags`, `description`) fields** with zero server relay.
   - Instruct the user: *"Open **TypeFree → 键盘 → 外观集市 → 📷 扫码/导入** and choose Camera Scan or Pick Photo QR to auto-fill the live sandbox."*
2. **Phone Clipboard 1-Tap Auto-Detect (Mobile AI Chat -> Keyboard Top Bar)**:
   - When the user copies your JSON block (even inside ```` ```json ```` fences) or `TF2:`/`TFL2:` string on their phone and pops up the TypeFree keyboard in any app, the keyboard top bar automatically shows **`🎨 发现皮肤「Name」· [一键试戴]`** (or **`⌨️ 发现配列「Name」· [一键启用]`**) for 1-tap activation without opening Settings.
3. **Unified Clipboard Paste & Deep-Link (`📷 扫码/导入`)**:
   - In **TypeFree → 键盘 → 外观集市 → `📷 扫码/导入`**, tapping **Paste Clipboard Code / JSON** (or expanding manual input) accepts **BOTH `.tftheme.json` themes and `.tflayout.json` layouts**, as well as `TF2:`/`TFL2:`/`TFPACK:` strings and `typefree://theme-preview?t=...` / `typefree://theme-preview?l=...` URIs.

---

## 4. Theme Engine v2.0 Multi-Layer Vector Extensions & `.tfpack` Rich Asset Packs

### 4.1 Theme Engine v2.0 Pure-Vector Fields (Zero Bitmap, `TF2:` `0x40` Wire Compatible)
- **Vertical Keycap Micro-Gradients** (inside `colors` / `darkColors`): `keyCapBgBottom`, `keyCapSecondaryBgBottom`, `spaceBarBgBottom`, `accentKeyBgBottom`.
- **Per-Key `keyAccents` v2 Overrides**: `bgBottom`, `border`, `shadow`, `subFg`, `cornerLabel` (`<= 4` chars), `iconLayers` (`<= 3` SVG layers in `24x24` viewBox), `iconReplaceLegend` (`true` replaces letter with icon + top-left `cornerLabel`).
- **Multi-Color Vector Layers (`SvgVectorLayer`: `{ "path", "color", "fill", "strokeWidth", "alpha" }`)**:
  - `backdropLayers` (`<= 4`, `360x220` viewBox)
  - `spaceBarLayers` (`<= 5`, `200x44` viewBox)
  - `enterKeyLayers` (`<= 4`, `64x44` viewBox)
  - `topOverhangLayers` (`<= 4`, `360x28` viewBox — rendered inside the existing `28.dp` floating overhang above the top divider, zero extra layout height)
- **Tactile & Shader Controls**:
  - `shadowStyle`: `"hard_rim"` | `"soft_elevation"`
  - `aspectMode`: `"meet"` | `"slice"` | `"stretch"`
  - `shaderEffect`: `"none"` | `"frosted_refraction"` | `"gyro_holo_foil"`
  - `soundPitch` (`0.75..1.35`), `soundBrightness` (`0.60..1.40`)
  - `stickerColor`, `stickerTargets` (e.g. `["a","e","i","o","u"]`)

### 4.2 `.tfpack` Rich Theme Archive (`<= 1.5 MB` ZIP, Zero Official Website Bandwidth)
- **Archive Structure** (`<= 24` entries, `<= 1.5 MB` compressed, `<= 4.0 MB` uncompressed, allowed extensions `.json`, `.webp`, `.png`, `.ogg`, `.wav`):
  - `theme.json` (root manifest with `"schema": "typefree.theme.v2"` and optional `"packAssets"`)
  - `assets/backdrop.webp`, `assets/spacebar.webp`, `assets/enter.webp`, `assets/key_<id>.webp`
  - `assets/overhang_idle.webp`, `assets/overhang_left.webp`, `assets/overhang_right.webp` (event-driven left/right paw animation on keystrokes, `0` redraw at rest)
  - `audio/tap_1.ogg`, `audio/tap_2.ogg`, `audio/space.ogg`, `audio/enter.ogg` (`<= 48 KB` per sample)
- **CLI Packaging & Verification**:
  ```bash
  python3 tools/tf_theme.py pack my-pack-dir/ --out my-pack.tfpack --qr-out previews/my-pack-qr.svg
  python3 tools/tf_theme.py lint my-pack.tfpack
  ```
- **QR & Distribution**: `TFPACK:<theme_id_or_https_url>#<sha256_prefix16>` resolves via GitHub Releases (`tfpacks-v1`) + CDN mirrors (`ghfast.top` / `gh-proxy.com`), never via `typefree.xuezhao.space`.
