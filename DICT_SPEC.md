# TypeFree Custom Dictionary, Codetable & Rime Schema Specification (`DICT_SPEC.md`)

This document is the authoritative machine specification for AI assistants and Coding Agents converting user word lists, Sogou `.scel` cell dictionaries, CSV/Excel glossaries, plain-text vocabularies, or desktop Rime configurations into **TypeFree IME** import standards.

---

## 1. Choosing the Right Target Format

TypeFree offers **built-in 1-tap open-source presets** plus **4 custom import targets** depending on how the user inputs text:

| Target | Best For | Output File | Phone Import Entry in TypeFree (`v4.0.1+`) |
| :--- | :--- | :--- | :--- |
| **0. Official 1-Tap Presets & Bazaar Schemas (Check First!)** | **XKJD6 (`星空键道6`)**, **Wubi 86 (`五笔86`)**, **Tiger (`虎码字词/单字`)** *(both editions)*; plus **Yi (`逸码`)**, **Cangjie 5 (`仓颉五代`)**, **Quick 5 (`速成五代`)**, **Luna Pinyin (`朙月拼音`)**, **Pocket Simp (`袖珍简化字拼音`)** *(Official Full 1-tap; on `foss-libre`, download `<id>.zip` from Bazaar `schemas-v1` and import via Target 3)* | *Built-in 1-tap download* | `键盘 → 词库` (官方完整版一键下载部署，左上角二级方案工具箱秒切；开源版支持前 4 款一键预设及手动导入 `.zip`) |
| **1. Pinyin Shared Sub-Dict (`pinyin`)** | Users typing with **Full Pinyin (`雾凇全拼`)**, **9-Key T9 (`九键拼音`)**, or **any of the 6 Shuangpin layouts (`小鹤/自然码/微软/搜狗/智能ABC/紫光双拼`)** | `<id>.dict.yaml` | `键盘 → 词库 → 📥 导入自定义拼音词库` |
| **2. Codetable Extension Sub-Dict (`ext`)** | Users typing with **Xiaohe YinXing (`小鹤音形`)**, **Wubi 86 (`五笔86`)**, **Tiger Code (`虎码`)**, **XKJD6 (`键道6`)**, **Yi (`逸码`)**, or custom shape tables | `<id>.dict.yaml` or `<id>.tsv` | `键盘 → 词库 → 码表进阶管理 → 分类子词库 (ext/)` |
| **3. Full Custom Rime Schema (`rime-zip`)** | Users migrating a custom/modified desktop Rime schema (`Squirrel` / `Weasel` / `Fcitx5`, e.g. 声笔、郑码、山人、魔改小鹤) to Android | `<schema_id>.zip` | `键盘 → 词库 → 导入 Rime 方案包 (.zip)` |
| **4. AI Voice & LLM Hotwords (`hotwords`)** | Fixing homophone errors in **Voice Dictation (`语音输入`)** for proper nouns, names, brands, medical/tech jargon | `<id>.hotwords.txt` | `语音与 AI → 个人词典 → 批量导入` (paste text) |

> **Tip for AI Agents**: When a user gives you a domain glossary (e.g., medical drugs, legal terms, company names, anime/game terms) without specifying a single mode, generate **both** Target 1 (`<id>.dict.yaml` for Pinyin/Shuangpin/T9 typing) **and** Target 4 (`<id>.hotwords.txt` for AI voice recognition).

---

## 2. Standard 1: Pinyin / Shuangpin / T9 Sub-Dictionary (`.dict.yaml`)

TypeFree's built-in Full Pinyin (`rime_ice`), T9 (`t9`), and all 6 Shuangpin schemas share the `rime_ice` dictionary tree (`cn_dicts/user_<id>.dict.yaml`). You NEVER need to convert Pinyin into 2-letter Shuangpin codes — `librime` automatically maps standard full Pinyin syllables onto the user's active Shuangpin or T9 layout.

### 2.1 Strict Encoding & Syntax Rules
1. **Encoding**: `UTF-8` **without BOM**, Unix `LF` (`\n`) line endings only (no `\r\n`). Maximum file size: `64 MB`.
2. **YAML Header**: Must start with `---`, declare `name`, `version`, `sort: by_weight`, `use_preset_vocabulary: false`, and end the header with a **standalone `...` line** (`...` on its own line — missing `...` causes `librime` deployment rejection).
3. **Tab-Separated Body (`\t`)**: Every entry line after `...` MUST use **literal Tab (`\t`)** characters between columns (NEVER spaces between columns):
   ```text
   <词条>\t<空格分隔的小写无声调全拼>\t<整数权重>
   ```
