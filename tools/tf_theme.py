#!/usr/bin/env python3
"""
TypeFree Theme & Custom Grid Layout Kit CLI (`tf-theme`)
========================================================
Deterministic validator, 6-panel stress-matrix local renderer (SVG + interactive Web Audio HTML),
`typefree://` compact deep-link packer, ADB live pusher, and Git Bazaar indexer.
Zero third-party Python dependencies (Python 3.8+ standard library only).
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import html
import json
import os
import re
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

VALID_SHAPES = {
    "rounded",
    "chamfered_mecha",
    "retro_round",
    "pill_capsule",
    "pixel_step",
    "cat_ear",
    "keyless_borderless",
}
VALID_STICKERS = {"none", "paw", "star", "mecha_crosshair", "leaf"}
VALID_FONTS = {"default", "monospace", "serif", "rounded"}
VALID_CANDIDATE_STYLES = {"chip_all", "first_only", "borderless", "underline"}
VALID_PARTICLES = {"none", "ripple_ring", "star_sparks", "pixel_blocks", "sakura_petals", "ink_drop"}
VALID_MASCOTS = {"none", "pixel_cat", "cyber_combo", "zen_woodfish"}
VALID_SOUNDS = {"system", "hifi_thocky", "cherry_blue", "topre_silent", "retro_typewriter", "water_drop"}
VALID_ROLES = {
    "char",
    "shift_or_clear",
    "backspace",
    "space_smart",
    "enter_smart",
    "comma_smart",
    "period_smart",
    "layer_symbol_emoji",
    "language_toggle",
    "tab",
    "escape",
    "arrow_left",
    "arrow_right",
    "arrow_up",
    "arrow_down",
    "clipboard_open",
    "voice_panel_open",
    "undo_action",
    "spacer",
}

HEX_RE = re.compile(r"^#?(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
SCRIPT_RE = re.compile(r"<[^>]+>|javascript:", re.IGNORECASE)


def parse_hex_rgb(raw: Any) -> Optional[Tuple[int, int, int, int]]:
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    if not HEX_RE.match(s):
        return None
    h = s.lstrip("#")
    if len(h) == 6:
        return (255, int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))


def rel_luminance(rgba: Tuple[int, int, int, int]) -> float:
    _, r, g, b = rgba

    def lin(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(c1: Tuple[int, int, int, int], c2: Tuple[int, int, int, int]) -> float:
    l1, l2 = rel_luminance(c1), rel_luminance(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def audit_theme_dict(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    issues: List[Dict[str, Any]] = []
    for meta_key in ("id", "name", "nameEn", "author", "description"):
        val = str(data.get(meta_key, ""))
        if SCRIPT_RE.search(val):
            issues.append({
                "field": meta_key,
                "severity": "ERROR",
                "message": f"检测到不安全的 HTML/脚本标签注入: {val[:40]}",
            })

    if not str(data.get("id", "")).strip():
        issues.append({"field": "id", "severity": "ERROR", "message": "缺少必填字段 id"})
    name_str = str(data.get("name", "")).strip()
    if not name_str:
        issues.append({"field": "name", "severity": "ERROR", "message": "缺少必填字段 name"})
    elif len(name_str) > 24:
        issues.append({"field": "name", "severity": "WARNING", "message": f"name 长度 ({len(name_str)}) 超过建议上限 24 字符，小屏卡片可能截断"})
    name_en_str = str(data.get("nameEn", "")).strip()
    if len(name_en_str) > 36:
        issues.append({"field": "nameEn", "severity": "WARNING", "message": f"nameEn 长度 ({len(name_en_str)}) 超过建议上限 36 字符"})

    shape = str(data.get("shapeKind", "rounded")).lower()
    if shape not in VALID_SHAPES:
        issues.append({"field": "shapeKind", "severity": "ERROR", "message": f"未知键帽形状 '{shape}'，可选: {sorted(VALID_SHAPES)}"})

    for enum_key, allowed, default_val in [
        ("cornerSticker", VALID_STICKERS, "none"),
        ("fontKind", VALID_FONTS, "default"),
        ("candidateStyle", VALID_CANDIDATE_STYLES, "chip_all"),
        ("particleEffect", VALID_PARTICLES, "none"),
        ("overhangMascot", VALID_MASCOTS, "none"),
        ("soundPackId", VALID_SOUNDS, "system"),
    ]:
        v = str(data.get(enum_key, default_val)).lower()
        if v not in allowed:
            issues.append({"field": enum_key, "severity": "ERROR", "message": f"未知枚举值 '{v}'，可选: {sorted(allowed)}"})

    radius = float(data.get("cornerRadiusDp", 6.5))
    if not (0.0 <= radius <= 22.0):
        issues.append({"field": "cornerRadiusDp", "severity": "ERROR", "message": f"圆角 {radius}dp 超出安全区间 [0, 22]"})

    rim = float(data.get("bottomRimDp", 1.25))
    if not (0.0 <= rim <= 4.0):
        issues.append({"field": "bottomRimDp", "severity": "ERROR", "message": f"底边阴影厚度 {rim}dp 超出安全区间 [0, 4]"})

    cand_corner = float(data.get("candidateCornerDp", 8.0))
    if not (0.0 <= cand_corner <= 20.0):
        issues.append({"field": "candidateCornerDp", "severity": "ERROR", "message": f"候选框圆角 {cand_corner}dp 超出安全区间 [0, 20]"})

    cand_bw = float(data.get("candidateBorderWidthDp", 1.0))
    if not (0.0 <= cand_bw <= 3.0):
        issues.append({"field": "candidateBorderWidthDp", "severity": "ERROR", "message": f"候选框线宽 {cand_bw}dp 超出安全区间 [0, 3]"})

    key_alpha = float(data.get("keyCapAlpha", 1.0))
    if not (0.0 <= key_alpha <= 1.0):
        issues.append({"field": "keyCapAlpha", "severity": "ERROR", "message": f"键帽不透明度 {key_alpha} 超出区间 [0.0, 1.0]"})

    max_p = int(data.get("maxParticles", 32))
    if not (0 <= max_p <= 64):
        issues.append({"field": "maxParticles", "severity": "ERROR", "message": f"粒子数上限 {max_p} 超出性能护栏 [0, 64]"})

    if "particleColor" in data and data["particleColor"] is not None:
        if parse_hex_rgb(data["particleColor"]) is None:
            issues.append({"field": "particleColor", "severity": "ERROR", "message": f"particleColor 十六进制颜色格式非法: {data['particleColor']}"})

    def check_palette(prefix: str, pal: Any) -> None:
        if not isinstance(pal, dict):
            issues.append({"field": prefix, "severity": "ERROR", "message": f"{prefix} 必须是颜色对象"})
            return
        required_colors = [
            "keyboardCanvas",
            "keyCapBg",
            "keyCapSecondaryBg",
            "accentKeyBg",
            "accentKeyText",
            "keyBorder",
            "keyShadow",
            "keyTextPrimary",
            "keyTextMuted",
        ]
        optional_colors = [
            "keyboardCanvasBottom",
            "keyCapPressedBg",
            "spaceBarBg",
            "spaceBarText",
            "keyTopHighlight",
            "keyPopupBg",
            "capsuleTrackBg",
            "capsuleSelectedBg",
            "pulseHaloColor",
            "cardElevatedBg",
            "candidateChipBg",
            "candidateChipBorder",
            "candidateHighlightBg",
            "candidateHighlightBorder",
            "candidateText",
            "candidateHighlightText",
        ]
        parsed: Dict[str, Tuple[int, int, int, int]] = {}
        for ck in required_colors:
            rgba = parse_hex_rgb(pal.get(ck))
            if rgba is None:
                issues.append({"field": f"{prefix}.{ck}", "severity": "ERROR", "message": f"颜色字段缺失或十六进制格式非法: {pal.get(ck)}"})
            else:
                if rgba[0] < 204:
                    issues.append({"field": f"{prefix}.{ck}", "severity": "ERROR", "message": f"核心颜色不透明度过低 (alpha={rgba[0]} < 204)，如需半透明请使用顶层 keyCapAlpha"})
                parsed[ck] = rgba

        for ck in optional_colors:
            if ck in pal and pal[ck] is not None:
                if parse_hex_rgb(pal[ck]) is None:
                    issues.append({"field": f"{prefix}.{ck}", "severity": "ERROR", "message": f"可选颜色字段十六进制格式非法: {pal[ck]}"})

        if {"keyboardCanvas", "keyCapBg", "keyTextPrimary", "keyTextMuted", "accentKeyBg", "accentKeyText"} <= parsed.keys():
            eff_bg = parsed["keyboardCanvas"] if shape == "keyless_borderless" else parsed["keyCapBg"]
            c_primary = contrast_ratio(parsed["keyTextPrimary"], eff_bg)
            if c_primary < 4.2:
                issues.append({
                    "field": f"{prefix}.keyTextPrimary",
                    "severity": "ERROR",
                    "contrast": round(c_primary, 2),
                    "message": f"主字母可读性对比度不足 ({c_primary:.2f}:1 < 4.20:1)，请调高文字与键帽反差",
                })
            c_muted = contrast_ratio(parsed["keyTextMuted"], eff_bg)
            if c_muted < 2.4:
                issues.append({
                    "field": f"{prefix}.keyTextMuted",
                    "severity": "WARNING",
                    "contrast": round(c_muted, 2),
                    "message": f"双拼/上滑副标对比度偏低 ({c_muted:.2f}:1 < 2.40:1)",
                })
            c_accent = contrast_ratio(parsed["accentKeyText"], parsed["accentKeyBg"])
            if c_accent < 3.2:
                issues.append({
                    "field": f"{prefix}.accentKeyText",
                    "severity": "ERROR",
                    "contrast": round(c_accent, 2),
                    "message": f"回车/大键文字与跳色底色对比度不足 ({c_accent:.2f}:1 < 3.20:1)",
                })
            if shape == "keyless_borderless":
                c_accent_canvas = contrast_ratio(parsed["accentKeyText"], parsed["keyboardCanvas"])
                if c_accent_canvas < 3.2:
                    issues.append({
                        "field": f"{prefix}.accentKeyText",
                        "severity": "ERROR",
                        "contrast": round(c_accent_canvas, 2),
                        "message": f"无边框模式 (keyless_borderless) 下回车文字直接悬浮于画布，accentKeyText 与 keyboardCanvas 对比度不足 ({c_accent_canvas:.2f}:1 < 3.20:1)",
                    })
            c_canvas = contrast_ratio(parsed["keyTextPrimary"], parsed["keyboardCanvas"])
            if c_canvas < 3.0:
                issues.append({
                    "field": f"{prefix}.keyboardCanvas",
                    "severity": "WARNING",
                    "contrast": round(c_canvas, 2),
                    "message": f"顶栏候选词与键盘画布底色对比度偏低 ({c_canvas:.2f}:1 < 3.00:1)",
                })

    check_palette("colors", data.get("colors"))
    if "darkColors" in data and data["darkColors"] is not None:
        check_palette("darkColors", data["darkColors"])
    return issues


def compile_layout_boxes(data: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    issues: List[Dict[str, Any]] = []
    boxes: List[Dict[str, Any]] = []

    for meta_key in ("id", "name", "nameEn", "author", "description"):
        val = str(data.get(meta_key, ""))
        if SCRIPT_RE.search(val):
            issues.append({"field": meta_key, "severity": "ERROR", "message": "检测到 HTML/脚本标签注入"})

    if not str(data.get("id", "")).strip():
        issues.append({"field": "id", "severity": "ERROR", "message": "缺少必填字段 id"})
    name_str = str(data.get("name", "")).strip()
    if not name_str:
        issues.append({"field": "name", "severity": "ERROR", "message": "缺少必填字段 name"})
    elif len(name_str) > 24:
        issues.append({"field": "name", "severity": "WARNING", "message": f"name 长度 ({len(name_str)}) 超过建议上限 24 字符，小屏卡片可能截断"})
    name_en_str = str(data.get("nameEn", "")).strip()
    if len(name_en_str) > 36:
        issues.append({"field": "nameEn", "severity": "WARNING", "message": f"nameEn 长度 ({len(name_en_str)}) 超过建议上限 36 字符"})

    pos_keys = data.get("positionedKeys") or []
    rows = data.get("rows") or []
    if not pos_keys and not rows:
        issues.append({"field": "layout", "severity": "ERROR", "message": "配列必须提供 rows 或 positionedKeys"})
        return boxes, issues

    if pos_keys:
        cols = float(data.get("gridCols", 10.0))
        g_rows = float(data.get("gridRows", 4.0))
        if not (3.0 <= cols <= 24.0):
            issues.append({"field": "gridCols", "severity": "ERROR", "message": f"gridCols={cols} 超出 [3, 24]"})
            cols = max(3.0, min(24.0, cols))
        if not (2.0 <= g_rows <= 8.0):
            issues.append({"field": "gridRows", "severity": "ERROR", "message": f"gridRows={g_rows} 超出 [2, 8]"})
            g_rows = max(2.0, min(8.0, g_rows))

        for idx, k in enumerate(pos_keys):
            role = str(k.get("role", "char")).lower()
            if role not in VALID_ROLES:
                issues.append({"field": f"positionedKeys[{idx}].role", "severity": "ERROR", "message": f"未知按键角色 '{role}'"})
            cx, ry = float(k.get("colX", 0.0)), float(k.get("rowY", 0.0))
            cs, rs = float(k.get("colSpan", 1.0)), float(k.get("rowSpan", 1.0))
            label = str(k.get("label") or k.get("text") or role)
            if cx < -0.01 or ry < -0.01 or cs <= 0.05 or rs <= 0.05 or (cx + cs) > cols + 0.05 or (ry + rs) > g_rows + 0.05:
                issues.append({
                    "field": f"positionedKeys[{idx}]",
                    "severity": "ERROR",
                    "message": f"按键 '{label}' 2D 坐标越界或宽高非法: ({cx}, {ry}, {cs}x{rs}) 超出画布 {cols}x{g_rows}",
                })
                continue
            if role != "spacer":
                boxes.append({
                    "id": k.get("id") or f"k2d_{idx}_{label}",
                    "role": role,
                    "text": str(k.get("text", "")),
                    "label": label,
                    "swipe": k.get("swipeUpText"),
                    "isAccent": bool(k.get("isAccent", False)),
                    "x": cx / cols,
                    "y": ry / g_rows,
                    "w": cs / cols,
                    "h": rs / g_rows,
                })
    else:
        if len(rows) > 7:
            issues.append({"field": "rows", "severity": "ERROR", "message": f"行数过多 ({len(rows)} > 7)"})
        total_rw = sum(max(0.05, float(r.get("rowWeight", 1.0))) for r in rows) or 1.0
        cy = 0.0
        for r_idx, row in enumerate(rows):
            rw = max(0.05, float(row.get("rowWeight", 1.0)))
            nh = rw / total_rw
            r_keys = row.get("keys") or []
            total_cw = sum(max(0.05, float(k.get("widthWeight", 1.0))) for k in r_keys) or 1.0
            cx = 0.0
            for c_idx, k in enumerate(r_keys):
                role = str(k.get("role", "char")).lower()
                if role not in VALID_ROLES:
                    issues.append({"field": f"rows[{r_idx}].keys[{c_idx}]", "severity": "ERROR", "message": f"未知角色 '{role}'"})
                cw = max(0.05, float(k.get("widthWeight", 1.0)))
                nw = cw / total_cw
                label = str(k.get("label") or k.get("text") or role)
                if role != "spacer":
                    boxes.append({
                        "id": f"r{r_idx}_c{c_idx}_{label}",
                        "role": role,
                        "text": str(k.get("text", "")),
                        "label": label,
                        "swipe": k.get("swipeUpText"),
                        "isAccent": bool(k.get("isAccent", False)),
                        "x": cx,
                        "y": cy,
                        "w": nw,
                        "h": nh,
                    })
                cx += nw
            cy += nh

    roles_present = {b["role"] for b in boxes}
    if "backspace" not in roles_present:
        issues.append({"field": "role.backspace", "severity": "ERROR", "message": "致命拓扑缺陷：配列缺失退格键 (backspace)，用户将无法删字"})
    if sum(1 for b in boxes if b["role"] == "char") < 5:
        issues.append({"field": "role.char", "severity": "ERROR", "message": "致命拓扑缺陷：有效字符输入键少于 5 个"})
    if "space_smart" not in roles_present:
        issues.append({"field": "role.space_smart", "severity": "WARNING", "message": "未包含智能空格键 (space_smart)"})

    for i, a in enumerate(boxes):
        if a["w"] < 0.045 or a["h"] < 0.11:
            issues.append({
                "field": a["id"],
                "severity": "WARNING",
                "message": f"按键 '{a['label']}' 触控热区过小 ({a['w']*100:.1f}% x {a['h']*100:.1f}%)",
            })
        for b in boxes[i + 1 :]:
            iw = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            ih = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if iw > 0.008 and ih > 0.008:
                inter = iw * ih
                min_area = max(0.0001, min(a["w"] * a["h"], b["w"] * b["h"]))
                if inter / min_area > 0.06:
                    issues.append({
                        "field": f"{a['id']}<->{b['id']}",
                        "severity": "ERROR",
                        "message": f"2D 触控热区重叠冲突: '{a['label']}' 与 '{b['label']}' 重叠率 {(inter/min_area)*100:.0f}%",
                    })

    return boxes, issues


def encode_share_uri(data_dict: Dict[str, Any]) -> str:
    is_layout = "rows" in data_dict or "positionedKeys" in data_dict or "layout" in str(data_dict.get("schema", "")).lower()
    compact = json.dumps(data_dict, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    compressed = gzip.compress(compact, mtime=0)
    b64 = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
    param = "l" if is_layout else "t"
    return f"typefree://theme-preview?{param}={b64}"


# ---------------------------------------------------------------------------
# Lossless Pure-Offline Binary + Uppercase Base32 QR Codec (TF2: / TFL2:)
# & Zero-Dependency ISO/IEC 18004 QR Code SVG Generator (Versions 1..15, ECC L)
# ---------------------------------------------------------------------------

QR_SHAPE_ORDER = ["rounded", "chamfered_mecha", "retro_round", "pill_capsule", "pixel_step", "cat_ear", "keyless_borderless"]
QR_STICKER_ORDER = ["none", "paw", "star", "mecha_crosshair", "leaf"]
QR_FONT_ORDER = ["default", "monospace", "serif", "rounded"]
QR_CAND_ORDER = ["chip_all", "first_only", "borderless", "underline"]
QR_PARTICLE_ORDER = ["none", "ripple_ring", "star_sparks", "pixel_blocks", "sakura_petals", "ink_drop"]
QR_MASCOT_ORDER = ["none", "pixel_cat", "cyber_combo", "zen_woodfish"]
QR_SOUND_ORDER = ["system", "hifi_thocky", "cherry_blue", "topre_silent", "retro_typewriter", "water_drop"]
QR_ROLE_ORDER = [
    "char", "shift_or_clear", "backspace", "space_smart", "enter_smart",
    "comma_smart", "period_smart", "layer_symbol_emoji", "language_toggle",
    "tab", "escape", "arrow_left", "arrow_right", "arrow_up", "arrow_down",
    "clipboard_open", "voice_panel_open", "undo_action", "spacer",
]
QR_COLOR_SLOTS = [
    "keyboardCanvas", "keyboardCanvasBottom", "keyCapBg", "keyCapPressedBg",
    "keyCapSecondaryBg", "accentKeyBg", "accentKeyText", "spaceBarBg", "spaceBarText",
    "keyBorder", "keyTopHighlight", "keyShadow", "keyPopupBg", "keyTextPrimary",
    "keyTextMuted", "capsuleTrackBg", "capsuleSelectedBg", "pulseHaloColor",
    "cardElevatedBg", "candidateChipBg", "candidateChipBorder", "candidateHighlightBg",
    "candidateHighlightBorder", "candidateText", "candidateHighlightText",
]


def _pack_u16_utf8(buf: bytearray, text: str, max_chars: int = 140) -> None:
    b = str(text or "")[:max_chars].encode("utf-8")[:4096]
    buf.extend(struct.pack(">H", len(b)))
    buf.extend(b)


def _pack_u8_utf8(buf: bytearray, text: str, max_chars: int = 64) -> None:
    b = str(text or "")[:max_chars].encode("utf-8")[:250]
    buf.append(len(b))
    buf.extend(b)


def _parse_argb32(val: Any) -> int:
    if val is None or val == "" or val == 0:
        return 0
    if isinstance(val, int):
        return val & 0xFFFFFFFF
    s = str(val).strip().lstrip("#")
    if len(s) == 6:
        return 0xFF000000 | int(s, 16)
    if len(s) == 8:
        return int(s, 16) & 0xFFFFFFFF
    return 0


def _pack_color_tokens(buf: bytearray, c: Dict[str, Any]) -> None:
    buf.append(1 if bool(c.get("isDark", False)) else 0)
    present_mask = 0
    alpha_mask = 0
    parsed = []
    for idx, key in enumerate(QR_COLOR_SLOTS):
        u = _parse_argb32(c.get(key))
        parsed.append(u)
        if u != 0:
            present_mask |= (1 << idx)
            if ((u >> 24) & 0xFF) != 0xFF:
                alpha_mask |= (1 << idx)
    buf.extend(struct.pack(">II", present_mask & 0xFFFFFFFF, alpha_mask & 0xFFFFFFFF))
    for idx, u in enumerate(parsed):
        if (present_mask & (1 << idx)) != 0:
            if (alpha_mask & (1 << idx)) != 0:
                buf.append((u >> 24) & 0xFF)
            buf.append((u >> 16) & 0xFF)
            buf.append((u >> 8) & 0xFF)
            buf.append(u & 0xFF)


def _frame_base32(prefix: str, raw_bytes: bytes) -> str:
    comp = zlib.compress(raw_bytes, 9)
    if len(comp) < len(raw_bytes):
        framed = bytes([1]) + comp
    else:
        framed = bytes([0]) + raw_bytes
    return prefix + base64.b32encode(framed).decode("ascii").rstrip("=")


def _idx_or_zero(order: List[str], code: Any) -> int:
    s = str(code or "").strip().lower()
    return order.index(s) if s in order else 0


def _q_dp20(val: Any, default: float) -> int:
    v = float(val if val is not None else default)
    return max(0, min(65535, int(round(max(0.0, min(120.0, v)) * 20.0))))


def encode_offline_qr_payload(data: Dict[str, Any]) -> str:
    is_layout = "rows" in data or "positionedKeys" in data or "layout" in str(data.get("schema", "")).lower()
    full_desc = str(data.get("description", ""))
    payload = _encode_layout_qr_inner(data, full_desc) if is_layout else _encode_theme_qr_inner(data, full_desc)
    prefix = "TFL2:" if is_layout else "TF2:"
    encoded = _frame_base32(prefix, payload)
    if len(encoded) > 440 and len(full_desc) > 36:
        short_desc = full_desc[:36]
        payload = _encode_layout_qr_inner(data, short_desc) if is_layout else _encode_theme_qr_inner(data, short_desc)
        encoded = _frame_base32(prefix, payload)
    return encoded


def _encode_theme_qr_inner(t: Dict[str, Any], desc: str) -> bytes:
    buf = bytearray([1])
    name = str(t.get("name", "自定义主题"))
    name_en = str(t.get("nameEn", name))
    ver = str(t.get("version", "1.0.0"))
    _pack_u16_utf8(buf, str(t.get("id", "custom_theme")), 64)
    _pack_u16_utf8(buf, name, 40)
    _pack_u16_utf8(buf, "" if name_en == name else name_en, 48)
    _pack_u16_utf8(buf, str(t.get("author", "Community")), 40)
    _pack_u16_utf8(buf, "" if ver == "1.0.0" else ver, 20)
    _pack_u16_utf8(buf, desc, 140)

    tags = [str(x).strip()[:20] for x in (t.get("tags") or []) if str(x).strip()][:8]
    buf.append(len(tags))
    for tg in tags:
        _pack_u8_utf8(buf, tg, 20)

    dark_c = t.get("darkColors") if isinstance(t.get("darkColors"), dict) else None
    p_col = _parse_argb32(t.get("particleColor"))
    rules = [(str(k).strip(), str(v).strip()) for k, v in (t.get("appPackageRules") or {}).items() if str(k).strip() and str(v).strip()][:16]
    flags = (0x01 if t.get("isFreeTier") else 0) | (0x02 if dark_c else 0) | (0x04 if p_col != 0 else 0) | (0x08 if rules else 0)
    buf.append(flags)

    buf.append(_idx_or_zero(QR_SHAPE_ORDER, t.get("shapeKind", "rounded")))
    buf.append(_idx_or_zero(QR_STICKER_ORDER, t.get("cornerSticker", "none")))
    buf.append(_idx_or_zero(QR_FONT_ORDER, t.get("fontKind", "default")))
    buf.append(_idx_or_zero(QR_CAND_ORDER, t.get("candidateStyle", "chip_all")))
    buf.append(_idx_or_zero(QR_PARTICLE_ORDER, t.get("particleEffect", "none")))
    buf.append(_idx_or_zero(QR_MASCOT_ORDER, t.get("overhangMascot", "none")))
    buf.append(_idx_or_zero(QR_SOUND_ORDER, t.get("soundPackId", "system")))

    buf.extend(struct.pack(
        ">7H",
        _q_dp20(t.get("cornerRadiusDp"), 6.5),
        _q_dp20(t.get("funcCornerRadiusDp"), 7.5),
        _q_dp20(t.get("bottomRimDp"), 1.25),
        _q_dp20(t.get("borderWidthDp"), 0.65),
        _q_dp20(t.get("pressDepthDp"), 1.0),
        _q_dp20(t.get("candidateCornerDp"), 8.0),
        _q_dp20(t.get("candidateBorderWidthDp"), 1.0),
    ))
    buf.append(max(0, min(200, int(round(float(t.get("badgeAlpha", 0.85)) * 200.0)))))
    buf.append(max(0, min(200, int(round(float(t.get("keyCapAlpha", 1.0)) * 200.0)))))
    buf.append(max(0, min(200, int(round(float(t.get("wallpaperDimAlpha", 0.35)) * 200.0)))))
    buf.append(max(0, min(250, int(round(float(t.get("hapticScale", 1.0)) * 100.0)))))
    buf.append(max(0, min(120, int(t.get("maxParticles", 36)))))

    if p_col != 0:
        buf.extend(struct.pack(">I", p_col & 0xFFFFFFFF))
    if rules:
        buf.append(len(rules))
        for rk, rv in rules:
            _pack_u8_utf8(buf, rk, 64)
            _pack_u8_utf8(buf, rv, 64)

    _pack_color_tokens(buf, t.get("colors") or {})
    if dark_c:
        _pack_color_tokens(buf, dark_c)
    return bytes(buf)


def _encode_layout_qr_inner(l: Dict[str, Any], desc: str) -> bytes:
    buf = bytearray([1])
    name = str(l.get("name", "自定义配列"))
    name_en = str(l.get("nameEn", name))
    ver = str(l.get("version", "1.0.0"))
    _pack_u16_utf8(buf, str(l.get("id", "custom_layout")), 64)
    _pack_u16_utf8(buf, name, 40)
    _pack_u16_utf8(buf, "" if name_en == name else name_en, 48)
    _pack_u16_utf8(buf, str(l.get("author", "Community")), 40)
    _pack_u16_utf8(buf, "" if ver == "1.0.0" else ver, 20)
    _pack_u16_utf8(buf, desc, 140)

    tags = [str(x).strip()[:20] for x in (l.get("tags") or []) if str(x).strip()][:8]
    buf.append(len(tags))
    for tg in tags:
        _pack_u8_utf8(buf, tg, 20)

    pos_keys = l.get("positionedKeys") or []
    is_2d = len(pos_keys) > 0
    buf.append((0x01 if l.get("isFreeTier") else 0) | (0x02 if is_2d else 0))

    if is_2d:
        buf.extend(struct.pack(
            ">HHB",
            max(400, min(6400, int(round(float(l.get("gridCols", 10.0)) * 200.0)))),
            max(200, min(3200, int(round(float(l.get("gridRows", 4.0)) * 200.0)))),
            min(96, len(pos_keys)),
        ))
        for k in pos_keys[:96]:
            buf.append(_idx_or_zero(QR_ROLE_ORDER, k.get("role", "char")))
            txt = str(k.get("text", ""))
            lbl = str(k.get("label", ""))
            swp = str(k.get("swipeUpText") or "")
            lng = str(k.get("longPressText") or "")
            kid = str(k.get("id") or "")
            has_lbl = bool(lbl and lbl != txt)
            kf = (0x01 if k.get("isAccent") else 0) | (0x02 if has_lbl else 0) | (0x04 if swp else 0) | (0x08 if lng else 0) | (0x10 if kid else 0)
            buf.append(kf)
            _pack_u8_utf8(buf, txt, 16)
            if has_lbl:
                _pack_u8_utf8(buf, lbl, 16)
            if swp:
                _pack_u8_utf8(buf, swp, 12)
            if lng:
                _pack_u8_utf8(buf, lng, 12)
            if kid:
                _pack_u8_utf8(buf, kid, 32)
            buf.extend(struct.pack(
                ">4H",
                max(0, min(6400, int(round(float(k.get("colX", 0.0)) * 200.0)))),
                max(0, min(3200, int(round(float(k.get("rowY", 0.0)) * 200.0)))),
                max(10, min(6400, int(round(float(k.get("colSpan", 1.0)) * 200.0)))),
                max(10, min(3200, int(round(float(k.get("rowSpan", 1.0)) * 200.0)))),
            ))
    else:
        rows = [r for r in (l.get("rows") or []) if r.get("keys")][:7]
        buf.append(len(rows))
        for r in rows:
            r_keys = (r.get("keys") or [])[:18]
            buf.extend(struct.pack(">HB", max(20, min(2000, int(round(float(r.get("rowWeight", 1.0)) * 200.0)))), len(r_keys)))
            for k in r_keys:
                buf.append(_idx_or_zero(QR_ROLE_ORDER, k.get("role", "char")))
                txt = str(k.get("text", ""))
                lbl = str(k.get("label", ""))
                swp = str(k.get("swipeUpText") or "")
                lng = str(k.get("longPressText") or "")
                has_lbl = bool(lbl and lbl != txt)
                kf = (0x01 if k.get("isAccent") else 0) | (0x02 if has_lbl else 0) | (0x04 if swp else 0) | (0x08 if lng else 0)
                buf.append(kf)
                _pack_u8_utf8(buf, txt, 16)
                if has_lbl:
                    _pack_u8_utf8(buf, lbl, 16)
                if swp:
                    _pack_u8_utf8(buf, swp, 12)
                if lng:
                    _pack_u8_utf8(buf, lng, 12)
                buf.extend(struct.pack(">H", max(20, min(4000, int(round(float(k.get("widthWeight", 1.0)) * 200.0))))))
    return bytes(buf)


# Minimal zero-dependency QR Code Alphanumeric matrix builder (ISO/IEC 18004 ECC Level L, v1..v15)
_QR_ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]

# ISO/IEC 18004 ECC Level L tables for Versions 1..25 (up to 1,852 Alphanumeric chars)
_ECC_PER_BLOCK_L = [0, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28, 28, 28, 30, 30, 26]
_NUM_BLOCKS_L = [0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8, 8, 9, 9, 10, 12]


def _qr_version_params_l(ver: int) -> Tuple[int, int, int, int, int, int, List[int]]:
    size = ver * 4 + 17
    raw_mods = (16 * ver + 128) * ver + 64
    if ver == 1:
        align: List[int] = []
    else:
        num_align = ver // 7 + 2
        raw_mods -= (25 * num_align - 10) * num_align - 55
        step = ((ver * 4 + num_align * 2 + 1) // (num_align * 2 - 2)) * 2
        align = [6] + [size - 7 - i * step for i in range(num_align - 2, -1, -1)]
    if ver >= 7:
        raw_mods -= 36
    total_all_cw = raw_mods // 8
    num_blocks = _NUM_BLOCKS_L[ver]
    ec_len = _ECC_PER_BLOCK_L[ver]
    g2_b = total_all_cw % num_blocks
    g1_b = num_blocks - g2_b
    g1_cw = (total_all_cw // num_blocks) - ec_len
    g2_cw = g1_cw + (1 if g2_b > 0 else 0)
    total_data_cw = total_all_cw - ec_len * num_blocks
    return total_data_cw, ec_len, g1_b, g1_cw, g2_b, g2_cw, align


def _rs_ec(data: List[int], ec_len: int) -> List[int]:
    gen = [1]
    for i in range(ec_len):
        nxt = [0] * (len(gen) + 1)
        f = _GF_EXP[i]
        for j, g in enumerate(gen):
            nxt[j] ^= g
            if g != 0:
                nxt[j + 1] ^= _GF_EXP[_GF_LOG[g] + _GF_LOG[f]]
        gen = nxt
    rem = [0] * ec_len
    for b in data:
        factor = b ^ rem[0]
        rem = rem[1:] + [0]
        if factor != 0:
            for i in range(ec_len):
                if gen[i + 1] != 0:
                    rem[i] ^= _GF_EXP[_GF_LOG[gen[i + 1]] + _GF_LOG[factor]]
    return rem


def build_qr_matrix(alnum_text: str) -> List[List[int]]:
    txt = alnum_text.upper()
    n = len(txt)
    ver = 0
    for v in range(1, len(_ECC_PER_BLOCK_L)):
        cc_bits = 9 if v <= 9 else 11
        data_bits = 4 + cc_bits + (n // 2) * 11 + (6 if n % 2 else 0)
        if data_bits <= _qr_version_params_l(v)[0] * 8:
            ver = v
            break
    if ver == 0:
        raise ValueError(f"QR text too long ({n} chars)")

    total_cw, ec_len, g1_b, g1_cw, g2_b, g2_cw, align = _qr_version_params_l(ver)
    bits: List[int] = []

    def push(val: int, count: int) -> None:
        for i in range(count - 1, -1, -1):
            bits.append((val >> i) & 1)

    push(0b0010, 4)
    push(n, 9 if ver <= 9 else 11)
    for i in range(0, n - 1, 2):
        push(_QR_ALNUM.index(txt[i]) * 45 + _QR_ALNUM.index(txt[i + 1]), 11)
    if n % 2 == 1:
        push(_QR_ALNUM.index(txt[-1]), 6)

    max_bits = total_cw * 8
    for _ in range(min(4, max_bits - len(bits))):
        bits.append(0)
    while len(bits) % 8 != 0:
        bits.append(0)
    cw = []
    for i in range(0, len(bits), 8):
        v = 0
        for b in bits[i : i + 8]:
            v = (v << 1) | b
        cw.append(v)
    pads = [0xEC, 0x11]
    pi = 0
    while len(cw) < total_cw:
        cw.append(pads[pi & 1])
        pi += 1

    blocks_d: List[List[int]] = []
    blocks_e: List[List[int]] = []
    pos = 0
    for _ in range(g1_b):
        blk = cw[pos : pos + g1_cw]
        pos += g1_cw
        blocks_d.append(blk)
        blocks_e.append(_rs_ec(blk, ec_len))
    for _ in range(g2_b):
        blk = cw[pos : pos + g2_cw]
        pos += g2_cw
        blocks_d.append(blk)
        blocks_e.append(_rs_ec(blk, ec_len))

    interleaved: List[int] = []
    max_dcw = max(g1_cw, g2_cw)
    for col in range(max_dcw):
        for blk in blocks_d:
            if col < len(blk):
                interleaved.append(blk[col])
    for col in range(ec_len):
        for blk in blocks_e:
            interleaved.append(blk[col])

    size = ver * 4 + 17
    mat = [[0] * size for _ in range(size)]
    is_fn = [[False] * size for _ in range(size)]

    def set_fn(r: int, c: int, val: int) -> None:
        if 0 <= r < size and 0 <= c < size:
            mat[r][c] = 1 if val else 0
            is_fn[r][c] = True

    def place_finder(fr: int, fc: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                on = 0 <= dr <= 6 and 0 <= dc <= 6 and (dc in (0, 6) or dr in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4))
                set_fn(fr + dr, fc + dc, 1 if on else 0)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    for i in range(8, size - 8):
        set_fn(6, i, 1 if i % 2 == 0 else 0)
        set_fn(i, 6, 1 if i % 2 == 0 else 0)

    for ar in align:
        for ac in align:
            if (ar == 6 and ac == 6) or (ar == 6 and ac == size - 7) or (ar == size - 7 and ac == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dist = max(abs(dr), abs(dc))
                    set_fn(ar + dr, ac + dc, 1 if dist != 1 else 0)

    set_fn(size - 8, 8, 1)
    for i in range(9):
        if i != 6:
            is_fn[8][i] = True
            is_fn[i][8] = True
    for i in range(8):
        is_fn[8][size - 1 - i] = True
        is_fn[size - 1 - i][8] = True

    if ver >= 7:
        rem = ver
        for _ in range(12):
            rem = (rem << 1) ^ (0x1F25 if (rem >> 11) & 1 else 0)
        v_info = (ver << 12) | (rem & 0xFFF)
        for i in range(18):
            bit = (v_info >> i) & 1
            a, b = i // 3, i % 3
            set_fn(size - 11 + b, a, bit)
            set_fn(a, size - 11 + b, bit)

    data_stream: List[int] = []
    for byte in interleaved:
        for i in range(7, -1, -1):
            data_stream.append((byte >> i) & 1)

    idx = 0
    up = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if up else range(size)
        for r in rows:
            for dc in (0, -1):
                cc = col + dc
                if not is_fn[r][cc]:
                    mat[r][cc] = data_stream[idx] if idx < len(data_stream) else 0
                    idx += 1
        up = not up
        col -= 2

    def mask_cond(m_id: int, r: int, c: int) -> bool:
        if m_id == 0:
            return (r + c) % 2 == 0
        if m_id == 1:
            return r % 2 == 0
        if m_id == 2:
            return c % 3 == 0
        if m_id == 3:
            return (r + c) % 3 == 0
        if m_id == 4:
            return (r // 2 + c // 3) % 2 == 0
        if m_id == 5:
            return (r * c) % 2 + (r * c) % 3 == 0
        if m_id == 6:
            return ((r * c) % 2 + (r * c) % 3) % 2 == 0
        return ((r + c) % 2 + (r * c) % 3) % 2 == 0

    def draw_format_bits(target: List[List[int]], m_id: int) -> None:
        fmt_data = (0b01 << 3) | m_id
        f_rem = fmt_data
        for _ in range(10):
            f_rem = (f_rem << 1) ^ (0x537 if (f_rem >> 9) & 1 else 0)
        fmt_bits = ((fmt_data << 10) | (f_rem & 0x3FF)) ^ 0x5412
        for i in range(6):
            target[i][8] = (fmt_bits >> i) & 1
        target[7][8] = (fmt_bits >> 6) & 1
        target[8][8] = (fmt_bits >> 7) & 1
        target[8][7] = (fmt_bits >> 8) & 1
        for i in range(9, 15):
            target[8][14 - i] = (fmt_bits >> i) & 1
        for i in range(8):
            target[8][size - 1 - i] = (fmt_bits >> i) & 1
        for i in range(8, 15):
            target[size - 15 + i][8] = (fmt_bits >> i) & 1

    def score_penalty(cand: List[List[int]]) -> int:
        pen = 0
        pat1 = (1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0)
        pat2 = (0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1)
        for r in range(size):
            row = cand[r]
            run_val, run_len = row[0], 1
            for c in range(1, size):
                if row[c] == run_val:
                    run_len += 1
                else:
                    if run_len >= 5:
                        pen += 3 + (run_len - 5)
                    run_val, run_len = row[c], 1
            if run_len >= 5:
                pen += 3 + (run_len - 5)
            for c in range(size - 10):
                seg = tuple(row[c : c + 11])
                if seg == pat1 or seg == pat2:
                    pen += 40
        for c in range(size):
            col_vals = [cand[r][c] for r in range(size)]
            run_val, run_len = col_vals[0], 1
            for r in range(1, size):
                if col_vals[r] == run_val:
                    run_len += 1
                else:
                    if run_len >= 5:
                        pen += 3 + (run_len - 5)
                    run_val, run_len = col_vals[r], 1
            if run_len >= 5:
                pen += 3 + (run_len - 5)
            for r in range(size - 10):
                seg = tuple(col_vals[r : r + 11])
                if seg == pat1 or seg == pat2:
                    pen += 40
        return pen

    best_mat: Optional[List[List[int]]] = None
    best_pen = 1 << 30
    for m_id in range(8):
        cand = [row[:] for row in mat]
        for r in range(size):
            for c in range(size):
                if not is_fn[r][c] and mask_cond(m_id, r, c):
                    cand[r][c] ^= 1
        draw_format_bits(cand, m_id)
        p = score_penalty(cand)
        if p < best_pen:
            best_pen = p
            best_mat = cand

    return best_mat or mat


def render_qr_svg(qr_payload: str, box_px: int = 360) -> str:
    mat = build_qr_matrix(qr_payload)
    n = len(mat)
    quiet = 4
    total = n + quiet * 2
    rects = [f'<rect width="{total}" height="{total}" fill="#FFFFFF"/>']
    for r, row in enumerate(mat):
        for c, v in enumerate(row):
            if v:
                rects.append(f'<rect x="{c + quiet}" y="{r + quiet}" width="1" height="1" fill="#000000"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{box_px}" height="{box_px}" viewBox="0 0 {total} {total}" shape-rendering="crispEdges">{"".join(rects)}</svg>'


def render_qr_svg_group(qr_payload: str, x: float, y: float, size_px: float) -> str:
    mat = build_qr_matrix(qr_payload)
    n = len(mat)
    quiet = 4
    total = n + quiet * 2
    scale = size_px / total
    rects = [f'<rect x="0" y="0" width="{total}" height="{total}" rx="1.6" fill="#FFFFFF"/>']
    for r, row in enumerate(mat):
        for c, v in enumerate(row):
            if v:
                rects.append(f'<rect x="{c + quiet}" y="{r + quiet}" width="1" height="1" fill="#000000"/>')
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.4f})" shape-rendering="crispEdges">{"".join(rects)}</g>'


def render_stress_matrix_svg(
    theme: Dict[str, Any],
    layout: Optional[Dict[str, Any]] = None,
    qr_payload_override: Optional[str] = None,
) -> str:
    c = theme.get("colors", {})
    canvas_top = c.get("keyboardCanvas", "#141519")
    canvas_bot = c.get("keyboardCanvasBottom", canvas_top)
    cap_bg = c.get("keyCapBg", "#262830")
    sec_bg = c.get("keyCapSecondaryBg", "#31333E")
    acc_bg = c.get("accentKeyBg", "#10B981")
    acc_fg = c.get("accentKeyText", "#FFFFFF")
    space_bg = c.get("spaceBarBg") or cap_bg
    space_fg = c.get("spaceBarText") or c.get("keyTextPrimary", "#F4F4F6")
    border_col = c.get("keyBorder", "#383A46")
    shadow_col = c.get("keyShadow", "#090A0D")
    txt_pri = c.get("keyTextPrimary", "#F4F4F6")
    txt_mut = c.get("keyTextMuted", "#9A9AA2")
    card_bg = c.get("cardElevatedBg", cap_bg)
    halo_col = c.get("pulseHaloColor", acc_bg)

    shape_kind = str(theme.get("shapeKind", "rounded")).lower()
    rx = 18.0 if shape_kind == "retro_round" else (14.0 if shape_kind == "pill_capsule" else float(theme.get("cornerRadiusDp", 6.5)))
    rim = 0.0 if shape_kind == "keyless_borderless" else float(theme.get("bottomRimDp", 1.5))
    mascot = str(theme.get("overhangMascot", "none"))
    particle = str(theme.get("particleEffect", "none"))
    sound_pack = str(theme.get("soundPackId", "system"))

    default_layout = {
        "rows": [
            {"rowWeight": 1.0, "keys": [{"role": "char", "text": ch, "swipeUpText": str((i + 1) % 10)} for i, ch in enumerate("qwertyuiop")]},
            {"rowWeight": 1.0, "keys": [{"role": "char", "text": ch} for ch in "asdfghjkl"]},
            {
                "rowWeight": 1.0,
                "keys": [{"role": "shift_or_clear", "label": "⇧", "widthWeight": 1.5}]
                + [{"role": "char", "text": ch} for ch in "zxcvbnm"]
                + [{"role": "backspace", "label": "⌫", "widthWeight": 1.5}],
            },
            {
                "rowWeight": 1.05,
                "keys": [
                    {"role": "layer_symbol_emoji", "label": "123", "widthWeight": 1.35},
                    {"role": "language_toggle", "label": "中", "widthWeight": 1.0},
                    {"role": "comma_smart", "label": "，", "widthWeight": 1.0},
                    {"role": "space_smart", "label": "TypeFree", "widthWeight": 3.95},
                    {"role": "period_smart", "label": "。", "widthWeight": 1.0},
                    {"role": "enter_smart", "label": "↵", "widthWeight": 1.7, "isAccent": True},
                ],
            },
        ]
    }
    boxes_std, _ = compile_layout_boxes(default_layout)
    boxes_custom, _ = compile_layout_boxes(layout) if layout else (boxes_std, [])

    def draw_keybed(ox: float, oy: float, kw: float, kh: float, boxes: List[Dict[str, Any]], title: str, compact_squeeze: bool = False) -> str:
        parts = [
            f'<text x="{ox}" y="{oy - 8}" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="bold">{html.escape(title)}</text>',
            f'<rect x="{ox}" y="{oy}" width="{kw}" height="{kh}" rx="12" fill="url(#kbGrad)" stroke="{border_col}" stroke-width="1"/>',
        ]
        top_h = 28.0
        cand_style = str(theme.get("candidateStyle", "chip_all")).lower()
        cand_rx = float(theme.get("candidateCornerDp", 8.0))
        cand_bw = float(theme.get("candidateBorderWidthDp", 1.0))
        cand_chip_bg = c.get("candidateChipBg") or cap_bg
        cand_chip_bd = c.get("candidateChipBorder") or border_col
        cand_hi_bg = c.get("candidateHighlightBg") or sec_bg
        cand_hi_bd = c.get("candidateHighlightBorder") or acc_bg
        cand_txt = c.get("candidateText") or txt_pri
        cand_hi_txt = c.get("candidateHighlightText") or (cand_hi_bd if cand_style in ("borderless", "underline") else txt_pri)
        cand_items = [(ox + 10, 66, "1. 客制化", True), (ox + 82, 74, "2. 主题工坊", False), (ox + 162, 74, "3. 声触联动", False)]
        for cx_p, cw_p, c_lbl, is_1st in cand_items:
            show_box = cand_style == "chip_all" or (cand_style == "first_only" and is_1st)
            if show_box:
                bg_c = cand_hi_bg if is_1st else cand_chip_bg
                bd_c = cand_hi_bd if is_1st else cand_chip_bd
                stroke_attr = f' stroke="{bd_c}" stroke-width="{cand_bw:.1f}"' if cand_bw > 0.05 else ""
                parts.append(f'<rect x="{cx_p}" y="{oy + 5}" width="{cw_p}" height="20" rx="{cand_rx:.1f}" fill="{bg_c}"{stroke_attr}/>')
            elif is_1st and cand_style == "underline":
                parts.append(f'<rect x="{cx_p + 12}" y="{oy + 24}" width="{cw_p - 24}" height="2.4" rx="1.2" fill="{cand_hi_bd}"/>')
            fg_c = cand_hi_txt if is_1st else cand_txt
            parts.append(f'<text x="{cx_p + cw_p/2:.1f}" y="{oy + 19}" fill="{fg_c}" font-size="11.5" font-weight="{"bold" if is_1st else "normal"}" text-anchor="middle">{c_lbl}</text>')
        if mascot != "none":
            m_txt = "ฅ^•ω•^_" if mascot == "pixel_cat" else ("SYNC·128" if mascot == "cyber_combo" else "◉ 功德+1")
            parts.append(f'<rect x="{ox + kw - 84}" y="{oy + 5}" width="74" height="18" rx="9" fill="{card_bg}" stroke="{border_col}" stroke-width="0.8"/>')
            parts.append(f'<text x="{ox + kw - 47}" y="{oy + 17}" fill="{txt_pri}" font-size="9.5" text-anchor="middle" font-family="monospace">{m_txt}</text>')

        grid_y = oy + top_h + 4
        grid_h = kh - top_h - 10
        pad = 2.2 if compact_squeeze else 3.0
        key_alpha = float(theme.get("keyCapAlpha", 1.0))
        op_attr = f' fill-opacity="{key_alpha:.2f}"' if key_alpha < 0.99 else ""
        for b in boxes:
            bx = ox + 6 + b["x"] * (kw - 12) + pad
            by = grid_y + b["y"] * grid_h + pad
            bw = max(4.0, b["w"] * (kw - 12) - pad * 2)
            bh = max(6.0, b["h"] * grid_h - pad * 2)
            role = b["role"]
            is_acc = b.get("isAccent") or role == "enter_smart"
            is_func = role not in ("char",)
            fill = acc_bg if is_acc else (space_bg if role == "space_smart" else (sec_bg if is_func else cap_bg))
            fg = acc_fg if is_acc else (space_fg if role == "space_smart" else txt_pri)

            if shape_kind != "keyless_borderless":
                if rim > 0 and key_alpha > 0.25:
                    parts.append(f'<rect x="{bx:.1f}" y="{by + rim:.1f}" width="{bw:.1f}" height="{bh - rim:.1f}" rx="{rx:.1f}" fill="{shadow_col}"{op_attr}/>')
                if shape_kind == "chamfered_mecha":
                    c_cut = min(5.0, bw * 0.22, bh * 0.22)
                    pts = f"{bx+c_cut:.1f},{by:.1f} {bx+bw-c_cut:.1f},{by:.1f} {bx+bw:.1f},{by+c_cut:.1f} {bx+bw:.1f},{by+bh-rim-c_cut:.1f} {bx+bw-c_cut:.1f},{by+bh-rim:.1f} {bx+c_cut:.1f},{by+bh-rim:.1f} {bx:.1f},{by+bh-rim-c_cut:.1f} {bx:.1f},{by+c_cut:.1f}"
                    parts.append(f'<polygon points="{pts}" fill="{fill}"{op_attr} stroke="{border_col}" stroke-width="0.9"/>')
                else:
                    parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh - rim:.1f}" rx="{rx:.1f}" fill="{fill}"{op_attr} stroke="{border_col}" stroke-width="0.7"/>')

            lbl = b["label"].upper() if (role == "char" and len(b["label"]) == 1) else b["label"]
            if b.get("swipe"):
                parts.append(f'<text x="{bx + bw/2:.1f}" y="{by + 9:.1f}" fill="{txt_mut}" font-size="8" text-anchor="middle">{html.escape(str(b["swipe"]))}</text>')
            parts.append(f'<text x="{bx + bw/2:.1f}" y="{by + (bh - rim)/2 + 4.5:.1f}" fill="{fg}" font-size="{11 if len(lbl) > 1 else 13.5}" font-weight="600" text-anchor="middle">{html.escape(lbl)}</text>')

        if particle != "none":
            p_col = theme.get("particleColor") or acc_bg
            parts.append(f'<circle cx="{ox + kw * 0.46:.1f}" cy="{grid_y + grid_h * 0.35:.1f}" r="14" fill="none" stroke="{p_col}" stroke-width="1.6" stroke-dasharray="3,2" opacity="0.85"/>')
        return "\n".join(parts)

    issues = audit_theme_dict(theme)
    err_cnt = sum(1 for i in issues if i["severity"] == "ERROR")
    warn_cnt = sum(1 for i in issues if i["severity"] == "WARNING")
    status_col = "#10B981" if err_cnt == 0 else "#FB7185"
    status_txt = f"PASS (0 Errors, {warn_cnt} Warnings)" if err_cnt == 0 else f"FAIL ({err_cnt} Errors, {warn_cnt} Warnings)"
    cand_mode = str(theme.get("candidateStyle", "chip_all"))
    qr_code = qr_payload_override or encode_offline_qr_payload(theme)
    qr_svg_block = render_qr_svg_group(qr_code, 620.0, 326.0, 160.0)

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="560" viewBox="0 0 820 560">',
        "<defs>",
        f'  <linearGradient id="kbGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{canvas_top}"/><stop offset="100%" stop-color="{canvas_bot}"/></linearGradient>',
        "</defs>",
        '<rect width="820" height="560" fill="#0B0D12"/>',
        f'<text x="24" y="30" fill="#F8FAFC" font-size="16" font-family="sans-serif" font-weight="bold">TypeFree Local Stress-Matrix Preview · {html.escape(str(theme.get("name", "")))} ({html.escape(str(theme.get("id", "")))})</text>',
        f'<text x="24" y="48" fill="{status_col}" font-size="12" font-family="monospace">Audit: {status_txt} | Shape: {shape_kind} | Cand: {cand_mode} | Sound: {sound_pack}</text>',
        draw_keybed(24, 76, 372, 206, boxes_std, "1. 标准 100% 视口 + 候选框/挂件/粒子态"),
        draw_keybed(420, 76, 372, 172, boxes_custom, f"2. 紧凑 88% 极限高度 + 自由配列 ({layout.get('name', '标准') if layout else '标准26键'})", compact_squeeze=True),
        '<text x="24" y="306" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="bold">3. 语音脉冲面板 + 报错红条可读性巡检</text>',
        f'<rect x="24" y="314" width="372" height="222" rx="12" fill="url(#kbGrad)" stroke="{border_col}"/>',
        f'<rect x="36" y="326" width="348" height="28" rx="8" fill="#E11D48" fill-opacity="0.18" stroke="#FB7185" stroke-width="0.9"/>',
        f'<text x="48" y="344" fill="{txt_pri}" font-size="11">⚠ 网络波动提示横幅可读性测试 · 点击重试</text>',
        f'<circle cx="210" cy="436" r="40" fill="{halo_col}" fill-opacity="0.24"/>',
        f'<circle cx="210" cy="436" r="28" fill="{acc_bg}"/>',
        f'<text x="210" y="441" fill="{acc_fg}" font-size="12" font-weight="bold" text-anchor="middle">按住说</text>',
        '<text x="420" y="306" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="bold">4. ✦ 子面板材质 &amp; 离线无损二维码 (扫码直装)</text>',
        f'<rect x="420" y="314" width="372" height="222" rx="12" fill="url(#kbGrad)" stroke="{border_col}"/>',
        f'<rect x="432" y="326" width="176" height="96" rx="10" fill="{card_bg}" stroke="{acc_bg}" stroke-width="1.2"/>',
        f'<text x="442" y="346" fill="{acc_bg}" font-size="11" font-weight="bold">✦ 上策 · 得体推进</text>',
        f'<text x="442" y="366" fill="{txt_pri}" font-size="11.5">确认关键边界，把选择权</text>',
        f'<text x="442" y="384" fill="{txt_pri}" font-size="11.5">自然交还给对方。</text>',
        f'<text x="442" y="406" fill="{txt_mut}" font-size="10">子面板与分割线对比正常</text>',
        f'<rect x="432" y="432" width="176" height="90" rx="10" fill="{card_bg}" stroke="{border_col}" stroke-width="0.9"/>',
        f'<text x="442" y="454" fill="{txt_pri}" font-size="11.5">中策 · 温和留白</text>',
        f'<text x="442" y="474" fill="{txt_mut}" font-size="10">离线码: {len(qr_code)} chars (无损)</text>',
        f'<text x="442" y="492" fill="{txt_mut}" font-size="10">外观集市 → 扫码填入</text>',
        qr_svg_block,
        '<text x="700" y="504" fill="#10B981" font-size="11" font-weight="bold" text-anchor="middle">TypeFree 扫码一键填入</text>',
        '<text x="700" y="520" fill="#94A3B8" font-size="9.5" text-anchor="middle">零服务器 · 100% 参数无损</text>',
        "</svg>",
    ]
    return "\n".join(svg)


def render_interactive_html(target_data: Dict[str, Any], svg_markup: str) -> str:
    uri = encode_share_uri(target_data)
    qr_code = encode_offline_qr_payload(target_data)
    qr_svg = render_qr_svg(qr_code, box_px=200)
    sound_pack = str(target_data.get("soundPackId", "hifi_thocky"))
    title = html.escape(str(target_data.get("name", "TypeFree Custom Pack")))
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{title} · TypeFree 本地声触预览与扫码直装台</title>
<style>
  body {{ margin:0; background:#090B10; color:#F1F5F9; font-family:system-ui,-apple-system,sans-serif; display:flex; flex-direction:column; align-items:center; padding:24px; }}
  .bar {{ display:flex; gap:12px; flex-wrap:wrap; align-items:center; margin:14px 0 20px; }}
  button, a.btn {{ background:#10B981; color:#042F2E; border:none; border-radius:10px; padding:10px 16px; font-weight:700; cursor:pointer; text-decoration:none; font-size:14px; }}
  button.sec {{ background:#1E293B; color:#E2E8F0; border:1px solid #334155; }}
  .svg-wrap {{ max-width:100%; overflow:auto; border-radius:16px; box-shadow:0 20px 50px rgba(0,0,0,.55); border:1px solid #1E293B; }}
  .qr-card {{ display:flex; gap:20px; align-items:center; flex-wrap:wrap; background:#111622; border:1px solid #1E293B; border-radius:16px; padding:16px 22px; margin-top:18px; max-width:820px; box-sizing:border-box; }}
  code {{ background:#131824; padding:8px 12px; border-radius:8px; font-size:12px; word-break:break-all; max-width:540px; display:block; color:#94A3B8; margin-top:8px; }}
</style>
</head>
<body>
  <h2 style="margin:0">{title} · 本地多工况巡检与扫码上机台</h2>
  <p style="color:#94A3B8;font-size:13px">按电脑键盘任意字母/空格/回车即可实时试听 WebAudio 合成的「{sound_pack}」轴体声效；手机打开 TypeFree「外观集市 → 扫码」对准下方二维码即可 100% 无损自动填入</p>
  <div class="bar">
    <button onclick="playSwitch('alpha')">试听字母键 ({sound_pack})</button>
    <button class="sec" onclick="playSwitch('space')">试听空格卫星轴</button>
    <button class="sec" onclick="playSwitch('enter')">试听回车键</button>
    <button class="sec" onclick="navigator.clipboard.writeText({json.dumps(qr_code)});this.textContent='✓ 已复制离线码 (发手机即刻识别)'">📋 复制无损离线码</button>
    <a class="btn" href="{uri}">📱 手机本机一键唤醒预览</a>
  </div>
  <div class="svg-wrap">{svg_markup}</div>
  <div class="qr-card">
    <div style="border-radius:12px;overflow:hidden;line-height:0">{qr_svg}</div>
    <div style="flex:1;min-width:240px">
      <div style="font-weight:700;color:#10B981;font-size:15px">📷 手机 TypeFree 扫码直装（零服务器 · 100% 参数无损）</div>
      <div style="font-size:13px;color:#CBD5E1;margin-top:6px">打开 TypeFree → 键盘 → 外观集市 → 点击「扫码」，对准左侧二维码（或直接保存预览图到手机相册选图识码），皮肤与配列均可自动填入顶栏沙盒试打。</div>
      <code>{html.escape(qr_code)}</code>
    </div>
  </div>
<script>
const ctx = new (window.AudioContext || window.webkitAudioContext)();
const pack = {json.dumps(sound_pack)};
function playSwitch(kind) {{
  if (ctx.state === 'suspended') ctx.resume();
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  if (pack === 'retro_typewriter' && kind === 'enter') {{
    osc.frequency.setValueAtTime(2489, now);
    gain.gain.setValueAtTime(0.28, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
    osc.connect(gain).connect(ctx.destination);
    osc.start(now); osc.stop(now + 0.16);
    return;
  }}
  const base = pack === 'cherry_blue' ? 1900 : (pack === 'water_drop' ? 620 : (kind === 'space' ? 142 : 210));
  osc.frequency.setValueAtTime(base * (0.97 + Math.random()*0.06), now);
  if (pack === 'water_drop') osc.frequency.exponentialRampToValueAtTime(1180, now + 0.045);
  gain.gain.setValueAtTime(0.32, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + 0.048);
  osc.connect(gain).connect(ctx.destination);
  osc.start(now); osc.stop(now + 0.05);
}}
window.addEventListener('keydown', (e) => {{
  if (e.key === ' ') playSwitch('space');
  else if (e.key === 'Enter') playSwitch('enter');
  else playSwitch('alpha');
}});
</script>
</body>
</html>"""


