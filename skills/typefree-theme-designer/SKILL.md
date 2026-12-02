---
name: typefree-theme-designer
description: Design, validate, preview (with zero-server lossless TF2:/TFL2: QR codes), and publish custom mechanical-switch themes (.tftheme.json) and arbitrary 2D/N-row keyboard layouts (.tflayout.json) for TypeFree IME.
---

# TypeFree Theme & Custom Grid Layout Designer Skill

Read [`../../AI_SPEC.md`](../../AI_SPEC.md) for the complete `typefree.theme.v1` and `typefree.layout.v1` schema, enum values, contrast ratios, and 2D coordinate rules, and use `./tools/tf-theme` (from the Bazaar repository root) to validate, render lossless offline QR previews, and index every artifact.

## Mandatory Agent Workflow

Never deliver an untested JSON file. Execute these steps in order:

1. **Clarify Aesthetic & Ergonomic Goals (if unspecified)**:
   - If the user only pasted a generic starter prompt without describing a style yet, ask 2–3 concise questions (e.g., visual theme/IP inspiration, dark vs light polarity, preferred switch sound `hifi_thocky` / `cherry_blue` / `topre_silent` / `retro_typewriter` / `water_drop`, and whether they also want a custom 2D/split key layout).
2. **Read [`AI_SPEC.md`](../../AI_SPEC.md)** to confirm valid enums (`shapeKind`, `candidateStyle`, `soundPackId`, `particleEffect`, `overhangMascot`, `backdropPattern`, `cornerSticker`, `role`) and universal customizer capabilities:
   - **4-Zone Color Blocking & Novelty Keys**: Use `keyCapBg` (alpha), `keyCapSecondaryBg` + `keyCapSecondaryText` (modifiers), `spaceBarBg` + `spaceBarText` (spacebar), `accentKeyBg` + `accentKeyText` (Enter), plus optional `keyAccents` (`"esc"`, `"w"`, `"a"`, `"s"`, `"d"`, or `"row0"`..`"row3"` gradient rows) and `spaceBarLabel` / `spaceBarTicker` so themed keyboards never degenerate into flat recolors.
   - **Custom AI Vector Backdrops & Corner Stickers**: Beyond built-in patterns/stickers, you can draw **any custom IP motif or pattern** with pure sandboxed SVG Path `d` commands (`M/L/H/V/C/S/Q/T/A/Z` + coordinates, zero XML tags):
     - `customStickerPath` (`24×24` viewBox, `<= 280` chars) + `customStickerFill` for keycap corner badges;
     - `customBackdropPath` (`<= 640` chars) + `customBackdropMode` (`"tile"` `32×32` seamless tile or `"cover"` `100×60` full-canvas emblem) + `customBackdropFill` for bespoke keyboard canvas engravings. All custom fields pack losslessly into `TF2:` offline QR codes!
3. **Author or scaffold** the file under `themes/<id>.tftheme.json` or `layouts/<id>.tflayout.json` (run `./tools/tf-theme init <id> --kind theme|layout --out <path>` or write the JSON directly).
4. **Run Deterministic Audit (`lint`)**:
   ```bash
   ./tools/tf-theme lint themes/<id>.tftheme.json
   ./tools/tf-theme lint layouts/<id>.tflayout.json
   ```
   - Fix every `[ERROR]` and aim for `0` `[WARNING]` items:
     - `keyTextPrimary` vs `keyCapBg` (or `keyboardCanvas` when `shapeKind == "keyless_borderless"`) must be `>= 4.2:1`.
     - `accentKeyText` vs `accentKeyBg` must be `>= 3.2:1`.
     - `keyTextMuted` vs `keyCapBg` should be `>= 2.4:1`.
     - Core hex colors must have alpha `>= 204` (`#RRGGBB` opaque hex recommended; use top-level `keyCapAlpha` for glass translucency).
     - Layouts must contain `"backspace"`, at least `5` `"char"` keys, stay strictly inside `[0, gridCols] x [0, gridRows]`, and have `0` key bounding-box overlaps (`<= 6%` IoU).
5. **Render Preview & Lossless Offline QR (`render` + `qr`)**:
   ```bash
   # Renders 4-panel stress-matrix SVG with embedded lossless TF2:/TFL2: QR code (or interactive .html with WebAudio switch synth)
   ./tools/tf-theme render themes/<id>.tftheme.json --out previews/<id>.svg

   # Optional standalone crisp QR SVG (or omit --out to print raw TF2:/TFL2: string)
   ./tools/tf-theme qr themes/<id>.tftheme.json --out previews/<id>-qr.svg
   ```
   - When pairing a custom layout showcase, pass `--layout layouts/<layout-id>.tflayout.json`, or pass `layouts/<layout-id>.tflayout.json` directly as `<file>` to generate a `TFL2:` layout preview + QR!