4. **Pinyin Romanization Rules (CRITICAL)**:
   - All lowercase ASCII letters `a-z` separated by a **single space** per Chinese character syllable.
   - **No tone marks or tone digits**: convert `zhōng guó` / `zhong1 guo2` -> `zhong guo`.
   - **`ü` MUST be written as `v`** (never `u:` or `ü`):
     - `律师` -> `lv shi`
     - `绿色` -> `lv se`
     - `女装` -> `nv zhuang`
     - `战略` -> `zhan lve` (note: `虐/略` = `nve`/`lve`; `居/区/许/元` after `j/q/x/y` use standard `u`: `ju`, `qu`, `xu`, `yuan`).
   - **Polyphones (`多音字`)**: Resolve polyphones by word context (`银行` -> `yin hang`, `行业` -> `hang ye`, `行动` -> `xing dong`; `重庆` -> `chong qing`, `重要` -> `zhong yao`; `长度` -> `chang du`, `成长` -> `cheng zhang`; `调参` -> `tiao can`, `调研` -> `diao yan`).
   - **Mixed Latin/Acronym Terms**: Because `rime_ice` `speller/alphabet` is `a-z`, spell mixed terms with lowercase letters (e.g. `阿司匹林\ta si pi lin\t100`, `深度学习\tshen du xue xi\t120`, `TypeFree\ttypefree\t100`); avoid digits (`0-9`) or punctuation inside the Pinyin code column.
   - **Weight**: Positive integer (recommended `50`–`500` for domain words so they rank cleanly alongside `rime_ice` base words without overriding common daily words).

### 2.2 Valid Pinyin `.dict.yaml` Example
```yaml
# Rime dictionary - Generated for TypeFree
# encoding: utf-8
---
name: cn_dicts/user_medical_demo
version: "1.0"
sort: by_weight
use_preset_vocabulary: false
...
阿司匹林	a si pi lin	120
奥司他韦	ao si ta wei	120
支原体肺炎	zhi yuan ti fei yan	110
核磁共振	he ci gong zhen	110
律政司	lv zheng si	100
```

---

## 3. Standard 2: Codetable Extension Sub-Dictionary (`ext/<id>.dict.yaml` or `.tsv`)

For shape or sound-shape codetables (`wubi86`, `tigress`, `tiger`, `xkjd6`, `flypy`, or custom Rime schemas including precompiled `build/*.table.bin` bundles), TypeFree mounts hot-swappable Layer +1 sub-dictionaries via `SubDictToggleManager` (`table_translator@ext_dict_*` with `initial_quality: -1`, leaving primary table ordering and precompiled `.table.bin` untouched).

- **Option A — Rime `.dict.yaml` (recommended)**:
  ```yaml
  # Rime dictionary
  # encoding: utf-8
  ---
  name: ext/dev_terms
  version: "1.0"
  sort: original
  use_preset_vocabulary: false
  ...
  微服务	wfwu	100
  容器化	rqhx	100
  ```
- **Option B — Plain `.tsv` / `.txt`**:
  - Either `词条\t编码[\t权重]` or `编码\t词条1\t词条2` (TypeFree auto-detects which column is the ASCII code `[a-zA-Z;']`).
  - Note: For standalone high-speed memory TSV replacement (`导入 TSV 码表`), use `编码\t词条1\t词条2` sorted by priority; for incremental mounting onto an imported Rime schema bundle, always use `码表进阶管理 → 分类子词库与扩展词库 (ext/)`.
- **Encoding Rules & Caveats for Imported Bundles**:
  - Entries MUST carry the target schema's codes (never raw Pinyin with spaces or bare unencoded words). When deriving 4-code phrases for Xiaohe YinXing (`flypy`) from plain Chinese words, use each character's 2-letter Xiaohe Shuangpin prefix (`Aa` = initial, `Ab` = final): 2-char `AaAbBaBb`, 3-char `AaBaCaCb`, 4+-char `AaBaCaZa` (resolving polyphones by word context).
  - Enabling/importing `ext/` sub-dicts rewrites `<schema_id>.custom.yaml`; if a custom `.zip` bundle carries manual patches in `<schema_id>.custom.yaml`, merge them into `<schema_id>.schema.yaml` before packaging.

---

## 4. Standard 3: Complete Custom Rime Schema Bundle (`.zip`)

When packaging a desktop Rime directory (`Weasel` / `Squirrel` / `ibus-rime` / `fcitx5-rime`) for `导入 Rime 方案包 (.zip)`:

1. **Required root files** (place at ZIP root or one clean folder level):
   - `<schema_id>.schema.yaml` (must contain `schema/schema_id` and `translator/dictionary`).
   - Either **Plain Track**: `<dict_name>.dict.yaml` (plus any imported sub-tables, every `.dict.yaml` MUST have a standalone `...` line), OR **Precompiled Track**: `build/<schema_id>.table.bin` (`Rime::Table` binary header).
