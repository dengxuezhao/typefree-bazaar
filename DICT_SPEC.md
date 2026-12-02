# TypeFree Custom Dictionary, Codetable & Rime Schema Specification (`DICT_SPEC.md`)

This document is the authoritative machine specification for AI assistants and Coding Agents converting user word lists, Sogou `.scel` cell dictionaries, CSV/Excel glossaries, plain-text vocabularies, or desktop Rime configurations into **TypeFree IME** import standards.

---

## 1. Choosing the Right Target Format

TypeFree supports **4 distinct import targets** depending on how the user inputs text:

| Target | Best For | Output File | Phone Import Entry in TypeFree |
| :--- | :--- | :--- | :--- |
| **1. Pinyin Shared Sub-Dict (`pinyin`)** | Users typing with **Full Pinyin (`雾凇全拼`)**, **9-Key T9 (`九键拼音`)**, or **any of the 6 Shuangpin layouts (`小鹤/自然码/微软/搜狗/智能ABC/紫光双拼`)** | `<id>.dict.yaml` | `键盘 → 词库 → 📥 导入自定义拼音词库` |
| **2. Codetable Extension Sub-Dict (`ext`)** | Users typing with **Xiaohe YinXing (`小鹤音形`)**, **Wubi 86 (`五笔86`)**, **Tiger Code (`虎码`)**, **XKJD6 (`键道6`)**, or custom shape tables | `<id>.dict.yaml` or `<id>.tsv` | `键盘 → 词库 → 码表进阶管理 → 分类子词库 (ext/)` |
| **3. Full Custom Rime Schema (`rime-zip`)** | Users migrating a complete desktop Rime schema (`Squirrel` / `Weasel` / `Fcitx5`) to Android | `<schema_id>.zip` | `键盘 → 词库 → 导入 Rime 方案包 (.zip)` |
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

For shape or sound-shape codetables (`wubi86`, `tigress`, `tiger`, `xkjd6`, `flypy`, or custom Rime schemas), TypeFree mounts hot-swappable Layer +1 sub-dictionaries via `SubDictToggleManager`.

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
  - Note: For standalone high-speed memory TSV replacement (`导入 TSV 码表`), use `编码\t词条1\t词条2` sorted by priority.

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
4. **Optional `typefree.toml` override (Authoritative `TypeFreeTomlParser` Schema)**:
   - Include a root `typefree.toml` whenever a schema uses **variable-length topup** (e.g. `yi` 逸码 2–6 codes, `xkjd6` 星空键道 6, 声笔) or **non-4-code fixed shape length** (e.g. 5-code Cangjie), so both `v3.9.x` and `v4.0+` clients apply exact behavior without misclassifying it as 4-code `FIXED_SHAPECODE`.
   - **Exact valid `archetype` enum values** (MUST match `SchemaArchetype` verbatim):
     - `FIXED_YINXING` — 4-code sound-shape codetables (e.g. Xiaohe Flypy; enables empty-code 2+(1~2) reverse split by default)
     - `PUSH_TOPUP_CODE` — variable-length / character-space separation topup codetables delegated natively to `librime` (e.g. `xkjd6`, `yi`, 声笔; sets `max_code_length = 0`, `fifth_key_top_commit = false`, `auto_commit_unique_full = false`)
     - `FIXED_SHAPECODE` — fixed-length pure shape codetables (e.g. Wubi 86, Tiger, Cangjie 5; disables reverse split)
     - `SENTENCE_PINYIN` — continuous Pinyin / multi-syllable schemas (`max_code_length = 0`, `lock_natural_order = false`, `allow_auto_learn = true`)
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

### 5.1 Line Syntax
One entry per line (`UTF-8` plain text, lines starting with `//` are ignored):
```text
<标准词条> = <常见同音误词1>, <同音误词2> # <分类或备注>
```
- If no homophone variants are needed, `<标准词条>` alone (or `<标准词条> # <备注>`) is also valid.

### 5.2 Example `.hotwords.txt`
```text
// 医疗与科技专有名词热词包
TypeFree = type free, 太普福瑞 # 输入法名称
DeepSeek = deep seek, 迪普西克 # AI模型
阿司匹林 = 阿斯匹林 # 常用药名
Kubernetes = k8s, 库伯内蒂斯 # 云原生
```
