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
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile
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
VALID_STICKERS = {"none", "paw", "star", "mecha_crosshair", "leaf", "relic_spiral", "heart", "sparkle"}
VALID_FONTS = {"default", "monospace", "serif", "rounded"}
VALID_CANDIDATE_STYLES = {"chip_all", "first_only", "borderless", "underline"}
VALID_PARTICLES = {"none", "ripple_ring", "star_sparks", "pixel_blocks", "sakura_petals", "ink_drop"}
VALID_MASCOTS = {"none", "pixel_cat", "cyber_combo", "zen_woodfish", "zonai_pulse"}
VALID_BACKDROP_PATTERNS = {
    "none",
    "zonai_rings",
    "mecha_hex",
    "dot_matrix",
    "ink_waves",
    "star_constellation",
    "comic_slash",
    "argyle_plaid",
    "topo_contour",
}
VALID_SOUNDS = {"system", "hifi_thocky", "cherry_blue", "topre_silent", "retro_typewriter", "water_drop"}
VALID_SHADOW_STYLES = {"hard_rim", "soft_elevation", "rim_and_ambient"}
VALID_ASPECT_MODES = {"meet", "slice", "stretch"}
VALID_SHADER_EFFECTS = {"none", "frosted_refraction", "gyro_holo_foil"}
VALID_CORNER_LABEL_ALIGNS = {"top_start", "bottom_end", "bottom_start", "top_end"}
VALID_DYNAMIC_TARGETS = {"space_bar", "space", "spacebar", "top_overhang", "overhang", "enter", "enter_key", "backdrop", "canvas"}
VALID_DYNAMIC_KINDS = {"weekday_progress", "month_progress"}
VALID_DYNAMIC_SHAPES = {"dot", "pill", "bar", "check_dot", "star", "heart", "custom"}
VALID_DESKTOP_MATERIALS = {"gradient", "solid", "vibrancy"}
VALID_DESKTOP_SHADOWS = {"soft", "hard", "none"}
VALID_DESKTOP_INDEX_STYLES = {"normal", "muted", "hidden"}
VALID_DESKTOP_BADGE_PLACEMENTS = {"none", "top_right", "bottom_right", "top_left"}
MAX_DYNAMIC_SLOTS = 4
MAX_KEY_OVERRIDES = 48
SAFE_REL_ASSET_RE = re.compile(r"^[a-zA-Z0-9._/-]{3,96}$")
SAFE_KEY_ID_RE = re.compile(r"^[a-z0-9_]{1,16}$")
TFPACK_ALLOWED_EXTS = {".json", ".webp", ".png", ".ogg", ".wav", ".ttf", ".otf"}
TFPACK_IMAGE_EXTS = {".webp", ".png"}
TFPACK_AUDIO_EXTS = {".ogg", ".wav"}
TFPACK_FONT_EXTS = {".ttf", ".otf"}
TFPACK_MAX_ARCHIVE_BYTES = 1_572_864
TFPACK_MAX_UNCOMPRESSED_BYTES = 4_194_304
TFPACK_MAX_ENTRIES = 48
TFPACK_MAX_AUDIO_BYTES = 49_152
TFPACK_MAX_FONT_BYTES = 262_144
VALID_ROLES = {
    "char",
    "shift_or_clear",
    "backspace",
    "space_smart",
    "enter_smart",
    "comma_smart",
    "period_smart",
    "layer_symbol_emoji",
    "layer_symbol",
    "layer_emoji",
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
ROLE_DEFAULT_LABELS = {
    "shift_or_clear": "⇧",
    "backspace": "⌫",
    "space_smart": "空格",
    "enter_smart": "↵",
    "comma_smart": "，",
    "period_smart": "。",
    "layer_symbol_emoji": "123",
    "layer_symbol": "符",
    "layer_emoji": "表情",
    "language_toggle": "中/英",
    "tab": "Tab",
    "escape": "Esc",
    "arrow_left": "←",
    "arrow_right": "→",
    "arrow_up": "↑",
    "arrow_down": "↓",
    "clipboard_open": "剪贴",
    "voice_panel_open": "语音",
    "undo_action": "撤销",
    "spacer": "",
}

HEX_RE = re.compile(r"^#?(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
SCRIPT_RE = re.compile(r"<[^>]+>|javascript:", re.IGNORECASE)
SAFE_SVG_PATH_RE = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9.,\s+-]{4,640}$")
SVG_CMD_RE = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]")


def sanitize_svg_path(raw: Any, max_len: int, max_cmds: int) -> Tuple[str, Optional[str]]:
    if raw is None or raw == "":
        return "", None
    if not isinstance(raw, str):
        return "", "SVG Path 必须是字符串"
    clean = re.sub(r"\s+", " ", raw.strip())
    if not clean:
        return "", None
    if len(clean) > max_len:
        return "", f"SVG Path 长度 ({len(clean)}) 超出安全上限 {max_len} 字符"
    if not SAFE_SVG_PATH_RE.match(clean):
        return "", "SVG Path 仅允许 M/L/H/V/C/S/Q/T/A/Z 与数字坐标，禁止包含 XML 标签或 URL"
    if clean[0] not in ("M", "m"):
        return "", "SVG Path 必须以 M 或 m 指令开头"
    cmd_cnt = len(SVG_CMD_RE.findall(clean))
    if not (2 <= cmd_cnt <= max_cmds):
        return "", f"SVG Path 指令数 ({cmd_cnt}) 超出安全区间 [2, {max_cmds}]"
    return clean, None


def _as_bool(raw: Any, default: bool) -> bool:
    if raw is None:
        return default
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        s = raw.strip().lower()
        if s in ("true", "1", "yes"):
            return True
        if s in ("false", "0", "no"):
            return False
        return default
    return bool(raw)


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


def composite_rgba_over(
    fg: Tuple[int, int, int, int], bg: Tuple[int, int, int, int]
) -> Tuple[int, int, int, int]:
    fa = fg[0] / 255.0
    if fa >= 0.999:
        return fg
    r = int(math.floor(fg[1] * fa + bg[1] * (1.0 - fa) + 0.5))
    g = int(math.floor(fg[2] * fa + bg[2] * (1.0 - fa) + 0.5))
    b = int(math.floor(fg[3] * fa + bg[3] * (1.0 - fa) + 0.5))
    return (255, max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))


def _round_half_up(v: float) -> int:
    """Matches Kotlin/Java `Float.roundToInt()` (`Math.round`) for non-negative values."""
    return int(math.floor(v + 0.5))


def _sanitize_desktop_font_family(raw: Any) -> str:
    if not isinstance(raw, str):
        return ""
    cleaned = re.sub(r"<[^>]*>", "", raw)
    cleaned = re.sub(r"(?i)javascript:", "", cleaned)
    cleaned = re.sub(r"[\x00-\x1F\x7F]", "", cleaned).strip()[:48]
    safe = "".join(ch for ch in cleaned if ch.isalnum() or ch in " ._-")
    return safe.strip()


def _is_safe_desktop_font_family(raw: str) -> bool:
    s = raw.strip()
    if not s:
        return True
    if len(s) > 48 or SCRIPT_RE.search(s):
        return False
    return all(ch.isalnum() or ch in " ._-" for ch in s)


def _extract_desktop_raw(data: Dict[str, Any]) -> Tuple[Optional[Any], str]:
    if "desktop" in data and data["desktop"] is not None:
        return data["desktop"], "desktop"
    if "desktopCandidate" in data and data["desktopCandidate"] is not None:
        return data["desktopCandidate"], "desktopCandidate"
    return None, "desktop"


def _parse_desktop_fields(d_raw: Dict[str, Any]) -> Dict[str, Any]:
    mat_raw = str(d_raw.get("backdropMaterial", "gradient") or "gradient").strip().lower().replace("-", "_")
    if mat_raw in ("acrylic", "mica", "glass", "frosted"):
        mat = "vibrancy"
    elif mat_raw in VALID_DESKTOP_MATERIALS:
        mat = mat_raw
    else:
        mat = "gradient"

    panel_opacity = _safe_float(d_raw.get("panelOpacity"), 1.0, 0.55, 1.0)
    shd_raw = str(d_raw.get("shadowStyle", "soft") or "soft").strip().lower()
    shd = shd_raw if shd_raw in VALID_DESKTOP_SHADOWS else "soft"
    padding_h = _safe_float(d_raw.get("paddingH"), 10.0, 4.0, 24.0)
    padding_v = _safe_float(d_raw.get("paddingV"), 8.0, 4.0, 20.0)
    item_spacing = _safe_float(d_raw.get("itemSpacing"), 6.0, 2.0, 16.0)

    hc_raw = d_raw.get("highlightCornerDp", -1.0)
    highlight_corner_dp = -1.0
    if hc_raw is not None and not isinstance(hc_raw, bool):
        try:
            hc_f = float(hc_raw)
            if math.isfinite(hc_f) and hc_f >= 0.0:
                highlight_corner_dp = max(0.0, min(20.0, hc_f))
        except (TypeError, ValueError):
            highlight_corner_dp = -1.0

    highlight_bg_bottom = _parse_argb32(d_raw.get("highlightBgBottom"))
    show_header_divider = _as_bool(d_raw.get("showHeaderDivider"), True)

    idx_raw = str(d_raw.get("indexNumberStyle", "normal") or "normal").strip().lower()
    idx_style = idx_raw if idx_raw in VALID_DESKTOP_INDEX_STYLES else "normal"
    index_color = _parse_argb32(d_raw.get("indexColor"))
    comment_color = _parse_argb32(d_raw.get("commentColor"))
    font_family = _sanitize_desktop_font_family(d_raw.get("fontFamily", ""))

    badge_raw = str(d_raw.get("badgePlacement", "none") or "none").strip().lower().replace("-", "_")
    badge_placement = badge_raw if badge_raw in VALID_DESKTOP_BADGE_PLACEMENTS else "none"
    backdrop_image_alpha = _safe_float(d_raw.get("backdropImageAlpha"), 0.28, 0.05, 1.0)

    hide_preedit: Optional[bool] = None
    if "hidePreeditHeader" in d_raw and d_raw["hidePreeditHeader"] is not None:
        raw_h = d_raw["hidePreeditHeader"]
        if isinstance(raw_h, bool):
            hide_preedit = raw_h
        elif isinstance(raw_h, str):
            s_h = raw_h.strip().lower()
            if s_h in ("true", "1", "yes"):
                hide_preedit = True
            elif s_h in ("false", "0", "no"):
                hide_preedit = False

    is_default = (
        mat == "gradient"
        and abs(panel_opacity - 1.0) <= 0.005
        and shd == "soft"
        and abs(padding_h - 10.0) <= 0.05
        and abs(padding_v - 8.0) <= 0.05
        and abs(item_spacing - 6.0) <= 0.05
        and highlight_corner_dp < 0.0
        and highlight_bg_bottom == 0
        and show_header_divider is True
        and idx_style == "normal"
        and index_color == 0
        and comment_color == 0
        and font_family == ""
        and badge_placement == "none"
        and abs(backdrop_image_alpha - 0.28) <= 0.005
        and hide_preedit is None
    )
    return {
        "backdropMaterial": mat,
        "panelOpacity": panel_opacity,
        "shadowStyle": shd,
        "paddingH": padding_h,
        "paddingV": padding_v,
        "itemSpacing": item_spacing,
        "highlightCornerDp": highlight_corner_dp,
        "highlightBgBottom": highlight_bg_bottom,
        "highlightBgBottomHex": _safe_opt_hex_color(d_raw.get("highlightBgBottom")),
        "showHeaderDivider": show_header_divider,
        "indexNumberStyle": idx_style,
        "indexColor": index_color,
        "indexColorHex": _safe_opt_hex_color(d_raw.get("indexColor")),
        "commentColor": comment_color,
        "commentColorHex": _safe_opt_hex_color(d_raw.get("commentColor")),
        "fontFamily": font_family,
        "badgePlacement": badge_placement,
        "backdropImageAlpha": backdrop_image_alpha,
        "hidePreeditHeader": hide_preedit,
        "isDefault": is_default,
    }


