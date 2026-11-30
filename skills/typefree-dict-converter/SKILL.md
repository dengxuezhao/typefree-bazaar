---
name: typefree-dict-converter
description: Convert Sogou .scel cell dictionaries, CSV/Excel/TXT word lists, Gboard exports, or desktop Rime folders into verified TypeFree Pinyin sub-dicts (.dict.yaml), codetable extensions (.dict.yaml/.tsv), Rime schema bundles (.zip), and AI voice hotwords (.hotwords.txt).
---

# TypeFree Custom Dictionary & Rime Schema Converter Skill

Read [`../../DICT_SPEC.md`](../../DICT_SPEC.md) for exact formatting rules (`UTF-8` without BOM, standalone `...` separator, lowercase tone-free Pinyin with `ü -> v`, Tab columns, and `.zip` hygiene), and use `./tools/tf-dict` (`python3 tools/tf_dict.py`) from the repository root to parse, convert, pack, and validate every dictionary artifact.

## Mandatory Agent Workflow

Never deliver an unvalidated dictionary file. Execute these steps in order:

1. **Identify Input Source & Target Engine**:
   - Inspect the user's file or pasted list (`.scel` Sogou binary cell dict, `.txt` / `.csv` / `.tsv` word list, Gboard export, raw domain terms, or desktop Rime directory).
   - If ambiguous, briefly confirm whether the user wants:
     - **Pinyin / Shuangpin / T9 typing dict** (`--target pinyin` -> `<id>.dict.yaml`, shared across Full Pinyin, T9, and all 6 Shuangpin layouts);
     - **Shape / Codetable sub-dict** (`--target ext` or `--target tsv` for Wubi / Tiger / Xiaohe / XKJD6);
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

   # Sanitize and pack a desktop Rime schema folder into a TypeFree-ready .zip
   ./tools/tf-dict pack-schema <desktop_rime_dir> --out dicts/<schema_id>.zip
   ```

3. **Resolve Missing or Polyphone Pinyin (When Source Has Words Only)**:
   - If the user's input has plain Chinese words without Pinyin and `pypinyin` is not installed, `tf-dict convert` will list any unromanized words (or you can generate `词条\tpin yin\t100` TSV directly and pass it through `tf-dict convert`).
   - Strictly obey `DICT_SPEC.md` §2.1:
     - Lowercase `a-z` syllables separated by single spaces, **no tone marks or numbers**.
     - Write **`ü` as `v`** (`律师 -> lv shi`, `女装 -> nv zhuang`, `战略 -> zhan lve`), while `j/q/x/y` keep `u` (`ju`, `qu`, `xu`, `yuan`).
     - Verify polyphones in context (`银行 -> yin hang` vs `行动 -> xing dong`, `重庆 -> chong qing` vs `重要 -> zhong yao`).
     - Avoid digits/symbols inside Pinyin code columns.

4. **Run Deterministic Audit (`lint`)**:
   ```bash
   ./tools/tf-dict lint dicts/<id>.dict.yaml
   ./tools/tf-dict lint dicts/<schema_id>.zip
   ./tools/tf-dict lint dicts/<id>.hotwords.txt
   ```
   - Fix every `[ERROR]` item until `lint` exits with code `0` (`[PASS ✓]`).

5. **Deliver Clean 1-Step Phone Import Instructions**:
   - **Pinyin / Shuangpin / T9 (`.dict.yaml`)**: Open **TypeFree → 键盘 → 词库 → `📥 导入自定义拼音词库`** and select `<id>.dict.yaml` (automatically active across 雾凇全拼、九键 T9 与全部 6 种双拼).
   - **Codetable Sub-Dict (`.dict.yaml` / `.tsv`)**: Open **TypeFree → 键盘 → 词库 → 码表进阶管理 → `分类子词库与扩展词库 (ext/)`** and import `<id>.dict.yaml`.
   - **Full Custom Rime Schema (`.zip`)**: Open **TypeFree → 键盘 → 词库 → `导入 Rime 方案包 (.zip)`** and select `<schema_id>.zip`.
   - **AI Voice Hotwords (`.hotwords.txt`)**: Copy the text, open **TypeFree → 语音与 AI → 个人词典 → `批量导入`**, and paste.