2. **Must strip before zipping**:
   - Desktop / frontend-specific configs: `default.yaml`, `default.custom.yaml`, `installation.yaml`, `user.yaml`, `weasel.yaml`, `weasel.custom.yaml`, `squirrel.yaml`, `squirrel.custom.yaml`, `ibus_rime.yaml`, `ibus_rime.custom.yaml`, and `*.trime.yaml`.
   - Stale desktop `build/` directory **if** plain `.dict.yaml` sources are present (TypeFree compiles `.dict.yaml` cleanly on-device via `librime 1.17.0`).
   - OS junk files: `.DS_Store`, `__MACOSX/`, `Thumbs.db`, `.git/`, `*.userdb/`.
3. **Encoding & Rime Compatibility Hygiene**:
   - Transcode any `GB18030` / `GBK` / `UTF-8-BOM` `.yaml`, `.txt`, `.tsv`, `.lua`, or `.toml` files to clean `UTF-8` (no BOM) with Unix `\n` line endings.
   - **Missing `symbols.yaml`**: TypeFree's built-in Rime assets do not ship desktop `symbols.yaml`. If `<schema_id>.schema.yaml` declares `punctuator/import_preset: symbols` without bundling `symbols.yaml`, change it to `import_preset: default` (done automatically by `tf-dict pack-schema`).
   - **Missing `essay.txt`**: If any `.dict.yaml` declares `use_preset_vocabulary: true` without bundling `essay.txt`, set `use_preset_vocabulary: false` (done automatically by `tf-dict pack-schema`).
   - **External `schema/dependencies` (reverse-lookup / auxiliary dicts)**: Check `schema/dependencies` (e.g. `pinyin_simp`, `sucheng`). Missing dependencies will be skipped with a warning during `librime` deployment (the main dictionary still compiles), so either bundle the dependency schemas/dicts or explicitly tell the user that those reverse-lookup entries require separate installation.
   - **Simplified / Traditional Global Toggle Compatibility (`traditionalization` / `simplification`)**: TypeFree's global Simplified/Traditional button toggles the Rime option names **`traditionalization`** and **`simplification`** (it does **NOT** toggle `zh_simp` or `zh_hant`). For Simplified-base custom schemas, declare `switches: - name: traditionalization` paired with `engine/filters: - simplifier@traditionalize` (`traditionalize/option_name: traditionalization`, `opencc_config: s2t.json`) so the keyboard's global Simp/Trad toggle works out of the box. (Note: For custom Traditional-native schemas outside the built-in `cangjie5`/`quick5`/`luna_pinyin`/`terra_pinyin` presets, both `simplification` and `traditionalization` receive the same boolean on toggle, so test `t2s` polarity on device.)
4. **Optional `typefree.toml` override (Authoritative `TypeFreeTomlParser` Schema)**:
   - Include a **root** `typefree.toml` (at the same directory level as `<schema_id>.schema.yaml`) whenever a schema uses **variable-length topup** (e.g. `yi` 逸码 1–6 codes, `xkjd6` 星空键道 6, 声笔) or **non-4-code fixed shape length** (e.g. 5-code Cangjie), so both `v3.9.x` and `v4.0+` clients apply exact behavior without misclassifying it as 4-code `FIXED_SHAPECODE`.
   - **Important Overlay Rule**: `TypeFreeTomlParser.parse` overlays only the keys explicitly present in `typefree.toml` onto the auto-inferred `SchemaProfile`. Setting `archetype` alone does **NOT** automatically reset `max_code_length` or commit flags — always explicitly write the companion keys shown below.
   - **Exact valid `archetype` enum values** (MUST match `SchemaArchetype` verbatim):
     - `FIXED_YINXING` — 4-code sound-shape codetables (e.g. Xiaohe Flypy; pair with `max_code_length = 4`, `reverse_split_enabled = true`)
     - `PUSH_TOPUP_CODE` — variable-length / character-space separation topup codetables delegated natively to `librime` (e.g. `xkjd6`, `yi`, 声笔; **must explicitly write** `max_code_length = 0`, `fifth_key_top_commit = false`, `auto_commit_unique_full = false`, `reverse_split_enabled = false`)
     - `FIXED_SHAPECODE` — fixed-length pure shape codetables (e.g. Wubi 86, Tiger, Cangjie 5; pair with explicit `max_code_length` such as `4` or `5` and `reverse_split_enabled = false`)
     - `SENTENCE_PINYIN` — continuous Pinyin / multi-syllable schemas (**must explicitly write** `max_code_length = 0`, `lock_natural_order = false`, `allow_auto_learn = true`)
   - **Exact supported keys** (unknown keys are ignored by older clients and rejected by `tf-dict lint`):
     - Strings: `schema_id`, `display_name`, `archetype`, `overlay_guide_key` (`";"` or `""` / `"none"` to disable), `reverse_lookup_dict`, `speller_alphabet`
     - Integer: `max_code_length` (`0` = unlimited / variable length)
     - Booleans (`true` / `false`): `lock_natural_order`, `allow_auto_learn`, `overlay_show_all_on_enter`, `semicolon_selects_second`, `reverse_split_enabled`, `reverse_split_suffix_only`, `fifth_key_top_commit`, `auto_commit_unique_full`, `direct_commands_enabled`, `auto_encode_phrases_enabled`
     - String array: `gt4_guard_prefixes` (e.g. `["ok", "os"]`)
   - **Example `typefree.toml` for a variable-length topup schema (`yi` 逸码)**:
     ```toml
     schema_id = "yi"
     display_name = "逸码"
     archetype = "PUSH_TOPUP_CODE"
     max_code_length = 0
     fifth_key_top_commit = false
     auto_commit_unique_full = false
     reverse_split_enabled = false
     ```

