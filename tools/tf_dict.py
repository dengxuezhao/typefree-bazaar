#!/usr/bin/env python3
"""
tf-dict: Zero-dependency TypeFree Custom Dictionary, Sogou .scel & Rime Schema Converter/Linter.
Requires only Python 3.8+ standard library (automatically uses `pypinyin` if installed).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import struct
import sys
import unicodedata
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TONE_MAP = {
    "ā": "a", "á": "a", "ǎ": "a", "à": "a",
    "ē": "e", "é": "e", "ě": "e", "è": "e",
    "ī": "i", "í": "i", "ǐ": "i", "ì": "i",
    "ō": "o", "ó": "o", "ǒ": "o", "ò": "o",
    "ū": "u", "ú": "u", "ǔ": "u", "ù": "u",
    "ǖ": "v", "ǘ": "v", "ǚ": "v", "ǜ": "v", "ü": "v", "Ü": "v",
    "ń": "n", "ň": "n", "ǹ": "n",
}

DESKTOP_FRONTEND_FILES = {
    "default.yaml",
    "default.custom.yaml",
    "installation.yaml",
    "user.yaml",
    "weasel.yaml",
    "weasel.custom.yaml",
    "squirrel.yaml",
    "squirrel.custom.yaml",
    "ibus_rime.yaml",
    "ibus_rime.custom.yaml",
}

VALID_ARCHETYPES = {
    "FIXED_YINXING",
    "PUSH_TOPUP_CODE",
    "FIXED_SHAPECODE",
    "SENTENCE_PINYIN",
}

TOML_STRING_KEYS = {
    "schema_id",
    "display_name",
    "archetype",
    "overlay_guide_key",
    "reverse_lookup_dict",
    "speller_alphabet",
}

TOML_INT_KEYS = {
    "max_code_length",
}

TOML_BOOL_KEYS = {
    "lock_natural_order",
    "allow_auto_learn",
    "overlay_show_all_on_enter",
    "semicolon_selects_second",
    "reverse_split_enabled",
    "reverse_split_suffix_only",
    "fifth_key_top_commit",
    "auto_commit_unique_full",
    "direct_commands_enabled",
    "auto_encode_phrases_enabled",
}

TOML_ARRAY_KEYS = {
    "gt4_guard_prefixes",
}

VALID_TOML_KEYS = TOML_STRING_KEYS | TOML_INT_KEYS | TOML_BOOL_KEYS | TOML_ARRAY_KEYS

TOML_TYPO_HINTS = {
    "max_code_len": "max_code_length",
    "auto_select_unique": "auto_commit_unique_full",
    "auto_commit_unique": "auto_commit_unique_full",
    "fifth_key_commit": "fifth_key_top_commit",
    "reverse_split": "reverse_split_enabled",
    "auto_learn": "allow_auto_learn",
}

TOML_ARCHETYPE_HINTS = {
    "PUSH_TOPUP": "PUSH_TOPUP_CODE",
    "PINYIN_SENTENCE": "SENTENCE_PINYIN",
    "FREE_CODETABLE": "PUSH_TOPUP_CODE 或 FIXED_YINXING",
}


def is_desktop_frontend_file(file_name: str) -> bool:
    lower = file_name.lower()
    return (
        lower in DESKTOP_FRONTEND_FILES
        or lower.startswith("squirrel.")
        or lower.startswith("weasel.")
        or lower.startswith("ibus_rime.")
        or lower.endswith(".trime.yaml")
    )


def _strip_toml_comment(line: str) -> str:
    in_quotes = False
    quote_char = '"'
    for i, ch in enumerate(line):
        if ch in ('"', "'") and (i == 0 or line[i - 1] != "\\"):
            if not in_quotes:
                in_quotes = True
                quote_char = ch
            elif ch == quote_char:
                in_quotes = False
        elif ch == "#" and not in_quotes:
            return line[:i]
    return line


def _unquote_scalar(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        return s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return s


def _strip_yaml_comment(line: str) -> str:
    in_single = False
    in_double = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single and (i == 0 or line[i - 1] != "\\"):
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double and (i == 0 or line[i - 1].isspace()):
            return line[:i]
    return line


def audit_typefree_toml(toml_text: str, field_prefix: str = "typefree.toml") -> List[Dict[str, str]]:
    """Validates `typefree.toml` strictly against Kotlin `TypeFreeTomlParser` & `SchemaArchetype`."""
    issues: List[Dict[str, str]] = []
    valid_enums_str = " | ".join(sorted(VALID_ARCHETYPES))
    seen_keys = set()
    archetype_val = ""

    for line_no, raw_line in enumerate(toml_text.splitlines(), start=1):
        clean = _strip_toml_comment(raw_line).strip()
        if not clean or clean.startswith("["):
            continue
        if "=" not in clean:
            issues.append({
                "severity": "ERROR",
                "field": f"{field_prefix}:{line_no}",
                "message": f"无法解析的 TOML 行（缺少 `=`）: `{clean[:40]}`",
            })
            continue
        key, raw_val = clean.split("=", 1)
        key = key.strip()
        raw_val = raw_val.strip()
        if not key or not raw_val:
            issues.append({
                "severity": "ERROR",
                "field": f"{field_prefix}:{line_no}",
                "message": f"TOML 键或值为空: `{clean[:40]}`",
            })
            continue

        if key not in VALID_TOML_KEYS:
            hint = TOML_TYPO_HINTS.get(key)
            extra = f"（是否应为 `{hint}`？）" if hint else ""
            issues.append({
                "severity": "ERROR",
                "field": f"{field_prefix}:{line_no}",
                "message": f"客户端 `TypeFreeTomlParser` 不识别键 `{key}`{extra}；请对照 DICT_SPEC.md §4 使用真实键名",
            })
            continue

        seen_keys.add(key)
        if key == "archetype":
            val = _unquote_scalar(raw_val).upper()
            if val not in VALID_ARCHETYPES:
                hint = TOML_ARCHETYPE_HINTS.get(val)
                extra = f"（应改为 `{hint}`）" if hint else ""
                issues.append({
                    "severity": "ERROR",
                    "field": f"{field_prefix}:{line_no}",
                    "message": f"非法 `archetype` 值 `{val}`{extra}；合法枚举为: {valid_enums_str}",
                })
            else:
                archetype_val = val
        elif key in TOML_INT_KEYS:
            if not re.fullmatch(r"\d+", raw_val):
                issues.append({
                    "severity": "ERROR",
                    "field": f"{field_prefix}:{line_no}",
                    "message": f"`{key}` 必须是非负整数（`0` 表示变长不限），当前为 `{raw_val}`",
                })
        elif key in TOML_BOOL_KEYS:
            if raw_val not in ("true", "false"):
                issues.append({
                    "severity": "ERROR",
                    "field": f"{field_prefix}:{line_no}",
                    "message": f"`{key}` 必须是布尔值 `true` 或 `false`，当前为 `{raw_val}`",
                })
        elif key in TOML_ARRAY_KEYS:
            if not (raw_val.startswith("[") and raw_val.endswith("]")):
                issues.append({
                    "severity": "ERROR",
                    "field": f"{field_prefix}:{line_no}",
                    "message": f"`{key}` 必须是字符串数组（如 `[\"ok\", \"os\"]`），当前为 `{raw_val}`",
                })

    if archetype_val == "PUSH_TOPUP_CODE":
        req_companion = ("max_code_length", "fifth_key_top_commit", "auto_commit_unique_full", "reverse_split_enabled")
        missing_c = [k for k in req_companion if k not in seen_keys]
        if missing_c:
            issues.append({
                "severity": "ERROR",
                "field": field_prefix,
                "message": (
                    f"`archetype = \"PUSH_TOPUP_CODE\"` 缺少必填配套键 `{', '.join(missing_c)}`"
                    "（客户端 `TypeFreeTomlParser` 仅覆盖显式写出的键，漏写会导致仍沿用默认 4 码截断推断）"
                ),
            })
    elif archetype_val == "SENTENCE_PINYIN":
        req_companion = ("max_code_length", "lock_natural_order", "allow_auto_learn")
        missing_c = [k for k in req_companion if k not in seen_keys]
        if missing_c:
            issues.append({
                "severity": "ERROR",
                "field": field_prefix,
                "message": f"`archetype = \"SENTENCE_PINYIN\"` 缺少必填配套键 `{', '.join(missing_c)}`",
            })

    return issues


def inspect_schema_yaml(yaml_text: str) -> Dict[str, Any]:
    """Extracts key Rime schema metadata used for TypeFree compatibility checks."""
    current_section = ""
    current_sub = ""
    desc_block_indent = -1
    schema_id = ""
    display_name = ""
    inline_desc = ""
    desc_lines: List[str] = []
    dependencies: List[str] = []
    translators: List[str] = []
    filters: List[str] = []
    switch_names: List[str] = []
    speller_auto_select = False
    speller_max_code_length: Optional[int] = None
    speller_auto_select_pattern = ""
    punctuator_preset = ""

    for raw_line in yaml_text.splitlines():
        no_comment = _strip_yaml_comment(raw_line)
        if not no_comment.strip():
            continue
        indent = len(no_comment) - len(no_comment.lstrip(" \t"))
        trimmed = no_comment.strip()

        if current_section == "schema" and current_sub == "description":
            if indent > desc_block_indent:
                desc_lines.append(trimmed)
                continue
            current_sub = ""
            desc_block_indent = -1

        if indent == 0 and trimmed.endswith(":") and not trimmed.startswith("-"):
            current_section = trimmed[:-1].strip()
            current_sub = ""
            desc_block_indent = -1
            continue
        if 1 <= indent <= 3 and trimmed.endswith(":") and not trimmed.startswith("-"):
            current_sub = trimmed[:-1].strip()
            if current_section == "schema" and current_sub == "description":
                desc_block_indent = indent
            continue

        if current_section == "schema":
            if trimmed.startswith("schema_id:"):
                schema_id = _unquote_scalar(trimmed.split(":", 1)[1])
            elif trimmed.startswith("name:") and not current_sub:
                display_name = _unquote_scalar(trimmed.split(":", 1)[1])
            elif trimmed.startswith("description:") and 1 <= indent <= 3:
                after = trimmed.split(":", 1)[1].strip()
                if after in ("", "|", "|-", "|+", ">", ">-", ">+"):
                    current_sub = "description"
                    desc_block_indent = indent
                else:
                    inline_desc = _unquote_scalar(after)
            elif current_sub == "dependencies" and trimmed.startswith("-"):
                dep = _unquote_scalar(trimmed[1:])
                if dep:
                    dependencies.append(dep)
        elif current_section == "switches":
            m_sw = re.match(r"^(?:-\s*)?name:\s*(.+)$", trimmed)
            if m_sw:
                sw_n = _unquote_scalar(m_sw.group(1))
                if sw_n:
                    switch_names.append(sw_n)
        elif current_section == "engine":
            if current_sub == "translators" and trimmed.startswith("-"):
                item = _unquote_scalar(trimmed[1:])
                if item:
                    translators.append(item)
            elif current_sub == "filters" and trimmed.startswith("-"):
                f_item = _unquote_scalar(trimmed[1:])
                if f_item:
                    filters.append(f_item)
        elif current_section == "speller":
            if trimmed.startswith("auto_select:"):
                speller_auto_select = _unquote_scalar(trimmed.split(":", 1)[1]).lower() == "true"
            elif trimmed.startswith("max_code_length:"):
                raw_len = _unquote_scalar(trimmed.split(":", 1)[1])
                if raw_len.isdigit():
                    speller_max_code_length = int(raw_len)
            elif trimmed.startswith("auto_select_pattern:"):
                speller_auto_select_pattern = _unquote_scalar(trimmed.split(":", 1)[1])
        elif current_section == "punctuator":
            if trimmed.startswith("import_preset:"):
                punctuator_preset = _unquote_scalar(trimmed.split(":", 1)[1])

    return {
        "schema_id": schema_id,
        "name": display_name,
        "description": "\n".join(desc_lines) if desc_lines else inline_desc,
        "dependencies": dependencies,
        "translators": translators,
        "filters": filters,
        "switch_names": switch_names,
        "speller_auto_select": speller_auto_select,
        "speller_max_code_length": speller_max_code_length,
        "speller_auto_select_pattern": speller_auto_select_pattern,
        "punctuator_preset": punctuator_preset,
    }


def heal_schema_yaml(yaml_text: str, has_symbols_yaml: bool) -> Tuple[str, List[str]]:
    """Rewrites missing `punctuator/import_preset: symbols` to `default` for TypeFree compatibility."""
    if has_symbols_yaml:
        return yaml_text, []
    out_lines: List[str] = []
    healed: List[str] = []
    current_section = ""
    for line in yaml_text.splitlines():
        no_comment = _strip_yaml_comment(line)
        indent = len(no_comment) - len(no_comment.lstrip(" \t"))
        trimmed = no_comment.strip()
        if indent == 0 and trimmed.endswith(":") and not trimmed.startswith("-"):
            current_section = trimmed[:-1].strip()
        if (
            current_section == "punctuator"
            and trimmed.startswith("import_preset:")
            and _unquote_scalar(trimmed.split(":", 1)[1]) == "symbols"
        ):
            leading_ws = line[: len(line) - len(line.lstrip(" \t"))] or "  "
            out_lines.append(f"{leading_ws}import_preset: default")
            healed.append("punctuator/import_preset: symbols -> default (no symbols.yaml in pack)")
            continue
        out_lines.append(line)
    return ("\n".join(out_lines) + "\n") if healed else yaml_text, healed


def heal_dict_yaml_preset_vocab(dict_text: str, has_essay_txt: bool) -> Tuple[str, bool]:
    """Disables `use_preset_vocabulary: true` in `.dict.yaml` header when `essay.txt` is absent."""
    if has_essay_txt:
        return dict_text, False
    out_lines: List[str] = []
    in_header = True
    changed = False
    for line in dict_text.splitlines():
        trimmed = line.strip()
        if in_header and trimmed == "...":
            in_header = False
        if (
            in_header
            and trimmed.startswith("use_preset_vocabulary:")
            and trimmed.split(":", 1)[1].strip().startswith("true")
        ):
            out_lines.append("use_preset_vocabulary: false")
            changed = True
            continue
        out_lines.append(line)
    return ("\n".join(out_lines) + "\n") if changed else dict_text, changed


def scan_dict_yaml_meta(dict_text: str) -> Dict[str, Any]:
    """Scans `.dict.yaml` header and body to extract `...`, `use_preset_vocabulary`, and max code length."""
    has_ellipsis = False
    uses_preset_vocab = False
    in_header = True
    text_col = 0
    code_col = 1
    in_columns = False
    parsed_cols: List[str] = []
    max_code_len = 0

    for raw in dict_text.splitlines():
        trimmed = raw.strip()
        if in_header:
            if trimmed == "...":
                has_ellipsis = True
                in_header = False
                if parsed_cols:
                    if "text" in parsed_cols:
                        text_col = parsed_cols.index("text")
                    if "code" in parsed_cols:
                        code_col = parsed_cols.index("code")
                continue
            no_comment = _strip_yaml_comment(raw).strip()
            if no_comment.startswith("use_preset_vocabulary:") and no_comment.split(":", 1)[1].strip().startswith("true"):
                uses_preset_vocab = True
            if no_comment == "columns:":
                in_columns = True
                continue
            if in_columns:
                if no_comment.startswith("-"):
                    parsed_cols.append(_unquote_scalar(no_comment[1:]).lower())
                elif raw and not raw[0].isspace():
                    in_columns = False
            continue

        if not trimmed or trimmed.startswith("#") or "\t" not in raw:
            continue
        parts = raw.split("\t")
        if len(parts) <= code_col:
            continue
        code = parts[code_col].strip()
        # Only measure single-token codetable codes (skip multi-syllable space-separated Pinyin)
        if code and " " not in code and re.fullmatch(r"[a-z;']+", code):
            if len(code) > max_code_len:
                max_code_len = len(code)

    return {
        "has_ellipsis": has_ellipsis,
        "uses_preset_vocab": uses_preset_vocab,
        "max_code_len": max_code_len,
    }


def sanitize_stem(raw: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_\-\u4e00-\u9fff]", "_", raw.strip())
    s = re.sub(r"_+", "_", s).strip("_.-")
    return (s[:48] or "custom_dict").lower()


def decode_smart_bytes(data: bytes) -> str:
    if data.startswith(b"\xef\xbb\xbf"):
        text = data[3:].decode("utf-8", errors="replace")
    elif data.startswith(b"\xff\xfe"):
        text = data[2:].decode("utf-16-le", errors="replace")
    elif data.startswith(b"\xfe\xff"):
        text = data[2:].decode("utf-16-be", errors="replace")
    else:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("gb18030", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def normalize_pinyin_code(raw_py: str) -> str:
    s = raw_py.strip()
    for k, v in TONE_MAP.items():
        s = s.replace(k, v)
    s = s.replace("u:", "v").replace("U:", "v")
    s = s.lower()
    # Convert apostrophe/hyphen syllable separators (`'shen'du` or `shen'du`) into spaces
    s = re.sub(r"['\-_]+", " ", s)
    # Strip trailing tone digits (e.g. `zhong1 guo2` -> `zhong guo`)
    tokens = []
    for tok in s.split():
        clean_tok = re.sub(r"[1-5]$", "", tok)
        clean_tok = re.sub(r"[^a-z]", "", clean_tok)
        if clean_tok:
            tokens.append(clean_tok)
    return " ".join(tokens)


def try_auto_romanize_word(word: str) -> Optional[str]:
    if re.fullmatch(r"[A-Za-z]+", word):
        return word.lower()
    try:
        from pypinyin import Style, lazy_pinyin  # type: ignore
        syllables = lazy_pinyin(word, style=Style.NORMAL, v_to_u=False)
        cleaned = []
        for syl in syllables:
            s = syl.replace("ü", "v").lower()
            s = re.sub(r"[^a-z]", "", s)
            if not s:
                return None
            cleaned.append(s)
        return " ".join(cleaned) if cleaned else None
    except Exception:
        return None


def parse_scel_bytes(data: bytes) -> List[Tuple[str, str, int]]:
    """
    Zero-dependency Sogou `.scel` binary cell dictionary decoder.
    Header magic: `0x40 0x15 0x00 0x00 0x44 0x43 0x53 0x01`
    Pinyin table offset: `0x1540`
    Word table offset: `0x2628` (or `0x26c4` when flag byte `data[4] == 0x45`)
    """
    if len(data) < 0x2628 or data[:4] != b"\x40\x15\x00\x00":
        raise ValueError("不是有效的搜狗 .scel 细胞词库文件 (magic header mismatch)")

    word_offset = 0x26C4 if data[4] == 0x45 else 0x2628

    py_map: Dict[int, str] = {}
    pos = 0x1540
    if data[pos : pos + 4] == b"\x9d\x01\x00\x00":
        pos += 4
    while pos + 4 <= word_offset:
        idx, byte_len = struct.unpack_from("<HH", data, pos)
        pos += 4
        if byte_len == 0 or byte_len > 64 or pos + byte_len > word_offset:
            break
        py_str = data[pos : pos + byte_len].decode("utf-16-le", errors="ignore").strip("\x00")
        pos += byte_len
        if py_str:
            py_map[idx] = normalize_pinyin_code(py_str)

    results: List[Tuple[str, str, int]] = []
    pos = word_offset
    n = len(data)
    while pos + 4 <= n:
        same_count, py_idx_bytes = struct.unpack_from("<HH", data, pos)
        pos += 4
        if same_count == 0 or same_count > 256 or py_idx_bytes == 0 or py_idx_bytes % 2 != 0 or pos + py_idx_bytes > n:
            break
        syllables: List[str] = []
        for i in range(0, py_idx_bytes, 2):
            (p_idx,) = struct.unpack_from("<H", data, pos + i)
            syl = py_map.get(p_idx, "")
            if syl:
                syllables.append(syl)
        pos += py_idx_bytes
        py_code = " ".join(syllables)

        for _ in range(same_count):
            if pos + 2 > n:
                break
            (w_bytes,) = struct.unpack_from("<H", data, pos)
            pos += 2
            if w_bytes == 0 or w_bytes > 256 or pos + w_bytes > n:
                pos = n
                break
            word = data[pos : pos + w_bytes].decode("utf-16-le", errors="ignore").strip("\x00").strip()
            pos += w_bytes
            if pos + 2 > n:
                break
            (ext_len,) = struct.unpack_from("<H", data, pos)
            pos += 2
            freq = 100
            if ext_len >= 2 and pos + ext_len <= n:
                (raw_freq,) = struct.unpack_from("<H", data, pos)
                freq = max(10, min(5000, raw_freq if raw_freq > 0 else 100))
            pos += ext_len
            if word and py_code:
                results.append((word, py_code, freq))

    if not results:
        raise ValueError("未能从 .scel 文件中解析出有效词条")
    return results


def parse_text_lexicon(text: str, target: str) -> Tuple[List[Tuple[str, str, int, str]], List[str]]:
    """
    Returns (entries, unromanized_words) where each entry is `(word, code, weight, note_or_variants)`.
    Handles Rime `.dict.yaml`, Gboard `.txt`, Sogou text (`'pin'yin word`), CSV, TSV, hotword `word = var1, var2`, and plain word lists.
    """
    lines = text.splitlines()
    start_idx = 0
    for idx, ln in enumerate(lines):
        if ln.strip() == "...":
            start_idx = idx + 1
            break

    is_gboard = any(ln.startswith("# Gboard Dictionary") for ln in lines[:5])
    entries: List[Tuple[str, str, int, str]] = []
    missing_py: List[str] = []

    for raw in lines[start_idx:]:
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith("//") or s in ("---", "..."):
            continue
        if start_idx == 0 and re.match(r"^(name|version|sort|use_preset_vocabulary|columns|import_tables)\s*:", s):
            continue

        # Gboard export: `shortcut\tword\tlocale`
        if is_gboard and "\t" in raw:
            parts = [p.strip() for p in raw.split("\t")]
            if len(parts) >= 2 and parts[1]:
                word = parts[1]
                code = normalize_pinyin_code(parts[0]) if target == "pinyin" else parts[0].lower()
                if not code and target == "pinyin":
                    code = try_auto_romanize_word(word) or ""
                if target == "pinyin" and not code:
                    missing_py.append(word)
                entries.append((word, code, 100, ""))
                continue

        # Hotword line `Word = var1, var2 # note`
        if ("=" in s or "->" in s) and "\t" not in s:
            note_parts = s.split("#", 1)
            main_p = note_parts[0].strip()
            note = note_parts[1].strip() if len(note_parts) > 1 else ""
            kv = re.split(r"\s*(?:=|->)\s*", main_p, maxsplit=1)
            word = kv[0].strip()
            variants = kv[1].strip() if len(kv) > 1 else ""
            if word:
                code = try_auto_romanize_word(word) or "" if target == "pinyin" else ""
                if target == "pinyin" and not code:
                    missing_py.append(word)
                entries.append((word, code, 100, f"{variants}#{note}" if note else variants))
            continue

        # Sogou text export: `'a'si'pi'lin 阿司匹林`
        m_sogou = re.match(r"^'([a-zA-Z']+)'?\s+(\S+)$", s)
        if m_sogou:
            py_raw, word = m_sogou.group(1), m_sogou.group(2)
            entries.append((word, normalize_pinyin_code(py_raw), 100, ""))
            continue

        # Tab-separated (`word\tcode\tweight` or `code\tword1\tword2`)
        if "\t" in raw:
            cols = [c.strip() for c in raw.split("\t") if c.strip()]
            if len(cols) >= 2:
                if cols[0].lower() in ("word", "term", "词条", "词语", "词汇", "名称", "code", "编码") and cols[1].lower() in ("pinyin", "code", "拼音", "编码", "词条", "word"):
                    continue
                c0_ascii = bool(re.fullmatch(r"[A-Za-z;' ]+", cols[0])) and any(ch.isalpha() for ch in cols[0])
                c1_ascii = bool(re.fullmatch(r"[A-Za-z;' ]+", cols[1])) and any(ch.isalpha() for ch in cols[1])
                if c0_ascii and not c1_ascii:
                    code_raw = cols[0]
                    if len(cols) == 3 and cols[2].isdigit():
                        code = normalize_pinyin_code(code_raw) if target == "pinyin" else code_raw.lower()
                        entries.append((cols[1], code, int(cols[2]), ""))
                    else:
                        code = normalize_pinyin_code(code_raw) if target == "pinyin" else code_raw.lower()
                        for w in cols[1:]:
                            entries.append((w, code, 100, ""))
                else:
                    word = cols[0]
                    code_raw = cols[1]
                    weight = int(cols[2]) if len(cols) >= 3 and cols[2].isdigit() else 100
                    code = normalize_pinyin_code(code_raw) if target == "pinyin" else code_raw.lower()
                    entries.append((word, code, weight, ""))
                continue

        # CSV line (`word,pinyin,weight` or `word,variants`)
        if "," in s and not s.startswith('"'):
            cols = [c.strip() for c in next(csv.reader([s])) if c.strip()]
            if len(cols) >= 2:
                if cols[0].lower() in ("word", "term", "词条", "词语", "词汇", "名称"):
                    continue
                word = cols[0]
                c1 = cols[1]
                if re.fullmatch(r"[A-Za-z0-9' üÜāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ\-]+", c1) and any(ch.isalpha() for ch in c1):
                    code = normalize_pinyin_code(c1) if target == "pinyin" else c1.lower()
                    weight = int(cols[2]) if len(cols) >= 3 and cols[2].isdigit() else 100
                    entries.append((word, code, weight, ""))
                    continue
                else:
                    code = (try_auto_romanize_word(word) or "") if target == "pinyin" else ""
                    if target == "pinyin" and not code:
                        missing_py.append(word)
                    entries.append((word, code, 100, ", ".join(cols[1:])))
                    continue

        # Space-separated `word pin yin` or single bare word
        parts = s.split()
        if len(parts) >= 2 and all(re.fullmatch(r"[A-Za-z1-5':üÜ]+", p) for p in parts[1:]):
            word = parts[0]
            raw_code = " ".join(parts[1:])
            code = normalize_pinyin_code(raw_code) if target == "pinyin" else raw_code.lower()
            entries.append((word, code, 100, ""))
        else:
            word = s.split("#", 1)[0].strip()
            if word:
                code = (try_auto_romanize_word(word) or "") if target == "pinyin" else ""
                if target == "pinyin" and not code:
                    missing_py.append(word)
                entries.append((word, code, 100, ""))

    return entries, missing_py


def cmd_convert(args: argparse.Namespace) -> int:
    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"[FAIL ✗] Input file not found: {in_path}", file=sys.stderr)
        return 2

    raw_bytes = in_path.read_bytes()
    target = args.target
    stem = sanitize_stem(args.id or in_path.stem)

    if in_path.suffix.lower() == ".scel" or raw_bytes[:4] == b"\x40\x15\x00\x00":
        scel_rows = parse_scel_bytes(raw_bytes)
        entries = [(w, py, wt, "") for (w, py, wt) in scel_rows]
        missing_py: List[str] = []
    else:
        text = decode_smart_bytes(raw_bytes)
        entries, missing_py = parse_text_lexicon(text, target)

    if target in ("pinyin", "ext", "tsv") and missing_py:
        preview = ", ".join(missing_py[:12])
        print(
            f"[FAIL ✗] 检测到 {len(missing_py)} 个纯中文词条缺失拼音/编码 ({preview}…)。\n"
            f"请安装 `pip install pypinyin` 后重试，或先由 AI 补全为 `词条\\t小写无调全拼\\t100` TSV 再运行转换。",
            file=sys.stderr,
        )
        return 1

    dedup: List[Tuple[str, str, int, str]] = []
    seen = set()
    for w, c, wt, note in entries:
        if target in ("pinyin", "ext", "tsv") and (not w or not c):
            continue
        key = (w, c) if target != "hotwords" else (w.lower(), "")
        if key not in seen:
            seen.add(key)
            dedup.append((w, c, wt, note))

    if not dedup:
        print("[FAIL ✗] 未提取到任何有效词条", file=sys.stderr)
        return 1

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if target == "pinyin":
        dict_name = f"cn_dicts/user_{stem}"
        lines = [
            "# Rime dictionary - Generated by tf-dict for TypeFree",
            "# encoding: utf-8",
            "---",
            f"name: {dict_name}",
            'version: "1.0"',
            "sort: by_weight",
            "use_preset_vocabulary: false",
            "...",
        ]
        for w, c, wt, _ in dedup:
            lines.append(f"{w}\t{c}\t{wt}")
        out_path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    elif target == "ext":
        dict_name = f"ext/{stem}"
        lines = [
            "# Rime dictionary - Generated by tf-dict for TypeFree",
            "# encoding: utf-8",
            "---",
            f"name: {dict_name}",
            'version: "1.0"',
            "sort: original",
            "use_preset_vocabulary: false",
            "...",
        ]
        for w, c, wt, _ in dedup:
            lines.append(f"{w}\t{c}\t{wt}")
        out_path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    elif target == "tsv":
        by_code: Dict[str, List[str]] = {}
        for w, c, _, _ in dedup:
            key_c = c.replace(" ", "")
            by_code.setdefault(key_c, [])
            if w not in by_code[key_c]:
                by_code[key_c].append(w)
        lines = [f"{k}\t" + "\t".join(ws) for k, ws in sorted(by_code.items())]
        out_path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    elif target == "hotwords":
        lines = [f"// TypeFree AI 语音识别个人词典热词包 ({stem})"]
        for w, _, _, meta in dedup:
            if "#" in meta:
                vars_part, note_part = meta.split("#", 1)
                if vars_part.strip():
                    lines.append(f"{w} = {vars_part.strip()} # {note_part.strip()}")
                else:
                    lines.append(f"{w} # {note_part.strip()}")
            elif meta.strip():
                lines.append(f"{w} = {meta.strip()}")
            else:
                lines.append(w)
        out_path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))

    print(f"✓ Converted {len(dedup)} entries ({target}) -> {out_path}")
    return 0


def cmd_pack_schema(args: argparse.Namespace) -> int:
    src_dir = Path(args.dir)
    if not src_dir.is_dir():
        print(f"[FAIL ✗] Schema directory not found: {src_dir}", file=sys.stderr)
        return 2

    schema_files = list(src_dir.rglob("*.schema.yaml"))
    if not schema_files:
        print(f"[FAIL ✗] 目录内未找到 *.schema.yaml: {src_dir}", file=sys.stderr)
        return 1

    has_plain_dict = any(True for _ in src_dir.rglob("*.dict.yaml"))
    has_symbols_yaml = any(p.name.lower() == "symbols.yaml" for p in src_dir.rglob("*") if p.is_file())
    has_essay_txt = any(p.name.lower() == "essay.txt" for p in src_dir.rglob("*") if p.is_file())
    out_zip = Path(args.out)
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    packed_count = 0
    skipped: List[str] = []
    healed_notes: List[str] = []

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in sorted(src_dir.rglob("*")):
            if not fp.is_file():
                continue
            rel = fp.relative_to(src_dir).as_posix()
            parts = set(fp.relative_to(src_dir).parts)
            name_lower = fp.name.lower()
            if (
                fp.name.startswith(".")
                or "__MACOSX" in parts
                or ".git" in parts
                or any(p.endswith(".userdb") for p in parts)
                or is_desktop_frontend_file(fp.name)
            ):
                skipped.append(rel)
                continue
            if has_plain_dict and "build" in parts:
                skipped.append(rel)
                continue

            raw = fp.read_bytes()
            if name_lower.endswith((".yaml", ".yml", ".txt", ".tsv", ".lua", ".toml")):
                txt = decode_smart_bytes(raw)
                if name_lower == "typefree.toml":
                    toml_issues = audit_typefree_toml(txt, field_prefix=rel)
                    toml_errs = [i for i in toml_issues if i["severity"] == "ERROR"]
                    if toml_errs:
                        for err in toml_errs:
                            print(f"[FAIL ✗] {err['field']}: {err['message']}", file=sys.stderr)
                        return 1
                elif name_lower.endswith(".schema.yaml"):
                    txt, schema_heals = heal_schema_yaml(txt, has_symbols_yaml=has_symbols_yaml)
                    for h in schema_heals:
                        healed_notes.append(f"{rel}: {h}")
                elif name_lower.endswith(".dict.yaml"):
                    if not any(ln.strip() == "..." for ln in txt.splitlines()):
                        print(f"[FAIL ✗] {rel} 缺失独立的 `...` YAML 表头结束行", file=sys.stderr)
                        return 1
                    txt, vocab_healed = heal_dict_yaml_preset_vocab(txt, has_essay_txt=has_essay_txt)
                    if vocab_healed:
                        healed_notes.append(f"{rel}: use_preset_vocabulary: true -> false (no essay.txt in pack)")
                zf.writestr(rel, txt.encode("utf-8"))
            else:
                zf.writestr(rel, raw)
            packed_count += 1

    heal_summary = f", healed {len(healed_notes)} compatibility items" if healed_notes else ""
    print(
        f"✓ Packed {packed_count} clean Rime schema files -> {out_zip} "
        f"(stripped {len(skipped)} desktop/cache files{heal_summary})"
    )
    for note in healed_notes:
        print(f"  [HEALED] {note}")
    return 0


def audit_single_dict_file(path: Path) -> List[Dict[str, str]]:
    issues: List[Dict[str, str]] = []
    if not path.is_file():
        return [{"severity": "ERROR", "field": "file", "message": f"File not found: {path}"}]

    raw = path.read_bytes()
    if len(raw) > 64 * 1024 * 1024:
        issues.append({"severity": "ERROR", "field": "size", "message": "文件超过 64MB 导入上限"})
        return issues

    name_lower = path.name.lower()
    if name_lower == "typefree.toml" or name_lower.endswith(".toml"):
        if raw.startswith(b"\xef\xbb\xbf"):
            issues.append({"severity": "ERROR", "field": "encoding", "message": "禁止包含 UTF-8 BOM 头 (请保存为无 BOM UTF-8)"})
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            issues.append({"severity": "ERROR", "field": "encoding", "message": "文件不是合法的 UTF-8 编码"})
            return issues
        issues.extend(audit_typefree_toml(text, field_prefix=path.name))
        return issues

    if name_lower.endswith(".zip"):
        try:
            with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
                names = [n for n in zf.namelist() if not n.endswith("/")]
                base_names_lower = {Path(n).name.lower() for n in names}
                has_symbols_yaml = "symbols.yaml" in base_names_lower
                has_essay_txt = "essay.txt" in base_names_lower
                schema_entries = [n for n in names if n.lower().endswith(".schema.yaml")]
                primary_schema_dir = ""
                if schema_entries:
                    primary_schema = sorted(
                        schema_entries,
                        key=lambda s: (len(Path(s).parts), "reverse" in s.lower() or "pinyin_simp" in s.lower(), s),
                    )[0]
                    primary_schema_dir = Path(primary_schema).parent.as_posix()
                has_typefree_toml = any(
                    Path(n).name.lower() == "typefree.toml"
                    and (not primary_schema_dir or Path(n).parent.as_posix() == primary_schema_dir)
                    for n in names
                )

                if not schema_entries:
                    issues.append({"severity": "ERROR", "field": "schema", "message": "ZIP 包内缺少 *.schema.yaml 主方案文件"})
                has_dict = any(n.lower().endswith(".dict.yaml") for n in names)
                has_bin = any(n.lower().endswith(".table.bin") for n in names)
                if not has_dict and not has_bin:
                    issues.append({"severity": "ERROR", "field": "dict", "message": "ZIP 包内既无 *.dict.yaml 明文词库也无 build/*.table.bin"})

                parsed_schemas: List[Tuple[str, Dict[str, Any]]] = []
                max_dict_code_len = 0

                for n in names:
                    if ".." in n:
                        issues.append({"severity": "ERROR", "field": n, "message": "ZIP 包含非法路径穿越 `..`"})
                    base_name = Path(n).name
                    base_lower = base_name.lower()
                    if is_desktop_frontend_file(base_name):
                        issues.append({"severity": "WARNING", "field": n, "message": "包含桌面/前端多余配置文件，建议用 `tf-dict pack-schema` 自动剔除"})
                    if base_lower == "typefree.toml":
                        if primary_schema_dir and Path(n).parent.as_posix() != primary_schema_dir:
                            issues.append({
                                "severity": "WARNING",
                                "field": n,
                                "message": f"`typefree.toml` 未与主方案位于同一根目录 (`{primary_schema_dir}`)，客户端 `SchemaPackageImporter` 只读取主方案根目录下的 `typefree.toml`",
                            })
                        t_txt = decode_smart_bytes(zf.read(n))
                        issues.extend(audit_typefree_toml(t_txt, field_prefix=n))
                    elif base_lower.endswith(".schema.yaml"):
                        s_raw = zf.read(n)
                        if s_raw.startswith(b"\xef\xbb\xbf"):
                            issues.append({"severity": "WARNING", "field": n, "message": "存在 UTF-8 BOM 头"})
                        s_txt = decode_smart_bytes(s_raw)
                        meta = inspect_schema_yaml(s_txt)
                        parsed_schemas.append((n, meta))
                        has_simplifier = any(f == "simplifier" or f.startswith("simplifier@") for f in meta["filters"])
                        sw_set = set(meta["switch_names"])
                        if has_simplifier and sw_set and not (sw_set & {"traditionalization", "simplification"}):
                            issues.append({
                                "severity": "WARNING",
                                "field": n,
                                "message": (
                                    f"方案启用了 `simplifier` 但 `switches` 开关名为 `{sorted(sw_set)}`；"
                                    "TypeFree 全局简繁开关仅联动 `traditionalization` 或 `simplification`，建议统一改用 `name: traditionalization`（配 `s2t.json`）"
                                ),
                            })
                        if meta["punctuator_preset"] == "symbols" and not has_symbols_yaml:
                            issues.append({
                                "severity": "ERROR",
                                "field": n,
                                "message": "引用了 `punctuator/import_preset: symbols` 但包内缺少 `symbols.yaml`（旧版 TypeFree 会编译失败）；请改为 `import_preset: default` 或使用 `tf-dict pack-schema` 自动修复",
                            })
                        for dep in meta["dependencies"]:
                            dep_l = dep.lower()
                            has_dep = (
                                f"{dep_l}.schema.yaml" in base_names_lower
                                or f"{dep_l}.dict.yaml" in base_names_lower
                                or f"{dep_l}.table.bin" in base_names_lower
                            )
                            if not has_dep:
                                issues.append({
                                    "severity": "WARNING",
                                    "field": n,
                                    "message": f"声明了外部依赖 `{dep}` 但压缩包未包含该方案/词库（主词库可编译，但依赖 `{dep}` 的反查等功能将不可用）",
                                })
                    elif base_lower.endswith(".dict.yaml"):
                        d_raw = zf.read(n)
                        if d_raw.startswith(b"\xef\xbb\xbf"):
                            issues.append({"severity": "WARNING", "field": n, "message": "存在 UTF-8 BOM 头"})
                        d_txt = decode_smart_bytes(d_raw)
                        d_meta = scan_dict_yaml_meta(d_txt)
                        if not d_meta["has_ellipsis"]:
                            issues.append({"severity": "ERROR", "field": n, "message": "缺失独立的 `...` 表头结束分隔行"})
                        if d_meta["uses_preset_vocab"] and not has_essay_txt:
                            issues.append({
                                "severity": "WARNING",
                                "field": n,
                                "message": "声明了 `use_preset_vocabulary: true` 但包内缺少 `essay.txt`，建议改为 `false` 或使用 `tf-dict pack-schema` 自动修复",
                            })
                        if d_meta["max_code_len"] > max_dict_code_len:
                            max_dict_code_len = d_meta["max_code_len"]

                if not has_typefree_toml:
                    for s_name, meta in parsed_schemas:
                        translators = meta["translators"]
                        has_table = any(t == "table_translator" or t.startswith("table_translator@") for t in translators)
                        if not has_table:
                            continue
                        is_native_topup = (
                            meta["speller_auto_select"]
                            and (meta["speller_max_code_length"] is None or meta["speller_max_code_length"] <= 0)
                            and not meta["speller_auto_select_pattern"]
                        )
                        mentions_topup = "顶功" in meta["name"] or "顶功" in meta["description"]
                        exceeds_4 = max_dict_code_len > 4 and (
                            meta["speller_max_code_length"] is None or meta["speller_max_code_length"] < max_dict_code_len
                        )
                        if is_native_topup or mentions_topup or exceeds_4:
                            reasons: List[str] = []
                            if is_native_topup or mentions_topup:
                                reasons.append("检测到 Rime 原生顶功特征（`speller/auto_select: true` 或顶功描述）")
                            if exceeds_4:
                                reasons.append(f"词库存在最长 {max_dict_code_len} 码词条（超过默认 4 码定长）")
                            issues.append({
                                "severity": "WARNING",
                                "field": s_name,
                                "message": (
                                    f"{'且'.join(reasons)}，建议在与主 `*.schema.yaml` 同级的方案根目录添加 `typefree.toml`（"
                                    "archetype = \"PUSH_TOPUP_CODE\", max_code_length = 0, "
                                    "fifth_key_top_commit = false, auto_commit_unique_full = false, reverse_split_enabled = false）以兼容所有 TypeFree 版本"
                                ),
                            })
        except zipfile.BadZipFile:
            issues.append({"severity": "ERROR", "field": "zip", "message": "损坏的 ZIP 压缩包"})
        return issues

    if raw.startswith(b"\xef\xbb\xbf"):
        issues.append({"severity": "ERROR", "field": "encoding", "message": "禁止包含 UTF-8 BOM 头 (请保存为无 BOM UTF-8)"})
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        issues.append({"severity": "ERROR", "field": "encoding", "message": "文件不是合法的 UTF-8 编码"})
        return issues

    if "\r\n" in text or "\r" in text:
        issues.append({"severity": "WARNING", "field": "newline", "message": "包含 Windows CRLF (`\\r\\n`) 换行符，建议统一为 LF (`\\n`)"})

    lines = text.splitlines()
    if name_lower.endswith(".dict.yaml") or name_lower.endswith(".yaml"):
        dots_idx = next((i for i, ln in enumerate(lines) if ln.strip() == "..."), -1)
        if dots_idx < 0:
            issues.append({"severity": "ERROR", "field": "header", "message": "缺失独立的 `...` YAML 表头结束分隔行"})
            return issues
        header_text = "\n".join(lines[:dots_idx])
        is_pinyin_dict = "cn_dicts/" in header_text
        valid_rows = 0
        for line_no, ln in enumerate(lines[dots_idx + 1 :], start=dots_idx + 2):
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            if "\t" not in ln:
                issues.append({"severity": "ERROR", "field": f"line:{line_no}", "message": f"词条与编码之间必须使用 Tab (`\\t`) 分隔，不能用空格: `{s[:40]}`"})
                if len(issues) > 15:
                    break
                continue
            cols = ln.split("\t")
            word, code = cols[0].strip(), cols[1].strip()
            if not word or not code:
                issues.append({"severity": "ERROR", "field": f"line:{line_no}", "message": "词条或编码列为空"})
                continue
            if "ü" in code or "Ü" in code or re.search(r"[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ1-5]", code):
                issues.append({"severity": "ERROR", "field": f"line:{line_no}", "message": f"拼音编码包含声调或 `ü`（应转为无调小写并将 ü 写为 v）: `{code}`"})
            elif is_pinyin_dict and not re.fullmatch(r"[a-z ]+", code):
                issues.append({"severity": "WARNING", "field": f"line:{line_no}", "message": f"拼音词库编码含非 `a-z` 字符: `{code}`"})
            if len(cols) >= 3 and cols[2].strip() and not re.fullmatch(r"\d+(\.\d+)?%?", cols[2].strip()):
                issues.append({"severity": "ERROR", "field": f"line:{line_no}", "message": f"第 3 列权重不是合法数字: `{cols[2].strip()}`"})
            valid_rows += 1
        if valid_rows == 0:
            issues.append({"severity": "ERROR", "field": "body", "message": "`...` 之后没有任何有效词条"})
    elif name_lower.endswith(".hotwords.txt") or "hotword" in name_lower:
        valid_hw = 0
        for line_no, ln in enumerate(lines, start=1):
            s = ln.strip()
            if not s or s.startswith("//") or s.startswith("#"):
                continue
            term = re.split(r"\s*(?:=|:|：|->|#)\s*", s, maxsplit=1)[0].strip()
            if term:
                valid_hw += 1
        if valid_hw == 0:
            issues.append({"severity": "ERROR", "field": "body", "message": "热词文件内未检测到有效词条"})
    else:
        valid_tsv = sum(1 for ln in lines if ln.strip() and not ln.strip().startswith("#") and "\t" in ln)
        if valid_tsv == 0:
            issues.append({"severity": "ERROR", "field": "body", "message": "TSV/TXT 码表内未检测到以 Tab (`\\t`) 分隔的有效词条行"})

    return issues


def cmd_lint(args: argparse.Namespace) -> int:
    worst = 0
    reports = []
    for f in args.files:
        p = Path(f)
        issues = audit_single_dict_file(p)
        errs = [i for i in issues if i["severity"] == "ERROR"]
        ok = len(errs) == 0
        if not ok:
            worst = 1
        rep = {
            "ok": ok,
            "file": str(p),
            "errorCount": len(errs),
            "warningCount": len(issues) - len(errs),
            "issues": issues,
        }
        reports.append(rep)
        if not args.json:
            badge = "PASS ✓" if ok else "FAIL ✗"
            print(f"[{badge}] {p.name} ({len(errs)} errors, {len(issues) - len(errs)} warnings)")
            for it in issues[:20]:
                print(f"  - [{it['severity']}] {it['field']}: {it['message']}")
    if args.json:
        print(json.dumps(reports[0] if len(reports) == 1 else {"ok": worst == 0, "results": reports}, ensure_ascii=False))
    return worst


def main() -> int:
    parser = argparse.ArgumentParser(prog="tf-dict", description="TypeFree Custom Dictionary & Rime Schema Converter/Linter")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_conv = sub.add_parser("convert", help="Convert .scel / .csv / .tsv / .txt / Gboard / Rime dict into TypeFree standard")
    p_conv.add_argument("input", help="Source dictionary file (.scel, .txt, .csv, .tsv, .dict.yaml)")
    p_conv.add_argument("--target", choices=["pinyin", "ext", "tsv", "hotwords"], default="pinyin")
    p_conv.add_argument("--id", default="", help="Dictionary identifier slug (e.g. medical_terms)")
    p_conv.add_argument("--out", required=True, help="Output file path")
    p_conv.set_defaults(func=cmd_convert)

    p_pack = sub.add_parser("pack-schema", help="Sanitize & package a desktop Rime directory into a TypeFree .zip bundle")
    p_pack.add_argument("dir", help="Source desktop Rime directory containing *.schema.yaml")
    p_pack.add_argument("--out", required=True, help="Output .zip path")
    p_pack.set_defaults(func=cmd_pack_schema)

    p_lint = sub.add_parser("lint", help="Validate encoding, `...` separator, Tab columns, Pinyin `v` rules & .zip safety")
    p_lint.add_argument("files", nargs="+")
    p_lint.add_argument("--json", action="store_true")
    p_lint.set_defaults(func=cmd_lint)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
