---
name: typefree-theme-designer
description: Design, validate, preview (mobile keyboard + macOS/Windows desktop horizontal & vertical candidate bar with zero-server lossless TF2:/TFL2: QR codes or .tfpack rich packs), and publish unified cross-platform themes (.tftheme.json / .tfpack) and arbitrary 2D/N-row keyboard layouts (.tflayout.json, including split layer_symbol + layer_emoji) for TypeFree IME v4.0+.
---

# TypeFree Unified Theme v2.0 (Mobile + Desktop), `.tfpack` Rich Pack & Custom Grid Layout Designer Skill

Read repo-root `AI_SPEC.md` (direct mirror: https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md ) for the complete `typefree.theme.v1` / `v2.0`, `.tfpack`, and `typefree.layout.v1` schema, exact SVG viewBoxes, contrast gates, and 2D coordinate rules, and use `./tools/tf-theme` (`python3 tools/tf_theme.py` from the Bazaar repository root) to validate, pack, render lossless QR previews, and index every artifact.

## Mandatory Agent Workflow

Never deliver an untested JSON or `.tfpack` file. Execute these steps in order:

1. **Clarify Aesthetic, Platform & Ergonomic Goals (if unspecified)**:
   - If the user only pasted a generic starter prompt without describing a style yet, ask 2–3 concise questions:
     - **目标平台**：`全平台通用（默认）` / `仅手机` / `仅桌面` — mobile (Android / iOS) and desktop (macOS / Windows) share **ONE** `.tftheme.json` / `.tfpack` and **ONE** skill (`typefree-theme-designer`), with shared core color/font/candidate tokens plus optional platform extensions (`keyAccents` / 32-key atlas for mobile; `desktop` block + `packAssets.desktopBackdropImage` / `desktopBadgeImage` for macOS & Windows).
     - **美学与手感**：visual theme/IP inspiration, dark vs light polarity, preferred switch sound (`hifi_thocky` / `cherry_blue` / `topre_silent` / `retro_typewriter` / `water_drop`), and whether they want a pure-offline `TF2:` QR vector skin, a `.tfpack` 32-key illustrated character pack, or a custom 2D/N-row layout (e.g. WeChat-style split `layer_symbol`「符」+ `layer_emoji`「表情」bottom row).