---

## 5. Standard 4: AI Voice ASR & LLM Hotword List (`.hotwords.txt`)

TypeFree's Personal Dictionary (`语音与 AI → 个人词典 → 批量导入`) corrects homophones in both on-device `sherpa-onnx` ASR and cloud BYOK LLM pipelines.

### 5.1 Line Syntax & Reserved Delimiters
One entry per line (`UTF-8` plain text, lines starting with `//` or `#` are ignored):
```text
<标准词条> = <常见同音误词1>, <同音误词2> # <分类或备注>
```
- If no homophone variants are needed, `<标准词条>` alone (or `<标准词条> # <备注>`) is also valid.
- **Delimiter Caution**: The client parser splits lines on `=`, `:`, `：`, `->`, and `#`. Avoid bare terms containing literal `#` or `:` (such as `C#` or `Re:Zero`) in batch import — write spoken/ASCII equivalents (e.g. `CSharp = c sharp`) instead so the term is not split mid-word.

### 5.2 Example `.hotwords.txt`
```text
// 医疗与科技专有名词热词包
TypeFree = type free, 太普福瑞 # 输入法名称
DeepSeek = deep seek, 迪普西克 # AI模型
阿司匹林 = 阿斯匹林 # 常用药名
Kubernetes = k8s, 库伯内蒂斯 # 云原生
```

---

## 6. Standard 5: Publishing Open-Source Rime Schemas to TypeFree Bazaar (`schemas/<id>.tfschema.json`)

Maintainers and open-source Rime schema authors can register redistributable open-source schemas (GPL / LGPL / MIT / Apache-2.0 — never proprietary/EULA-restricted tables) under `schemas/<id>.tfschema.json` so TypeFree `v4.0+` users can install them in 1 tap:

```json
{
  "schema": "typefree.schema.v1",
  "id": "yi",
  "name": "逸码",
  "nameEn": "Yi Code (26-Root Top-Up)",
  "nameHant": "逸碼",
  "license": "GPL-3.0",
  "archetypeLabel": "单字顶功 (PUSH_TOPUP_CODE)",
  "archetypeLabelEn": "Single-Char Push-Topup",
  "archetypeLabelHant": "單字頂功 (PUSH_TOPUP_CODE)",
  "description": "开源 26 码元单字顶功方案，支持变长 1～6 码原生顶屏与简繁拆分提示。",
  "descriptionEn": "Open-source 26-root single-character push-topup schema with variable 1–6 code native auto-push.",
  "descriptionHant": "開源 26 碼元單字頂功方案，支援變長 1～6 碼原生頂屏與簡繁拆分提示。",
  "zipFile": "yi.zip",
  "updatedAt": "2026-12-02",
  "sizeBytes": 151362,
  "sha256": "<full_64_hex_sha256_of_zip>",
  "url": "https://github.com/dengxuezhao/typefree-bazaar/releases/download/schemas-v1/yi.zip"
}
```
- `url` must point to `https://github.com/...` or `https://raw.githubusercontent.com/...` (enforced by both `tf-theme build-bazaar` and the Android client). When submitting a PR for a new schema, attach `<id>.zip` to the PR description so maintainers can upload `<id>.zip` to the `schemas-v1` GitHub Release **before** merging `schemas/<id>.tfschema.json` (preventing 404s).
- Package `<id>.zip` via `./tools/tf-dict pack-schema` and pass `./tools/tf-dict lint <id>.zip` (`0` errors) before computing `sizeBytes` and `sha256`.