def cmd_init(args: argparse.Namespace) -> int:
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    short_id = args.id[:14]
    if args.kind == "layout":
        tpl = {
            "schema": "typefree.layout.v1",
            "id": args.id,
            "name": f"{short_id} 配列",
            "nameEn": f"{short_id} Layout",
            "author": "Community Creator",
            "version": "1.0.0",
            "updatedAt": "2026-11-29",
            "description": "使用 tf-theme CLI 生成的自定义网格配列",
            "tags": ["自定义配列", "客制化"],
            "gridCols": 10.0,
            "gridRows": 4.0,
            "positionedKeys": [
                {"role": "char", "text": ch, "colX": float(i), "rowY": 0.0, "colSpan": 1.0, "rowSpan": 1.0}
                for i, ch in enumerate("qwertyuiop")
            ]
            + [
                {"role": "char", "text": ch, "colX": 0.5 + float(i), "rowY": 1.0, "colSpan": 1.0, "rowSpan": 1.0}
                for i, ch in enumerate("asdfghjkl")
            ]
            + [{"role": "shift_or_clear", "colX": 0.0, "rowY": 2.0, "colSpan": 1.5, "rowSpan": 1.0}]
            + [
                {"role": "char", "text": ch, "colX": 1.5 + float(i), "rowY": 2.0, "colSpan": 1.0, "rowSpan": 1.0}
                for i, ch in enumerate("zxcvbnm")
            ]
            + [
                {"role": "backspace", "colX": 8.5, "rowY": 2.0, "colSpan": 1.5, "rowSpan": 1.0},
                {"role": "layer_symbol_emoji", "colX": 0.0, "rowY": 3.0, "colSpan": 1.4, "rowSpan": 1.0},
                {"role": "language_toggle", "colX": 1.4, "rowY": 3.0, "colSpan": 1.0, "rowSpan": 1.0},
                {"role": "comma_smart", "colX": 2.4, "rowY": 3.0, "colSpan": 1.0, "rowSpan": 1.0},
                {"role": "space_smart", "colX": 3.4, "rowY": 3.0, "colSpan": 3.9, "rowSpan": 1.0},
                {"role": "period_smart", "colX": 7.3, "rowY": 3.0, "colSpan": 1.0, "rowSpan": 1.0},
                {"role": "enter_smart", "colX": 8.3, "rowY": 3.0, "colSpan": 1.7, "rowSpan": 1.0, "isAccent": True},
            ],
        }
    else:
        tpl = {
            "schema": "typefree.theme.v1",
            "id": args.id,
            "name": f"{short_id} 主题",
            "nameEn": f"{short_id} Theme",
            "author": "Community Creator",
            "version": "1.0.0",
            "updatedAt": "2026-11-29",
            "description": "使用 tf-theme CLI 生成的客制化声触皮肤",
            "tags": ["客制化", "麻将音"],
            "shapeKind": "rounded",
            "cornerRadiusDp": 7.0,
            "funcCornerRadiusDp": 8.0,
            "bottomRimDp": 1.8,
            "borderWidthDp": 0.7,
            "pressDepthDp": 1.4,
            "cornerSticker": "none",
            "fontKind": "default",
            "badgeAlpha": 0.85,
            "candidateStyle": "chip_all",
            "candidateCornerDp": 8.0,
            "candidateBorderWidthDp": 1.0,
            "keyCapAlpha": 1.0,
            "particleEffect": "ripple_ring",
            "particleColor": "#10B981",
            "maxParticles": 28,
            "overhangMascot": "none",
            "soundPackId": "hifi_thocky",
            "hapticScale": 1.05,
            "colors": {
                "isDark": True,
                "keyboardCanvas": "#14161D",
                "keyboardCanvasBottom": "#0E1015",
                "keyCapBg": "#242834",
                "keyCapPressedBg": "#323848",
                "keyCapSecondaryBg": "#2D3240",
                "accentKeyBg": "#10B981",
                "accentKeyText": "#042F2E",
                "keyBorder": "#383F52",
                "keyTopHighlight": "#475069",
                "keyShadow": "#08090D",
                "keyPopupBg": "#2F3545",
                "keyTextPrimary": "#F1F5F9",
                "keyTextMuted": "#94A3B8",
                "capsuleTrackBg": "#1C202B",
                "capsuleSelectedBg": "#2E3546",
                "pulseHaloColor": "#10B981",
                "cardElevatedBg": "#1B1F2A",
            },
        }
    out_path.write_text(json.dumps(tpl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✓ Created {args.kind} scaffold at {out_path}")
    return 0


def lint_single_path(target: Path, as_json: bool) -> Tuple[int, Dict[str, Any]]:
    if not target.is_file():
        rep = {"ok": False, "file": str(target), "issues": [{"field": "file", "severity": "ERROR", "message": f"File not found: {target}"}]}
        if not as_json:
            print(f"[FAIL ✗] {target}: File not found")
        return 2, rep
    raw_bytes = target.read_bytes()
    if len(raw_bytes) > 384 * 1024:
        rep = {"ok": False, "file": str(target), "issues": [{"field": "size", "severity": "ERROR", "message": "文件超过 384KB 安全上限"}]}
        if not as_json:
            print(f"[FAIL ✗] {target.name}: 文件超过 384KB 安全上限")
        return 2, rep
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except Exception as exc:
        rep = {"ok": False, "file": str(target), "issues": [{"field": "json", "severity": "ERROR", "message": f"JSON 语法损坏: {exc}"}]}
        if not as_json:
            print(f"[FAIL ✗] {target.name}: JSON 语法损坏 ({exc})")
        return 1, rep

    if not isinstance(data, dict):
        rep = {"ok": False, "file": str(target), "issues": [{"field": "root", "severity": "ERROR", "message": "根节点必须是 JSON 对象"}]}
        if not as_json:
            print(f"[FAIL ✗] {target.name}: 根节点必须是 JSON 对象")
        return 1, rep

    is_layout = "rows" in data or "positionedKeys" in data or "layout" in str(data.get("schema", "")).lower()
    if is_layout:
        _, issues = compile_layout_boxes(data)
        kind = "layout"
    else:
        issues = audit_theme_dict(data)
        kind = "theme"

    errors = [i for i in issues if i["severity"] == "ERROR"]
    ok = len(errors) == 0
    sha = hashlib.sha256(raw_bytes).hexdigest()
    report = {
        "ok": ok,
        "kind": kind,
        "id": data.get("id", ""),
        "file": str(target),
        "sha256": sha,
        "errorCount": len(errors),
        "warningCount": len(issues) - len(errors),
        "issues": issues,
    }
    if not as_json:
        badge = "PASS ✓" if ok else "FAIL ✗"
        print(f"[{badge}] {target.name} ({kind}: {data.get('id', '<missing-id>')}) | sha256={sha[:12]}…")
        for item in issues:
            print(f"  - [{item['severity']}] {item['field']}: {item['message']}")
    return (0 if ok else 1), report


def cmd_lint(args: argparse.Namespace) -> int:
    targets = [Path(f) for f in args.files]
    worst_rc = 0
    reports = []
    for t in targets:
        rc, rep = lint_single_path(t, args.json)
        worst_rc = max(worst_rc, rc)
        reports.append(rep)
    if args.json:
        out_payload: Any = reports[0] if len(reports) == 1 else {"ok": worst_rc == 0, "results": reports}
        print(json.dumps(out_payload, ensure_ascii=False))
    return worst_rc


def _is_layout_dict(data: Dict[str, Any]) -> bool:
    return "rows" in data or "positionedKeys" in data or "layout" in str(data.get("schema", "")).lower()


def _fallback_showcase_theme_for_layout(layout_data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "schema": "typefree.theme.v1",
        "id": str(layout_data.get("id", "layout-preview")),
        "name": str(layout_data.get("name", "配列预览")),
        "author": str(layout_data.get("author", "TypeFree")),
        "version": str(layout_data.get("version", "1.0.0")),
        "description": str(layout_data.get("description", "自定义自由网格配列预览")),
        "tags": list(layout_data.get("tags", ["配列"])),
        "shapeKind": "rounded",
        "cornerRadiusDp": 7.0,
        "funcCornerRadiusDp": 8.0,
        "bottomRimDp": 1.6,
        "borderWidthDp": 0.7,
        "candidateStyle": "chip_all",
        "soundPackId": "hifi_thocky",
        "colors": {
            "isDark": True,
            "keyboardCanvas": "#14161D",
            "keyboardCanvasBottom": "#0E1015",
            "keyCapBg": "#242834",
            "keyCapSecondaryBg": "#2D3240",
            "accentKeyBg": "#10B981",
            "accentKeyText": "#042F2E",
            "keyBorder": "#383F52",
            "keyShadow": "#08090D",
            "keyTextPrimary": "#F1F5F9",
            "keyTextMuted": "#94A3B8",
            "cardElevatedBg": "#1B1F2A",
            "pulseHaloColor": "#10B981",
        },
    }


def cmd_render(args: argparse.Namespace) -> int:
    primary_data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    if _is_layout_dict(primary_data):
        theme_data = _fallback_showcase_theme_for_layout(primary_data)
        layout_data = primary_data
        qr_override = encode_offline_qr_payload(primary_data)
        target_for_html = primary_data
    else:
        theme_data = primary_data
        layout_data = json.loads(Path(args.layout).read_text(encoding="utf-8")) if args.layout else None
        qr_override = encode_offline_qr_payload(primary_data)
        target_for_html = primary_data
    svg = render_stress_matrix_svg(theme_data, layout_data, qr_payload_override=qr_override)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() in (".html", ".htm"):
        out.write_text(render_interactive_html(target_for_html, svg), encoding="utf-8")
    else:
        out.write_text(svg, encoding="utf-8")
    print(f"✓ Rendered local stress-matrix preview (with lossless QR) -> {out}")
    return 0


def cmd_uri(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    print(encode_share_uri(data))
    return 0


def cmd_qr(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    issues = (
        [i for i in compile_layout_boxes(data)[1] if i["severity"] == "ERROR"]
        if _is_layout_dict(data)
        else [i for i in audit_theme_dict(data) if i["severity"] == "ERROR"]
    )
    if issues and not args.force:
        print(f"✗ Refusing to generate QR for artifact with {len(issues)} errors (run `tf-theme lint` first):", file=sys.stderr)
        for it in issues:
            print(f"  - {it['field']}: {it['message']}", file=sys.stderr)
        return 1
    qr_code = encode_offline_qr_payload(data)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_qr_svg(qr_code, box_px=args.size), encoding="utf-8")
        print(f"✓ Generated lossless offline QR ({len(qr_code)} chars) -> {out}")
    else:
        print(qr_code)
    return 0


def resolve_adb_binary() -> str:
    import shutil
    found = shutil.which("adb")
    if found:
        return found
    candidates = [
        os.environ.get("ANDROID_HOME", ""),
        os.environ.get("ANDROID_SDK_ROOT", ""),
        str(Path.home() / "Library/Android/sdk"),
        str(Path.home() / "Android/Sdk"),
    ]
    for base in candidates:
        if base:
            p = Path(base) / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")
            if p.is_file():
                return str(p)
    return "adb"


def cmd_push(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    issues = (
        [i for i in compile_layout_boxes(data)[1] if i["severity"] == "ERROR"]
        if _is_layout_dict(data)
        else [i for i in audit_theme_dict(data) if i["severity"] == "ERROR"]
    )
    if issues and not args.force:
        print(f"✗ Refusing to push artifact with {len(issues)} errors (run `tf-theme lint` first):", file=sys.stderr)
        for it in issues:
            print(f"  - {it['field']}: {it['message']}", file=sys.stderr)
        return 1
    uri = encode_share_uri(data)
    cmd = [
        resolve_adb_binary(),
        "shell",
        "am",
        "start",
        "-a",
        "android.intent.action.VIEW",
        "-d",
        uri,
        args.pkg,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"ADB push failed: {res.stderr.strip() or res.stdout.strip()}", file=sys.stderr)
        return res.returncode
    print(f"✓ Pushed '{data.get('name')}' to {args.pkg} via deep-link ({len(uri)} bytes)")
    return 0


def cmd_build_bazaar(args: argparse.Namespace) -> int:
    src_dir = Path(args.dir)
    themes_out: List[Dict[str, Any]] = []
    layouts_out: List[Dict[str, Any]] = []
    rejected: List[str] = []
    ignored_dirs = {"bazaar", "chaos-invalid", "tests", "deploy", ".github", "node_modules"}

    for fp in sorted(src_dir.rglob("*.json")):
        rel_parts = set(fp.relative_to(src_dir).parts)
        if fp.name == "index.json" or (rel_parts & ignored_dirs):
            continue
        raw_bytes = fp.read_bytes()
        try:
            data = json.loads(raw_bytes.decode("utf-8"))
        except Exception as exc:
            rejected.append(f"{fp.name}: invalid JSON ({exc})")
            continue
        if not isinstance(data, dict):
            continue
        is_layout = _is_layout_dict(data)
        sha = hashlib.sha256(raw_bytes).hexdigest()
        rel = fp.relative_to(src_dir).as_posix()
        if is_layout:
            _, issues = compile_layout_boxes(data)
            errs = [i for i in issues if i["severity"] == "ERROR"]
            if errs:
                rejected.append(f"{rel}: {errs[0]['message']}")
                continue
            entry = dict(data)
            entry["path"] = rel
            entry["sha256"] = sha
            layouts_out.append(entry)
        else:
            issues = audit_theme_dict(data)
            errs = [i for i in issues if i["severity"] == "ERROR"]
            if errs:
                rejected.append(f"{rel}: {errs[0]['message']}")
                continue
            entry = dict(data)
            entry["path"] = rel
            entry["sha256"] = sha
            themes_out.append(entry)

    themes_out.sort(key=lambda t: (0 if t.get("id") == "zelda-sheikah-slate" else 1, str(t.get("id", ""))))

    index_obj = {
        "schema": "typefree.bazaar.index.v1",
        "themeCount": len(themes_out),
        "layoutCount": len(layouts_out),
        "themes": themes_out,
        "layouts": layouts_out,
    }
    out_file = Path(args.out)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(index_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✓ Built Bazaar index at {out_file}: {len(themes_out)} themes, {len(layouts_out)} layouts ({len(rejected)} rejected)")
    for r in rejected:
        print(f"  [rejected] {r}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="tf-theme", description="TypeFree Theme & Custom Grid Layout CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Scaffold a new theme.json or layout.json")
    p_init.add_argument("id")
    p_init.add_argument("--kind", choices=["theme", "layout"], default="theme")
    p_init.add_argument("--out", required=True)
    p_init.set_defaults(func=cmd_init)

    p_lint = sub.add_parser("lint", help="Validate WCAG contrast, schema safety, and 2D layout collisions")
    p_lint.add_argument("files", nargs="+")
    p_lint.add_argument("--json", action="store_true")
    p_lint.set_defaults(func=cmd_lint)

    p_render = sub.add_parser("render", help="Render local stress-matrix preview (.svg or interactive .html) with embedded lossless QR")
    p_render.add_argument("file")
    p_render.add_argument("--layout", default=None)
    p_render.add_argument("--out", required=True)
    p_render.set_defaults(func=cmd_render)

    p_qr = sub.add_parser("qr", help="Generate zero-server lossless TF2:/TFL2: offline QR code string or standalone SVG")
    p_qr.add_argument("file")
    p_qr.add_argument("--out", default=None, help="Optional output .svg path (prints TF2:/TFL2: string to stdout when omitted)")
    p_qr.add_argument("--size", type=int, default=360, help="SVG pixel width/height (default: 360)")
    p_qr.add_argument("--force", action="store_true")
    p_qr.set_defaults(func=cmd_qr)

    p_uri = sub.add_parser("uri", help="Encode theme or layout into compact typefree://theme-preview?t=... or ?l=... URI")
    p_uri.add_argument("file")
    p_uri.set_defaults(func=cmd_uri)

    p_push = sub.add_parser("push", help="Live-push theme or layout to connected Android device via ADB deep-link")
    p_push.add_argument("file")
    p_push.add_argument("--pkg", default="com.typefree.ime")
    p_push.add_argument("--force", action="store_true")
    p_push.set_defaults(func=cmd_push)

    p_baz = sub.add_parser("build-bazaar", help="Compile validated Git Bazaar index.json with SHA-256 pinning")
    p_baz.add_argument("dir")
    p_baz.add_argument("--out", required=True)
    p_baz.set_defaults(func=cmd_build_bazaar)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