2. **Choose the Optimal Capability Tier (Read `AI_SPEC.md` §1–§4 / https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md )**:
   - **Tier A — Theme Engine v2.0 Multi-Layer Vector + Unified Desktop Candidate Styling (Default Recommendation · 100% Offline `TF2:` QR)**:
     - Best whenever clean geometric/hand-drawn vector art suffices — zero server needed, scans instantly offline via a single `TF2:` QR code (`0x40` wire extension, applies uniformly to mobile 26-key QWERTY / 9-key T9 and macOS/Windows desktop candidate windows):
     - **Spherical PBT Micro-Gradients & Soft Shadow**: Set `*BgBottom` (`keyCapBgBottom`, `keyCapSecondaryBgBottom`, `spaceBarBgBottom`, `accentKeyBgBottom`) and optional `shadowStyle: "soft_elevation"`, plus acoustic tuning `soundPitch` (`0.75..1.35`) & `soundBrightness` (`0.60..1.40`).
     - **Optional Cross-Platform `desktop` Block (`TF2:` bit `0x0800`, safely ignored on mobile)**: Refine macOS & Windows candidate windows via `backdropMaterial` (`gradient` / `solid` / `vibrancy`), `panelOpacity` (`0.55..1.0`), `shadowStyle` (`soft` / `hard` / `none`), `paddingH` (`4..24`), `paddingV` (`4..20`), `itemSpacing` (`2..16`), `highlightCornerDp` (`-1` or `0..20`), `highlightBgBottom` (hex vertical highlight gradient), `showHeaderDivider` (`bool`), `indexNumberStyle` (`normal` / `muted` / `hidden`), `indexColor` / `commentColor` (hex), `fontFamily` (`<= 48` chars), `badgePlacement` (`none` / `top_right` / `bottom_right` / `top_left`), `backdropImageAlpha` (`0.05..1.0`), and `hidePreeditHeader` (`bool`). Note Windows TSF in-process popup graceful degradation: colors, `highlightBgBottom` gradient, corners, borders, padding, spacing, `fontFamily`, index/comment styling, divider, and `hidePreeditHeader` all apply faithfully, while `vibrancy` and raster overlays gracefully fall back to high-contrast solid/gradient cards.
     - **4 Multi-Color Vector Canvases (`SvgVectorLayer`)**:
       - `backdropLayers` (`<= 4` layers: **`32×32`** tile when `customBackdropMode == "tile"`, or **`100×60`** full canvas when `"cover"`);
       - `spaceBarLayers` (`<= 5` layers, **`280×46`** viewBox; set `"hideSpaceBarText": true` for unobstructed centerpiece art);
       - `enterKeyLayers` (`<= 4` layers, **`64×44`** viewBox);
       - `topOverhangLayers` (`<= 4` layers, **`360×28`** viewBox — peeking characters/crests inside the `28.dp` non-touch-intercepting top overhang!).
     - **Novelty Keys, Outlined Bubble Corner Labels & Targeted Stickers**: `keyAccents` (`<= 48` keys on `"q"`..`"m"`, `"comma"`, `"period"`, `"shift"`, `"backspace"`, or `"row0"`..`"row3"`; **every entry MUST include `"bg"`** — set `"bg"` equal to `colors.keyCapBg` if keeping base key color; **never set `iconLayers` on `"row0"`..`"row3"`**, and on alpha keys with `iconLayers`, MUST either set `"cornerLabel": "Q"` OR set `"iconReplaceLegend": false` so letters never vanish; customize Space/Enter via `colors.spaceBarBg`+`spaceBarLayers` and `colors.accentKeyBg`+`enterKeyLayers`), global `cornerLabelAlign` / `cornerLabelFg` / `cornerLabelOutlineColor` / `cornerLabelOutlineWidthDp` (`0.0..3.5`), plus `customStickerPath` (`24×24`, `<= 280` chars) with `stickerColor` and `stickerTargets` (`<= 48` key IDs).
     - **Typography Scales & Day-Level Dynamic Widgets**: Optional `keyFontScale` / `subFontScale` (`0.80..1.25`), declarative `dynamicSlots` (`weekday_progress` with optional `todayColor` current-day highlight, or `month_progress`, encoded in `TF2:` `0x0400` alongside static `spaceBarLayers` fallback), and `spaceBarLabel` (`<= 140` chars) weekday/countdown placeholders (`{weekday_zh}`, `{weekday_mood}`, `{weekday:Mon|...|Sun}`, `{days_until:YYYY-MM-DD}`).
     - **QR Compactness Rule**: `./tools/tf-theme qr` supports ISO/IEC 18004 Versions 1..40 (`<= 4,296` chars; aim for `<= 1,852` chars / Version 25 for fast phone camera scanning) by reusing relative SVG path fragments (`c`, `s`, `q`, `l`, `a`) across repeated motifs so `zlib` compresses them tightly. Note that `keyBaseHeightRatio`, `keyArtOverflowTopDp`, and `autoCornerLegend` only visually activate when `.tfpack` raster key sprites are present (see `AI_SPEC.md` §4.3–§4.4).
   - **Tier B — `.tfpack` 32-Key Pop-Out Pedestal, Desktop Overlays, Shader & Sampled Audio Pack (`v4.0.1+`)**:
     - Best when the user wants **every key to have a distinct raster illustration**, **character ears/heads popping out above half-height rounded keycaps**, **desktop candidate window backdrop/badge artwork**, **painterly landscapes**, **shaders**, or **recorded switch audio**:
     - **32-Key Sprite Atlas + Pop-Out Half-Height Pedestal**: Put an `8×4` sprite sheet (`<= 1280×720`) at `assets/key_atlas.webp` (`packAssets.keyAtlasImage`, default order: `q..p, a..l, z..m, shift, backspace, sym_123, lang, space, enter` + automatic T9 fallback), set `"keyBaseHeightRatio": 0.62` + `"keyArtOverflowTopDp": 5.5` so character heads pop above the lower rounded pedestal without clipping, and set `"autoCornerLegend": true` + `"cornerLabelAlign": "bottom_end"` + `"cornerLabelFg"` + `"cornerLabelOutlineColor"` + `"cornerLabelOutlineWidthDp": 2.3` (`0.0..3.5`) for crisp outlined bubble letters!
     - **Desktop `.tfpack` Raster Overlays**: Add `assets/desktop_backdrop.webp` (`packAssets.desktopBackdropImage`, blended via `desktop.backdropImageAlpha`) and/or `assets/desktop_badge.webp` (`packAssets.desktopBadgeImage`, placed via `desktop.badgePlacement`) alongside mobile assets in the same `.tfpack` archive (macOS AppKit & Windows companion/WPF render full overlays; Windows TSF in-process popups gracefully degrade to solid/gradient cards).
     - **Optical Shaders, Interactive Paws & Custom Switch Samples**: Supports `"shaderEffect": "frosted_refraction"` (`O(1)` frosted-jade keycaps over `assets/backdrop.webp`) or `"gyro_holo_foil"` (tilt-reactive holographic foil, `0` redraw at rest), `assets/overhang_idle|left|right.webp` (paw-swapping mascot), and `audio/tap_1|tap_2|space|enter.ogg|.wav` (`<= 48 KB` each).