6. **Deliver Clean Phone Loading Instructions**:
   - Show the rendered SVG/QR image (or raw JSON + `TF2:`/`TFL2:` string if running in a text-only chat) and tell the user:
     - **扫码上机（推荐）**：打开手机 **TypeFree → 键盘 → 外观集市 → `📷 扫码/导入`**，直接选「摄像头扫码」扫预览图上的二维码（或选「相册选图识码」），皮肤/配列会 100% 无损填入顶栏沙盒试打。
     - **手机复制一键试戴**：若在手机上聊天，直接复制 JSON 代码块或 `TF2:`/`TFL2:` 离线码，任意弹出 TypeFree 键盘即可点顶栏 **`[一键试戴]`**；也可在 **`外观集市 → 📷 扫码/导入`** 点击「粘贴剪贴板口令 / JSON 一键填入」（同一入口同时支持 `.tftheme.json` 皮肤与 `.tflayout.json` 配列）。
7. **Publish to Official TypeFree Bazaar (PR Workflow & No-GitHub Proxy Track)**:
   - Always proactively tell the creator how to submit their finished theme/layout to the official marketplace (`https://github.com/dengxuezhao/typefree-bazaar`) to share with all users (and claim campaign Pro rewards if active):
   - **Track A — GitHub Pull Request (for Coding Agents / GitHub users)**:
     1. Fork `https://github.com/dengxuezhao/typefree-bazaar` and add **ONLY** `themes/<id>.tftheme.json` or `layouts/<id>.tflayout.json` (**NEVER modify `bazaar/index.json` in a PR** — GitHub Actions rebuilds `bazaar/index.json` automatically on merge to prevent merge conflicts). Ensure `wallpaperLocalPath` is NOT set (marketplace themes must be portable pure-parameter/SVG designs).
     2. Run all three local pre-PR checks (`0` errors, `0` rejected):
        ```bash
        python3 ./tools/tf_theme.py lint themes/<id>.tftheme.json
        python3 ./tools/check_pr_quality.py --repo-root . --targets themes/<id>.tftheme.json
        python3 ./tools/tf_theme.py build-bazaar . --out /tmp/index.check.json
        ```
     3. Open a Pull Request following `.github/pull_request_template.md`: fill out design highlights (`>= 3` coordinated sensory dimensions), attach **2 real phone screenshots** (normal typing view + candidate/voice/assistant panel view), and check the reward claim option in Section 4 if participating in the co-creation campaign.
   - **Track B — No-GitHub Proxy Submission (for Mobile / Doubao / Web Chat users)**:
     - If the user does not use GitHub, tell them to take **2 real phone screenshots** after applying the theme/layout, generate/copy the `TF2:` / `TFL2:` token (via TypeFree `外观集市 → 我的 → 复制离线码` or `https://typefree.xuezhao.space/campaign/`), and post the screenshots in TypeFree QQ group `801143863` followed by `@群机器人 /打卡 群昵称 + 申请上架集市 + TF2:口令` (or post in the Coolapk/community campaign thread) so maintainers can package and merge a credited PR on their behalf.
6. **Theme v2.0 Multi-Layer SVG & `.tfpack` Rich Packs**:
   - Prefer **Theme Engine v2.0 pure-vector fields** (`spaceBarLayers`, `enterKeyLayers`, `topOverhangLayers`, `backdropLayers`, `keyAccents.<key>.iconLayers` + `border`/`shadow`/`subFg`/`cornerLabel`, `shadowStyle: "soft_elevation"`, vertical micro-gradients `*BgBottom`, `soundPitch`/`soundBrightness`) whenever geometric/icon art suffices — it stays 100% offline inside a single `TF2:` QR code (`0x40` extension)!
   - When the user wants photographic/painterly art (青绿山水、树脂滴胶键帽、全息闪卡 `shaderEffect: "gyro_holo_foil"`、实时磨砂折射 `shaderEffect: "frosted_refraction"`、顶沿互动趴趴猫 `overhang_idle/left/right.webp`、客制化实录轴体 `.ogg`/`.wav` `<= 48 KB`), package a `.tfpack` (`<= 1.5 MB`) with `python3 tools/tf_theme.py pack <dir> --out <id>.tfpack` and share via local `.tfpack` import or `TFPACK:<id>#<sha16>` QR. Remind creators not to bundle copyrighted commercial game/anime official artwork into public Bazaar submissions.