def _normalize_desktop_spec(raw_theme: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    raw_d, _ = _extract_desktop_raw(raw_theme)
    if not isinstance(raw_d, dict):
        return None
    parsed = _parse_desktop_fields(raw_d)
    return None if parsed["isDefault"] else parsed


def _resolve_desktop_spec_for_render(raw_theme: Dict[str, Any]) -> Dict[str, Any]:
    raw_d, _ = _extract_desktop_raw(raw_theme)
    if isinstance(raw_d, dict):
        parsed = _parse_desktop_fields(raw_d)
        parsed["isCustom"] = not parsed["isDefault"]
        return parsed
    parsed = _parse_desktop_fields({})
    parsed["isCustom"] = False
    return parsed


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
        ("backdropPattern", VALID_BACKDROP_PATTERNS, "none"),
        ("soundPackId", VALID_SOUNDS, "system"),
        ("shadowStyle", VALID_SHADOW_STYLES, "hard_rim"),
        ("aspectMode", VALID_ASPECT_MODES, "meet"),
        ("shaderEffect", VALID_SHADER_EFFECTS, "none"),
    ]:
        v = str(data.get(enum_key, default_val)).lower()
        if v not in allowed:
            issues.append({"field": enum_key, "severity": "ERROR", "message": f"未知枚举值 '{v}'，可选: {sorted(allowed)}"})

    def _req_float(obj: Dict[str, Any], key: str, default_v: float, label_field: Optional[str] = None) -> Optional[float]:
        raw_v = obj.get(key, default_v)
        if raw_v is None:
            raw_v = default_v
        if isinstance(raw_v, bool):
            issues.append({"field": label_field or key, "severity": "ERROR", "message": f"{label_field or key} 必须是数值，当前为布尔值 {raw_v}"})
            return None
        try:
            fv = float(raw_v)
            if not math.isfinite(fv):
                raise ValueError("non-finite")
            return fv
        except Exception:
            issues.append({"field": label_field or key, "severity": "ERROR", "message": f"{label_field or key} 必须是合法数值，当前为 {raw_v!r}"})
            return None

    def _req_int(obj: Dict[str, Any], key: str, default_v: int, label_field: Optional[str] = None) -> Optional[int]:
        raw_v = obj.get(key, default_v)
        if raw_v is None:
            raw_v = default_v
        if isinstance(raw_v, bool):
            issues.append({"field": label_field or key, "severity": "ERROR", "message": f"{label_field or key} 必须是整数，当前为布尔值 {raw_v}"})
            return None
        try:
            return int(raw_v)
        except Exception:
            issues.append({"field": label_field or key, "severity": "ERROR", "message": f"{label_field or key} 必须是合法整数，当前为 {raw_v!r}"})
            return None

    radius = _req_float(data, "cornerRadiusDp", 6.5)
    if radius is not None and not (0.0 <= radius <= 22.0):
        issues.append({"field": "cornerRadiusDp", "severity": "ERROR", "message": f"圆角 {radius}dp 超出安全区间 [0, 22]"})

    rim = _req_float(data, "bottomRimDp", 1.25)
    if rim is not None and not (0.0 <= rim <= 5.0):
        issues.append({"field": "bottomRimDp", "severity": "ERROR", "message": f"底边阴影厚度 {rim}dp 超出安全区间 [0, 5]"})

    cand_corner = _req_float(data, "candidateCornerDp", 8.0)
    if cand_corner is not None and not (0.0 <= cand_corner <= 20.0):
        issues.append({"field": "candidateCornerDp", "severity": "ERROR", "message": f"候选框圆角 {cand_corner}dp 超出安全区间 [0, 20]"})

    cand_bw = _req_float(data, "candidateBorderWidthDp", 1.0)
    if cand_bw is not None and not (0.0 <= cand_bw <= 3.0):
        issues.append({"field": "candidateBorderWidthDp", "severity": "ERROR", "message": f"候选框线宽 {cand_bw}dp 超出安全区间 [0, 3]"})

    key_alpha = _req_float(data, "keyCapAlpha", 1.0)
    if key_alpha is not None and not (0.0 <= key_alpha <= 1.0):
        issues.append({"field": "keyCapAlpha", "severity": "ERROR", "message": f"键帽不透明度 {key_alpha} 超出区间 [0.0, 1.0]"})

    if "badgeAlpha" in data and data["badgeAlpha"] is not None:
        b_alpha = _req_float(data, "badgeAlpha", 0.85)
        if b_alpha is not None and not (0.30 <= b_alpha <= 1.0):
            issues.append({"field": "badgeAlpha", "severity": "ERROR", "message": f"副标透明度 {b_alpha} 超出安全区间 [0.30, 1.0]"})
    for font_scale_key in ("keyFontScale", "subFontScale"):
        if font_scale_key in data and data[font_scale_key] is not None:
            fs_val = _req_float(data, font_scale_key, 1.0)
            if fs_val is not None and not (0.80 <= fs_val <= 1.25):
                issues.append({"field": font_scale_key, "severity": "ERROR", "message": f"{font_scale_key}={fs_val} 超出安全区间 [0.80, 1.25]"})
    if "hapticScale" in data and data["hapticScale"] is not None:
        h_scale = _req_float(data, "hapticScale", 1.0)
        if h_scale is not None and not (0.4 <= h_scale <= 1.6):
            issues.append({"field": "hapticScale", "severity": "ERROR", "message": f"震感倍率 {h_scale} 超出安全区间 [0.4, 1.6]"})

    max_p = _req_int(data, "maxParticles", 36)
    if max_p is not None and not (0 <= max_p <= 64):
        issues.append({"field": "maxParticles", "severity": "ERROR", "message": f"粒子数上限 {max_p} 超出性能护栏 [0, 64]"})

    if "particleColor" in data and data["particleColor"] is not None:
        if parse_hex_rgb(data["particleColor"]) is None:
            issues.append({"field": "particleColor", "severity": "ERROR", "message": f"particleColor 十六进制颜色格式非法: {data['particleColor']}"})
    if "backdropPatternColor" in data and data["backdropPatternColor"] is not None:
        if parse_hex_rgb(data["backdropPatternColor"]) is None:
            issues.append({"field": "backdropPatternColor", "severity": "ERROR", "message": f"backdropPatternColor 十六进制颜色格式非法: {data['backdropPatternColor']}"})
    if "backdropPatternAlpha" in data and data["backdropPatternAlpha"] is not None:
        pat_alpha = _req_float(data, "backdropPatternAlpha", 0.22)
        if pat_alpha is not None and not (0.03 <= pat_alpha <= 0.60):
            issues.append({"field": "backdropPatternAlpha", "severity": "ERROR", "message": f"底纹透明度 {pat_alpha} 超出安全区间 [0.03, 0.60]"})

    _, st_err = sanitize_svg_path(data.get("customStickerPath"), 280, 36)
    if st_err:
        issues.append({"field": "customStickerPath", "severity": "ERROR", "message": st_err})
    _, bd_err = sanitize_svg_path(data.get("customBackdropPath"), 640, 72)
    if bd_err:
        issues.append({"field": "customBackdropPath", "severity": "ERROR", "message": bd_err})
    if "customBackdropMode" in data and data["customBackdropMode"] is not None:
        bd_mode = str(data.get("customBackdropMode", "tile")).strip().lower()
        if bd_mode not in ("tile", "cover"):
            issues.append({"field": "customBackdropMode", "severity": "ERROR", "message": f"customBackdropMode 仅允许 'tile' 或 'cover'，当前为 '{bd_mode}'"})
    for sp_field, max_sp_len in (("spaceBarLabel", 140), ("spaceBarTicker", 32)):
        sp_val = str(data.get(sp_field) or "")
        if SCRIPT_RE.search(sp_val):
            issues.append({"field": sp_field, "severity": "ERROR", "message": f"{sp_field} 包含不安全标签"})
        elif len(sp_val.strip()) > max_sp_len:
            issues.append({"field": sp_field, "severity": "WARNING", "message": f"{sp_field} 长度超过建议上限 {max_sp_len} 字符"})
    if "spaceBarFontSizeSp" in data and data["spaceBarFontSizeSp"] is not None:
        sp_fs = _req_float(data, "spaceBarFontSizeSp", 0.0)
        if sp_fs is not None and sp_fs > 0.0 and not (7.5 <= sp_fs <= 16.0):
            issues.append({"field": "spaceBarFontSizeSp", "severity": "ERROR", "message": f"spaceBarFontSizeSp={sp_fs} 超出安全区间 [7.5, 16.0]"})
    if "spaceBarMaxLines" in data and data["spaceBarMaxLines"] is not None:
        sp_ml = _req_int(data, "spaceBarMaxLines", 1)
        if sp_ml is not None and not (1 <= sp_ml <= 3):
            issues.append({"field": "spaceBarMaxLines", "severity": "ERROR", "message": f"spaceBarMaxLines={sp_ml} 超出安全区间 [1, 3]"})

    if "soundPitch" in data and data["soundPitch"] is not None:
        s_pitch = _req_float(data, "soundPitch", 1.0)
        if s_pitch is not None and not (0.75 <= s_pitch <= 1.35):
            issues.append({"field": "soundPitch", "severity": "ERROR", "message": f"soundPitch={s_pitch} 超出安全区间 [0.75, 1.35]"})
    if "soundBrightness" in data and data["soundBrightness"] is not None:
        s_bright = _req_float(data, "soundBrightness", 1.0)
        if s_bright is not None and not (0.60 <= s_bright <= 1.40):
            issues.append({"field": "soundBrightness", "severity": "ERROR", "message": f"soundBrightness={s_bright} 超出安全区间 [0.60, 1.40]"})
    if "stickerColor" in data and data["stickerColor"] is not None:
        if parse_hex_rgb(data["stickerColor"]) is None:
            issues.append({"field": "stickerColor", "severity": "ERROR", "message": f"stickerColor 十六进制颜色格式非法: {data['stickerColor']}"})
    if "stickerTargets" in data and data["stickerTargets"] is not None:
        raw_st = data["stickerTargets"]
        if not isinstance(raw_st, list):
            issues.append({"field": "stickerTargets", "severity": "ERROR", "message": "stickerTargets 必须是按键 ID 字符串数组"})
        else:
            if len(raw_st) > MAX_KEY_OVERRIDES:
                issues.append({"field": "stickerTargets", "severity": "WARNING", "message": f"stickerTargets 数量 ({len(raw_st)}) 超出上限 {MAX_KEY_OVERRIDES}"})
            for idx_st, st_id in enumerate(raw_st[:MAX_KEY_OVERRIDES]):
                clean_st = str(st_id or "").strip().lower()
                if not SAFE_KEY_ID_RE.match(clean_st):
                    issues.append({"field": f"stickerTargets[{idx_st}]", "severity": "ERROR", "message": f"非法按键 ID '{st_id}'（需为 1..16 位小写字母/数字/下划线）"})
    if "keyBaseHeightRatio" in data and data["keyBaseHeightRatio"] is not None:
        kb_ratio = _req_float(data, "keyBaseHeightRatio", 1.0)
        if kb_ratio is not None and not (0.45 <= kb_ratio <= 1.0):
            issues.append({"field": "keyBaseHeightRatio", "severity": "ERROR", "message": f"keyBaseHeightRatio={kb_ratio} 超出安全区间 [0.45, 1.0]"})
    if "keyArtOverflowTopDp" in data and data["keyArtOverflowTopDp"] is not None:
        ov_top = _req_float(data, "keyArtOverflowTopDp", 0.0)
        if ov_top is not None and not (0.0 <= ov_top <= 10.0):
            issues.append({"field": "keyArtOverflowTopDp", "severity": "ERROR", "message": f"keyArtOverflowTopDp={ov_top} 超出安全区间 [0.0, 10.0]"})
    if "cornerLabelAlign" in data and data["cornerLabelAlign"] is not None:
        c_align = str(data.get("cornerLabelAlign", "top_start")).strip().lower()
        if c_align not in VALID_CORNER_LABEL_ALIGNS:
            issues.append({"field": "cornerLabelAlign", "severity": "ERROR", "message": f"未知 cornerLabelAlign '{c_align}'，可选: {sorted(VALID_CORNER_LABEL_ALIGNS)}"})
    for cl_col_field in ("cornerLabelFg", "cornerLabelOutlineColor"):
        if cl_col_field in data and data[cl_col_field] is not None and parse_hex_rgb(data[cl_col_field]) is None:
            issues.append({"field": cl_col_field, "severity": "ERROR", "message": f"{cl_col_field} 十六进制颜色格式非法: {data[cl_col_field]}"})
    if "cornerLabelOutlineWidthDp" in data and data["cornerLabelOutlineWidthDp"] is not None:
        cl_ow = _req_float(data, "cornerLabelOutlineWidthDp", 0.0)
        if cl_ow is not None and not (0.0 <= cl_ow <= 3.5):
            issues.append({"field": "cornerLabelOutlineWidthDp", "severity": "ERROR", "message": f"cornerLabelOutlineWidthDp={cl_ow} 超出安全区间 [0.0, 3.5]"})

    def _audit_svg_layers(field_name: str, raw_layers: Any, max_cnt: int, max_len: int, max_cmds: int) -> None:
        if raw_layers is None:
            return
        if not isinstance(raw_layers, list):
            issues.append({"field": field_name, "severity": "ERROR", "message": f"{field_name} 必须是图层数组"})
            return
        if len(raw_layers) > max_cnt:
            issues.append({"field": field_name, "severity": "WARNING", "message": f"{field_name} 图层数 ({len(raw_layers)}) 超出上限 {max_cnt}"})
        for idx_l, item in enumerate(raw_layers[:max_cnt]):
            if not isinstance(item, dict):
                issues.append({"field": f"{field_name}[{idx_l}]", "severity": "ERROR", "message": "SVG 图层必须是对象"})
                continue
            _, p_err = sanitize_svg_path(item.get("path"), max_len, max_cmds)
            if p_err:
                issues.append({"field": f"{field_name}[{idx_l}].path", "severity": "ERROR", "message": p_err})
            if item.get("color") is not None and item.get("color") != "" and parse_hex_rgb(item.get("color")) is None:
                issues.append({"field": f"{field_name}[{idx_l}].color", "severity": "ERROR", "message": f"图层颜色格式非法: {item.get('color')}"})

    _audit_svg_layers("backdropLayers", data.get("backdropLayers"), 4, 640, 72)
    _audit_svg_layers("spaceBarLayers", data.get("spaceBarLayers"), 5, 640, 72)
    _audit_svg_layers("enterKeyLayers", data.get("enterKeyLayers"), 4, 480, 56)
    _audit_svg_layers("topOverhangLayers", data.get("topOverhangLayers"), 4, 640, 72)

    raw_dyn = data.get("dynamicSlots")
    if raw_dyn is not None:
        if not isinstance(raw_dyn, list):
            issues.append({"field": "dynamicSlots", "severity": "ERROR", "message": "dynamicSlots 必须是动态槽位对象数组"})
        else:
            if len(raw_dyn) > MAX_DYNAMIC_SLOTS:
                issues.append({"field": "dynamicSlots", "severity": "WARNING", "message": f"dynamicSlots 数量 ({len(raw_dyn)}) 超出上限 {MAX_DYNAMIC_SLOTS}"})
            for idx_d, ds in enumerate(raw_dyn[:MAX_DYNAMIC_SLOTS]):
                if not isinstance(ds, dict):
                    issues.append({"field": f"dynamicSlots[{idx_d}]", "severity": "ERROR", "message": "动态槽位必须是对象"})
                    continue
                d_tgt = str(ds.get("target", "space_bar")).strip().lower().replace("-", "_")
                if d_tgt not in VALID_DYNAMIC_TARGETS:
                    issues.append({"field": f"dynamicSlots[{idx_d}].target", "severity": "ERROR", "message": f"未知 target '{d_tgt}'，可选: space_bar, top_overhang, enter, backdrop"})
                d_kind = str(ds.get("kind", "weekday_progress")).strip().lower().replace("-", "_")
                if d_kind not in VALID_DYNAMIC_KINDS:
                    issues.append({"field": f"dynamicSlots[{idx_d}].kind", "severity": "ERROR", "message": f"未知 kind '{d_kind}'，可选: {sorted(VALID_DYNAMIC_KINDS)}"})
                d_shape = str(ds.get("shape", "bar" if d_kind == "month_progress" else "dot")).strip().lower().replace("-", "_")
                if d_shape not in VALID_DYNAMIC_SHAPES:
                    issues.append({"field": f"dynamicSlots[{idx_d}].shape", "severity": "ERROR", "message": f"未知 shape '{d_shape}'，可选: {sorted(VALID_DYNAMIC_SHAPES)}"})
                if "count" in ds and ds["count"] is not None:
                    d_cnt = _req_int(ds, "count", 0 if d_kind == "month_progress" else 7, f"dynamicSlots[{idx_d}].count")
                    if d_cnt is not None:
                        if d_kind == "month_progress" and not (d_cnt in (0, 1) or 2 <= d_cnt <= 14):
                            issues.append({"field": f"dynamicSlots[{idx_d}].count", "severity": "ERROR", "message": f"month_progress count={d_cnt} 需为 0(连续条) 或 [2, 14]"})
                        elif d_kind != "month_progress" and not (2 <= d_cnt <= 14):
                            issues.append({"field": f"dynamicSlots[{idx_d}].count", "severity": "ERROR", "message": f"weekday_progress count={d_cnt} 超出安全区间 [2, 14]"})
                for d_col in ("activeColor", "inactiveColor", "todayColor"):
                    if ds.get(d_col) is not None and ds.get(d_col) != "" and parse_hex_rgb(ds.get(d_col)) is None:
                        issues.append({"field": f"dynamicSlots[{idx_d}].{d_col}", "severity": "ERROR", "message": f"颜色格式非法: {ds.get(d_col)}"})
                for d_path_key in ("activePath", "inactivePath"):
                    _, dp_err = sanitize_svg_path(ds.get(d_path_key), 220, 24)
                    if dp_err:
                        issues.append({"field": f"dynamicSlots[{idx_d}].{d_path_key}", "severity": "ERROR", "message": dp_err})

    def _check_rel_asset_path(
        field_label: str, raw_path: Any, allowed_exts: Optional[set] = None
    ) -> None:
        pv = str(raw_path or "").strip().replace("\\", "/")
        if pv.startswith("./"):
            pv = pv[2:]
        if not pv:
            return
        if ".." in pv or pv.startswith("/") or ":" in pv or "\\" in str(raw_path or "") or not SAFE_REL_ASSET_RE.match(pv):
            issues.append({
                "field": field_label,
                "severity": "ERROR",
                "message": f"资源相对路径非法 '{raw_path}'（须匹配 ^[a-zA-Z0-9._/-]{{3,96}}$ 且禁止 .. 或绝对路径）",
            })
            return
        if allowed_exts is not None:
            ext = Path(pv).suffix.lower()
            if ext not in allowed_exts:
                issues.append({
                    "field": field_label,
                    "severity": "ERROR",
                    "message": f"资源扩展名 '{ext or '(无)'}' 不受支持，仅允许: {sorted(allowed_exts)}",
                })

    pack_assets = data.get("packAssets")
    if pack_assets is not None:
        if not isinstance(pack_assets, dict):
            issues.append({"field": "packAssets", "severity": "ERROR", "message": "packAssets 必须是对象"})
        else:
            for pk_field in (
                "backdropImage", "darkBackdropImage", "spaceBarImage", "spaceBarPressedImage", "enterKeyImage",
                "keyAtlasImage", "keyAtlasPressedImage", "keyFrame9SliceImage",
                "overhangIdleImage", "overhangLeftImage", "overhangRightImage",
                "desktopBackdropImage", "desktopBadgeImage",
                "desktopBackdrop", "desktopBadge",
            ):
                if pack_assets.get(pk_field):
                    _check_rel_asset_path(f"packAssets.{pk_field}", pack_assets.get(pk_field), TFPACK_IMAGE_EXTS)
            for pk_audio in ("audioTap1", "audioTap2", "audioSpace", "audioEnter", "audioRelease"):
                if pack_assets.get(pk_audio):
                    _check_rel_asset_path(f"packAssets.{pk_audio}", pack_assets.get(pk_audio), TFPACK_AUDIO_EXTS)
            if pack_assets.get("keyFontFile"):
                _check_rel_asset_path("packAssets.keyFontFile", pack_assets.get("keyFontFile"), TFPACK_FONT_EXTS)
            if "mascotFrameImages" in pack_assets and pack_assets["mascotFrameImages"] is not None:
                mf_list = pack_assets["mascotFrameImages"]
                if not isinstance(mf_list, list):
                    issues.append({"field": "packAssets.mascotFrameImages", "severity": "ERROR", "message": "packAssets.mascotFrameImages 必须是相对路径数组"})
                else:
                    for idx_m, m_rel in enumerate(mf_list[:8]):
                        _check_rel_asset_path(f"packAssets.mascotFrameImages[{idx_m}]", m_rel, TFPACK_IMAGE_EXTS)
            raw_sha16 = pack_assets.get("packSha256Prefix16")
            if raw_sha16 is not None and str(raw_sha16).strip() != "":
                s_sha = str(raw_sha16).strip()
                if not isinstance(raw_sha16, str) or not re.match(r"^[0-9a-fA-F]{16,64}$", s_sha):
                    issues.append({
                        "field": "packAssets.packSha256Prefix16",
                        "severity": "ERROR",
                        "message": "packAssets.packSha256Prefix16 必须是 16..64 位十六进制 SHA-256 指纹前缀",
                    })
            raw_dl_url = pack_assets.get("packDownloadUrl")
            if raw_dl_url is not None and str(raw_dl_url).strip() != "":
                s_url = str(raw_dl_url).strip()
                if (
                    not isinstance(raw_dl_url, str)
                    or not s_url.startswith("https://")
                    or " " in s_url
                    or ".." in s_url
                    or len(s_url) > 280
                    or "typefree.xuezhao.space" in s_url.lower()
                ):
                    issues.append({
                        "field": "packAssets.packDownloadUrl",
                        "severity": "ERROR",
                        "message": "packAssets.packDownloadUrl 必须是 <=280 字符的合法 https:// GitHub/CDN 地址（禁止指向 typefree.xuezhao.space 官网）",
                    })
            if "keyAtlasCols" in pack_assets and pack_assets["keyAtlasCols"] is not None:
                ka_cols = _req_int(pack_assets, "keyAtlasCols", 8, "packAssets.keyAtlasCols")
                if ka_cols is not None and not (1 <= ka_cols <= 12):
                    issues.append({"field": "packAssets.keyAtlasCols", "severity": "ERROR", "message": f"keyAtlasCols={ka_cols} 超出安全区间 [1, 12]"})
            if "keyAtlasRows" in pack_assets and pack_assets["keyAtlasRows"] is not None:
                ka_rows = _req_int(pack_assets, "keyAtlasRows", 4, "packAssets.keyAtlasRows")
                if ka_rows is not None and not (1 <= ka_rows <= 8):
                    issues.append({"field": "packAssets.keyAtlasRows", "severity": "ERROR", "message": f"keyAtlasRows={ka_rows} 超出安全区间 [1, 8]"})
            if "keyImages" in pack_assets and pack_assets["keyImages"] is not None:
                ki_map = pack_assets["keyImages"]
                if not isinstance(ki_map, dict):
                    issues.append({"field": "packAssets.keyImages", "severity": "ERROR", "message": "packAssets.keyImages 必须是按键 ID 到相对路径的对象"})
                else:
                    if len(ki_map) > MAX_KEY_OVERRIDES:
                        issues.append({"field": "packAssets.keyImages", "severity": "WARNING", "message": f"keyImages 数量 ({len(ki_map)}) 超出上限 {MAX_KEY_OVERRIDES}"})
                    for kk, kv in list(ki_map.items())[:MAX_KEY_OVERRIDES]:
                        if not SAFE_KEY_ID_RE.match(str(kk).strip().lower()):
                            issues.append({"field": f"packAssets.keyImages.{kk}", "severity": "ERROR", "message": f"非法按键 ID '{kk}'"})
                        _check_rel_asset_path(f"packAssets.keyImages.{kk}", kv, TFPACK_IMAGE_EXTS)
            if "keyAtlasOrder" in pack_assets and pack_assets["keyAtlasOrder"] is not None:
                ka_ord = pack_assets["keyAtlasOrder"]
                if not isinstance(ka_ord, list):
                    issues.append({"field": "packAssets.keyAtlasOrder", "severity": "ERROR", "message": "packAssets.keyAtlasOrder 必须是按键 ID 数组"})
                else:
                    if len(ka_ord) > 64:
                        issues.append({"field": "packAssets.keyAtlasOrder", "severity": "WARNING", "message": f"keyAtlasOrder 长度 ({len(ka_ord)}) 超出上限 64"})
                    for idx_o, oid in enumerate(ka_ord[:64]):
                        if not SAFE_KEY_ID_RE.match(str(oid or "").strip().lower()):
                            issues.append({"field": f"packAssets.keyAtlasOrder[{idx_o}]", "severity": "ERROR", "message": f"非法按键 ID '{oid}'"})

    if data.get("desktop") is not None and data.get("desktopCandidate") is not None:
        issues.append({
            "field": "desktopCandidate",
            "severity": "WARNING",
            "message": "同时配置了 desktop 与别名 desktopCandidate，客户端优先使用 desktop，建议仅保留 desktop",
        })
    raw_desktop, desktop_key = _extract_desktop_raw(data)
    valid_desktop_dict: Optional[Dict[str, Any]] = None
    if raw_desktop is not None:
        if not isinstance(raw_desktop, dict):
            issues.append({"field": desktop_key, "severity": "ERROR", "message": f"{desktop_key} 必须是对象"})
        else:
            valid_desktop_dict = raw_desktop
            if "backdropMaterial" in raw_desktop and raw_desktop["backdropMaterial"] is not None:
                d_mat = str(raw_desktop["backdropMaterial"]).strip().lower().replace("-", "_")
                if d_mat not in VALID_DESKTOP_MATERIALS:
                    issues.append({
                        "field": f"{desktop_key}.backdropMaterial",
                        "severity": "ERROR",
                        "message": f"未知桌面材质 '{raw_desktop['backdropMaterial']}'，可选: {sorted(VALID_DESKTOP_MATERIALS)}",
                    })
            if "panelOpacity" in raw_desktop and raw_desktop["panelOpacity"] is not None:
                d_op = _req_float(raw_desktop, "panelOpacity", 1.0, f"{desktop_key}.panelOpacity")
                if d_op is not None and not (0.55 <= d_op <= 1.0):
                    issues.append({"field": f"{desktop_key}.panelOpacity", "severity": "ERROR", "message": f"panelOpacity={d_op} 超出安全区间 [0.55, 1.0]"})
            if "shadowStyle" in raw_desktop and raw_desktop["shadowStyle"] is not None:
                d_shd = str(raw_desktop["shadowStyle"]).strip().lower()
                if d_shd not in VALID_DESKTOP_SHADOWS:
                    issues.append({
                        "field": f"{desktop_key}.shadowStyle",
                        "severity": "ERROR",
                        "message": f"未知桌面阴影样式 '{raw_desktop['shadowStyle']}'，可选: {sorted(VALID_DESKTOP_SHADOWS)}",
                    })
            if "paddingH" in raw_desktop and raw_desktop["paddingH"] is not None:
                d_ph = _req_float(raw_desktop, "paddingH", 10.0, f"{desktop_key}.paddingH")
                if d_ph is not None and not (4.0 <= d_ph <= 24.0):
                    issues.append({"field": f"{desktop_key}.paddingH", "severity": "ERROR", "message": f"paddingH={d_ph} 超出安全区间 [4, 24]"})
            if "paddingV" in raw_desktop and raw_desktop["paddingV"] is not None:
                d_pv = _req_float(raw_desktop, "paddingV", 8.0, f"{desktop_key}.paddingV")
                if d_pv is not None and not (4.0 <= d_pv <= 20.0):
                    issues.append({"field": f"{desktop_key}.paddingV", "severity": "ERROR", "message": f"paddingV={d_pv} 超出安全区间 [4, 20]"})
            if "itemSpacing" in raw_desktop and raw_desktop["itemSpacing"] is not None:
                d_sp = _req_float(raw_desktop, "itemSpacing", 6.0, f"{desktop_key}.itemSpacing")
                if d_sp is not None and not (2.0 <= d_sp <= 16.0):
                    issues.append({"field": f"{desktop_key}.itemSpacing", "severity": "ERROR", "message": f"itemSpacing={d_sp} 超出安全区间 [2, 16]"})
            if "highlightCornerDp" in raw_desktop and raw_desktop["highlightCornerDp"] is not None:
                d_hc = _req_float(raw_desktop, "highlightCornerDp", -1.0, f"{desktop_key}.highlightCornerDp")
                if d_hc is not None and not (abs(d_hc - (-1.0)) <= 1e-6 or 0.0 <= d_hc <= 20.0):
                    issues.append({"field": f"{desktop_key}.highlightCornerDp", "severity": "ERROR", "message": f"highlightCornerDp={d_hc} 必须为 -1（继承）或区间 [0, 20]"})
            for d_hex_key in ("highlightBgBottom", "indexColor", "commentColor"):
                if d_hex_key in raw_desktop and raw_desktop[d_hex_key] is not None and raw_desktop[d_hex_key] != "":
                    if parse_hex_rgb(raw_desktop[d_hex_key]) is None:
                        issues.append({
                            "field": f"{desktop_key}.{d_hex_key}",
                            "severity": "ERROR",
                            "message": f"{d_hex_key} 十六进制颜色格式非法: {raw_desktop[d_hex_key]}",
                        })
            for d_bool_key in ("showHeaderDivider", "hidePreeditHeader"):
                if d_bool_key in raw_desktop and raw_desktop[d_bool_key] is not None:
                    if not isinstance(raw_desktop[d_bool_key], bool):
                        issues.append({
                            "field": f"{desktop_key}.{d_bool_key}",
                            "severity": "ERROR",
                            "message": f"{d_bool_key} 必须是布尔值 (true/false)，当前为 {raw_desktop[d_bool_key]!r}",
                        })
            if "indexNumberStyle" in raw_desktop and raw_desktop["indexNumberStyle"] is not None:
                d_idx = str(raw_desktop["indexNumberStyle"]).strip().lower()
                if d_idx not in VALID_DESKTOP_INDEX_STYLES:
                    issues.append({
                        "field": f"{desktop_key}.indexNumberStyle",
                        "severity": "ERROR",
                        "message": f"未知序号样式 '{raw_desktop['indexNumberStyle']}'，可选: {sorted(VALID_DESKTOP_INDEX_STYLES)}",
                    })
            if "fontFamily" in raw_desktop and raw_desktop["fontFamily"] is not None:
                d_ff = raw_desktop["fontFamily"]
                if not isinstance(d_ff, str):
                    issues.append({"field": f"{desktop_key}.fontFamily", "severity": "ERROR", "message": "fontFamily 必须是字符串"})
                elif len(d_ff.strip()) > 48:
                    issues.append({"field": f"{desktop_key}.fontFamily", "severity": "ERROR", "message": f"fontFamily 长度 ({len(d_ff.strip())}) 超出上限 48 字符"})
                elif not _is_safe_desktop_font_family(d_ff):
                    issues.append({"field": f"{desktop_key}.fontFamily", "severity": "ERROR", "message": f"fontFamily '{d_ff}' 包含不安全字符（仅允许字母/数字/汉字/空格/._-）"})
            if "badgePlacement" in raw_desktop and raw_desktop["badgePlacement"] is not None:
                d_bp = str(raw_desktop["badgePlacement"]).strip().lower().replace("-", "_")
                if d_bp not in VALID_DESKTOP_BADGE_PLACEMENTS:
                    issues.append({
                        "field": f"{desktop_key}.badgePlacement",
                        "severity": "ERROR",
                        "message": f"未知桌面徽章位置 '{raw_desktop['badgePlacement']}'，可选: {sorted(VALID_DESKTOP_BADGE_PLACEMENTS)}",
                    })
            if "backdropImageAlpha" in raw_desktop and raw_desktop["backdropImageAlpha"] is not None:
                d_bia = _req_float(raw_desktop, "backdropImageAlpha", 0.28, f"{desktop_key}.backdropImageAlpha")
                if d_bia is not None and not (0.05 <= d_bia <= 1.0):
                    issues.append({"field": f"{desktop_key}.backdropImageAlpha", "severity": "ERROR", "message": f"backdropImageAlpha={d_bia} 超出安全区间 [0.05, 1.0]"})

    raw_accents = data.get("keyAccents")
    if raw_accents is not None:
        if not isinstance(raw_accents, dict):
            issues.append({"field": "keyAccents", "severity": "ERROR", "message": "keyAccents 必须是按键 ID 到颜色对象的映射"})
        else:
            if len(raw_accents) > MAX_KEY_OVERRIDES:
                issues.append({"field": "keyAccents", "severity": "WARNING", "message": f"keyAccents 条目数 ({len(raw_accents)}) 超过上限 {MAX_KEY_OVERRIDES}，超出部分将被截断"})
            for ak, av in list(raw_accents.items())[:MAX_KEY_OVERRIDES]:
                bg_hex = av if isinstance(av, str) else (av.get("bg") if isinstance(av, dict) else None)
                fg_hex = av.get("fg") if isinstance(av, dict) else None
                bg_rgba = parse_hex_rgb(bg_hex)
                if bg_rgba is None:
                    issues.append({"field": f"keyAccents.{ak}.bg", "severity": "ERROR", "message": f"跳色键 '{ak}' 的 bg 颜色格式非法: {bg_hex}"})
                elif fg_hex is not None:
                    fg_rgba = parse_hex_rgb(fg_hex)
                    if fg_rgba is None:
                        issues.append({"field": f"keyAccents.{ak}.fg", "severity": "ERROR", "message": f"跳色键 '{ak}' 的 fg 颜色格式非法: {fg_hex}"})
                    else:
                        ca = contrast_ratio(fg_rgba, bg_rgba)
                        if ca < 3.2:
                            issues.append({
                                "field": f"keyAccents.{ak}",
                                "severity": "ERROR",
                                "contrast": round(ca, 2),
                                "message": f"跳色键 '{ak}' 文字与底色对比度不足 ({ca:.2f}:1 < 3.20:1)",
                            })
                if isinstance(av, dict):
                    for opt_ak in ("bgBottom", "border", "shadow", "subFg"):
                        if av.get(opt_ak) is not None and parse_hex_rgb(av.get(opt_ak)) is None:
                            issues.append({"field": f"keyAccents.{ak}.{opt_ak}", "severity": "ERROR", "message": f"颜色格式非法: {av.get(opt_ak)}"})
                    _audit_svg_layers(f"keyAccents.{ak}.iconLayers", av.get("iconLayers"), 3, 320, 48)
                    ak_clean = str(ak).strip().lower()
                    if ak_clean in ("space", "enter"):
                        issues.append({
                            "field": f"keyAccents.{ak}",
                            "severity": "WARNING",
                            "message": f"内置 26 键空格与回车不使用 keyAccents['{ak_clean}']，请改用 colors.spaceBarBg + spaceBarLayers 或 colors.accentKeyBg + enterKeyLayers",
                        })
                    has_icons = isinstance(av.get("iconLayers"), list) and len(av.get("iconLayers")) > 0
                    rep_leg = _as_bool(av.get("iconReplaceLegend"), True)
                    has_c_lbl = bool(str(av.get("cornerLabel") or "").strip())
                    if re.fullmatch(r"row\d+", ak_clean) and has_icons:
                        if rep_leg:
                            issues.append({
                                "field": f"keyAccents.{ak}.iconLayers",
                                "severity": "ERROR",
                                "message": f"整行配置 '{ak}' 启用了 iconLayers 且 iconReplaceLegend=true，会导致整行所有字母被隐藏或显示相同角标；请移除整行 iconLayers 或设 iconReplaceLegend: false",
                            })
                        elif has_c_lbl:
                            issues.append({
                                "field": f"keyAccents.{ak}.cornerLabel",
                                "severity": "WARNING",
                                "message": f"整行配置 '{ak}' 设置了 cornerLabel，整行按键将显示同一角标文本",
                            })
                    has_auto_pack_art = (
                        _as_bool(data.get("autoCornerLegend"), False)
                        and isinstance(pack_assets, dict)
                        and bool(
                            pack_assets.get("keyAtlasImage")
                            or (isinstance(pack_assets.get("keyImages"), dict) and pack_assets["keyImages"].get(ak_clean))
                        )
                    )
                    if has_icons and rep_leg and not has_c_lbl and not has_auto_pack_art and len(ak_clean) == 1 and ak_clean.isalpha():
                        issues.append({
                            "field": f"keyAccents.{ak}.cornerLabel",
                            "severity": "ERROR",
                            "message": f"字母键 '{ak}' 配置了 iconLayers 且默认 iconReplaceLegend=true（隐藏主字母），但未设置 cornerLabel（如 '{ak.upper()}'），该键将丢失字母显示；请补充 cornerLabel 或设 iconReplaceLegend: false",
                        })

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
            "keyCapSecondaryText",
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
            "keyCapBgBottom",
            "keyCapSecondaryBgBottom",
            "spaceBarBgBottom",
            "accentKeyBgBottom",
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
            legend_obj = data.get("legend") if isinstance(data.get("legend"), dict) else {}
            legend_mode = str(legend_obj.get("mode", "full")).strip().lower()
            legend_effect = str(legend_obj.get("effect", "none")).strip().lower()
            is_blank_legend = legend_mode in {"blank", "home_dots", "homing_bars", "homing", "dots", "bars", "homing_bar"}
            is_art_legend = legend_mode == "art"
            is_clean_legend = legend_mode in {"clean", "minimal", "no_sub", "no_badges"}
            is_stealth_legend = legend_effect == "stealth"
            if shape == "keyless_borderless" and is_blank_legend and prefix == "colors":
                issues.append({
                    "field": "legend.mode",
                    "severity": "ERROR",
                    "message": "无边框模式 (keyless_borderless) 不允许搭配无刻 (blank / home_dots)，否则键盘不可见",
                })
            c_primary = contrast_ratio(parsed["keyTextPrimary"], eff_bg)
            if is_blank_legend:
                c_surface = contrast_ratio(parsed["keyCapBg"], parsed["keyboardCanvas"])
                if shape != "keyless_borderless" and c_surface < 1.15 and float(data.get("borderWidthDp", 0.65) or 0.0) < 0.30:
                    issues.append({
                        "field": f"{prefix}.keyCapBg",
                        "severity": "WARNING",
                        "contrast": round(c_surface, 2),
                        "message": f"无刻模式下键帽与画布反差过低 ({c_surface:.2f}:1 < 1.15:1) 且无描边",
                    })
            elif is_art_legend:
                pass
            elif is_stealth_legend:
                if c_primary < 1.15:
                    issues.append({
                        "field": f"{prefix}.keyTextPrimary",
                        "severity": "ERROR",
                        "contrast": round(c_primary, 2),
                        "message": f"暗刻 (stealth) 模式下字符与键帽完全同色不可分辨 ({c_primary:.2f}:1 < 1.15:1)",
                    })
            elif c_primary < 4.2:
                issues.append({
                    "field": f"{prefix}.keyTextPrimary",
                    "severity": "ERROR",
                    "contrast": round(c_primary, 2),
                    "message": f"主字母可读性对比度不足 ({c_primary:.2f}:1 < 4.20:1)，请调高文字与键帽反差",
                })
            if not (is_blank_legend or is_art_legend or is_clean_legend or is_stealth_legend):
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
            if shape != "keyless_borderless" and not is_blank_legend and not is_stealth_legend and "keyCapSecondaryBg" in parsed:
                sec_fg = parse_hex_rgb(pal.get("keyCapSecondaryText")) if pal.get("keyCapSecondaryText") else parsed["keyTextPrimary"]
                if sec_fg is not None:
                    c_sec = contrast_ratio(sec_fg, parsed["keyCapSecondaryBg"])
                    if c_sec < 3.2:
                        issues.append({
                            "field": f"{prefix}.keyCapSecondaryText",
                            "severity": "ERROR",
                            "contrast": round(c_sec, 2),
                            "message": f"功能键文字与功能键底色对比度不足 ({c_sec:.2f}:1 < 3.20:1)，可配置独立 keyCapSecondaryText",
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
            cand_fg = parse_hex_rgb(pal.get("candidateText")) if pal.get("candidateText") else parsed["keyTextPrimary"]
            c_canvas = contrast_ratio(cand_fg or parsed["keyTextPrimary"], parsed["keyboardCanvas"])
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

    if valid_desktop_dict is not None and isinstance(data.get("colors"), dict):
        pal_c = data["colors"]
        panel_bg_rgba = parse_hex_rgb(pal_c.get("keyboardCanvas"))
        pri_txt_rgba = parse_hex_rgb(pal_c.get("candidateText")) or parse_hex_rgb(pal_c.get("keyTextPrimary"))
        if panel_bg_rgba is not None and pri_txt_rgba is not None:
            cand_style_v = str(data.get("candidateStyle", "chip_all")).strip().lower()
            chip_bg_rgba = parse_hex_rgb(pal_c.get("candidateChipBg")) or parse_hex_rgb(pal_c.get("keyCapBg"))
            eff_cand_bg = (
                composite_rgba_over(chip_bg_rgba, panel_bg_rgba)
                if (cand_style_v == "chip_all" and chip_bg_rgba is not None)
                else panel_bg_rgba
            )
            hi_bg_rgba = (
                parse_hex_rgb(pal_c.get("candidateHighlightBg"))
                or parse_hex_rgb(pal_c.get("capsuleSelectedBg"))
                or parse_hex_rgb(pal_c.get("keyCapSecondaryBg"))
                or panel_bg_rgba
            )
            hi_bg_eff = composite_rgba_over(hi_bg_rgba, panel_bg_rgba)
            hi_txt_rgba = parse_hex_rgb(pal_c.get("candidateHighlightText"))
            if hi_txt_rgba is None:
                acc_rgba = parse_hex_rgb(pal_c.get("accentKeyBg"))
                if cand_style_v in ("borderless", "underline") and acc_rgba is not None and contrast_ratio(acc_rgba, panel_bg_rgba) >= 2.6:
                    hi_txt_rgba = acc_rgba
                elif contrast_ratio(pri_txt_rgba, hi_bg_eff) >= 3.0:
                    hi_txt_rgba = pri_txt_rgba
                else:
                    hi_txt_rgba = (255, 20, 21, 25) if rel_luminance(hi_bg_eff) > 0.36 else (255, 255, 255, 255)

            hi_bot_rgba = parse_hex_rgb(valid_desktop_dict.get("highlightBgBottom"))
            if hi_bot_rgba is not None:
                hi_bot_eff = composite_rgba_over(hi_bot_rgba, panel_bg_rgba)
                hi_txt_eff = composite_rgba_over(hi_txt_rgba, hi_bot_eff)
                c_hi_bot = contrast_ratio(hi_txt_eff, hi_bot_eff)
                if c_hi_bot < 3.2:
                    issues.append({
                        "field": f"{desktop_key}.highlightBgBottom",
                        "severity": "ERROR",
                        "contrast": round(c_hi_bot, 2),
                        "message": f"桌面高亮候选底色渐变终点 highlightBgBottom 与高亮文字对比度不足 ({c_hi_bot:.2f}:1 < 3.20:1)",
                    })

            idx_style_v = str(valid_desktop_dict.get("indexNumberStyle", "normal") or "normal").strip().lower()
            idx_col_rgba = parse_hex_rgb(valid_desktop_dict.get("indexColor"))
            if idx_col_rgba is not None and idx_style_v != "hidden":
                idx_eff = composite_rgba_over(idx_col_rgba, eff_cand_bg)
                c_idx = contrast_ratio(idx_eff, eff_cand_bg)
                if c_idx < 2.2:
                    issues.append({
                        "field": f"{desktop_key}.indexColor",
                        "severity": "ERROR",
                        "contrast": round(c_idx, 2),
                        "message": f"桌面候选序号色 indexColor 与背景对比度不足 ({c_idx:.2f}:1 < 2.20:1)",
                    })
                elif c_idx < 3.0:
                    issues.append({
                        "field": f"{desktop_key}.indexColor",
                        "severity": "WARNING",
                        "contrast": round(c_idx, 2),
                        "message": f"桌面候选序号色 indexColor 与背景对比度偏低 ({c_idx:.2f}:1 < 3.00:1)",
                    })

            cmt_col_rgba = parse_hex_rgb(valid_desktop_dict.get("commentColor"))
            if cmt_col_rgba is not None:
                cmt_eff = composite_rgba_over(cmt_col_rgba, eff_cand_bg)
                c_cmt = contrast_ratio(cmt_eff, eff_cand_bg)
                if c_cmt < 2.0:
                    issues.append({
                        "field": f"{desktop_key}.commentColor",
                        "severity": "ERROR",
                        "contrast": round(c_cmt, 2),
                        "message": f"桌面候选注释/辅码色 commentColor 与背景对比度不足 ({c_cmt:.2f}:1 < 2.00:1)",
                    })
                elif c_cmt < 2.4:
                    issues.append({
                        "field": f"{desktop_key}.commentColor",
                        "severity": "WARNING",
                        "contrast": round(c_cmt, 2),
                        "message": f"桌面候选注释/辅码色 commentColor 与背景对比度偏低 ({c_cmt:.2f}:1 < 2.40:1)",
                    })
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
            raw_label = str(k.get("label") or "").strip()
            text_val = str(k.get("text", ""))
            label = raw_label or text_val or ROLE_DEFAULT_LABELS.get(role, role)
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
                    "text": text_val,
                    "label": label,
                    "rawLabel": raw_label,
                    "swipe": k.get("swipeUpText"),
                    "isAccent": _as_bool(k.get("isAccent"), False),
                    "rowIdx": int(ry),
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
                raw_label = str(k.get("label") or "").strip()
                text_val = str(k.get("text", ""))
                label = raw_label or text_val or ROLE_DEFAULT_LABELS.get(role, role)
                if role != "spacer":
                    boxes.append({
                        "id": f"r{r_idx}_c{c_idx}_{label}",
                        "role": role,
                        "text": text_val,
                        "label": label,
                        "rawLabel": raw_label,
                        "swipe": k.get("swipeUpText"),
                        "isAccent": _as_bool(k.get("isAccent"), False),
                        "rowIdx": r_idx,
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
QR_STICKER_ORDER = ["none", "paw", "star", "mecha_crosshair", "leaf", "relic_spiral", "heart", "sparkle"]
QR_FONT_ORDER = ["default", "monospace", "serif", "rounded"]
QR_CAND_ORDER = ["chip_all", "first_only", "borderless", "underline"]
QR_PARTICLE_ORDER = ["none", "ripple_ring", "star_sparks", "pixel_blocks", "sakura_petals", "ink_drop"]
QR_MASCOT_ORDER = ["none", "pixel_cat", "cyber_combo", "zen_woodfish", "zonai_pulse"]
QR_BACKDROP_ORDER = [
    "none", "zonai_rings", "mecha_hex", "dot_matrix", "ink_waves",
    "star_constellation", "comic_slash", "argyle_plaid", "topo_contour",
]
QR_SOUND_ORDER = ["system", "hifi_thocky", "cherry_blue", "topre_silent", "retro_typewriter", "water_drop"]
QR_SHADOW_STYLE_ORDER = ["hard_rim", "soft_elevation", "rim_and_ambient"]
QR_ASPECT_MODE_ORDER = ["meet", "slice", "stretch"]
QR_SHADER_EFFECT_ORDER = ["none", "frosted_refraction", "gyro_holo_foil"]
QR_CORNER_ALIGN_ORDER = ["top_start", "top_end", "bottom_start", "bottom_end"]
QR_DYNAMIC_TARGET_ORDER = ["space_bar", "top_overhang", "enter", "backdrop"]
QR_DYNAMIC_KIND_ORDER = ["weekday_progress", "month_progress"]
QR_DYNAMIC_SHAPE_ORDER = ["dot", "pill", "bar", "check_dot", "star", "heart", "custom"]
QR_DESKTOP_MATERIAL_ORDER = ["gradient", "solid", "vibrancy"]
QR_DESKTOP_SHADOW_ORDER = ["soft", "hard", "none"]
QR_DESKTOP_INDEX_STYLE_ORDER = ["normal", "muted", "hidden"]
QR_DESKTOP_BADGE_ORDER = ["none", "top_right", "bottom_right", "top_left"]
QR_KEY_HIGHLIGHT_STYLE_ORDER = ["line", "none", "bevel", "gloss", "rim_light"]
QR_KEY_HIGHLIGHT_PRESSED_ORDER = ["hide", "dim", "keep"]
QR_PROFILE_RIM_TONE_ORDER = ["flat", "auto"]
QR_PROFILE_PRESS_MODE_ORDER = ["translate", "sink"]
QR_LEGEND_MODE_ORDER = ["full", "clean", "home_dots", "blank", "art", "homing_bars"]
QR_LEGEND_POS_ORDER = ["center", "top_start", "bottom_inset"]
QR_LEGEND_CASE_ORDER = ["auto", "lower", "upper"]
QR_LEGEND_EFFECT_ORDER = ["none", "stealth", "engraved", "shine_through"]
QR_POPUP_SHAPE_ORDER = ["default", "follow_keycap"]
QR_ROLE_ORDER = [
    "char", "shift_or_clear", "backspace", "space_smart", "enter_smart",
    "comma_smart", "period_smart", "layer_symbol_emoji", "language_toggle",
    "tab", "escape", "arrow_left", "arrow_right", "arrow_up", "arrow_down",
    "clipboard_open", "voice_panel_open", "undo_action", "spacer",
    "layer_symbol", "layer_emoji",
]
QR_COLOR_SLOTS = [
    "keyboardCanvas", "keyboardCanvasBottom", "keyCapBg", "keyCapPressedBg",
    "keyCapSecondaryBg", "accentKeyBg", "accentKeyText", "spaceBarBg", "spaceBarText",
    "keyBorder", "keyTopHighlight", "keyShadow", "keyPopupBg", "keyTextPrimary",
    "keyTextMuted", "capsuleTrackBg", "capsuleSelectedBg", "pulseHaloColor",
    "cardElevatedBg", "candidateChipBg", "candidateChipBorder", "candidateHighlightBg",
    "candidateHighlightBorder", "candidateText", "candidateHighlightText",
    "keyCapSecondaryText",
]


def _pack_u16_utf8(buf: bytearray, text: str, max_chars: int = 140) -> None:
    b = str(text or "")[:max_chars].encode("utf-8")[:4096]
    buf.extend(struct.pack(">H", len(b)))
    buf.extend(b)


def _pack_u8_utf8(buf: bytearray, text: str, max_chars: int = 64) -> None:
    b = str(text or "")[:max_chars].encode("utf-8")
    if len(b) > 252:
        end = 252
        while end > 0 and (b[end] & 0xC0) == 0x80:
            end -= 1
        b = b[:end]
    buf.append(len(b))
    buf.extend(b)


def _parse_argb32(val: Any) -> int:
    if val is None or val == "" or val == 0 or isinstance(val, bool):
        return 0
    if isinstance(val, int):
        return val & 0xFFFFFFFF
    s = str(val).strip().lstrip("#")
    try:
        if len(s) == 6:
            return 0xFF000000 | int(s, 16)
        if len(s) == 8:
            return int(s, 16) & 0xFFFFFFFF
    except ValueError:
        return 0
    return 0


def _pack_color_tokens(buf: bytearray, c: Dict[str, Any]) -> None:
    buf.append(1 if _as_bool(c.get("isDark"), False) else 0)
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
    v = _safe_float(val, default, 0.0, 120.0)
    return max(0, min(65535, int(round(v * 20.0))))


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


def _pack_bottom_gradients(buf: bytearray, c: Dict[str, Any]) -> None:
    slots = [
        _parse_argb32(c.get("keyCapBgBottom")),
        _parse_argb32(c.get("keyCapSecondaryBgBottom")),
        _parse_argb32(c.get("spaceBarBgBottom")),
        _parse_argb32(c.get("accentKeyBgBottom")),
    ]
    mask = 0
    for i, u in enumerate(slots):
        if u != 0:
            mask |= (1 << i)
    buf.append(mask)
    for i, u in enumerate(slots):
        if (mask & (1 << i)) != 0:
            buf.extend(struct.pack(">I", u & 0xFFFFFFFF))


def _sanitize_svg_layer_list(raw_list: Any, max_cnt: int, max_len: int, max_cmds: int) -> List[Dict[str, Any]]:
    if not isinstance(raw_list, list):
        return []
    out: List[Dict[str, Any]] = []
    for item in raw_list[:max_cnt]:
        if not isinstance(item, dict):
            continue
        p, err = sanitize_svg_path(item.get("path"), max_len, max_cmds)
        if err or not p:
            continue
        col = _parse_argb32(item.get("color"))
        fill = _as_bool(item.get("fill"), True)
        sw = _safe_float(item.get("strokeWidth"), 1.4, 0.2, 12.0)
        alpha = _safe_float(item.get("alpha"), 1.0, 0.05, 1.0)
        out.append({"path": p, "color": col, "fill": fill, "strokeWidth": sw, "alpha": alpha})
    return out


def _pack_svg_layers(buf: bytearray, layers: List[Dict[str, Any]]) -> None:
    buf.append(len(layers))
    for l in layers:
        _pack_u16_utf8(buf, l["path"], 640)
        buf.extend(struct.pack(">I", l["color"] & 0xFFFFFFFF))
        sw_quant = max(2, min(120, int(round(l["strokeWidth"] * 10.0))))
        buf.append((0x80 if l["fill"] else 0) | (sw_quant & 0x7F))
        buf.append(max(10, min(200, int(round(l["alpha"] * 200.0)))))


def _has_bottom_gradient(c: Optional[Dict[str, Any]]) -> bool:
    if not isinstance(c, dict):
        return False
    return any(_parse_argb32(c.get(k)) != 0 for k in ("keyCapBgBottom", "keyCapSecondaryBgBottom", "spaceBarBgBottom", "accentKeyBgBottom"))


def _build_tlv_v2_tail_entries(t: Dict[str, Any]) -> List[Tuple[int, bytes]]:
    entries: List[Tuple[int, bytes]] = []

    raw_hl = t.get("keyHighlight")
    if isinstance(raw_hl, dict):
        hl_style = str(raw_hl.get("style", "line")).strip().lower().replace("-", "_")
        if hl_style not in QR_KEY_HIGHLIGHT_STYLE_ORDER:
            hl_style = "line"
        hl_press = str(raw_hl.get("onPressed", "hide")).strip().lower().replace("-", "_")
        if hl_press not in QR_KEY_HIGHLIGHT_PRESSED_ORDER:
            hl_press = "hide"
        hl_w = _safe_float(raw_hl.get("widthDp"), 1.0, 0.4, 3.0)
        hl_span = _safe_float(raw_hl.get("span"), 0.72, 0.20, 1.0)
        hl_inset = _safe_float(raw_hl.get("insetDp"), 1.0, 0.0, 4.0)
        raw_alpha = _safe_float(raw_hl.get("alpha"), 0.0, 0.0, 1.0)
        hl_alpha = max(0.05, min(1.0, raw_alpha)) if raw_alpha > 0.005 else 0.0
        is_hl_default = (
            hl_style == "line"
            and abs(hl_w - 1.0) <= 0.01
            and abs(hl_span - 0.72) <= 0.01
            and abs(hl_inset - 1.0) <= 0.01
            and hl_alpha <= 0.005
            and hl_press == "hide"
        )
        if not is_hl_default:
            p0 = (_idx_or_zero(QR_KEY_HIGHLIGHT_STYLE_ORDER, hl_style) & 0x07) | (
                (_idx_or_zero(QR_KEY_HIGHLIGHT_PRESSED_ORDER, hl_press) & 0x03) << 3
            )
            w_b = max(20, min(150, _round_half_up(hl_w * 50.0)))
            s_b = max(40, min(200, _round_half_up(hl_span * 200.0)))
            i_b = max(0, min(160, _round_half_up(hl_inset * 40.0)))
            a_b = 0 if hl_alpha <= 0.005 else max(10, min(200, _round_half_up(hl_alpha * 200.0)))
            entries.append((0x01, bytes([p0, w_b, s_b, i_b, a_b])))

    raw_prof = t.get("keycapProfile")
    if isinstance(raw_prof, dict):
        rim_tone = str(raw_prof.get("rimTone", "flat")).strip().lower().replace("-", "_")
        if rim_tone not in QR_PROFILE_RIM_TONE_ORDER:
            rim_tone = "flat"
        press_mode = str(raw_prof.get("pressMode", "translate")).strip().lower().replace("-", "_")
        if press_mode not in QR_PROFILE_PRESS_MODE_ORDER:
            press_mode = "translate"
        side_wall = _safe_float(raw_prof.get("sideWallDp"), 0.0, 0.0, 2.5)
        if side_wall > 0.01 or rim_tone != "flat" or press_mode != "translate":
            p0 = (_idx_or_zero(QR_PROFILE_RIM_TONE_ORDER, rim_tone) & 0x03) | (
                (_idx_or_zero(QR_PROFILE_PRESS_MODE_ORDER, press_mode) & 0x03) << 2
            )
            sw_b = max(0, min(200, _round_half_up(side_wall * 80.0)))
            entries.append((0x02, bytes([p0, sw_b])))

    raw_lg = t.get("legend")
    if isinstance(raw_lg, dict):
        lg_mode = str(raw_lg.get("mode", "full")).strip().lower().replace("-", "_")
        if lg_mode in ("homing", "dots"):
            lg_mode = "home_dots"
        elif lg_mode in ("bars", "homing_bar"):
            lg_mode = "homing_bars"
        elif lg_mode in ("minimal", "no_sub", "no_badges"):
            lg_mode = "clean"
        elif lg_mode not in QR_LEGEND_MODE_ORDER:
            lg_mode = "full"
        shape_kind = str(t.get("shapeKind", "rounded")).strip().lower()
        if shape_kind == "keyless_borderless" and lg_mode in ("blank", "home_dots", "homing_bars"):
            lg_mode = "clean"
        lg_pos = str(raw_lg.get("position", "center")).strip().lower().replace("-", "_")
        if lg_pos in ("cherry", "top_left"):
            lg_pos = "top_start"
        elif lg_pos in ("front", "side", "bottom"):
            lg_pos = "bottom_inset"
        elif lg_pos not in QR_LEGEND_POS_ORDER:
            lg_pos = "center"
        lg_case = str(raw_lg.get("case") or raw_lg.get("letterCase") or "auto").strip().lower().replace("-", "_")
        if lg_case not in QR_LEGEND_CASE_ORDER:
            lg_case = "auto"
        lg_eff = str(raw_lg.get("effect", "none")).strip().lower().replace("-", "_")
        if lg_eff not in QR_LEGEND_EFFECT_ORDER:
            lg_eff = "none"
        if lg_mode != "full" or lg_pos != "center" or lg_case != "auto" or lg_eff != "none":
            p0 = (_idx_or_zero(QR_LEGEND_MODE_ORDER, lg_mode) & 0x07) | (
                (_idx_or_zero(QR_LEGEND_POS_ORDER, lg_pos) & 0x03) << 3
            )
            p1 = (_idx_or_zero(QR_LEGEND_CASE_ORDER, lg_case) & 0x03) | (
                (_idx_or_zero(QR_LEGEND_EFFECT_ORDER, lg_eff) & 0x07) << 2
            )
            entries.append((0x03, bytes([p0, p1])))

    popup_raw = str(t.get("popupShape", "default")).strip().lower().replace("-", "_")
    popup_shape = "follow_keycap" if popup_raw in ("follow_keycap", "keycap", "matched") else "default"
    rel_sound = _as_bool(t.get("releaseSoundEnabled"), True)
    if popup_shape != "default" or not rel_sound:
        p_idx = _idx_or_zero(QR_POPUP_SHAPE_ORDER, popup_shape) & 0x07
        muted_bit = 0x10 if not rel_sound else 0
        entries.append((0x04, bytes([p_idx | muted_bit])))

    return entries


def _build_v2_vector_ext_bytes(t: Dict[str, Any], raw_accents_dict: Optional[Dict[str, Any]]) -> bytes:
    colors_c = t.get("colors") if isinstance(t.get("colors"), dict) else {}
    dark_c = t.get("darkColors") if isinstance(t.get("darkColors"), dict) else None
    has_colors_bottom = _has_bottom_gradient(colors_c)
    has_dark_bottom = _has_bottom_gradient(dark_c)

    shadow_style = str(t.get("shadowStyle", "hard_rim")).strip().lower()
    aspect_mode = str(t.get("aspectMode", "meet")).strip().lower()
    shader_effect = str(t.get("shaderEffect", "none")).strip().lower()
    s_pitch = _safe_float(t.get("soundPitch"), 1.0, 0.5, 2.0)
    s_bright = _safe_float(t.get("soundBrightness"), 1.0, 0.5, 2.0)
    has_style_audio = (
        (shadow_style in QR_SHADOW_STYLE_ORDER and shadow_style != "hard_rim")
        or (aspect_mode in QR_ASPECT_MODE_ORDER and aspect_mode != "meet")
        or (shader_effect in QR_SHADER_EFFECT_ORDER and shader_effect != "none")
        or abs(s_pitch - 1.0) > 0.005
        or abs(s_bright - 1.0) > 0.005
    )

    sticker_col = _parse_argb32(t.get("stickerColor"))
    seen_targets = set()
    clean_targets: List[str] = []
    for raw_t in (t.get("stickerTargets") or []):
        ct = re.sub(r"[^a-z0-9_]", "", str(raw_t).strip().lower())[:16]
        if ct and ct not in seen_targets:
            seen_targets.add(ct)
            clean_targets.append(ct)
            if len(clean_targets) >= MAX_KEY_OVERRIDES:
                break
    has_sticker_v2 = sticker_col != 0 or len(clean_targets) > 0

    bd_layers = _sanitize_svg_layer_list(t.get("backdropLayers"), 4, 640, 72)
    sp_layers = _sanitize_svg_layer_list(t.get("spaceBarLayers"), 5, 640, 72)
    ent_layers = _sanitize_svg_layer_list(t.get("enterKeyLayers"), 4, 480, 56)
    ovh_layers = _sanitize_svg_layer_list(t.get("topOverhangLayers"), 4, 640, 72)

    accent_v2_list: List[Tuple[str, Dict[str, Any]]] = []
    if isinstance(raw_accents_dict, dict):
        for ak, av in list(raw_accents_dict.items())[:MAX_KEY_OVERRIDES]:
            ck = re.sub(r"[^a-z0-9_]", "", str(ak).strip().lower())[:16]
            if not ck or not isinstance(av, dict) or _parse_argb32(av.get("bg")) == 0:
                continue
            bg_b = _parse_argb32(av.get("bgBottom"))
            brd = _parse_argb32(av.get("border"))
            shd = _parse_argb32(av.get("shadow"))
            sub_fg = _parse_argb32(av.get("subFg"))
            c_lbl = re.sub(r"<[^>]*>", "", str(av.get("cornerLabel") or "")).strip()[:4]
            icons = _sanitize_svg_layer_list(av.get("iconLayers"), 3, 320, 48)
            rep_leg = _as_bool(av.get("iconReplaceLegend"), True)
            if bg_b != 0 or brd != 0 or shd != 0 or sub_fg != 0 or c_lbl or icons or (not rep_leg):
                accent_v2_list.append((ck, {
                    "bgBottom": bg_b,
                    "border": brd,
                    "shadow": shd,
                    "subFg": sub_fg,
                    "cornerLabel": c_lbl,
                    "iconLayers": icons,
                    "iconReplaceLegend": rep_leg,
                }))

    kb_ratio = _safe_float(t.get("keyBaseHeightRatio"), 1.0, 0.45, 1.0)
    ov_top_dp = _safe_float(t.get("keyArtOverflowTopDp"), 0.0, 0.0, 10.0)
    c_align_raw = str(t.get("cornerLabelAlign") or "top_start").strip().lower()
    c_align = c_align_raw if c_align_raw in QR_CORNER_ALIGN_ORDER else "top_start"
    c_fg_raw = _parse_argb32(t.get("cornerLabelFg"))
    c_fg = (0xFF000000 | (c_fg_raw & 0xFFFFFF)) if c_fg_raw != 0 else 0
    c_out_col = _parse_argb32(t.get("cornerLabelOutlineColor"))
    c_out_w = _safe_float(t.get("cornerLabelOutlineWidthDp"), 0.0, 0.0, 3.5)
    auto_c_leg = _as_bool(t.get("autoCornerLegend"), False)
    has_key_art_v2 = (
        abs(kb_ratio - 1.0) > 0.005
        or ov_top_dp > 0.05
        or c_align != "top_start"
        or c_fg != 0
        or c_out_col != 0
        or c_out_w > 0.05
        or auto_c_leg
    )

    key_font_scale = _safe_float(t.get("keyFontScale"), 1.0, 0.80, 1.25)
    sub_font_scale = _safe_float(t.get("subFontScale"), 1.0, 0.80, 1.25)
    clean_dyn_slots: List[Dict[str, Any]] = []
    if isinstance(t.get("dynamicSlots"), list):
        for ds in t["dynamicSlots"][:MAX_DYNAMIC_SLOTS]:
            if not isinstance(ds, dict):
                continue
            raw_t = str(ds.get("target", "space_bar")).strip().lower().replace("-", "_")
            norm_t = {
                "space": "space_bar", "spacebar": "space_bar", "space_bar": "space_bar",
                "overhang": "top_overhang", "top_overhang": "top_overhang",
                "enter": "enter", "enter_key": "enter",
                "backdrop": "backdrop", "canvas": "backdrop",
            }.get(raw_t, "space_bar")
            raw_k = str(ds.get("kind", "weekday_progress")).strip().lower().replace("-", "_")
            norm_k = raw_k if raw_k in QR_DYNAMIC_KIND_ORDER else "weekday_progress"
            def_shape = "bar" if (norm_k == "month_progress" and "shape" not in ds) else "dot"
            raw_s = str(ds.get("shape", def_shape)).strip().lower().replace("-", "_")
            norm_s = raw_s if raw_s in QR_DYNAMIC_SHAPE_ORDER else "dot"
            act_p, _ = sanitize_svg_path(ds.get("activePath"), 220, 24)
            inact_p, _ = sanitize_svg_path(ds.get("inactivePath"), 220, 24)
            if norm_s == "custom" and not act_p:
                norm_s = "dot"
            raw_cnt = _safe_int(ds.get("count"), 0 if norm_k == "month_progress" else 7, 0, 31)
            cnt = (0 if raw_cnt <= 1 else max(2, min(14, raw_cnt))) if norm_k == "month_progress" else max(2, min(14, raw_cnt))
            max_canvas = {"top_overhang": 360.0, "space_bar": 280.0, "backdrop": 100.0}.get(norm_t, 64.0)
            bw = _safe_float(ds.get("width"), 0.0, 0.0, max_canvas)
            bh = _safe_float(ds.get("height"), 0.0, 0.0, max_canvas)
            has_box = bw > 0.05 and bh > 0.05
            clean_dyn_slots.append({
                "target": norm_t,
                "kind": norm_k,
                "count": cnt,
                "startMonday": _as_bool(ds.get("startMonday"), True),
                "shape": norm_s,
                "activeColor": _parse_argb32(ds.get("activeColor")),
                "inactiveColor": _parse_argb32(ds.get("inactiveColor")),
                "todayColor": _parse_argb32(ds.get("todayColor")),
                "inactiveAlpha": _safe_float(ds.get("inactiveAlpha"), 0.28, 0.08, 0.90),
                "strokeWidth": _safe_float(ds.get("strokeWidth"), 1.5, 0.4, 6.0),
                "x": _safe_float(ds.get("x"), 0.0, 0.0, max_canvas) if has_box else 0.0,
                "y": _safe_float(ds.get("y"), 0.0, 0.0, max_canvas) if has_box else 0.0,
                "width": max(4.0, bw) if has_box else 0.0,
                "height": max(2.0, bh) if has_box else 0.0,
                "activePath": act_p,
                "inactivePath": inact_p,
                "replaceStaticLayers": _as_bool(ds.get("replaceStaticLayers"), True),
            })
    has_typo_dyn_v2 = (
        abs(key_font_scale - 1.0) > 0.005
        or abs(sub_font_scale - 1.0) > 0.005
        or len(clean_dyn_slots) > 0
    )
    desktop_spec = _normalize_desktop_spec(t)
    tlv_entries = _build_tlv_v2_tail_entries(t)

    v2_flags = (
        (0x0001 if has_colors_bottom else 0)
        | (0x0002 if has_dark_bottom else 0)
        | (0x0004 if has_style_audio else 0)
        | (0x0008 if has_sticker_v2 else 0)
        | (0x0010 if bd_layers else 0)
        | (0x0020 if sp_layers else 0)
        | (0x0040 if ent_layers else 0)
        | (0x0080 if ovh_layers else 0)
        | (0x0100 if accent_v2_list else 0)
        | (0x0200 if has_key_art_v2 else 0)
        | (0x0400 if has_typo_dyn_v2 else 0)
        | (0x0800 if desktop_spec is not None else 0)
        | (0x8000 if tlv_entries else 0)
    )
    if v2_flags == 0:
        return b""

    ext = bytearray()
    ext.extend(struct.pack(">H", v2_flags))
    if has_colors_bottom:
        _pack_bottom_gradients(ext, colors_c)
    if has_dark_bottom and dark_c is not None:
        _pack_bottom_gradients(ext, dark_c)
    if has_style_audio:
        style_bits = (
            (_idx_or_zero(QR_SHADOW_STYLE_ORDER, shadow_style) & 0x03)
            | ((_idx_or_zero(QR_ASPECT_MODE_ORDER, aspect_mode) & 0x03) << 2)
            | ((_idx_or_zero(QR_SHADER_EFFECT_ORDER, shader_effect) & 0x07) << 4)
        )
        ext.append(style_bits)
        ext.append(max(25, min(85, int(round((max(0.75, min(1.35, s_pitch)) - 0.50) * 100.0)))))
        ext.append(max(10, min(90, int(round((max(0.60, min(1.40, s_bright)) - 0.50) * 100.0)))))
    if has_sticker_v2:
        ext.append(1 if sticker_col != 0 else 0)
        if sticker_col != 0:
            ext.extend(struct.pack(">I", sticker_col & 0xFFFFFFFF))
        ext.append(len(clean_targets))
        for ct in clean_targets:
            _pack_u8_utf8(ext, ct, 16)
    if bd_layers:
        _pack_svg_layers(ext, bd_layers)
    if sp_layers:
        _pack_svg_layers(ext, sp_layers)
    if ent_layers:
        _pack_svg_layers(ext, ent_layers)
    if ovh_layers:
        _pack_svg_layers(ext, ovh_layers)
    if accent_v2_list:
        ext.append(len(accent_v2_list))
        for ck, ov in accent_v2_list:
            _pack_u8_utf8(ext, ck, 16)
            ov_mask = (
                (0x01 if ov["bgBottom"] != 0 else 0)
                | (0x02 if ov["border"] != 0 else 0)
                | (0x04 if ov["shadow"] != 0 else 0)
                | (0x08 if ov["subFg"] != 0 else 0)
                | (0x10 if ov["cornerLabel"] else 0)
                | (0x20 if ov["iconLayers"] else 0)
                | (0x40 if not ov["iconReplaceLegend"] else 0)
            )
            ext.append(ov_mask)
            if ov_mask & 0x01:
                ext.extend(struct.pack(">I", ov["bgBottom"] & 0xFFFFFFFF))
            if ov_mask & 0x02:
                ext.extend(struct.pack(">I", ov["border"] & 0xFFFFFFFF))
            if ov_mask & 0x04:
                ext.extend(struct.pack(">I", ov["shadow"] & 0xFFFFFFFF))
            if ov_mask & 0x08:
                ext.extend(struct.pack(">I", ov["subFg"] & 0xFFFFFFFF))
            if ov_mask & 0x10:
                _pack_u8_utf8(ext, ov["cornerLabel"], 4)
            if ov_mask & 0x20:
                _pack_svg_layers(ext, ov["iconLayers"])
    if has_key_art_v2:
        ext.append(max(10, min(120, int(round((kb_ratio - 0.40) * 200.0)))))
        ext.append(max(0, min(200, int(round(ov_top_dp * 20.0)))))
        corner_bits = (
            (_idx_or_zero(QR_CORNER_ALIGN_ORDER, c_align) & 0x03)
            | (0x04 if auto_c_leg else 0)
            | (0x08 if c_fg != 0 else 0)
            | (0x10 if c_out_col != 0 else 0)
        )
        ext.append(corner_bits)
        ext.append(max(0, min(140, int(round(c_out_w * 40.0)))))
        if c_fg != 0:
            ext.extend(struct.pack(">I", c_fg & 0xFFFFFFFF))
        if c_out_col != 0:
            ext.extend(struct.pack(">I", c_out_col & 0xFFFFFFFF))
    if has_typo_dyn_v2:
        ext.append(max(60, min(150, int(round((key_font_scale - 0.50) * 200.0)))))
        ext.append(max(60, min(150, int(round((sub_font_scale - 0.50) * 200.0)))))
        ext.append(len(clean_dyn_slots))
        for ds in clean_dyn_slots:
            hdr_bits = (
                (_idx_or_zero(QR_DYNAMIC_TARGET_ORDER, ds["target"]) & 0x03)
                | ((_idx_or_zero(QR_DYNAMIC_KIND_ORDER, ds["kind"]) & 0x03) << 2)
                | (0x10 if ds["startMonday"] else 0)
                | (0x20 if ds["replaceStaticLayers"] else 0)
            )
            ext.append(hdr_bits)
            shape_and_cnt = (_idx_or_zero(QR_DYNAMIC_SHAPE_ORDER, ds["shape"]) & 0x07) | ((ds["count"] & 0x1F) << 3)
            ext.append(shape_and_cnt)
            has_box = ds["width"] > 0.05 and ds["height"] > 0.05
            opt_mask = (
                (0x01 if ds["activeColor"] != 0 else 0)
                | (0x02 if ds["inactiveColor"] != 0 else 0)
                | (0x04 if has_box else 0)
                | (0x08 if ds["activePath"] else 0)
                | (0x10 if ds["inactivePath"] else 0)
                | (0x20 if ds["todayColor"] != 0 else 0)
            )
            ext.append(opt_mask)
            ext.append(max(16, min(180, int(round(ds["inactiveAlpha"] * 200.0)))))
            ext.append(max(8, min(120, int(round(ds["strokeWidth"] * 20.0)))))
            if opt_mask & 0x01:
                ext.extend(struct.pack(">I", ds["activeColor"] & 0xFFFFFFFF))
            if opt_mask & 0x02:
                ext.extend(struct.pack(">I", ds["inactiveColor"] & 0xFFFFFFFF))
            if opt_mask & 0x04:
                for bv in (ds["x"], ds["y"], ds["width"], ds["height"]):
                    ext.extend(struct.pack(">H", max(0, min(3600, int(round(bv * 10.0))))))
            if opt_mask & 0x08:
                _pack_u16_utf8(ext, ds["activePath"], 220)
            if opt_mask & 0x10:
                _pack_u16_utf8(ext, ds["inactivePath"], 220)
            if opt_mask & 0x20:
                ext.extend(struct.pack(">I", ds["todayColor"] & 0xFFFFFFFF))
    if desktop_spec is not None:
        mat_idx = _idx_or_zero(QR_DESKTOP_MATERIAL_ORDER, desktop_spec["backdropMaterial"])
        shd_idx = _idx_or_zero(QR_DESKTOP_SHADOW_ORDER, desktop_spec["shadowStyle"])
        idx_style = _idx_or_zero(QR_DESKTOP_INDEX_STYLE_ORDER, desktop_spec["indexNumberStyle"])
        badge_idx = _idx_or_zero(QR_DESKTOP_BADGE_ORDER, desktop_spec["badgePlacement"])
        hide_val = desktop_spec["hidePreeditHeader"]
        hide_bits = 0 if hide_val is None else (2 if hide_val else 1)
        packed0 = (
            (mat_idx & 0x03)
            | ((shd_idx & 0x03) << 2)
            | ((idx_style & 0x03) << 4)
            | ((badge_idx & 0x03) << 6)
        )
        ext.append(packed0)
        d_opt = (
            (0x01 if not desktop_spec["showHeaderDivider"] else 0)
            | (0x02 if desktop_spec["highlightCornerDp"] >= 0.0 else 0)
            | (0x04 if desktop_spec["highlightBgBottom"] != 0 else 0)
            | (0x08 if desktop_spec["indexColor"] != 0 else 0)
            | (0x10 if desktop_spec["commentColor"] != 0 else 0)
            | (0x20 if desktop_spec["fontFamily"] else 0)
            | ((hide_bits & 0x03) << 6)
        )
        ext.append(d_opt)
        ext.append(max(110, min(200, _round_half_up(max(0.55, min(1.0, desktop_spec["panelOpacity"])) * 200.0))))
        ext.append(max(40, min(240, _round_half_up(max(4.0, min(24.0, desktop_spec["paddingH"])) * 10.0))))
        ext.append(max(40, min(200, _round_half_up(max(4.0, min(20.0, desktop_spec["paddingV"])) * 10.0))))
        ext.append(max(20, min(160, _round_half_up(max(2.0, min(16.0, desktop_spec["itemSpacing"])) * 10.0))))
        ext.append(max(10, min(200, _round_half_up(max(0.05, min(1.0, desktop_spec["backdropImageAlpha"])) * 200.0))))
        if d_opt & 0x02:
            ext.append(max(0, min(200, _round_half_up(max(0.0, min(20.0, desktop_spec["highlightCornerDp"])) * 10.0))))
        if d_opt & 0x04:
            ext.extend(struct.pack(">I", desktop_spec["highlightBgBottom"] & 0xFFFFFFFF))
        if d_opt & 0x08:
            ext.extend(struct.pack(">I", desktop_spec["indexColor"] & 0xFFFFFFFF))
        if d_opt & 0x10:
            ext.extend(struct.pack(">I", desktop_spec["commentColor"] & 0xFFFFFFFF))
        if d_opt & 0x20:
            _pack_u8_utf8(ext, desktop_spec["fontFamily"], 48)
    if tlv_entries:
        capped_tlv = tlv_entries[:32]
        ext.append(len(capped_tlv))
        for tag_id, payload_b in capped_tlv:
            ext.append(tag_id & 0xFF)
            p_slice = payload_b[:255]
            ext.append(len(p_slice))
            ext.extend(p_slice)
    return bytes(ext)


def encode_tfpack_qr_token(id_or_url: str, sha256_hex: str) -> str:
    clean_sha = re.sub(r"[^0-9a-f]", "", sha256_hex.strip().lower())[:16]
    return f"TFPACK:{id_or_url.strip()}#{clean_sha}"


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
    pat_kind = str(t.get("backdropPattern", "none")).strip().lower()
    clean_sticker_path, _ = sanitize_svg_path(t.get("customStickerPath"), 280, 36)
    clean_backdrop_path, _ = sanitize_svg_path(t.get("customBackdropPath"), 640, 72)
    raw_sp_label = re.sub(r"<[^>]*>", "", str(t.get("spaceBarLabel") or "").replace("\r\n", "\n").replace("\r", "\n"))
    sp_lines = [ln.strip() for ln in raw_sp_label.split("\n")]
    while sp_lines and not sp_lines[0]:
        sp_lines.pop(0)
    while sp_lines and not sp_lines[-1]:
        sp_lines.pop()
    clean_sp_label = "\n".join(sp_lines[:3])[:140]
    clean_sp_ticker = re.sub(r"<[^>]*>", "", str(t.get("spaceBarTicker") or "")).strip()[:32]
    hide_sp_text = _as_bool(t.get("hideSpaceBarText"), False)
    sp_max_lines = _safe_int(t.get("spaceBarMaxLines"), 1, 1, 3)
    sp_font_sp = _safe_float(t.get("spaceBarFontSizeSp"), 0.0, 0.0, 32.0)
    has_sp_ext = bool(clean_sp_label or clean_sp_ticker or hide_sp_text or sp_font_sp > 0.0 or sp_max_lines > 1)
    clean_accents: List[Tuple[str, int, int]] = []
    if isinstance(t.get("keyAccents"), dict):
        for ak, av in list(t["keyAccents"].items())[:MAX_KEY_OVERRIDES]:
            ck = re.sub(r"[^a-z0-9_]", "", str(ak).strip().lower())[:16]
            if not ck:
                continue
            bg_u = _parse_argb32(av if isinstance(av, str) else (av.get("bg") if isinstance(av, dict) else None))
            fg_u = _parse_argb32(av.get("fg") if isinstance(av, dict) else None)
            if bg_u != 0:
                clean_accents.append((ck, 0xFF000000 | (bg_u & 0xFFFFFF), (0xFF000000 | (fg_u & 0xFFFFFF)) if fg_u != 0 else 0))

    v2_ext_bytes = _build_v2_vector_ext_bytes(t, t.get("keyAccents") if isinstance(t.get("keyAccents"), dict) else None)
    has_backdrop = (pat_kind in QR_BACKDROP_ORDER and pat_kind != "none") or bool(clean_backdrop_path)
    has_universal_ext = bool(clean_sticker_path or clean_backdrop_path or has_sp_ext or clean_accents)
    flags = (
        (0x01 if _as_bool(t.get("isFreeTier"), False) else 0)
        | (0x02 if dark_c else 0)
        | (0x04 if p_col != 0 else 0)
        | (0x08 if rules else 0)
        | (0x10 if has_backdrop else 0)
        | (0x20 if has_universal_ext else 0)
        | (0x40 if v2_ext_bytes else 0)
    )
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
    buf.append(max(0, min(200, int(round(_safe_float(t.get("badgeAlpha"), 0.85, 0.0, 1.0) * 200.0)))))
    buf.append(max(0, min(200, int(round(_safe_float(t.get("keyCapAlpha"), 1.0, 0.0, 1.0) * 200.0)))))
    buf.append(max(0, min(200, int(round(_safe_float(t.get("wallpaperDimAlpha"), 0.35, 0.0, 1.0) * 200.0)))))
    buf.append(max(0, min(250, int(round(_safe_float(t.get("hapticScale"), 1.0, 0.0, 2.5) * 100.0)))))
    buf.append(_safe_int(t.get("maxParticles"), 36, 0, 120))

    if p_col != 0:
        buf.extend(struct.pack(">I", p_col & 0xFFFFFFFF))
    if rules:
        buf.append(len(rules))
        for rk, rv in rules:
            _pack_u8_utf8(buf, rk, 64)
            _pack_u8_utf8(buf, rv, 64)
    if has_backdrop:
        buf.append(_idx_or_zero(QR_BACKDROP_ORDER, pat_kind))
        buf.append(max(0, min(200, int(round(_safe_float(t.get("backdropPatternAlpha"), 0.22, 0.0, 1.0) * 200.0)))))
        pat_col = _parse_argb32(t.get("backdropPatternColor"))
        buf.append(1 if pat_col != 0 else 0)
        if pat_col != 0:
            buf.extend(struct.pack(">I", pat_col & 0xFFFFFFFF))
    if has_universal_ext:
        ext_flags = (
            (0x01 if clean_sticker_path else 0)
            | (0x02 if clean_backdrop_path else 0)
            | (0x04 if has_sp_ext else 0)
            | (0x08 if clean_accents else 0)
        )
        buf.append(ext_flags)
        if ext_flags & 0x01:
            _pack_u16_utf8(buf, clean_sticker_path, 280)
            buf.append(1 if _as_bool(t.get("customStickerFill"), False) else 0)
        if ext_flags & 0x02:
            _pack_u16_utf8(buf, clean_backdrop_path, 640)
            mode_bits = (1 if str(t.get("customBackdropMode", "tile")).strip().lower() == "cover" else 0) | (
                2 if _as_bool(t.get("customBackdropFill"), False) else 0
            )
            buf.append(mode_bits)
        if ext_flags & 0x04:
            _pack_u8_utf8(buf, clean_sp_label, 140)
            _pack_u8_utf8(buf, clean_sp_ticker, 14)
            sp_style = (0x80 if hide_sp_text else 0) | (sp_max_lines & 0x07)
            buf.append(sp_style)
            sp_font_byte = 0 if sp_font_sp <= 0.0 else max(75, min(160, int(round(max(7.5, min(16.0, sp_font_sp)) * 10.0))))
            buf.append(sp_font_byte)
        if ext_flags & 0x08:
            buf.append(len(clean_accents))
            for ak, bg_u, fg_u in clean_accents:
                _pack_u8_utf8(buf, ak, 16)
                buf.extend(struct.pack(">I", bg_u & 0xFFFFFFFF))
                buf.append(1 if fg_u != 0 else 0)
                if fg_u != 0:
                    buf.extend(struct.pack(">I", fg_u & 0xFFFFFFFF))

    _pack_color_tokens(buf, t.get("colors") or {})
    if dark_c:
        _pack_color_tokens(buf, dark_c)
    if v2_ext_bytes:
        buf.extend(v2_ext_bytes)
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
            kf = (0x01 if _as_bool(k.get("isAccent"), False) else 0) | (0x02 if has_lbl else 0) | (0x04 if swp else 0) | (0x08 if lng else 0) | (0x10 if kid else 0)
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
                kf = (0x01 if _as_bool(k.get("isAccent"), False) else 0) | (0x02 if has_lbl else 0) | (0x04 if swp else 0) | (0x08 if lng else 0)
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


# Minimal zero-dependency QR Code Alphanumeric matrix builder (ISO/IEC 18004 ECC Level L, v1..v40)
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

# ISO/IEC 18004 ECC Level L tables for Versions 1..40 (up to 4,296 Alphanumeric chars)
_ECC_PER_BLOCK_L = [
    0, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28,
    28, 28, 28, 30, 30, 26, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30,
]
_NUM_BLOCKS_L = [
    0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7,
    8, 8, 9, 9, 10, 12, 12, 12, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 24, 25,
]


def _qr_version_params_l(ver: int) -> Tuple[int, int, int, int, int, int, List[int]]:
    size = ver * 4 + 17
    raw_mods = (16 * ver + 128) * ver + 64
    if ver == 1:
        align: List[int] = []
    else:
        num_align = ver // 7 + 2
        raw_mods -= (25 * num_align - 10) * num_align - 55
        step = 26 if ver == 32 else ((ver * 4 + num_align * 2 + 1) // (num_align * 2 - 2)) * 2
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
    is_alnum = all(ch in _QR_ALNUM for ch in alnum_text)
    raw_utf8 = alnum_text.encode("utf-8")
    txt = alnum_text.upper()
    n = len(txt) if is_alnum else len(raw_utf8)
    ver = 0
    for v in range(1, len(_ECC_PER_BLOCK_L)):
        if is_alnum:
            cc_bits = 9 if v <= 9 else (11 if v <= 26 else 13)
            data_bits = 4 + cc_bits + (n // 2) * 11 + (6 if n % 2 else 0)
        else:
            cc_bits = 8 if v <= 9 else 16
            data_bits = 4 + cc_bits + n * 8
        if data_bits <= _qr_version_params_l(v)[0] * 8:
            ver = v
            break
    if ver == 0:
        raise ValueError(f"QR text too long ({n} units)")

    total_cw, ec_len, g1_b, g1_cw, g2_b, g2_cw, align = _qr_version_params_l(ver)
    bits: List[int] = []

    def push(val: int, count: int) -> None:
        for i in range(count - 1, -1, -1):
            bits.append((val >> i) & 1)

    if is_alnum:
        push(0b0010, 4)
        push(n, 9 if ver <= 9 else (11 if ver <= 26 else 13))
        for i in range(0, n - 1, 2):
            push(_QR_ALNUM.index(txt[i]) * 45 + _QR_ALNUM.index(txt[i + 1]), 11)
        if n % 2 == 1:
            push(_QR_ALNUM.index(txt[-1]), 6)
    else:
        push(0b0100, 4)
        push(n, 8 if ver <= 9 else 16)
        for b in raw_utf8:
            push(b, 8)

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
    eff_px = max(box_px, total * 5)
    rects = [f'<rect width="{total}" height="{total}" fill="#FFFFFF"/>']
    for r, row in enumerate(mat):
        for c, v in enumerate(row):
            if v:
                rects.append(f'<rect x="{c + quiet}" y="{r + quiet}" width="1" height="1" fill="#000000"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{eff_px}" height="{eff_px}" viewBox="0 0 {total} {total}" shape-rendering="crispEdges">{"".join(rects)}</svg>'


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


def render_backdrop_pattern_svg(
    pat_kind: str,
    ox: float,
    oy: float,
    kw: float,
    kh: float,
    clip_id: str,
    pri_col: str,
    sec_col: str,
    alpha: float,
    custom_path: str = "",
    custom_mode: str = "tile",
    custom_fill: bool = False,
) -> str:
    clean_custom, _ = sanitize_svg_path(custom_path, 640, 72)
    if not clean_custom and pat_kind == "none":
        return ""
    a1 = max(0.04, min(0.65, alpha))
    a2 = max(0.04, min(0.55, alpha * 0.82))
    elems: List[str] = []
    if clean_custom:
        if str(custom_mode).strip().lower() == "cover":
            sx, sy = kw / 100.0, kh / 60.0
            paint = f'fill="{pri_col}"' if custom_fill else f'fill="none" stroke="{pri_col}" stroke-width="1.15"'
            elems.append(
                f'<g transform="translate({ox:.1f},{oy:.1f}) scale({sx:.3f},{sy:.3f})" opacity="{a1:.2f}"><path d="{html.escape(clean_custom)}" {paint}/></g>'
            )
        else:
            cell = 36.0
            sc = cell / 32.0
            cols = min(16, int(kw / cell) + 2)
            rows = min(10, int(kh / cell) + 2)
            for r in range(rows):
                for c_idx in range(cols):
                    col = pri_col if (r + c_idx) % 2 == 0 else sec_col
                    op = a1 if (r + c_idx) % 2 == 0 else a2
                    paint = f'fill="{col}"' if custom_fill else f'fill="none" stroke="{col}" stroke-width="1.25"'
                    tx, ty = ox + c_idx * cell, oy + r * cell
                    elems.append(
                        f'<g transform="translate({tx:.1f},{ty:.1f}) scale({sc:.3f},{sc:.3f})" opacity="{op:.2f}"><path d="{html.escape(clean_custom)}" {paint}/></g>'
                    )
        return f'<g clip-path="url(#{clip_id})">{"".join(elems)}</g>'

    if pat_kind == "zonai_rings":
        c1x, c1y = ox + kw * 0.16, oy + kh * 0.82
        for idx, r in enumerate([kh * 0.24, kh * 0.42, kh * 0.62, kh * 0.84]):
            if idx % 2 == 0:
                elems.append(f'<circle cx="{c1x:.1f}" cy="{c1y:.1f}" r="{r:.1f}" fill="none" stroke="{pri_col}" stroke-width="1.2" opacity="{a1:.2f}"/>')
                rr = r + 3.5
                elems.append(
                    f'<path d="M {c1x + rr * 0.26:.1f} {c1y - rr * 0.96:.1f} A {rr:.1f} {rr:.1f} 0 0 1 {c1x + rr * 0.94:.1f} {c1y + rr * 0.34:.1f}" '
                    f'fill="none" stroke="{sec_col}" stroke-width="2.0" opacity="{a2:.2f}"/>'
                )
            else:
                elems.append(f'<circle cx="{c1x:.1f}" cy="{c1y:.1f}" r="{r:.1f}" fill="none" stroke="{sec_col}" stroke-width="1.15" stroke-dasharray="5,3.5" opacity="{a2:.2f}"/>')
        c2x, c2y = ox + kw * 0.86, oy + kh * 0.18
        for idx, r in enumerate([kh * 0.28, kh * 0.50, kh * 0.74]):
            col = sec_col if idx == 1 else pri_col
            sw = 1.9 if idx == 0 else 1.15
            elems.append(
                f'<path d="M {c2x - r * 0.09:.1f} {c2y + r * 0.99:.1f} A {r:.1f} {r:.1f} 0 0 1 {c2x - r * 0.82:.1f} {c2y - r * 0.57:.1f}" '
                f'fill="none" stroke="{col}" stroke-width="{sw}" opacity="{a1:.2f}"/>'
            )
        elems.append(f'<line x1="{c1x:.1f}" y1="{c1y:.1f}" x2="{c2x:.1f}" y2="{c2y:.1f}" stroke="{pri_col}" stroke-width="1.0" stroke-dasharray="4,4" opacity="{a1 * 0.65:.2f}"/>')
        for nx, ny in [(c1x, c1y), (ox + kw * 0.52, oy + kh * 0.48), (c2x, c2y)]:
            dr = 4.6
            elems.append(
                f'<polygon points="{nx:.1f},{ny - dr:.1f} {nx + dr:.1f},{ny:.1f} {nx:.1f},{ny + dr:.1f} {nx - dr:.1f},{ny:.1f}" '
                f'fill="none" stroke="{sec_col}" stroke-width="1.2" opacity="{a2:.2f}"/>'
            )
    elif pat_kind == "mecha_hex":
        x = ox - kh
        while x < ox + kw + kh:
            elems.append(f'<line x1="{x:.1f}" y1="{oy + kh:.1f}" x2="{x + kh * 0.65:.1f}" y2="{oy:.1f}" stroke="{pri_col}" stroke-width="1.0" opacity="{a1:.2f}"/>')
            x += 28.0
        elems.append(f'<line x1="{ox:.1f}" y1="{oy + kh * 0.22:.1f}" x2="{ox + kw:.1f}" y2="{oy + kh * 0.22:.1f}" stroke="{sec_col}" stroke-width="1.4" opacity="{a2:.2f}"/>')
    elif pat_kind == "dot_matrix":
        y = oy + 6.0
        while y < oy + kh:
            x = ox + 6.0
            while x < ox + kw:
                elems.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.2" fill="{pri_col}" opacity="{a1:.2f}"/>')
                x += 12.0
            y += 12.0
    elif pat_kind == "ink_waves":
        for row in range(4):
            by = oy + kh * (0.24 + row * 0.22)
            ww = kw / 3.0
            col = pri_col if row % 2 == 0 else sec_col
            d = f"M {ox:.1f} {by:.1f} " + " ".join(
                f"C {ox + i*ww + ww*0.35:.1f} {by - 12:.1f}, {ox + i*ww + ww*0.65:.1f} {by + 12:.1f}, {ox + (i+1)*ww:.1f} {by:.1f}"
                for i in range(3)
            )
            elems.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.2" opacity="{a1:.2f}"/>')
    elif pat_kind == "star_constellation":
        pts = [(ox + kw * 0.12, oy + kh * 0.24), (ox + kw * 0.28, oy + kh * 0.62), (ox + kw * 0.48, oy + kh * 0.30), (ox + kw * 0.68, oy + kh * 0.72), (ox + kw * 0.88, oy + kh * 0.28)]
        for i in range(len(pts) - 1):
            elems.append(f'<line x1="{pts[i][0]:.1f}" y1="{pts[i][1]:.1f}" x2="{pts[i+1][0]:.1f}" y2="{pts[i+1][1]:.1f}" stroke="{pri_col}" stroke-width="1.0" opacity="{a1:.2f}"/>')
        for px, py in pts:
            elems.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.4" fill="{sec_col}" opacity="{a2:.2f}"/>')
    elif pat_kind == "comic_slash":
        orig_x, orig_y = ox + kw * 0.12, oy + kh * 0.92
        for i in range(7):
            ang = (-12.0 - i * 13.0) * (math.pi / 180.0)
            ln = kw * 1.25
            ex, ey = orig_x + math.cos(ang) * ln, orig_y + math.sin(ang) * ln
            col = pri_col if i % 2 == 0 else sec_col
            sw = 2.1 if i % 3 == 0 else 1.1
            elems.append(f'<line x1="{orig_x:.1f}" y1="{orig_y:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{col}" stroke-width="{sw}" opacity="{a1:.2f}"/>')
    elif pat_kind == "argyle_plaid":
        step = 34.0
        x = ox - kh
        while x < ox + kw + kh:
            elems.append(f'<line x1="{x:.1f}" y1="{oy:.1f}" x2="{x + kh:.1f}" y2="{oy + kh:.1f}" stroke="{pri_col}" stroke-width="1.0" opacity="{a1:.2f}"/>')
            elems.append(f'<line x1="{x + kh:.1f}" y1="{oy:.1f}" x2="{x:.1f}" y2="{oy + kh:.1f}" stroke="{sec_col}" stroke-width="1.0" stroke-dasharray="4,3" opacity="{a2:.2f}"/>')
            x += step
    elif pat_kind == "topo_contour":
        for idx in range(5):
            by = oy + kh * (0.16 + idx * 0.18)
            col = pri_col if idx % 2 == 0 else sec_col
            d = (
                f"M {ox:.1f} {by:.1f} "
                f"C {ox + kw*0.28:.1f} {by - 16 + idx*3:.1f}, {ox + kw*0.46:.1f} {by + 18 - idx*2:.1f}, {ox + kw*0.68:.1f} {by - 6:.1f} "
                f"S {ox + kw*0.88:.1f} {by + 12:.1f}, {ox + kw:.1f} {by - 4:.1f}"
            )
            elems.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.15" opacity="{a1:.2f}"/>')
    return f'<g clip-path="url(#{clip_id})">{"".join(elems)}</g>'


def _svg_color_and_alpha(hex_color: Optional[str], extra_alpha: float = 1.0, fallback: str = "#FFFFFF") -> Tuple[str, float]:
    """Converts Android `#RRGGBB` or `#AARRGGBB` to SVG-safe `#RRGGBB` + combined opacity."""
    rgba = parse_hex_rgb(hex_color) if isinstance(hex_color, str) and hex_color else None
    if rgba is None:
        rgba = parse_hex_rgb(fallback) or (255, 255, 255, 255)
    a, r, g, b = rgba
    combined_alpha = max(0.0, min(1.0, (a / 255.0) * float(extra_alpha)))
    return f"#{r:02X}{g:02X}{b:02X}", combined_alpha


def _safe_hex_color(val: Any, fallback: str) -> str:
    """Sanitizes any untrusted palette color value into a strict `#RRGGBB` hex string (SVG injection guard)."""
    rgb, _ = _svg_color_and_alpha(val if isinstance(val, str) else None, 1.0, fallback=fallback)
    return rgb


def _safe_opt_hex_color(val: Any) -> Optional[str]:
    """Sanitizes an optional palette color value into `#RRGGBB`, or None if absent/invalid."""
    if not isinstance(val, str) or parse_hex_rgb(val) is None:
        return None
    rgb, _ = _svg_color_and_alpha(val, 1.0)
    return rgb


def _safe_float(val: Any, default: float, lo: float, hi: float) -> float:
    """Parses and clamps numeric theme parameters safely without crashing on non-numeric unlinted input."""
    if val is None or isinstance(val, bool):
        return default
    try:
        parsed = float(val)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(parsed):
        return default
    return max(lo, min(hi, parsed))


def _safe_int(val: Any, default: int, lo: int, hi: int) -> int:
    if val is None or isinstance(val, bool):
        return default
    try:
        parsed = int(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, parsed))


def _normalize_svg_layers(raw_layers: Any, max_layers: int = 8, max_len: int = 640, max_cmds: int = 72) -> List[Dict[str, Any]]:
    if not isinstance(raw_layers, list):
        return []
    out: List[Dict[str, Any]] = []
    for item in raw_layers[:max_layers]:
        if not isinstance(item, dict):
            continue
        clean_path, _ = sanitize_svg_path(item.get("path"), max_len, max_cmds)
        if not clean_path:
            continue
        raw_col = item.get("color")
        col_str = str(raw_col).strip() if isinstance(raw_col, str) and parse_hex_rgb(raw_col) is not None else None
        fill = _as_bool(item.get("fill"), True)
        try:
            sw = float(item.get("strokeWidth", 1.5))
        except (TypeError, ValueError):
            sw = 1.5
        try:
            alpha = float(item.get("alpha", 1.0))
        except (TypeError, ValueError):
            alpha = 1.0
        out.append({
            "path": clean_path,
            "color": col_str,
            "fill": fill,
            "strokeWidth": max(0.2, min(12.0, sw)),
            "alpha": max(0.0, min(1.0, alpha)),
        })
    return out


def _render_vector_layers_svg(
    layers: List[Dict[str, Any]],
    ox: float,
    oy: float,
    box_w: float,
    box_h: float,
    vb_w: float,
    vb_h: float,
    fallback_color: str,
    aspect_mode: str = "meet",
    padding: float = 0.0,
    clip_id: Optional[str] = None,
    layer_id_attr: Optional[str] = None,
) -> str:
    """Matches Android `DrawScope.drawSvgVectorLayers` viewBox scaling and centering."""
    if not layers or box_w <= 0.0 or box_h <= 0.0 or vb_w <= 0.0 or vb_h <= 0.0:
        return ""
    avail_w = max(1.0, box_w - padding * 2.0)
    avail_h = max(1.0, box_h - padding * 2.0)
    raw_sx = avail_w / vb_w
    raw_sy = avail_h / vb_h
    am = str(aspect_mode or "meet").strip().lower()
    if am == "slice":
        s = max(raw_sx, raw_sy)
        sx, sy = s, s
    elif am == "stretch":
        sx, sy = raw_sx, raw_sy
    else:
        s = min(raw_sx, raw_sy)
        sx, sy = s, s
    tx = ox + padding + (avail_w - vb_w * sx) * 0.5
    ty = oy + padding + (avail_h - vb_h * sy) * 0.5
    path_elems: List[str] = []
    for layer in layers:
        col_hex, op = _svg_color_and_alpha(layer["color"], layer["alpha"], fallback=fallback_color)
        if op <= 0.005:
            continue
        if layer["fill"]:
            op_attr = f' fill-opacity="{op:.3f}"' if op < 0.995 else ""
            path_elems.append(f'<path d="{html.escape(layer["path"])}" fill="{col_hex}"{op_attr}/>')
        else:
            op_attr = f' stroke-opacity="{op:.3f}"' if op < 0.995 else ""
            path_elems.append(
                f'<path d="{html.escape(layer["path"])}" fill="none" stroke="{col_hex}" '
                f'stroke-width="{layer["strokeWidth"]:.2f}" stroke-linecap="round" stroke-linejoin="round"{op_attr}/>'
            )
    if not path_elems:
        return ""
    inner = f'<g transform="translate({tx:.2f},{ty:.2f}) scale({sx:.4f},{sy:.4f})">{"".join(path_elems)}</g>'
    attrs: List[str] = []
    if layer_id_attr:
        attrs.append(f'data-tf-layer="{html.escape(layer_id_attr)}"')
    if clip_id:
        attrs.append(f'clip-path="url(#{clip_id})"')
    if attrs:
        return f'<g {" ".join(attrs)}>{inner}</g>'
    return inner


def _render_backdrop_layers_svg(
    layers: List[Dict[str, Any]],
    ox: float,
    oy: float,
    kw: float,
    kh: float,
    clip_id: str,
    mode: str,
    aspect_mode: str,
    fallback_color: str,
) -> str:
    if not layers:
        return ""
    if str(mode or "tile").strip().lower() == "cover":
        return _render_vector_layers_svg(
            layers=layers,
            ox=ox,
            oy=oy,
            box_w=kw,
            box_h=kh,
            vb_w=100.0,
            vb_h=60.0,
            fallback_color=fallback_color,
            aspect_mode=aspect_mode,
            padding=0.0,
            clip_id=clip_id,
            layer_id_attr="backdropLayers",
        )
    # Tile 32x32 repeating multi-layer pattern across the keybed
    cell = 36.0
    sc = cell / 32.0
    cols = min(18, max(1, int(kw / cell) + 1))
    rows = min(10, max(1, int(kh / cell) + 1))
    path_parts: List[str] = []
    for layer in layers:
        col_hex, op = _svg_color_and_alpha(layer["color"], layer["alpha"], fallback=fallback_color)
        if op <= 0.005:
            continue
        if layer["fill"]:
            op_attr = f' fill-opacity="{op:.3f}"' if op < 0.995 else ""
            path_parts.append(f'<path d="{html.escape(layer["path"])}" fill="{col_hex}"{op_attr}/>')
        else:
            op_attr = f' stroke-opacity="{op:.3f}"' if op < 0.995 else ""
            path_parts.append(
                f'<path d="{html.escape(layer["path"])}" fill="none" stroke="{col_hex}" '
                f'stroke-width="{layer["strokeWidth"]:.2f}" stroke-linecap="round" stroke-linejoin="round"{op_attr}/>'
            )
    if not path_parts:
        return ""
    tile_inner = "".join(path_parts)
    tiles: List[str] = []
    for r in range(rows):
        for c_idx in range(cols):
            tiles.append(
                f'<g transform="translate({ox + c_idx * cell:.1f},{oy + r * cell:.1f}) scale({sc:.4f},{sc:.4f})">{tile_inner}</g>'
            )
    return f'<g data-tf-layer="backdropLayers" clip-path="url(#{clip_id})">{"".join(tiles)}</g>'


def render_stress_matrix_svg(
    theme: Dict[str, Any],
    layout: Optional[Dict[str, Any]] = None,
    qr_payload_override: Optional[str] = None,
) -> str:
    c = theme.get("colors") if isinstance(theme.get("colors"), dict) else {}
    dark_c = theme.get("darkColors") if isinstance(theme.get("darkColors"), dict) else None
    canvas_top = _safe_hex_color(c.get("keyboardCanvas"), "#141519")
    canvas_bot = _safe_hex_color(c.get("keyboardCanvasBottom"), canvas_top)
    cap_bg = _safe_hex_color(c.get("keyCapBg"), "#262830")
    sec_bg = _safe_hex_color(c.get("keyCapSecondaryBg"), "#31333E")
    acc_bg = _safe_hex_color(c.get("accentKeyBg"), "#10B981")
    acc_fg = _safe_hex_color(c.get("accentKeyText"), "#FFFFFF")
    border_col = _safe_hex_color(c.get("keyBorder"), "#383A46")
    txt_pri = _safe_hex_color(c.get("keyTextPrimary"), "#F4F4F6")
    txt_mut = _safe_hex_color(c.get("keyTextMuted"), "#9A9AA2")
    card_bg = _safe_hex_color(c.get("cardElevatedBg"), cap_bg)
    halo_col = _safe_hex_color(c.get("pulseHaloColor"), acc_bg)

    shape_kind = str(theme.get("shapeKind", "rounded")).lower()
    aspect_mode = str(theme.get("aspectMode", "meet")).strip().lower()
    sticker_kind = str(theme.get("cornerSticker", "none")).lower()
    custom_sticker_path, _ = sanitize_svg_path(theme.get("customStickerPath"), 280, 36)
    custom_sticker_fill = _as_bool(theme.get("customStickerFill"), False)
    raw_sticker_col = theme.get("stickerColor")
    sticker_color_override = str(raw_sticker_col).strip() if isinstance(raw_sticker_col, str) and parse_hex_rgb(raw_sticker_col) is not None else None
    raw_sticker_targets = theme.get("stickerTargets")
    sticker_targets: Optional[set] = None
    if isinstance(raw_sticker_targets, list) and len(raw_sticker_targets) > 0:
        cleaned_targets = {str(t).strip().lower() for t in raw_sticker_targets if str(t).strip()}
        if cleaned_targets:
            sticker_targets = cleaned_targets

    corner_label_align = str(theme.get("cornerLabelAlign", "top_start")).strip().lower()
    raw_cl_fg = theme.get("cornerLabelFg")
    corner_label_fg = str(raw_cl_fg).strip() if isinstance(raw_cl_fg, str) and parse_hex_rgb(raw_cl_fg) is not None else None
    raw_cl_outline = theme.get("cornerLabelOutlineColor")
    corner_label_outline = str(raw_cl_outline).strip() if isinstance(raw_cl_outline, str) and parse_hex_rgb(raw_cl_outline) is not None else None
    corner_label_outline_dp = _safe_float(theme.get("cornerLabelOutlineWidthDp"), 0.0, 0.0, 6.0)

    pat_kind = str(theme.get("backdropPattern", "none")).lower()
    pat_alpha = _safe_float(theme.get("backdropPatternAlpha"), 0.22, 0.0, 1.0)
    pat_override = _safe_opt_hex_color(theme.get("backdropPatternColor"))
    custom_bd_path, _ = sanitize_svg_path(theme.get("customBackdropPath"), 640, 72)
    custom_bd_mode = str(theme.get("customBackdropMode", "tile")).strip().lower()
    custom_bd_fill = _as_bool(theme.get("customBackdropFill"), False)

    backdrop_layers = _normalize_svg_layers(theme.get("backdropLayers"), max_layers=6, max_len=640, max_cmds=72)
    space_bar_layers = _normalize_svg_layers(theme.get("spaceBarLayers"), max_layers=6, max_len=640, max_cmds=72)
    enter_key_layers = _normalize_svg_layers(theme.get("enterKeyLayers"), max_layers=6, max_len=480, max_cmds=72)
    top_overhang_layers = _normalize_svg_layers(theme.get("topOverhangLayers"), max_layers=6, max_len=640, max_cmds=72)

    sp_hide_default = _as_bool(theme.get("hideSpaceBarText"), False)
    sp_custom_label = str(theme.get("spaceBarLabel") or "").replace("\r\n", "\n").strip()[:56]
    sp_custom_ticker = str(theme.get("spaceBarTicker") or "").strip()[:14]
    sp_font_sp = _safe_float(theme.get("spaceBarFontSizeSp"), 0.0, 0.0, 32.0)
    sp_max_lines = _safe_int(theme.get("spaceBarMaxLines"), 1, 1, 3)

    raw_accents = theme.get("keyAccents") if isinstance(theme.get("keyAccents"), dict) else {}
    accent_map: Dict[str, Dict[str, Any]] = {}
    for ak, av in list(raw_accents.items())[:MAX_KEY_OVERRIDES]:
        ck = str(ak).strip().lower()
        if isinstance(av, str):
            safe_av = _safe_opt_hex_color(av)
            if safe_av is not None:
                accent_map[ck] = {"bg": safe_av}
        elif isinstance(av, dict):
            safe_bg = _safe_opt_hex_color(av.get("bg"))
            if safe_bg is not None:
                icon_layers = _normalize_svg_layers(av.get("iconLayers"), max_layers=4, max_len=360, max_cmds=48)
                corner_lbl = str(av.get("cornerLabel") or "").strip()[:4]
                accent_map[ck] = {
                    "bg": safe_bg,
                    "bgBottom": _safe_opt_hex_color(av.get("bgBottom")),
                    "fg": _safe_opt_hex_color(av.get("fg")),
                    "border": _safe_opt_hex_color(av.get("border")),
                    "subFg": _safe_opt_hex_color(av.get("subFg")),
                    "iconLayers": icon_layers,
                    "iconReplaceLegend": _as_bool(av.get("iconReplaceLegend"), True),
                    "cornerLabel": corner_lbl,
                }

    rx = 18.0 if shape_kind == "retro_round" else (14.0 if shape_kind == "pill_capsule" else _safe_float(theme.get("cornerRadiusDp"), 6.5, 0.0, 28.0))
    rim = 0.0 if shape_kind == "keyless_borderless" else _safe_float(theme.get("bottomRimDp"), 1.25, 0.0, 5.0)
    mascot = str(theme.get("overhangMascot", "none"))
    particle = str(theme.get("particleEffect", "none"))
    sound_pack = str(theme.get("soundPackId", "system"))

    dynamic_defs: List[str] = []
    grad_cache: Dict[Tuple[str, str], str] = {}

    def register_vgrad(top_hex: str, bot_hex: Optional[str]) -> str:
        top_rgb, _ = _svg_color_and_alpha(top_hex)
        if not bot_hex or parse_hex_rgb(bot_hex) is None:
            return top_rgb
        bot_rgb, _ = _svg_color_and_alpha(bot_hex)
        if top_rgb == bot_rgb:
            return top_rgb
        key_pair = (top_rgb, bot_rgb)
        gid = grad_cache.get(key_pair)
        if gid is None:
            gid = f"kg{len(grad_cache)}"
            grad_cache[key_pair] = gid
            dynamic_defs.append(
                f'  <linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0%" stop-color="{top_rgb}"/>'
                f'<stop offset="100%" stop-color="{bot_rgb}"/>'
                f"</linearGradient>"
            )
        return f"url(#{gid})"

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

    def key_lookup_ids(b: Dict[str, Any]) -> List[str]:
        role = b["role"]
        if role == "char":
            ch = str(b.get("text", "")).strip().lower()
            return [ch] if ch else []
        role_aliases = {
            "shift_or_clear": ["shift"],
            "backspace": ["backspace"],
            "space_smart": ["space"],
            "enter_smart": ["enter"],
            "layer_symbol_emoji": ["123"],
            "layer_symbol": ["symbol", "sym", "123"],
            "layer_emoji": ["emoji"],
            "language_toggle": ["lang"],
            "escape": ["esc"],
            "tab": ["tab"],
            "comma_smart": [",", "comma"],
            "period_smart": [".", "period"],
        }
        return role_aliases.get(role, [role])

    def resolve_key_accent(b: Dict[str, Any], default_fg: str) -> Optional[Dict[str, Any]]:
        if not accent_map:
            return None
        ov = None
        for kid in key_lookup_ids(b):
            if kid in accent_map:
                ov = accent_map[kid]
                break
        if ov is None:
            ov = accent_map.get(f"row{b.get('rowIdx', -1)}")
        if not ov:
            return None
        ov_bg = ov["bg"]
        ov_fg = ov.get("fg")
        if not ov_fg:
            bg_rgba = parse_hex_rgb(ov_bg) or (255, 40, 40, 40)
            def_rgba = parse_hex_rgb(default_fg) or (255, 240, 240, 240)
            if contrast_ratio(def_rgba, bg_rgba) >= 3.4:
                ov_fg = default_fg
            else:
                ov_fg = "#141519" if rel_luminance(bg_rgba) > 0.36 else "#F8FAFC"
        res = dict(ov)
        res["fg"] = ov_fg
        return res

    def draw_keybed(
        ox: float,
        oy: float,
        kw: float,
        kh: float,
        boxes: List[Dict[str, Any]],
        title: str,
        pal: Dict[str, Any],
        grad_id: str,
        clip_id: str,
        compact_squeeze: bool = False,
    ) -> str:
        p_cap_bg = _safe_hex_color(pal.get("keyCapBg"), "#262830")
        p_cap_bg_bot = _safe_opt_hex_color(pal.get("keyCapBgBottom"))
        p_sec_bg = _safe_hex_color(pal.get("keyCapSecondaryBg"), "#31333E")
        p_sec_bg_bot = _safe_opt_hex_color(pal.get("keyCapSecondaryBgBottom"))
        p_acc_bg = _safe_hex_color(pal.get("accentKeyBg"), "#10B981")
        p_acc_bg_bot = _safe_opt_hex_color(pal.get("accentKeyBgBottom"))
        p_acc_fg = _safe_hex_color(pal.get("accentKeyText"), "#FFFFFF")
        p_space_bg = _safe_hex_color(pal.get("spaceBarBg"), p_cap_bg)
        p_space_bg_bot = _safe_opt_hex_color(pal.get("spaceBarBgBottom"))
        p_txt_pri = _safe_hex_color(pal.get("keyTextPrimary"), "#F4F4F6")
        p_txt_mut = _safe_hex_color(pal.get("keyTextMuted"), "#9A9AA2")
        p_sec_fg = _safe_hex_color(pal.get("keyCapSecondaryText"), p_txt_pri)
        p_space_fg = _safe_hex_color(pal.get("spaceBarText"), p_txt_pri)
        p_border = _safe_hex_color(pal.get("keyBorder"), "#383A46")
        p_top_hi = _safe_opt_hex_color(pal.get("keyTopHighlight"))
        p_shadow = _safe_hex_color(pal.get("keyShadow"), "#090A0D")
        p_halo = _safe_hex_color(pal.get("pulseHaloColor"), p_acc_bg)
        pat_pri = (pat_override if (pat_override and pal is c) else None) or p_acc_bg

        bd_svg = (
            _render_backdrop_layers_svg(backdrop_layers, ox, oy, kw, kh, clip_id, custom_bd_mode, aspect_mode, pat_pri)
            if backdrop_layers
            else render_backdrop_pattern_svg(pat_kind, ox, oy, kw, kh, clip_id, pat_pri, p_halo, pat_alpha, custom_bd_path, custom_bd_mode, custom_bd_fill)
        )
        parts = [
            f'<text x="{ox}" y="{oy - 8}" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="bold">{html.escape(title)}</text>',
            f'<rect x="{ox}" y="{oy}" width="{kw}" height="{kh}" rx="12" fill="url(#{grad_id})" stroke="{p_border}" stroke-width="1"/>',
            bd_svg,
        ]
        top_h = 28.0
        if top_overhang_layers:
            parts.append(
                _render_vector_layers_svg(
                    layers=top_overhang_layers,
                    ox=ox,
                    oy=oy,
                    box_w=kw,
                    box_h=top_h,
                    vb_w=360.0,
                    vb_h=28.0,
                    fallback_color=p_acc_bg,
                    aspect_mode=aspect_mode,
                    padding=0.0,
                    clip_id=clip_id,
                    layer_id_attr="topOverhangLayers",
                )
            )

        cand_style = str(theme.get("candidateStyle", "chip_all")).lower()
        cand_rx = _safe_float(theme.get("candidateCornerDp"), 8.0, 0.0, 24.0)
        cand_bw = _safe_float(theme.get("candidateBorderWidthDp"), 1.0, 0.0, 6.0)
        cand_chip_bg = _safe_hex_color(pal.get("candidateChipBg"), p_cap_bg)
        cand_chip_bd = _safe_hex_color(pal.get("candidateChipBorder"), p_border)
        cand_hi_bg = _safe_hex_color(pal.get("candidateHighlightBg"), p_sec_bg)
        cand_hi_bd = _safe_hex_color(pal.get("candidateHighlightBorder"), p_acc_bg)
        cand_txt = _safe_hex_color(pal.get("candidateText"), p_txt_pri)
        cand_hi_txt = _safe_hex_color(
            pal.get("candidateHighlightText"),
            cand_hi_bd if cand_style in ("borderless", "underline") else p_txt_pri,
        )
        cand_items = [(ox + 10, 62, "1. 客制化", True), (ox + 78, 70, "2. 主题工坊", False), (ox + 154, 68, "3. 声触联动", False)]
        for cx_p, cw_p, c_lbl, is_1st in cand_items:
            show_box = cand_style == "chip_all" or (cand_style == "first_only" and is_1st)
            if show_box:
                bg_c = cand_hi_bg if is_1st else cand_chip_bg
                bd_c = cand_hi_bd if is_1st else cand_chip_bd
                stroke_attr = f' stroke="{bd_c}" stroke-width="{cand_bw:.1f}"' if cand_bw > 0.05 else ""
                parts.append(f'<rect x="{cx_p}" y="{oy + 5}" width="{cw_p}" height="20" rx="{cand_rx:.1f}" fill="{bg_c}"{stroke_attr}/>')
            elif is_1st and cand_style == "underline":
                parts.append(f'<rect x="{cx_p + 10}" y="{oy + 23.5}" width="{cw_p - 20}" height="2.6" rx="1.3" fill="{cand_hi_bd}"/>')
            fg_c = cand_hi_txt if is_1st else cand_txt
            parts.append(f'<text x="{cx_p + cw_p/2:.1f}" y="{oy + 19}" fill="{fg_c}" font-size="11.0" font-weight="{"bold" if is_1st else "normal"}" text-anchor="middle">{c_lbl}</text>')

        grid_y = oy + top_h + 4
        grid_h = kh - top_h - 10
        pad = 2.2 if compact_squeeze else 3.0
        key_alpha = _safe_float(theme.get("keyCapAlpha"), 1.0, 0.0, 1.0)
        op_attr = f' fill-opacity="{key_alpha:.2f}"' if key_alpha < 0.99 else ""
        font_kind = str(theme.get("fontKind", "default")).lower()
        font_attr = (
            ' font-family="Georgia, \'Noto Serif SC\', serif"'
            if font_kind == "serif"
            else (' font-family="monospace"' if font_kind == "monospace" else "")
        )
        for b in boxes:
            bx = ox + 6 + b["x"] * (kw - 12) + pad
            by = grid_y + b["y"] * grid_h + pad
            bw = max(4.0, b["w"] * (kw - 12) - pad * 2)
            bh = max(6.0, b["h"] * grid_h - pad * 2)
            face_h = max(4.0, bh - rim)
            role = b["role"]
            is_acc = b.get("isAccent") or role == "enter_smart"
            is_punct_char = role in ("comma_smart", "period_smart")
            is_func = role not in ("char",) and not is_punct_char
            k_ov = resolve_key_accent(b, p_txt_pri) if pal is c else None
            if k_ov and not is_acc:
                fill_top = k_ov["bg"]
                fill_bot = k_ov.get("bgBottom")
                fg = k_ov["fg"]
                k_border = k_ov.get("border") or p_border
                k_sub_fg = k_ov.get("subFg") or p_txt_mut
            else:
                fill_top = p_acc_bg if is_acc else (p_space_bg if role == "space_smart" else (p_sec_bg if is_func else p_cap_bg))
                fill_bot = p_acc_bg_bot if is_acc else (p_space_bg_bot if role == "space_smart" else (p_sec_bg_bot if is_func else p_cap_bg_bot))
                fg = p_acc_fg if is_acc else (p_space_fg if role == "space_smart" else (p_sec_fg if is_func else p_txt_pri))
                k_border = p_border
                k_sub_fg = p_txt_mut

            fill_paint = register_vgrad(fill_top, fill_bot)

            if shape_kind != "keyless_borderless":
                if rim > 0 and key_alpha > 0.25:
                    if shape_kind == "chamfered_mecha":
                        c_cut = min(5.0, bw * 0.22, bh * 0.22)
                        s_pts = f"{bx+c_cut:.1f},{by+rim:.1f} {bx+bw-c_cut:.1f},{by+rim:.1f} {bx+bw:.1f},{by+rim+c_cut:.1f} {bx+bw:.1f},{by+bh-c_cut:.1f} {bx+bw-c_cut:.1f},{by+bh:.1f} {bx+c_cut:.1f},{by+bh:.1f} {bx:.1f},{by+bh-c_cut:.1f} {bx:.1f},{by+rim+c_cut:.1f}"
                        parts.append(f'<polygon points="{s_pts}" fill="{p_shadow}"{op_attr}/>')
                    else:
                        parts.append(f'<rect x="{bx:.1f}" y="{by + rim:.1f}" width="{bw:.1f}" height="{bh - rim:.1f}" rx="{rx:.1f}" fill="{p_shadow}"{op_attr}/>')
                if shape_kind == "chamfered_mecha":
                    c_cut = min(5.0, bw * 0.22, bh * 0.22)
                    pts = f"{bx+c_cut:.1f},{by:.1f} {bx+bw-c_cut:.1f},{by:.1f} {bx+bw:.1f},{by+c_cut:.1f} {bx+bw:.1f},{by+face_h-c_cut:.1f} {bx+bw-c_cut:.1f},{by+face_h:.1f} {bx+c_cut:.1f},{by+face_h:.1f} {bx:.1f},{by+face_h-c_cut:.1f} {bx:.1f},{by+c_cut:.1f}"
                    parts.append(f'<polygon points="{pts}" fill="{fill_paint}"{op_attr} stroke="{k_border}" stroke-width="0.95"/>')
                else:
                    parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{face_h:.1f}" rx="{rx:.1f}" fill="{fill_paint}"{op_attr} stroke="{k_border}" stroke-width="0.75"/>')
                if p_top_hi and not is_acc:
                    parts.append(f'<line x1="{bx + bw*0.18:.1f}" y1="{by + 1.2:.1f}" x2="{bx + bw*0.82:.1f}" y2="{by + 1.2:.1f}" stroke="{p_top_hi}" stroke-width="0.9" opacity="0.5"/>')

            ov_icon_layers = (k_ov.get("iconLayers") or []) if (k_ov and not is_acc) else []
            ov_replace_legend = bool(ov_icon_layers) and bool(k_ov.get("iconReplaceLegend", True)) if k_ov else False
            ov_corner_label = str(k_ov.get("cornerLabel") or "") if k_ov else ""

            if role == "space_smart" and space_bar_layers:
                parts.append(
                    _render_vector_layers_svg(
                        layers=space_bar_layers,
                        ox=bx,
                        oy=by,
                        box_w=bw,
                        box_h=face_h,
                        vb_w=280.0,
                        vb_h=46.0,
                        fallback_color=fg,
                        aspect_mode=aspect_mode,
                        padding=2.0,
                        layer_id_attr="spaceBarLayers",
                    )
                )
            elif is_acc and enter_key_layers:
                parts.append(
                    _render_vector_layers_svg(
                        layers=enter_key_layers,
                        ox=bx,
                        oy=by,
                        box_w=bw,
                        box_h=face_h,
                        vb_w=64.0,
                        vb_h=44.0,
                        fallback_color=fg,
                        aspect_mode=aspect_mode,
                        padding=2.5,
                        layer_id_attr="enterKeyLayers",
                    )
                )
            elif ov_icon_layers:
                icon_pad = 2.6 if not compact_squeeze else 1.8
                parts.append(
                    _render_vector_layers_svg(
                        layers=ov_icon_layers,
                        ox=bx,
                        oy=by,
                        box_w=bw,
                        box_h=face_h,
                        vb_w=24.0,
                        vb_h=24.0,
                        fallback_color=fg,
                        aspect_mode=aspect_mode,
                        padding=icon_pad,
                        layer_id_attr="keyIconLayers",
                    )
                )

            k_ids = key_lookup_ids(b)
            sticker_allowed = (sticker_targets is None) or any(kid in sticker_targets for kid in k_ids)
            if role == "char" and not ov_icon_layers and sticker_allowed and (custom_sticker_path or sticker_kind != "none") and not compact_squeeze:
                if custom_sticker_path:
                    if sticker_color_override:
                        st_col, st_op = _svg_color_and_alpha(sticker_color_override, 1.0, fallback=fg)
                    else:
                        st_col, st_op = _svg_color_and_alpha(fg, 0.42 if custom_sticker_fill else 0.46)
                    st_paint = (
                        f'fill="{st_col}" fill-opacity="{st_op:.2f}"'
                        if custom_sticker_fill
                        else f'fill="none" stroke="{st_col}" stroke-width="2.1" stroke-opacity="{st_op:.2f}"'
                    )
                    st_sc = 6.8 / 24.0
                    parts.append(
                        f'<g transform="translate({bx + bw - 9.4:.1f},{by + face_h - 9.4:.1f}) scale({st_sc:.3f},{st_sc:.3f})"><path d="{html.escape(custom_sticker_path)}" {st_paint}/></g>'
                    )
                else:
                    sx, sy = bx + bw - 5.2, by + face_h - 5.2
                    if sticker_kind == "relic_spiral":
                        parts.append(f'<polygon points="{sx:.1f},{sy-2.6:.1f} {sx+2.6:.1f},{sy:.1f} {sx:.1f},{sy+2.6:.1f} {sx-2.6:.1f},{sy:.1f}" fill="none" stroke="{p_txt_mut}" stroke-width="0.85" opacity="0.55"/>')
                        parts.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="0.85" fill="{p_txt_mut}" opacity="0.65"/>')
                    elif sticker_kind == "star":
                        parts.append(f'<line x1="{sx-2.4:.1f}" y1="{sy:.1f}" x2="{sx+2.4:.1f}" y2="{sy:.1f}" stroke="{p_txt_mut}" stroke-width="0.9" opacity="0.5"/>')
                        parts.append(f'<line x1="{sx:.1f}" y1="{sy-2.4:.1f}" x2="{sx:.1f}" y2="{sy+2.4:.1f}" stroke="{p_txt_mut}" stroke-width="0.9" opacity="0.5"/>')
                    elif sticker_kind == "heart":
                        parts.append(f'<path d="M {sx:.1f} {sy+2.3:.1f} C {sx-3.2:.1f} {sy+0.2:.1f}, {sx-2.6:.1f} {sy-2.3:.1f}, {sx:.1f} {sy-0.6:.1f} C {sx+2.6:.1f} {sy-2.3:.1f}, {sx+3.2:.1f} {sy+0.2:.1f}, {sx:.1f} {sy+2.3:.1f} Z" fill="{fg}" opacity="0.38"/>')
                    elif sticker_kind == "sparkle":
                        parts.append(f'<polygon points="{sx:.1f},{sy-2.7:.1f} {sx+0.8:.1f},{sy-0.8:.1f} {sx+2.7:.1f},{sy:.1f} {sx+0.8:.1f},{sy+0.8:.1f} {sx:.1f},{sy+2.7:.1f} {sx-0.8:.1f},{sy+0.8:.1f} {sx-2.7:.1f},{sy:.1f} {sx-0.8:.1f},{sy-0.8:.1f}" fill="{fg}" opacity="0.42"/>')

            lbl = b["label"].upper() if (role == "char" and len(b["label"]) == 1) else b["label"]
            if role == "space_smart":
                m_map = {
                    "pixel_cat": "ฅ^•ﻌ•^ฅ",
                    "cyber_combo": "⚡SYNC",
                    "zen_woodfish": "◉",
                    "zonai_pulse": "◈ ZONAI",
                }
                if sp_custom_label:
                    lbl = sp_custom_label
                    if sp_custom_ticker and "\n" not in lbl:
                        if sp_max_lines >= 2 and len(lbl) >= 12:
                            lbl = f"{lbl}\n{sp_custom_ticker}"
                        elif len(lbl) <= 14 and bw >= 76:
                            lbl = f"{lbl} · {sp_custom_ticker}"
                else:
                    base_sp = "" if sp_hide_default else lbl
                    m_idle = sp_custom_ticker if sp_custom_ticker else (m_map.get(mascot, "◈") if mascot != "none" else "")
                    if not base_sp:
                        lbl = m_idle
                    elif m_idle and bw >= 76:
                        lbl = f"{base_sp} · {m_idle}"
                    else:
                        lbl = base_sp
            if is_acc and enter_key_layers:
                lbl = ""
            if b.get("swipe"):
                parts.append(f'<text x="{bx + bw/2:.1f}" y="{by + 9:.1f}" fill="{k_sub_fg}" font-size="8" text-anchor="middle">{html.escape(str(b["swipe"]))}</text>')
            if ov_replace_legend:
                if ov_corner_label:
                    cl_fill, cl_op = _svg_color_and_alpha(corner_label_fg, 1.0, fallback=fg)
                    if corner_label_align == "bottom_end":
                        cl_x, cl_y, cl_anchor = bx + bw - 2.6, by + face_h - 2.4, "end"
                    elif corner_label_align == "bottom_start":
                        cl_x, cl_y, cl_anchor = bx + 2.6, by + face_h - 2.4, "start"
                    elif corner_label_align == "top_end":
                        cl_x, cl_y, cl_anchor = bx + bw - 2.6, by + 9.2, "end"
                    else:
                        cl_x, cl_y, cl_anchor = bx + 2.8, by + 9.2, "start"
                    outline_attr = ""
                    if corner_label_outline and corner_label_outline_dp > 0.05:
                        ol_hex, ol_op = _svg_color_and_alpha(corner_label_outline, 1.0)
                        ol_w = max(0.8, min(4.0, corner_label_outline_dp * 1.15))
                        outline_attr = f' stroke="{ol_hex}" stroke-opacity="{ol_op:.2f}" stroke-width="{ol_w:.2f}" stroke-linejoin="round" paint-order="stroke fill"'
                    op_cl = f' fill-opacity="{cl_op:.2f}"' if cl_op < 0.995 else ""
                    parts.append(
                        f'<text x="{cl_x:.1f}" y="{cl_y:.1f}" fill="{cl_fill}"{op_cl}{outline_attr}{font_attr} font-size="8.6" font-weight="bold" text-anchor="{cl_anchor}">{html.escape(ov_corner_label)}</text>'
                    )
            elif role == "layer_emoji" and not ov_icon_layers and not str(b.get("rawLabel") or "").strip():
                ecx = bx + bw / 2.0
                ecy = by + face_h / 2.0
                er = max(4.2, min(bw, face_h) * 0.28)
                eye_r = max(0.85, er * 0.14)
                parts.append(
                    f'<g data-tf-role="layer_emoji"><title>表情</title>'
                    f'<circle cx="{ecx:.1f}" cy="{ecy:.1f}" r="{er:.1f}" fill="none" stroke="{fg}" stroke-width="1.25"/>'
                    f'<circle cx="{ecx - er * 0.36:.1f}" cy="{ecy - er * 0.22:.1f}" r="{eye_r:.2f}" fill="{fg}"/>'
                    f'<circle cx="{ecx + er * 0.36:.1f}" cy="{ecy - er * 0.22:.1f}" r="{eye_r:.2f}" fill="{fg}"/>'
                    f'<path d="M {ecx - er * 0.42:.1f} {ecy + er * 0.12:.1f} Q {ecx:.1f} {ecy + er * 0.58:.1f} {ecx + er * 0.42:.1f} {ecy + er * 0.12:.1f}" '
                    f'fill="none" stroke="{fg}" stroke-width="1.2" stroke-linecap="round"/>'
                    f"</g>"
                )
            elif role == "space_smart" and "\n" in lbl:
                sp_lns = lbl.split("\n")[:3]
                f_sz = sp_font_sp if sp_font_sp >= 7.5 else (8.0 if len(sp_lns) >= 3 else 8.8)
                line_gap = f_sz * 1.15
                start_y = by + face_h / 2.0 - ((len(sp_lns) - 1) * line_gap) / 2.0 + f_sz * 0.36
                for li, ln_txt in enumerate(sp_lns):
                    parts.append(f'<text x="{bx + bw/2:.1f}" y="{start_y + li * line_gap:.1f}" fill="{fg}"{font_attr} font-size="{f_sz:.1f}" font-weight="600" text-anchor="middle">{html.escape(ln_txt)}</text>')
            elif lbl:
                f_sz = (
                    sp_font_sp
                    if (role == "space_smart" and sp_font_sp >= 7.5)
                    else (8.2 if (role == "space_smart" and len(lbl) > 18) else (9.4 if (role == "space_smart" and len(lbl) > 10) else (11 if len(lbl) > 1 else 13.5)))
                )
                parts.append(f'<text x="{bx + bw/2:.1f}" y="{by + face_h/2 + 4.2:.1f}" fill="{fg}"{font_attr} font-size="{f_sz}" font-weight="600" text-anchor="middle">{html.escape(lbl)}</text>')

        if particle != "none":
            p_col = (_safe_opt_hex_color(theme.get("particleColor")) if pal is c else None) or p_halo
            parts.append(f'<circle cx="{ox + kw * 0.46:.1f}" cy="{grid_y + grid_h * 0.35:.1f}" r="14" fill="none" stroke="{p_col}" stroke-width="1.6" stroke-dasharray="3,2" opacity="0.85"/>')
        return "\n".join(parts)

    def draw_desktop_candidate_preview(pal: Dict[str, Any]) -> Tuple[str, str]:
        d_cfg = _resolve_desktop_spec_for_render(theme)
        pa_raw = theme.get("packAssets") if isinstance(theme.get("packAssets"), dict) else {}
        d_bd_img = str(pa_raw.get("desktopBackdropImage") or pa_raw.get("desktopBackdrop") or "").strip()
        d_badge_img = str(pa_raw.get("desktopBadgeImage") or pa_raw.get("desktopBadge") or "").strip()

        p_bg_top = _safe_hex_color(pal.get("keyboardCanvas"), "#141519")
        p_bg_bot = _safe_hex_color(pal.get("keyboardCanvasBottom"), p_bg_top)
        p_border = _safe_hex_color(pal.get("keyBorder"), "#383A46")
        p_acc = _safe_hex_color(pal.get("accentKeyBg"), "#10B981")
        p_txt_pri = _safe_hex_color(pal.get("candidateText"), _safe_hex_color(pal.get("keyTextPrimary"), "#F4F4F6"))
        p_txt_sec = _safe_hex_color(pal.get("keyTextMuted"), "#9A9AA2")
        p_chip_bg = _safe_hex_color(pal.get("candidateChipBg"), _safe_hex_color(pal.get("keyCapBg"), "#262830"))
        p_chip_bd = _safe_hex_color(pal.get("candidateChipBorder"), p_border)
        p_hi_bg = _safe_hex_color(
            pal.get("candidateHighlightBg"),
            _safe_hex_color(pal.get("capsuleSelectedBg"), _safe_hex_color(pal.get("keyCapSecondaryBg"), "#31333E")),
        )
        p_hi_bd = _safe_hex_color(pal.get("candidateHighlightBorder"), p_acc)

        cand_style_v = str(theme.get("candidateStyle", "chip_all")).strip().lower()
        panel_bg_rgba = parse_hex_rgb(p_bg_top) or (255, 20, 21, 25)
        hi_bg_rgba = parse_hex_rgb(p_hi_bg) or (255, 49, 51, 62)
        pri_rgba = parse_hex_rgb(p_txt_pri) or (255, 244, 244, 246)
        acc_rgba = parse_hex_rgb(p_acc) or (255, 16, 185, 129)
        if _safe_opt_hex_color(pal.get("candidateHighlightText")):
            p_hi_txt = _safe_hex_color(pal.get("candidateHighlightText"), p_txt_pri)
        elif cand_style_v in ("borderless", "underline"):
            p_hi_txt = p_acc if contrast_ratio(acc_rgba, panel_bg_rgba) >= 2.6 else p_txt_pri
        elif contrast_ratio(pri_rgba, hi_bg_rgba) >= 3.0:
            p_hi_txt = p_txt_pri
        else:
            p_hi_txt = "#141519" if rel_luminance(hi_bg_rgba) > 0.36 else "#FFFFFF"

        d_mat = d_cfg["backdropMaterial"]
        d_op = d_cfg["panelOpacity"]
        d_shd = d_cfg["shadowStyle"]
        d_pad_h = max(5.0, min(18.0, d_cfg["paddingH"] * 0.85))
        d_pad_v = max(5.0, min(14.0, d_cfg["paddingV"] * 0.80))
        d_gap = max(2.5, min(12.0, d_cfg["itemSpacing"] * 0.85))
        d_panel_rx = _safe_float(theme.get("candidateCornerDp"), 8.0, 2.0, 20.0)
        d_hi_rx = d_cfg["highlightCornerDp"] if d_cfg["highlightCornerDp"] >= 0.0 else d_panel_rx
        d_panel_bw = _safe_float(theme.get("candidateBorderWidthDp"), 1.0, 0.5, 3.0)
        d_hi_bot = d_cfg["highlightBgBottomHex"]
        d_show_div = d_cfg["showHeaderDivider"]
        d_idx_style = d_cfg["indexNumberStyle"]
        d_idx_col_custom = d_cfg["indexColorHex"]
        d_cmt_col = d_cfg["commentColorHex"] or p_txt_sec
        d_font_family = d_cfg["fontFamily"]
        d_badge_pos = d_cfg["badgePlacement"]
        d_bd_img_alpha = d_cfg["backdropImageAlpha"]
        d_hide_hdr = d_cfg["hidePreeditHeader"] is True

        d_font_kind = str(theme.get("fontKind", "default")).strip().lower()
        if d_font_family:
            esc_ff = html.escape(d_font_family, quote=True)
            d_font_attr = f' font-family="\'{esc_ff}\', \'PingFang SC\', \'Microsoft YaHei\', sans-serif"'
        elif d_font_kind == "serif":
            d_font_attr = ' font-family="Georgia, \'Noto Serif SC\', serif"'
        elif d_font_kind == "monospace":
            d_font_attr = ' font-family="monospace"'
        elif d_font_kind == "rounded":
            d_font_attr = ' font-family="ui-rounded, \'SF Pro Rounded\', system-ui, sans-serif"'
        else:
            d_font_attr = ' font-family="system-ui, -apple-system, \'PingFang SC\', sans-serif"'

        panel_fill = p_bg_top if d_mat == "solid" else register_vgrad(p_bg_top, p_bg_bot)
        eff_panel_op = min(0.86, d_op * 0.88) if d_mat == "vibrancy" else d_op
        hi_fill = register_vgrad(p_hi_bg, d_hi_bot)
        use_hi_box = cand_style_v in ("chip_all", "first_only") or (d_hi_bot is not None)

        def _render_panel_shell(px: float, py: float, pw: float, ph: float, clip_name: str) -> List[str]:
            out: List[str] = []
            if d_shd == "soft":
                out.append(f'<rect x="{px - 2:.1f}" y="{py + 5:.1f}" width="{pw + 4:.1f}" height="{ph + 2:.1f}" rx="{d_panel_rx + 1.5:.1f}" fill="#000000" fill-opacity="0.26"/>')
                out.append(f'<rect x="{px:.1f}" y="{py + 2:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{d_panel_rx:.1f}" fill="#000000" fill-opacity="0.22"/>')
            elif d_shd == "hard":
                out.append(f'<rect x="{px + 4:.1f}" y="{py + 4:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{d_panel_rx:.1f}" fill="#000000" fill-opacity="0.58"/>')
            out.append(
                f'<rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{d_panel_rx:.1f}" '
                f'fill="{panel_fill}" fill-opacity="{eff_panel_op:.2f}" stroke="{p_border}" stroke-width="{d_panel_bw:.1f}"/>'
            )
            if d_mat == "vibrancy":
                out.append(
                    f'<g clip-path="url(#{clip_name})">'
                    f'<rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph * 0.45:.1f}" fill="#FFFFFF" fill-opacity="0.09"/>'
                    f'<line x1="{px + d_panel_rx:.1f}" y1="{py + 0.8:.1f}" x2="{px + pw - d_panel_rx:.1f}" y2="{py + 0.8:.1f}" stroke="#FFFFFF" stroke-opacity="0.28" stroke-width="1.0"/>'
                    f"</g>"
                )
            if d_bd_img:
                out.append(
                    f'<g data-tf-desktop-backdrop="1" clip-path="url(#{clip_name})" opacity="{d_bd_img_alpha:.2f}">'
                    f'<circle cx="{px + pw * 0.82:.1f}" cy="{py + ph * 0.25:.1f}" r="{min(pw, ph) * 0.42:.1f}" fill="{p_acc}"/>'
                    f'<circle cx="{px + pw * 0.16:.1f}" cy="{py + ph * 0.88:.1f}" r="{min(pw, ph) * 0.34:.1f}" fill="{p_hi_bd}"/>'
                    f"</g>"
                )
            if d_badge_pos != "none":
                bw_b, bh_b = 34.0, 14.0
                if d_badge_pos == "top_left":
                    bx_b, by_b = px + 6.0, py + 4.5
                elif d_badge_pos == "bottom_right":
                    bx_b, by_b = px + pw - bw_b - 6.0, py + ph - bh_b - 4.5
                else:
                    bx_b, by_b = px + pw - bw_b - 6.0, py + 4.5
                b_lbl = "IMG" if d_badge_img else "✦"
                out.append(
                    f'<g data-tf-desktop-badge="{html.escape(d_badge_pos)}">'
                    f'<rect x="{bx_b:.1f}" y="{by_b:.1f}" width="{bw_b:.1f}" height="{bh_b:.1f}" rx="7" fill="{p_acc}" fill-opacity="0.20" stroke="{p_acc}" stroke-width="0.8"/>'
                    f'<text x="{bx_b + bw_b / 2:.1f}" y="{by_b + 10.2:.1f}" fill="{p_acc}" font-size="8.2" font-family="monospace" font-weight="bold" text-anchor="middle">{b_lbl}</text>'
                    f"</g>"
                )
            return out

        parts: List[str] = []
        # Simulated translucent-friendly desktop wallpaper stage
        parts.append('<g clip-path="url(#clipP5)" data-tf-layer="desktopCandidatePreview">')
        parts.append('<rect x="24" y="574" width="768" height="204" rx="12" fill="url(#deskWallGrad)"/>')
        parts.append(f'<circle cx="150" cy="660" r="96" fill="{p_acc}" fill-opacity="0.14"/>')
        parts.append('<circle cx="430" cy="740" r="88" fill="#6366F1" fill-opacity="0.14"/>')
        parts.append(f'<circle cx="670" cy="632" r="82" fill="{p_hi_bd}" fill-opacity="0.14"/>')
        parts.append('<rect x="24" y="574" width="768" height="204" rx="12" fill="none" stroke="#334155" stroke-width="1"/>')

        meta_bits = [
            f"{d_mat} ({int(round(d_op * 100))}%)",
            f"shd:{d_shd}",
            f"idx:{d_idx_style}",
            f"hdr:{'off' if d_hide_hdr else ('div' if d_show_div else 'nodiv')}",
        ]
        if d_font_family:
            meta_bits.append(f"font:{d_font_family[:16]}")
        meta_line = " · ".join(meta_bits)

        parts.append('<text x="38" y="593" fill="#CBD5E1" font-size="10.5" font-family="monospace" font-weight="bold">HORIZONTAL · 横排候选窗</text>')
        parts.append('<text x="502" y="593" fill="#CBD5E1" font-size="10.5" font-family="monospace" font-weight="bold">VERTICAL · 竖排展开</text>')

        # --- Left: Horizontal Candidate Bar ---
        hx = 38.0
        hw = 442.0
        h_hdr_h = 0.0 if d_hide_hdr else 22.0
        h_div_gap = 0.0 if d_hide_hdr else (6.0 if d_show_div else 3.0)
        h_row_h = 28.0
        hh = d_pad_v * 2.0 + h_hdr_h + h_div_gap + h_row_h
        hy = 634.0 if d_hide_hdr else 606.0
        if d_hide_hdr:
            parts.append('<text x="40" y="624" fill="#94A3B8" font-size="9.5" font-family="monospace">↳ preedit header collapsed (hidePreeditHeader: true · 行内直打模式)</text>')

        parts.extend(_render_panel_shell(hx, hy, hw, hh, "clipDeskH"))

        if not d_hide_hdr:
            hdr_left_x = hx + d_pad_h + (40.0 if d_badge_pos == "top_left" else 0.0)
            parts.append(f'<text x="{hdr_left_x:.1f}" y="{hy + d_pad_v + 14.0:.1f}" fill="{p_acc}"{d_font_attr} font-size="11.5" font-weight="600">type&#39;free</text>')
            parts.append(f'<rect x="{hdr_left_x + 56:.1f}" y="{hy + d_pad_v + 3.5:.1f}" width="1.6" height="12.5" rx="0.8" fill="{p_acc}"/>')
            hdr_tag_x = hx + hw - d_pad_h - (40.0 if d_badge_pos == "top_right" else 0.0)
            parts.append(f'<text x="{hdr_tag_x:.1f}" y="{hy + d_pad_v + 13.5:.1f}" fill="{p_txt_sec}" font-size="9.5" font-family="monospace" text-anchor="end">中 · 全拼</text>')
            if d_show_div:
                div_y = hy + d_pad_v + h_hdr_h + 1.5
                parts.append(f'<line x1="{hx + d_pad_h:.1f}" y1="{div_y:.1f}" x2="{hx + hw - d_pad_h:.1f}" y2="{div_y:.1f}" stroke="{p_border}" stroke-opacity="0.65" stroke-width="0.85"/>')

        row_y = hy + d_pad_v + h_hdr_h + h_div_gap
        h_items = [
            ("1", "客制化", "", True),
            ("2", "主题工坊", "z't", False),
            ("3", "桌面端", "", False),
            ("4", "流畅", "", False),
        ]
        cx_h = hx + d_pad_h
        max_x_h = hx + hw - d_pad_h - 24.0
        idx_op = "0.52" if d_idx_style == "muted" else "0.95"
        for idx_s, word, cmt, is_1st in h_items:
            idx_w = 0.0 if d_idx_style == "hidden" else 13.0
            word_w = len(word) * 12.0
            cmt_w = (len(cmt) * 6.5 + 5.0) if cmt else 0.0
            item_w = idx_w + word_w + cmt_w + 16.0
            if cx_h + item_w > max_x_h:
                break
            if is_1st and use_hi_box:
                stroke_hi = f' stroke="{p_hi_bd}" stroke-width="{min(1.5, d_panel_bw):.1f}"' if d_panel_bw > 0.05 else ""
                parts.append(f'<rect x="{cx_h:.1f}" y="{row_y:.1f}" width="{item_w:.1f}" height="{h_row_h:.1f}" rx="{d_hi_rx:.1f}" fill="{hi_fill}"{stroke_hi}/>')
            elif is_1st and cand_style_v == "underline":
                parts.append(f'<rect x="{cx_h + 6:.1f}" y="{row_y + h_row_h - 3.2:.1f}" width="{item_w - 12:.1f}" height="2.6" rx="1.3" fill="{p_hi_bd}"/>')
            elif (not is_1st) and cand_style_v == "chip_all":
                parts.append(f'<rect x="{cx_h:.1f}" y="{row_y:.1f}" width="{item_w:.1f}" height="{h_row_h:.1f}" rx="{d_panel_rx:.1f}" fill="{p_chip_bg}" stroke="{p_chip_bd}" stroke-width="0.8"/>')

            tx_cur = cx_h + 8.0
            ty_mid = row_y + h_row_h * 0.5 + 4.2
            fg_word = p_hi_txt if is_1st else p_txt_pri
            if d_idx_style != "hidden":
                idx_fg = d_idx_col_custom or (p_hi_txt if is_1st else p_txt_sec)
                parts.append(f'<text x="{tx_cur:.1f}" y="{ty_mid - 0.3:.1f}" fill="{idx_fg}" fill-opacity="{idx_op}" font-size="10.0" font-family="monospace" font-weight="600">{idx_s}.</text>')
                tx_cur += idx_w
            parts.append(f'<text x="{tx_cur:.1f}" y="{ty_mid:.1f}" fill="{fg_word}"{d_font_attr} font-size="12.0" font-weight="{"700" if is_1st else "500"}">{html.escape(word)}</text>')
            if cmt:
                tx_cur += word_w + 4.0
                parts.append(f'<text x="{tx_cur:.1f}" y="{ty_mid - 0.4:.1f}" fill="{d_cmt_col}" font-size="9.5" font-family="monospace">{html.escape(cmt)}</text>')
            cx_h += item_w + d_gap

        parts.append(f'<text x="{hx + hw - d_pad_h - 2:.1f}" y="{row_y + h_row_h * 0.5 + 4.0:.1f}" fill="{p_txt_sec}" font-size="11" font-family="monospace" text-anchor="end">‹ ›</text>')

        # Info strip below horizontal candidate bar (left column only, x=38..480)
        info_y = max(hy + hh + 20.0, 718.0)
        pad_info = f"pad:{d_cfg['paddingH']:.0f}×{d_cfg['paddingV']:.0f}dp · gap:{d_cfg['itemSpacing']:.0f}dp · hiRx:{d_hi_rx:.0f}dp"
        if d_hi_bot:
            pad_info += f" · hiGrad:{p_hi_bg}→{d_hi_bot}"
        if d_badge_pos != "none":
            pad_info += f" · badge:{d_badge_pos}"
        parts.append(f'<text x="38" y="{min(726.0, info_y):.1f}" fill="#CBD5E1" font-size="9.2" font-family="monospace">{html.escape(meta_line[:84])}</text>')
        parts.append(f'<text x="38" y="{min(744.0, info_y + 17.0):.1f}" fill="#94A3B8" font-size="9.2" font-family="monospace">{html.escape(pad_info[:84])}</text>')
        asset_note_parts: List[str] = []
        if d_bd_img:
            asset_note_parts.append(f"desktopBackdropImage={d_bd_img} (α={d_bd_img_alpha:.2f})")
        if d_badge_img:
            asset_note_parts.append(f"desktopBadgeImage={d_badge_img}")
        if asset_note_parts:
            asset_note = "Pack: " + " | ".join(asset_note_parts)
        else:
            asset_note = "Unified Skin · Win TSF 进程内弹窗自动回退高对比纯色/渐变卡片"
        parts.append(f'<text x="38" y="{min(762.0, info_y + 34.0):.1f}" fill="#64748B" font-size="9.0" font-family="monospace">{html.escape(asset_note[:76])}</text>')

        # --- Right: Vertical Candidate Menu ---
        vx = 502.0
        vw = 276.0
        v_pad_v = max(5.0, min(11.0, d_cfg["paddingV"] * 0.65))
        v_hdr_h = 0.0 if d_hide_hdr else 20.0
        v_div_gap = 0.0 if d_hide_hdr else (5.0 if d_show_div else 2.5)
        v_row_h = 24.5
        v_gap = max(2.0, min(7.0, d_cfg["itemSpacing"] * 0.48))
        v_items = [
            ("1", "客制化", "k'z", True),
            ("2", "主题工坊", "z't", False),
            ("3", "全平台皮肤", "q'p", False),
            ("4", "极速输入", "j's", False),
        ]
        vh = v_pad_v * 2.0 + v_hdr_h + v_div_gap + len(v_items) * v_row_h + (len(v_items) - 1) * v_gap
        vy = 604.0 if (604.0 + vh <= 772.0) else max(598.0, 772.0 - vh)
        parts.extend(_render_panel_shell(vx, vy, vw, vh, "clipDeskV"))

        if not d_hide_hdr:
            vh_x = vx + d_pad_h + (40.0 if d_badge_pos == "top_left" else 0.0)
            parts.append(f'<text x="{vh_x:.1f}" y="{vy + v_pad_v + 13.0:.1f}" fill="{p_acc}"{d_font_attr} font-size="11.0" font-weight="600">ke&#39;zhi&#39;hua</text>')
            if d_show_div:
                vdiv_y = vy + v_pad_v + v_hdr_h + 1.5
                parts.append(f'<line x1="{vx + d_pad_h:.1f}" y1="{vdiv_y:.1f}" x2="{vx + vw - d_pad_h:.1f}" y2="{vdiv_y:.1f}" stroke="{p_border}" stroke-opacity="0.65" stroke-width="0.85"/>')

        cur_vy = vy + v_pad_v + v_hdr_h + v_div_gap
        row_inner_w = vw - d_pad_h * 2.0
        for idx_s, word, cmt, is_1st in v_items:
            if is_1st and use_hi_box:
                stroke_hi = f' stroke="{p_hi_bd}" stroke-width="{min(1.4, d_panel_bw):.1f}"' if d_panel_bw > 0.05 else ""
                parts.append(f'<rect x="{vx + d_pad_h:.1f}" y="{cur_vy:.1f}" width="{row_inner_w:.1f}" height="{v_row_h:.1f}" rx="{d_hi_rx:.1f}" fill="{hi_fill}"{stroke_hi}/>')
            elif is_1st and cand_style_v == "underline":
                parts.append(f'<rect x="{vx + d_pad_h + 6:.1f}" y="{cur_vy + v_row_h - 2.8:.1f}" width="{row_inner_w - 12:.1f}" height="2.4" rx="1.2" fill="{p_hi_bd}"/>')
            elif (not is_1st) and cand_style_v == "chip_all":
                parts.append(f'<rect x="{vx + d_pad_h:.1f}" y="{cur_vy:.1f}" width="{row_inner_w:.1f}" height="{v_row_h:.1f}" rx="{d_panel_rx:.1f}" fill="{p_chip_bg}" stroke="{p_chip_bd}" stroke-width="0.75"/>')

            tx_v = vx + d_pad_h + 8.0
            ty_v = cur_vy + v_row_h * 0.5 + 4.0
            fg_word = p_hi_txt if is_1st else p_txt_pri
            if d_idx_style != "hidden":
                idx_fg = d_idx_col_custom or (p_hi_txt if is_1st else p_txt_sec)
                parts.append(f'<text x="{tx_v:.1f}" y="{ty_v - 0.3:.1f}" fill="{idx_fg}" fill-opacity="{idx_op}" font-size="10.0" font-family="monospace" font-weight="600">{idx_s}.</text>')
                tx_v += 15.0
            parts.append(f'<text x="{tx_v:.1f}" y="{ty_v:.1f}" fill="{fg_word}"{d_font_attr} font-size="11.8" font-weight="{"700" if is_1st else "500"}">{html.escape(word)}</text>')
            cmt_right_x = vx + vw - d_pad_h - (42.0 if (d_badge_pos == "bottom_right" and idx_s == "4") else 8.0)
            parts.append(f'<text x="{cmt_right_x:.1f}" y="{ty_v - 0.3:.1f}" fill="{d_cmt_col}" font-size="9.5" font-family="monospace" text-anchor="end">{html.escape(cmt)}</text>')
            cur_vy += v_row_h + v_gap

        parts.append("</g>")

        extra_clips = (
            f'  <clipPath id="clipDeskH"><rect x="{hx:.1f}" y="{hy:.1f}" width="{hw:.1f}" height="{hh:.1f}" rx="{d_panel_rx:.1f}"/></clipPath>\n'
            f'  <clipPath id="clipDeskV"><rect x="{vx:.1f}" y="{vy:.1f}" width="{vw:.1f}" height="{vh:.1f}" rx="{d_panel_rx:.1f}"/></clipPath>'
        )
        return "\n".join(parts), extra_clips

    issues = audit_theme_dict(theme)
    err_cnt = sum(1 for i in issues if i["severity"] == "ERROR")
    warn_cnt = sum(1 for i in issues if i["severity"] == "WARNING")
    status_col = "#10B981" if err_cnt == 0 else "#FB7185"
    status_txt = f"PASS (0 Errors, {warn_cnt} Warnings)" if err_cnt == 0 else f"FAIL ({err_cnt} Errors, {warn_cnt} Warnings)"
    cand_mode = str(theme.get("candidateStyle", "chip_all"))
    pat_badge = f"v2-layers:{custom_bd_mode}" if backdrop_layers else (f"custom:{custom_bd_mode}" if custom_bd_path else pat_kind)
    qr_code = qr_payload_override or encode_offline_qr_payload(theme)
    qr_svg_block = render_qr_svg_group(qr_code, 620.0, 326.0, 160.0)

    panel2_pal = dark_c if (dark_c and layout is None) else c
    panel2_grad_id = "kbGradDark" if (dark_c and layout is None) else "kbGrad"
    panel2_title = (
        "2. 夜间双模伴侣盘 (darkColors) + 底纹巡检"
        if (dark_c and layout is None)
        else f"2. 紧凑 88% 极限高度 + 自由配列 ({layout.get('name', '标准') if layout else '标准26键'})"
    )
    panel2_h = 206 if (dark_c and layout is None) else 172
    d_top = _safe_hex_color(panel2_pal.get("keyboardCanvas"), canvas_top)
    d_bot = _safe_hex_color(panel2_pal.get("keyboardCanvasBottom"), d_top)
    pat_pri_main = pat_override or acc_bg

    # Pre-render keybeds and desktop preview so dynamically registered gradients populate `dynamic_defs`
    keybed1_svg = draw_keybed(24, 76, 372, 206, boxes_std, "1. 主色盘 100% 视口 + 四色撞色/底纹/挂件态", c, "kbGrad", "clipP1")
    keybed2_svg = draw_keybed(420, 76, 372, panel2_h, boxes_custom, panel2_title, panel2_pal, panel2_grad_id, "clipP2", compact_squeeze=(not (dark_c and layout is None)))
    desktop_panel_svg, desktop_extra_clips = draw_desktop_candidate_preview(c)
    bd_p3_svg = (
        _render_backdrop_layers_svg(backdrop_layers, 24, 314, 372, 222, "clipP3", custom_bd_mode, aspect_mode, pat_pri_main)
        if backdrop_layers
        else render_backdrop_pattern_svg(pat_kind, 24, 314, 372, 222, "clipP3", pat_pri_main, halo_col, pat_alpha * 1.15, custom_bd_path, custom_bd_mode, custom_bd_fill)
    )
    bd_p4_svg = (
        _render_backdrop_layers_svg(backdrop_layers, 420, 314, 372, 222, "clipP4", custom_bd_mode, aspect_mode, pat_pri_main)
        if backdrop_layers
        else render_backdrop_pattern_svg(pat_kind, 420, 314, 372, 222, "clipP4", pat_pri_main, halo_col, pat_alpha, custom_bd_path, custom_bd_mode, custom_bd_fill)
    )

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="804" viewBox="0 0 820 804">',
        "<defs>",
        f'  <linearGradient id="kbGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{canvas_top}"/><stop offset="100%" stop-color="{canvas_bot}"/></linearGradient>',
        f'  <linearGradient id="kbGradDark" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{d_top}"/><stop offset="100%" stop-color="{d_bot}"/></linearGradient>',
        '  <linearGradient id="deskWallGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#141926"/><stop offset="50%" stop-color="#1A2234"/><stop offset="100%" stop-color="#111827"/></linearGradient>',
        *dynamic_defs,
        '  <clipPath id="clipP1"><rect x="24" y="76" width="372" height="206" rx="12"/></clipPath>',
        f'  <clipPath id="clipP2"><rect x="420" y="76" width="372" height="{panel2_h}" rx="12"/></clipPath>',
        '  <clipPath id="clipP3"><rect x="24" y="314" width="372" height="222" rx="12"/></clipPath>',
        '  <clipPath id="clipP4"><rect x="420" y="314" width="372" height="222" rx="12"/></clipPath>',
        '  <clipPath id="clipP5"><rect x="24" y="574" width="768" height="204" rx="12"/></clipPath>',
        desktop_extra_clips,
        "</defs>",
        '<rect width="820" height="804" fill="#0B0D12"/>',
        f'<text x="24" y="30" fill="#F8FAFC" font-size="16" font-family="sans-serif" font-weight="bold">TypeFree Local Stress-Matrix Preview · {html.escape(str(theme.get("name", "")))} ({html.escape(str(theme.get("id", "")))})</text>',
        f'<text x="24" y="48" fill="{status_col}" font-size="11" font-family="monospace">Audit: {html.escape(status_txt)} | Shape: {html.escape(shape_kind)} | Pattern: {html.escape(pat_badge)} | Cand: {html.escape(cand_mode)} | Sound: {html.escape(sound_pack)}</text>',
        keybed1_svg,
        keybed2_svg,
        '<text x="24" y="306" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="bold">3. 语音脉冲面板 + 底纹显影 &amp; 报错横幅可读性巡检</text>',
        f'<rect x="24" y="314" width="372" height="222" rx="12" fill="url(#kbGrad)" stroke="{border_col}"/>',
        bd_p3_svg,
        f'<rect x="36" y="326" width="348" height="28" rx="8" fill="#E11D48" fill-opacity="0.16" stroke="#E11D48" stroke-width="0.9"/>',
        f'<text x="48" y="344" fill="{txt_pri}" font-size="11">⚠ 网络波动提示横幅可读性测试 · 点击重试</text>',
        f'<circle cx="210" cy="436" r="40" fill="{halo_col}" fill-opacity="0.24"/>',
        f'<circle cx="210" cy="436" r="28" fill="{acc_bg}"/>',
        f'<text x="210" y="441" fill="{acc_fg}" font-size="12" font-weight="bold" text-anchor="middle">按住说</text>',
        '<text x="420" y="306" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="bold">4. ✦ 子面板材质 &amp; 离线无损二维码 (扫码直装)</text>',
        f'<rect x="420" y="314" width="372" height="222" rx="12" fill="url(#kbGrad)" stroke="{border_col}"/>',
        bd_p4_svg,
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
        '<text x="24" y="564" fill="#94A3B8" font-size="12" font-family="monospace" font-weight="bold">5. 桌面端候选窗预览 (macOS / Windows · 横排 + 竖排 · 全平台统一皮肤巡检)</text>',
        desktop_panel_svg,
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


def audit_tfpack_bytes(pack_bytes: bytes) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    issues: List[Dict[str, Any]] = []
    if len(pack_bytes) > TFPACK_MAX_ARCHIVE_BYTES:
        issues.append({"field": "archiveSize", "severity": "ERROR", "message": f".tfpack 体积 ({len(pack_bytes)//1024} KB) 超出 1536 KB 安全上限"})
        return None, issues
    import io
    try:
        zf = zipfile.ZipFile(io.BytesIO(pack_bytes), "r")
    except Exception as exc:
        issues.append({"field": "zip", "severity": "ERROR", "message": f"非法的 ZIP/.tfpack 归档: {exc}"})
        return None, issues

    with zf:
        infos = [zi for zi in zf.infolist() if not zi.is_dir()]
        if len(infos) == 0:
            issues.append({"field": "entries", "severity": "ERROR", "message": ".tfpack 归档为空"})
            return None, issues
        if len(infos) > TFPACK_MAX_ENTRIES:
            issues.append({"field": "entries", "severity": "ERROR", "message": f".tfpack 条目数 ({len(infos)}) 超出上限 {TFPACK_MAX_ENTRIES}"})
        total_uncomp = 0
        manifest_obj: Optional[Dict[str, Any]] = None
        entry_set = set()
        saw_legacy_manifest_json = False
        for zi in infos:
            rel = zi.filename.replace("\\", "/").strip("/")
            if not rel or ".." in rel or ":" in rel or zi.filename.startswith("/"):
                issues.append({"field": zi.filename, "severity": "ERROR", "message": f"检测到不安全路径越界条目: {zi.filename}"})
                continue
            entry_set.add(rel)
            ext = Path(rel).suffix.lower()
            if ext not in TFPACK_ALLOWED_EXTS:
                issues.append({"field": rel, "severity": "ERROR", "message": f"禁止打包非白名单扩展名 '{ext}'"})
                continue
            data_b = zf.read(zi)
            total_uncomp += len(data_b)
            if total_uncomp > TFPACK_MAX_UNCOMPRESSED_BYTES:
                issues.append({"field": "uncompressedSize", "severity": "ERROR", "message": ".tfpack 解压后总大小超出 4096 KB 安全上限"})
                break
            if ext in (".ogg", ".wav") and len(data_b) > TFPACK_MAX_AUDIO_BYTES:
                issues.append({"field": rel, "severity": "ERROR", "message": f"音频采样 '{rel}' ({len(data_b)//1024} KB) 超出单文件 48 KB 上限"})
            if rel == "manifest.json":
                saw_legacy_manifest_json = True
            if rel in ("theme.json", "manifest.tftheme.json") or (manifest_obj is None and "/" not in rel and rel.endswith(".tftheme.json")):
                try:
                    manifest_obj = json.loads(data_b.decode("utf-8"))
                except Exception as exc:
                    issues.append({"field": rel, "severity": "ERROR", "message": f"theme.json 语法损坏: {exc}"})
        if manifest_obj is None:
            msg = (
                "客户端仅识别根目录 theme.json 或 manifest.tftheme.json（不识别 manifest.json，请重命名为 theme.json）"
                if saw_legacy_manifest_json
                else ".tfpack 缺少根目录 theme.json 清单"
            )
            issues.append({"field": "theme.json", "severity": "ERROR", "message": msg})
        elif isinstance(manifest_obj, dict):
            issues.extend(audit_theme_dict(manifest_obj))
            pa_obj = manifest_obj.get("packAssets")
            if isinstance(pa_obj, dict):
                for pk_f in (
                    "backdropImage", "darkBackdropImage", "spaceBarImage", "spaceBarPressedImage", "enterKeyImage",
                    "keyAtlasImage", "keyAtlasPressedImage", "keyFrame9SliceImage", "keyFontFile",
                    "overhangIdleImage", "overhangLeftImage", "overhangRightImage",
                    "desktopBackdropImage", "desktopBadgeImage",
                    "desktopBackdrop", "desktopBadge",
                    "audioTap1", "audioTap2", "audioSpace", "audioEnter", "audioRelease",
                ):
                    ref_p = str(pa_obj.get(pk_f) or "").strip().replace("\\", "/")
                    if ref_p.startswith("./"):
                        ref_p = ref_p[2:]
                    if ref_p and ref_p not in entry_set:
                        issues.append({"field": f"packAssets.{pk_f}", "severity": "ERROR", "message": f"清单引用的资源文件 '{ref_p}' 未包含在 .tfpack 压缩包内"})
                ki_obj = pa_obj.get("keyImages")
                if isinstance(ki_obj, dict):
                    for kk, kv in ki_obj.items():
                        ref_k = str(kv or "").strip().replace("\\", "/")
                        if ref_k.startswith("./"):
                            ref_k = ref_k[2:]
                        if ref_k and ref_k not in entry_set:
                            issues.append({"field": f"packAssets.keyImages.{kk}", "severity": "ERROR", "message": f"清单引用的按键图片 '{ref_k}' 未包含在 .tfpack 压缩包内"})
        else:
            issues.append({"field": "theme.json", "severity": "ERROR", "message": "theme.json 根节点必须是对象"})
            manifest_obj = None
    return manifest_obj, issues


def lint_single_path(target: Path, as_json: bool) -> Tuple[int, Dict[str, Any]]:
    if not target.is_file():
        rep = {"ok": False, "file": str(target), "issues": [{"field": "file", "severity": "ERROR", "message": f"File not found: {target}"}]}
        if not as_json:
            print(f"[FAIL ✗] {target}: File not found")
        return 2, rep
    raw_bytes = target.read_bytes()
    if target.suffix.lower() == ".tfpack":
        manifest_obj, issues = audit_tfpack_bytes(raw_bytes)
        errors = [i for i in issues if i["severity"] == "ERROR"]
        ok = len(errors) == 0
        sha = hashlib.sha256(raw_bytes).hexdigest()
        tid = (manifest_obj or {}).get("id", "")
        report = {
            "ok": ok,
            "kind": "tfpack",
            "id": tid,
            "file": str(target),
            "sha256": sha,
            "qr": encode_tfpack_qr_token(tid or target.stem, sha) if tid else "",
            "errorCount": len(errors),
            "warningCount": len(issues) - len(errors),
            "issues": issues,
        }
        if not as_json:
            badge = "PASS ✓" if ok else "FAIL ✗"
            print(f"[{badge}] {target.name} (tfpack: {tid or '<missing-id>'}) | {len(raw_bytes)/1024:.1f} KB | sha256={sha[:16]}…")
            for item in issues:
                print(f"  - [{item['severity']}] {item['field']}: {item['message']}")
        return (0 if ok else 1), report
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
    pre_issues = (
        [i for i in compile_layout_boxes(primary_data)[1] if i["severity"] == "ERROR"]
        if _is_layout_dict(primary_data)
        else [i for i in audit_theme_dict(primary_data) if i["severity"] == "ERROR"]
    )
    if pre_issues and not getattr(args, "force", False):
        print(f"✗ Refusing to render artifact with {len(pre_issues)} errors (run `tf-theme lint` first):", file=sys.stderr)
        for it in pre_issues:
            print(f"  - {it['field']}: {it['message']}", file=sys.stderr)
        return 1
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
    qr_ver = (len(build_qr_matrix(qr_override)) - 17) // 4
    if qr_ver > 15:
        print(
            f"⚠ 提示: 离线码密度较高 (QR v{qr_ver}, {len(qr_override)} chars)，四宫格内嵌码模块较小；"
            f"真机扫码请额外生成高清独立二维码: ./tools/tf-theme qr {args.file} --size 720 --out {out.with_name(out.stem + '-qr.svg')}"
        )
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


def _auto_slice_art_into_dir(art_path: Path, stage_assets_dir: Path) -> List[str]:
    """Slices a source image into bounded backdrop.png (960x580) + spacebar.png (440x110) using macOS sips or copy fallback."""
    stage_assets_dir.mkdir(parents=True, exist_ok=True)
    created: List[str] = []
    if not art_path.is_file():
        raise FileNotFoundError(f"--auto-slice-art source image not found: {art_path}")
    backdrop_out = stage_assets_dir / "backdrop.png"
    space_out = stage_assets_dir / "spacebar.png"
    sips_bin = shutil.which("sips")
    if sips_bin:
        subprocess.run([sips_bin, "-s", "format", "png", "-Z", "880", str(art_path), "--out", str(backdrop_out)], check=True, capture_output=True)
        subprocess.run([sips_bin, "-s", "format", "png", "-z", "120", "460", str(art_path), "--out", str(space_out)], check=True, capture_output=True)
    else:
        shutil.copy2(art_path, backdrop_out)
        shutil.copy2(art_path, space_out)
    created.extend(["assets/backdrop.png", "assets/spacebar.png"])
    return created


def cmd_pack(args: argparse.Namespace) -> int:
    src = Path(args.source)
    import io
    import tempfile

    with tempfile.TemporaryDirectory(prefix="tfpack_stage_") as tmp_s:
        stage = Path(tmp_s)
        if src.is_dir():
            for item in sorted(src.rglob("*")):
                if item.is_file() and not item.name.startswith("."):
                    rel = item.relative_to(src)
                    dst = stage / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(item, dst)
        elif src.is_file() and src.suffix.lower() == ".json":
            shutil.copy2(src, stage / "theme.json")
            for sub_name in ("assets", "audio"):
                sib = src.parent / sub_name
                if sib.is_dir():
                    shutil.copytree(sib, stage / sub_name, dirs_exist_ok=True)
        else:
            print(f"✗ Source must be a pack directory or theme.json file: {src}", file=sys.stderr)
            return 2

        manifest_file = stage / "theme.json"
        if not manifest_file.is_file():
            candidates = list(stage.glob("*.tftheme.json")) + list(stage.glob("*.json"))
            if not candidates:
                print("✗ Missing theme.json inside pack directory", file=sys.stderr)
                return 2
            shutil.move(str(candidates[0]), str(manifest_file))

        if args.auto_slice_art:
            _auto_slice_art_into_dir(Path(args.auto_slice_art), stage / "assets")

        manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
        pa = dict(manifest_data.get("packAssets") or {})
        for field_k, rel_candidates in [
            ("backdropImage", ["assets/backdrop.webp", "assets/backdrop.png"]),
            ("spaceBarImage", ["assets/spacebar.webp", "assets/spacebar.png"]),
            ("spaceBarPressedImage", ["assets/spacebar_pressed.webp", "assets/spacebar_pressed.png"]),
            ("enterKeyImage", ["assets/enter.webp", "assets/enter.png"]),
            ("keyAtlasImage", ["assets/key_atlas.webp", "assets/key_atlas.png", "assets/atlas.webp", "assets/atlas.png"]),
            ("overhangIdleImage", ["assets/overhang_idle.webp", "assets/overhang_idle.png"]),
            ("overhangLeftImage", ["assets/overhang_left.webp", "assets/overhang_left.png"]),
            ("overhangRightImage", ["assets/overhang_right.webp", "assets/overhang_right.png"]),
            ("desktopBackdropImage", ["assets/desktop_backdrop.webp", "assets/desktop_backdrop.png", "assets/desktop_bg.webp", "assets/desktop_bg.png"]),
            ("desktopBadgeImage", ["assets/desktop_badge.webp", "assets/desktop_badge.png"]),
            ("audioTap1", ["audio/tap_1.ogg", "audio/tap_1.wav"]),
            ("audioTap2", ["audio/tap_2.ogg", "audio/tap_2.wav"]),
            ("audioSpace", ["audio/space.ogg", "audio/space.wav"]),
            ("audioEnter", ["audio/enter.ogg", "audio/enter.wav"]),
        ]:
            if not pa.get(field_k):
                for rc in rel_candidates:
                    if (stage / rc).is_file():
                        pa[field_k] = rc
                        break
        if args.download_url:
            pa["packDownloadUrl"] = str(args.download_url).strip()
        if pa:
            manifest_data["packAssets"] = pa
        manifest_data.setdefault("schema", "typefree.theme.v2")
        manifest_file.write_text(json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        buf = io.BytesIO()
        files_to_pack = sorted(
            [p for p in stage.rglob("*") if p.is_file() and not p.name.startswith(".")],
            key=lambda p: (0 if p.name == "theme.json" else 1, p.relative_to(stage).as_posix()),
        )
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for fp in files_to_pack:
                rel_posix = fp.relative_to(stage).as_posix()
                zi = zipfile.ZipInfo(rel_posix, date_time=(2026, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                zf.writestr(zi, fp.read_bytes())

        pack_bytes = buf.getvalue()
        _, issues = audit_tfpack_bytes(pack_bytes)
        errors = [i for i in issues if i["severity"] == "ERROR"]
        if errors and not args.force:
            print(f"✗ Refusing to build .tfpack with {len(errors)} validation error(s):", file=sys.stderr)
            for err in errors:
                print(f"  - [{err['field']}] {err['message']}", file=sys.stderr)
            return 1

        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(pack_bytes)
        sha_hex = hashlib.sha256(pack_bytes).hexdigest()
        qr_target = str(args.download_url or manifest_data.get("id") or out_path.stem).strip()
        qr_token = encode_tfpack_qr_token(qr_target, sha_hex)
        if args.qr_out:
            qr_svg_path = Path(args.qr_out)
            qr_svg_path.parent.mkdir(parents=True, exist_ok=True)
            qr_svg_path.write_text(render_qr_svg(qr_token, box_px=360), encoding="utf-8")
        if getattr(args, "bazaar_json_out", None):
            bazaar_manifest = json.loads(json.dumps(manifest_data))
            bazaar_pa = dict(bazaar_manifest.get("packAssets") or {})
            bazaar_pa["packSha256Prefix16"] = sha_hex[:16]
            if args.download_url:
                bazaar_pa["packDownloadUrl"] = str(args.download_url).strip()
            bazaar_manifest["packAssets"] = bazaar_pa
            bazaar_json_path = Path(args.bazaar_json_out)
            bazaar_json_path.parent.mkdir(parents=True, exist_ok=True)
            bazaar_json_path.write_text(json.dumps(bazaar_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"✓ Packed {out_path} ({len(pack_bytes)/1024:.1f} KB, {len(files_to_pack)} entries)")
        print(f"  sha256 : {sha_hex}")
        print(f"  qr     : {qr_token}")
        if getattr(args, "bazaar_json_out", None):
            print(f"  bazaar : {args.bazaar_json_out} (packSha256Prefix16={sha_hex[:16]})")
        return 0


def _resolve_git_last_commit_date(src_dir: Path, rel_path: str) -> str:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(src_dir), "log", "-1", "--format=%cs", "--", rel_path],
            stderr=subprocess.DEVNULL,
            timeout=5,
        ).decode("utf-8", errors="ignore").strip()
        if len(out) == 10 and out[4] == "-" and out[7] == "-":
            return out
    except Exception:
        pass
    return ""


def cmd_build_bazaar(args: argparse.Namespace) -> int:
    src_dir = Path(args.dir)
    themes_out: List[Dict[str, Any]] = []
    layouts_out: List[Dict[str, Any]] = []
    schemas_out: List[Dict[str, Any]] = []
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
        rel = fp.relative_to(src_dir).as_posix()
        if data.get("schema") == "typefree.schema.v1" or fp.name.endswith(".tfschema.json"):
            sid = str(data.get("id") or "").strip()
            sname = str(data.get("name") or "").strip()
            zip_name = str(data.get("zipFile") or f"{sid}.zip").strip()
            zip_path = fp.parent / zip_name
            pinned_url = str(data.get("url") or "").strip()
            pinned_sha = str(data.get("sha256") or "").strip().lower()
            try:
                pinned_size = int(data.get("sizeBytes") or 0)
            except Exception as exc:
                rejected.append(f"{rel}: invalid sizeBytes ({exc})")
                continue
            if not sid or not sname:
                rejected.append(f"{rel}: missing id or name")
                continue
            entry = dict(data)
            if zip_path.is_file():
                zip_bytes = zip_path.read_bytes()
                if not pinned_url:
                    entry["path"] = zip_path.relative_to(src_dir).as_posix()
                elif not pinned_url.startswith(("https://github.com/", "https://raw.githubusercontent.com/")):
                    rejected.append(f"{rel}: schema url must start with https://github.com/ or https://raw.githubusercontent.com/")
                    continue
                entry["sizeBytes"] = len(zip_bytes)
                entry["sha256"] = hashlib.sha256(zip_bytes).hexdigest()
            elif (
                pinned_url.startswith(("https://github.com/", "https://raw.githubusercontent.com/"))
                and len(pinned_sha) == 64
                and pinned_size > 0
            ):
                entry["url"] = pinned_url
                entry["sizeBytes"] = pinned_size
                entry["sha256"] = pinned_sha
            else:
                rejected.append(f"{rel}: missing local {zip_name} or valid GitHub pinned (url, sha256, sizeBytes)")
                continue
            schemas_out.append(entry)
            continue
        is_layout = _is_layout_dict(data)
        sha = hashlib.sha256(raw_bytes).hexdigest()
        try:
            if is_layout:
                _, issues = compile_layout_boxes(data)
            else:
                issues = audit_theme_dict(data)
        except Exception as exc:
            rejected.append(f"{rel}: validation exception ({exc})")
            continue
        errs = [i for i in issues if i["severity"] == "ERROR"]
        if errs:
            rejected.append(f"{rel}: {errs[0]['message']}")
            continue
        if not is_layout and isinstance(data.get("packAssets"), dict) and data["packAssets"]:
            pa_bazaar = data["packAssets"]
            pa_sha = str(pa_bazaar.get("packSha256Prefix16") or "").strip().lower()
            pa_url = str(pa_bazaar.get("packDownloadUrl") or "").strip()
            if not re.match(r"^[0-9a-f]{16,64}$", pa_sha):
                rejected.append(f"{rel}: themes declaring packAssets in Bazaar index must specify packAssets.packSha256Prefix16 (16..64 hex chars)")
                continue
            if pa_url and (
                not pa_url.startswith(("https://github.com/", "https://raw.githubusercontent.com/"))
                or not pa_url.lower().endswith(".tfpack")
            ):
                rejected.append(f"{rel}: packAssets.packDownloadUrl in Bazaar index must point to a GitHub .tfpack URL (https://github.com/... or https://raw.githubusercontent.com/...)")
                continue
        entry = dict(data)
        if not str(entry.get("updatedAt") or entry.get("updated") or "").strip():
            git_date = _resolve_git_last_commit_date(src_dir, rel)
            if git_date:
                entry["updatedAt"] = git_date
        entry["path"] = rel
        entry["sha256"] = sha
        if is_layout:
            layouts_out.append(entry)
        else:
            themes_out.append(entry)

    themes_out.sort(key=lambda t: (0 if t.get("id") == "zelda-sheikah-slate" else 1, str(t.get("id", ""))))
    schema_order = {
        "xkjd6": 0,
        "yi": 1,
        "cangjie5": 2,
        "quick5": 3,
        "pinyin_simp": 4,
        "luna_pinyin": 5,
    }
    schemas_out.sort(key=lambda s: (schema_order.get(str(s.get("id", "")), 99), str(s.get("id", ""))))

    out_file = Path(args.out)
    hidden_builtins: List[str] = []
    for candidate_index in (out_file, src_dir / "bazaar" / "index.json"):
        if candidate_index.is_file():
            try:
                existing_obj = json.loads(candidate_index.read_text(encoding="utf-8"))
                raw_hidden = existing_obj.get("hiddenBuiltinThemeIds") if isinstance(existing_obj, dict) else None
                if isinstance(raw_hidden, list):
                    seen_hidden = set()
                    for item in raw_hidden:
                        tid = str(item or "").strip().lower()
                        if tid and tid not in seen_hidden:
                            seen_hidden.add(tid)
                            hidden_builtins.append(tid)
                    break
            except Exception:
                pass

    index_obj: Dict[str, Any] = {
        "schema": "typefree.bazaar.index.v1",
    }
    if hidden_builtins:
        index_obj["hiddenBuiltinThemeIds"] = hidden_builtins
    index_obj.update({
        "themeCount": len(themes_out),
        "layoutCount": len(layouts_out),
        "schemaCount": len(schemas_out),
        "themes": themes_out,
        "layouts": layouts_out,
        "schemas": schemas_out,
    })
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(index_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"✓ Built Bazaar index at {out_file}: {len(themes_out)} themes, "
        f"{len(layouts_out)} layouts, {len(schemas_out)} schemas ({len(rejected)} rejected)"
    )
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
    p_render.add_argument("--force", action="store_true")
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

    p_pack = sub.add_parser("pack", help="Build and audit a .tfpack rich theme archive (<= 1.5 MB) with TFPACK: QR token")
    p_pack.add_argument("source", help="Directory containing theme.json + assets/ + audio/, or path to theme.json")
    p_pack.add_argument("--out", required=True, help="Output .tfpack archive path")
    p_pack.add_argument("--auto-slice-art", default=None, help="Optional source artwork to slice into backdrop.png + spacebar.png")
    p_pack.add_argument("--download-url", default=None, help="Optional HTTPS URL for TFPACK: QR token")
    p_pack.add_argument("--qr-out", default=None, help="Optional output .svg path for TFPACK: QR code")
    p_pack.add_argument("--bazaar-json-out", default=None, help="Optional output .tftheme.json hybrid manifest with packSha256Prefix16 for Bazaar PRs")
    p_pack.add_argument("--force", action="store_true")
    p_pack.set_defaults(func=cmd_pack)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