3. **Author, Pack & Run Deterministic Audit (`lint`)**:
   ```bash
   # Pure-vector theme or 2D layout
   ./tools/tf-theme lint themes/<id>.tftheme.json
   ./tools/tf-theme lint layouts/<id>.tflayout.json

   # Rich .tfpack archive (<= 1.5 MB compressed, <= 48 entries)
   ./tools/tf-theme pack <pack_dir>/ --out <id>.tfpack --qr-out previews/<id>-qr.svg
   ./tools/tf-theme lint <id>.tfpack
   ```
   - Fix every `[ERROR]` and aim for `0` `[WARNING]` items (`contrast(keyTextPrimary, eff_bg) >= 4.2:1`, `contrast(accentKeyText, accentKeyBg) >= 3.2:1`, `contrast(keyCapSecondaryText ?? keyTextPrimary, keyCapSecondaryBg) >= 3.2:1` when `shapeKind != "keyless_borderless"`, `contrast(keyTextMuted, eff_bg) >= 2.4:1`, opaque `#RRGGBB` core colors, and `0` hitbox overlaps on 2D layouts).

4. **Render Stress-Matrix Preview, Visually Self-Inspect & Emit Standalone Crisp Offline QR (`render` + `qr`)**:
   ```bash
   ./tools/tf-theme render themes/<id>.tftheme.json --out previews/<id>.svg
   ./tools/tf-theme qr themes/<id>.tftheme.json --size 720 --out previews/<id>-qr.svg
   ```
   - `render` renders **BOTH** the full Mobile Theme Engine v2.0 vector stack (Panels 1–4: `backdropLayers`, `topOverhangLayers`, `spaceBarLayers`, `enterKeyLayers`, `*BgBottom` micro-gradients, per-key `iconLayers`, `iconReplaceLegend` + outlined `cornerLabel`, `stickerTargets`, plus split `layer_symbol`「符」& `layer_emoji` smiley keys on layouts) **AND** the **Desktop Horizontal + Vertical Candidate Window Preview (Panel 5)** (`backdropMaterial`, `panelOpacity`, `shadowStyle`, `paddingH`/`paddingV`, `itemSpacing`, `highlightCornerDp`/`highlightBgBottom`, `showHeaderDivider`/`hidePreeditHeader`, `indexNumberStyle`/`indexColor`, `commentColor`, `fontFamily`, `badgePlacement`, and desktop `.tfpack` overlay indicators). **Before delivering**, convert `previews/<id>.svg` to PNG (or open/inspect it directly) and **visually self-check BOTH the mobile keyboard AND the desktop horizontal/vertical candidate bar**: character/face proportions, zero icon-over-legend overlap, top overhang clearance over left candidates, crisp corner-label contrast, desktop translucency/highlight gradient legibility, and index/comment readability; refine SVG paths or `desktop` tokens and re-render if anything looks off.
   - Always generate and share the standalone `<id>-qr.svg` alongside `<id>.svg` whenever QR version exceeds v15 (`> ~758` chars) so phone cameras scan effortlessly (`>= 5px` per module).

