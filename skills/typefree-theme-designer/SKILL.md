---
name: typefree-theme-designer
description: Design, validate, preview, and publish custom mechanical-switch themes (.tftheme.json) and arbitrary 2D/N-row keyboard layouts (.tflayout.json) in a TypeFree Bazaar repository using the tf-theme CLI.
---

# TypeFree Theme & Custom Grid Layout Designer Skill

Read [`../../AI_SPEC.md`](../../AI_SPEC.md) for the complete `typefree.theme.v1` and `typefree.layout.v1` schema, enum values, contrast ratios, and 2D coordinate rules, and use `./tools/tf-theme` (from the Bazaar repository root) to validate, preview, and index every artifact.

## Mandatory Agent Workflow

Never deliver an untested JSON file. Execute these steps in order from the Bazaar repository root:

1. **Read [`AI_SPEC.md`](../../AI_SPEC.md)** to confirm valid enums (`shapeKind`, `candidateStyle`, `soundPackId`, `particleEffect`, `overhangMascot`, `role`) and numeric bounds.
2. **Author or scaffold** the file under `themes/<id>.tftheme.json` or `layouts/<id>.tflayout.json` (you can run `./tools/tf-theme init <id> --kind theme|layout --out <path>` or write the JSON directly).
3. **Run Deterministic Audit (`lint`)**:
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
4. **Render Stress-Matrix Preview (`render`)**:
   ```bash
   ./tools/tf-theme render themes/<id>.tftheme.json --out previews/<id>.svg
   ```
   - When pairing a custom layout showcase, pass `--layout layouts/<layout-id>.tflayout.json`.
5. **Rebuild the Marketplace Index (`build-bazaar`)**:
   ```bash
   ./tools/tf-theme build-bazaar . --out bazaar/index.json
   ```
   - Confirm `(0 rejected)` in the CLI output so every theme and layout is admitted with its `sha256` pin.
