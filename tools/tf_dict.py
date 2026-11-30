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
    "weasel.yaml",
    "weasel.custom.yaml",
    "squirrel.yaml",
    "squirrel.custom.yaml",
    "ibus_rime.yaml",
    "ibus_rime.custom.yaml",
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
    out_zip = Path(args.out)
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    packed_count = 0
    skipped: List[str] = []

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
                or name_lower in DESKTOP_FRONTEND_FILES
            ):
                skipped.append(rel)
                continue
            if has_plain_dict and "build" in parts:
                skipped.append(rel)
                continue

            raw = fp.read_bytes()
            if name_lower.endswith((".yaml", ".yml", ".txt", ".tsv", ".lua", ".toml")):
                txt = decode_smart_bytes(raw)
                if name_lower.endswith(".dict.yaml"):
                    if not any(ln.strip() == "..." for ln in txt.splitlines()):
                        print(f"[FAIL ✗] {rel} 缺失独立的 `...` YAML 表头结束行", file=sys.stderr)
                        return 1
                zf.writestr(rel, txt.encode("utf-8"))
            else:
                zf.writestr(rel, raw)
            packed_count += 1

    print(f"✓ Packed {packed_count} clean Rime schema files -> {out_zip} (stripped {len(skipped)} desktop/cache files)")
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
    if name_lower.endswith(".zip"):
        try:
            with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
                names = [n for n in zf.namelist() if not n.endswith("/")]
                if not any(n.lower().endswith(".schema.yaml") for n in names):
                    issues.append({"severity": "ERROR", "field": "schema", "message": "ZIP 包内缺少 *.schema.yaml 主方案文件"})
                has_dict = any(n.lower().endswith(".dict.yaml") for n in names)
                has_bin = any(n.lower().endswith(".table.bin") for n in names)
                if not has_dict and not has_bin:
                    issues.append({"severity": "ERROR", "field": "dict", "message": "ZIP 包内既无 *.dict.yaml 明文词库也无 build/*.table.bin"})
                for n in names:
                    if ".." in n:
                        issues.append({"severity": "ERROR", "field": n, "message": "ZIP 包含非法路径穿越 `..`"})
                    if Path(n).name.lower() in DESKTOP_FRONTEND_FILES:
                        issues.append({"severity": "WARNING", "field": n, "message": "包含桌面端多余配置文件，建议用 `tf-dict pack-schema` 自动剔除"})
                    if n.lower().endswith(".dict.yaml"):
                        d_raw = zf.read(n)
                        if d_raw.startswith(b"\xef\xbb\xbf"):
                            issues.append({"severity": "WARNING", "field": n, "message": "存在 UTF-8 BOM 头"})
                        d_txt = decode_smart_bytes(d_raw)
                        if not any(ln.strip() == "..." for ln in d_txt.splitlines()):
                            issues.append({"severity": "ERROR", "field": n, "message": "缺失独立的 `...` 表头结束分隔行"})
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