5. **Deliver Clean Phone Loading Instructions & Proactively Guide Iteration (`Official Full Edition`)**:
   - **扫码上机（推荐）**：打开手机 **TypeFree → 键盘 → 外观集市 → `📷 扫码/导入`**，选「摄像头扫码」对准独立高清 `TF2:` / `TFL2:` / `TFPACK:` 二维码即可自动填入顶栏实时沙盒试打；本地 `.tfpack` 文件可在 **外观集市 → 定制工坊** 点击 **「📦 从手机文件导入键盘皮肤包」** 直接加载。
   - **手机复制试戴**：若复制紧凑 `TF2:`/`TFL2:` 离线码或短 JSON（`<= 4,000` 字符），弹出键盘即可点顶栏 **`[一键试戴]`**；若多图层/双模 JSON 超过 `3,800` 字符（顶栏自动识别在 `4,000` 字符处截断），请引导用户在 **`外观集市 → 📷 扫码/导入`** 点击 **「粘贴剪贴板口令 / JSON 一键填入」**（完整读取原始剪贴板无截断）。
   - **主动询问微调与上架意愿（必做）**：交付二维码与预览图后，主动询问用户真机试敲后是否需要微调配色、键帽圆角、轴体音调（`soundPitch` / `soundBrightness`）或插画细节，并主动告知下方 **2 种发布与上架通道**（很多普通用户不知道做完怎么发布）。

6. **Guide the User to Publish to Official TypeFree Bazaar (Beginner Zero-GitHub Track & PR Track)**:
   - **Creator Copyright Warranty**: Public Bazaar submissions must only contain original, public-domain, or creator-authorized graphics/fonts/audio (never rip copyrighted commercial game/anime/IP sprites such as official `©MALTESE` assets into public submissions; `wallpaperLocalPath` must remain unset, and sensory traits in `check_pr_quality.py` must be `>= 3`).
   - **Track A — 免 GitHub 群内一键代上架（最适合普通用户 · 30 秒搞定，优先向非技术用户介绍）**:
     1. 手机扫码/导入实装后，截 **2 张真机实拍图**（第 1 张：普通打字态展示键帽；第 2 张：候选词 / 语音面板 / Jev 军师态展示可读性）。
     2. 加入 TypeFree 官方反馈 QQ 群 `801143863`（或在酷安/小红书活动帖评论区），发出 **`2 张真机图 + 创作者署名 + TF2:/TFL2: 口令（或 .tfpack 包）`**（QQ 群内可直接发 `@群机器人 /打卡 你的署名 + 申请上架集市 + TF2:口令`）：纯矢量皮肤与配列合入「外观集市」列表永久署名；`.tfpack` 包由维护者挂载至 `tfpacks-v1` Release CDN 并生成官方 `TFPACK:` 免流扫码卡。
   - **Track B — GitHub Pull Request（适合开发者，或由当前电脑端 AI Agent 自动代提 PR）**:
     - 若用户在电脑端使用 Claude Code / Cursor / Antigravity / Codex，主动询问：*「需要我直接帮你运行质检、Fork `dengxuezhao/typefree-bazaar` 并创建 Pull Request 吗？你只需提供创作者署名和 2 张真机截图即可。」*
     1. **Pure-vector themes & layouts**: Fork `https://github.com/dengxuezhao/typefree-bazaar` and add **ONLY** `themes/<id>.tftheme.json` or `layouts/<id>.tflayout.json` (**NEVER edit `bazaar/index.json` manually** — GitHub Actions rebuilds it on merge, making the item live in the in-app Bazaar list).
     2. **`.tfpack` rich packs (via GitHub Issue or QQ Group)**: Because `.tfpack` archives contain raster/audio assets distributed via the `tfpacks-v1` Release CDN + `TFPACK:<id>#<sha16>` QR (not indexed as bare JSON in `themes/`, GitHub PRs require repo file diffs, and GitHub attachments reject raw `.tfpack` extensions), rename or zip the archive as **`<id>.tfpack.zip`** and open a **GitHub Issue** on `dengxuezhao/typefree-bazaar` (or share in QQ Group `801143863`) with 2 real phone screenshots so maintainers can restore `<id>.tfpack` onto `tfpacks-v1` and publish its `TFPACK:` QR card.
     3. Run local pre-PR checks (`0` errors, `>= 3` sensory traits, `0` rejected):
        ```bash
        python3 ./tools/tf_theme.py lint themes/<id>.tftheme.json
        python3 ./tools/check_pr_quality.py --repo-root . --targets themes/<id>.tftheme.json
        python3 ./tools/tf_theme.py build-bazaar . --out /tmp/index.check.json
        ```
     4. Open a Pull Request following `.github/pull_request_template.md` with **2 real phone screenshots** and confirm the material authorization checkbox.
