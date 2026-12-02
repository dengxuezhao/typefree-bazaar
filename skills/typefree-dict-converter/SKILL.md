---
name: typefree-dict-converter
description: Convert Sogou .scel cell dictionaries, CSV/Excel/TXT word lists, Gboard exports, or desktop Rime folders into verified TypeFree Pinyin sub-dicts (.dict.yaml), codetable extensions (.dict.yaml/.tsv), self-healed Rime schema bundles (.zip with PUSH_TOPUP_CODE support), AI voice hotwords (.hotwords.txt), and author Bazaar schema manifests (.tfschema.json).
---

# TypeFree Custom Dictionary & Rime Schema Converter Skill (`v4.0.1+`)

Read repo-root `DICT_SPEC.md` (direct mirror: https://typefree.xuezhao.space/bazaar-spec/DICT_SPEC.md ) for exact formatting rules (`UTF-8` without BOM, standalone `...` separator, lowercase tone-free Pinyin with `ü -> v`, Tab columns, `typefree.toml` archetypes, `traditionalization` / `simplification` switches, and `.zip` hygiene), and use `./tools/tf-dict` (`python3 tools/tf_dict.py`) from the repository root to parse, convert, pack, and validate every dictionary artifact.

## Mandatory Agent Workflow

Never deliver an unvalidated dictionary file. Execute these steps in order:

1. **Check Official 1-Tap Presets First & Identify Target Engine**:
   - **Shortcut for Official Schemas (`v4.0.1+`)**:
     - Both **Official Full** and **Pure FOSS (`foss-libre`)** ship 1-tap built-in downloads inside **TypeFree → 键盘 → 词库** for **星空键道 6 (`xkjd6`)**, **五笔 86 (`wubi86`)**, and **虎码字词/单字 (`tigress`/`tiger`)**.
     - **Official Full (`v4.0.1+`)** also provides 1-tap Bazaar downloads for **逸码 (`yi`)**, **仓颉五代 (`cangjie5`)**, **速成五代 (`quick5`)**, **朙月拼音 (`luna_pinyin`)**, and **袖珍简化字拼音 (`pinyin_simp`)** (on `foss-libre`, users can download the pre-packed `<id>.zip` directly from `https://github.com/dengxuezhao/typefree-bazaar/releases/tag/schemas-v1` and import via `导入 Rime 方案包 (.zip)` without repacking).
     - Only run `pack-schema` when the user has a **custom/modified desktop Rime folder** or an unlisted schema (e.g., 小鹤音形官方挂接包、声笔、郑码、山人、自定义魔改方案).
   - Otherwise, inspect the user's file or pasted list (`.scel`, `.txt`, `.csv`, `.tsv`, Gboard export, raw domain glossary, or desktop Rime directory) and match the target:
     - **Pinyin / Shuangpin / T9 typing dict** (`--target pinyin` -> `<id>.dict.yaml`, shared across 雾凇全拼、九键 T9 与全部 6 种双拼);
     - **Shape / Codetable sub-dict** (`--target ext` or `--target tsv` for Wubi / Tiger / Xiaohe / XKJD6 / Yi);
     - **Full desktop Rime schema migration** (`pack-schema` -> `<schema_id>.zip`);
     - **AI Voice Dictation homophone hotwords** (`--target hotwords` -> `<id>.hotwords.txt`).
   - *Default convenience*: When given a domain word list (medical, legal, gaming, company names) for general use, generate **both** `<id>.dict.yaml` (Pinyin) and `<id>.hotwords.txt` (AI Voice Hotwords).

2. **Convert or Pack Using `./tools/tf-dict`**:
   ```bash
   # Convert Sogou .scel / .txt / .csv / .tsv / Gboard export to Pinyin .dict.yaml
   ./tools/tf-dict convert <input_file> --target pinyin --id <english_slug> --out dicts/<id>.dict.yaml

   # Convert to AI Voice Hotwords list
   ./tools/tf-dict convert <input_file> --target hotwords --id <english_slug> --out dicts/<id>.hotwords.txt

   # Convert encoded word+code table to Codetable Layer +1 sub-dict
   ./tools/tf-dict convert <input_file> --target ext --id <english_slug> --out dicts/<id>.dict.yaml

   # Sanitize, self-heal, and pack a desktop Rime schema folder into a TypeFree-ready .zip
   ./tools/tf-dict pack-schema <desktop_rime_dir> --out dicts/<schema_id>.zip
   ```

3. **Resolve Missing or Polyphone Pinyin (When Source Has Words Only)**:
   - Strictly obey `DICT_SPEC.md` §2.1:
     - Lowercase `a-z` syllables separated by single spaces, **no tone marks or numbers**.
     - Write **`ü` as `v`** (`律师 -> lv shi`, `女装 -> nv zhuang`, `战略 -> zhan lve`), while `j/q/x/y` keep `u` (`ju`, `qu`, `xu`, `yuan`).
     - Verify polyphones in context (`银行 -> yin hang` vs `行动 -> xing dong`, `重庆 -> chong qing` vs `重要 -> zhong yao`).
     - Avoid digits/symbols inside Pinyin code columns.

4. **Rime Schema Migration & Variable-Length Topup Self-Check (When Using `pack-schema`)**:
   - Inspect `*.schema.yaml` and `*.dict.yaml` when migrating desktop Rime repos:
     - **Auto-Healed Desktop Presets**: Both `tf-dict pack-schema` and TypeFree `v4.0.1+`'s on-device `SchemaPackageImporter` automatically heal missing `symbols.yaml` (`punctuator/import_preset: symbols` -> `default`), missing `essay.txt` (`use_preset_vocabulary: true` -> `false`), GB18030/BOM encodings, and stale desktop `build/` caches when `.dict.yaml` sources are present.
     - **External `schema/dependencies`**: Check `dependencies:` (e.g., `pinyin_simp`, `sucheng`) and `reverse_lookup`. If missing from the `.zip`, either bundle them or tell the user clearly (e.g., `pinyin_simp` can be 1-tap installed in Official Full `键盘 → 词库`, or imported from Bazaar `schemas-v1` on `foss-libre`).
     - **Simplified / Traditional Switch Hygiene**: Ensure Simplified-base schemas declare `switches: - name: traditionalization` paired with `simplifier@traditionalize` (`option_name: traditionalization`, `opencc_config: s2t.json`); TypeFree's global Simp/Trad toggle drives `traditionalization` and `simplification` (it does NOT toggle `zh_simp` or `zh_hant`).
     - **Variable-Length Topup / >4-Code Schemas (`PUSH_TOPUP_CODE`)**: While TypeFree `v4.0.1+` `SchemaInspector` auto-detects native variable-length push-topup schemas (1–6 codes without 4-code truncation), always include an explicit **root** `typefree.toml` (next to `<id>.schema.yaml`) with **all 4 mandatory companion keys** (`archetype = "PUSH_TOPUP_CODE"`, `max_code_length = 0`, `fifth_key_top_commit = false`, `auto_commit_unique_full = false`, `reverse_split_enabled = false`) — omitting companion keys is rejected as an `[ERROR]` by `tf-dict lint` because `TypeFreeTomlParser` overlays only explicit keys.
     - **Bazaar Open-Source Schema Submission**: If an open-source Rime schema author wants to list their `.zip` in the official Bazaar (`schemas/<id>.tfschema.json`, GPL/LGPL/MIT/Apache-2.0 only), author the JSON manifest following `DICT_SPEC.md` §6 (`url` on `https://github.com/...`) and verify with `python3 tools/tf_theme.py build-bazaar . --out /tmp/index.check.json`.

5. **Run Deterministic Audit (`lint`)**:
   ```bash
   ./tools/tf-dict lint dicts/<id>.dict.yaml
   ./tools/tf-dict lint dicts/<schema_id>.zip
   ./tools/tf-dict lint dicts/<id>.hotwords.txt
   ```
   - Fix every `[ERROR]` item until `lint` exits with code `0` (`[PASS ✓]`), and report any `[WARNING]` items clearly.

6. **Deliver Clean 1-Step Phone Import & Switching Instructions (`v4.0.1+`)**:
   - **Pinyin / Shuangpin / T9 (`.dict.yaml`)**: Open **TypeFree → 键盘 → 词库 → `📥 导入自定义拼音词库`** and select `<id>.dict.yaml` (shared across 雾凇全拼、九键 T9 与全部 6 种双拼).
   - **Codetable Sub-Dict (`.dict.yaml` / `.tsv`)**: Open **TypeFree → 键盘 → 词库 → 码表进阶管理 → `分类子词库与扩展词库 (ext/)`** and import `<id>.dict.yaml`.
   - **Full Custom Rime Schema (`.zip`)**: Open **TypeFree → 键盘 → 词库 → `导入 Rime 方案包 (.zip)`**, select `<schema_id>.zip`, then switch anytime in 1 tap from the keyboard top-left **工具箱 → 输入方案** (Official Full groups schemas into 2-level categories; `foss-libre` shows the flat 1-tap switcher); global **简繁切换** works across all built-in schemas and any imported Rime schema declaring a `traditionalization` or `simplification` switch.
   - **AI Voice Hotwords (`.hotwords.txt`)**: Copy the text, open **TypeFree → 语音与 AI → 个人词典 → `批量导入`**, and paste (avoid bare `#` or `:` inside word terms, as those act as line delimiters).

7. **Proactively Guide Tuning, Sharing & Official Bazaar Listing**:
   - After delivering the file(s), ask the user if any polyphone readings, word weights, or `typefree.toml` commit rules need adjustment after real typing.
   - Guide the user clearly on how to share or publish their work:
     - **Sharing Domain Sub-Dicts (`.dict.yaml` / `.hotwords.txt`)**: Send the single validated file directly to colleagues/friends — recipients import in 1 step via `📥 导入自定义拼音词库` or `个人词典 → 批量导入`.
     - **Publishing an Open-Source Rime Schema to Official Bazaar (1-Tap Install for All Users)**: If the schema `.zip` is licensed under an open-source license permitting redistribution (GPL / LGPL / MIT / Apache-2.0 — never proprietary/EULA-restricted tables such as official Xiaohe YinXing or unlicensed commercial cell dicts):
       - **Zero-GitHub Track (Easiest)**: Share `<schema_id>.zip`, its open-source license/upstream URL, and a phone typing screenshot in TypeFree QQ group `801143863` so maintainers can verify and mount it on the `schemas-v1` Bazaar mirror.
       - **GitHub PR Track (or Offer to Submit PR for the User)**: Fork `https://github.com/dengxuezhao/typefree-bazaar`, add `schemas/<id>.tfschema.json` per `DICT_SPEC.md` §6, run `python3 tools/tf_theme.py build-bazaar . --out /tmp/index.check.json` (`0` rejected), and open a Pull Request attaching `<id>.zip` so maintainers upload `<id>.zip` to the `schemas-v1` Release **before** merging the PR.
