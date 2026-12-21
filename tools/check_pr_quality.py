#!/usr/bin/env python3
"""
TypeFree Bazaar PR Quality & Anti-Clone Gate (`check_pr_quality.py`)
====================================================================
Zero-dependency Python 3.8+ quality checker for Pull Requests to `typefree-bazaar`.
Checks:
1. Theme richness: rejects bare color-swap submissions lacking sensory coordination
   (shape / sound / particle / mascot / candidateStyle / font / dual-mode / transparency).
2. Palette anti-clone distance: computes weighted RGB distance across core theme colors
   against all other themes in `themes/` to flag near-duplicate color tweaks.
3. Layout completeness: requires clear scenario description and tags.
4. Emits an optional Markdown summary for GitHub Actions PR comments.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


CORE_COLOR_WEIGHTS: List[Tuple[str, float]] = [
    ("keyboardCanvas", 1.2),
    ("keyCapBg", 1.3),
    ("keyCapSecondaryBg", 0.9),
    ("accentKeyBg", 1.2),
    ("keyTextPrimary", 1.0),
]

CLONE_ERROR_THRESHOLD = 14.0
CLONE_WARN_THRESHOLD = 26.0


def parse_rgb(raw: Any) -> Optional[Tuple[int, int, int]]:
    if not isinstance(raw, str):
        return None
    s = raw.strip().lstrip("#")
    try:
        if len(s) == 6:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        if len(s) == 8:
            return (int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16))
    except ValueError:
        return None
    return None


def _safe_float(raw: Any, default: float) -> float:
    if raw is None or isinstance(raw, bool):
        return default
    try:
        v = float(raw)
        return v if math.isfinite(v) else default
    except Exception:
        return default


def palette_distance(a: Dict[str, Any], b: Dict[str, Any]) -> Optional[float]:
    ca = a.get("colors")
    cb = b.get("colors")
    if not isinstance(ca, dict) or not isinstance(cb, dict):
        return None
    total_w = 0.0
    weighted_sum = 0.0
    for key, w in CORE_COLOR_WEIGHTS:
        ra = parse_rgb(ca.get(key))
        rb = parse_rgb(cb.get(key))
        if ra is None or rb is None:
            continue
        dist = math.sqrt((ra[0] - rb[0]) ** 2 + (ra[1] - rb[1]) ** 2 + (ra[2] - rb[2]) ** 2)
        weighted_sum += dist * w
        total_w += w
    if total_w == 0.0:
        return None
    return weighted_sum / total_w


def theme_sensory_traits(data: Dict[str, Any]) -> List[str]:
    traits: List[str] = []
    if str(data.get("shapeKind", "rounded")).lower() != "rounded":
        traits.append(f"shapeKind={data.get('shapeKind')}")
    if str(data.get("soundPackId", "system")).lower() != "system":
        traits.append(f"soundPackId={data.get('soundPackId')}")
    if str(data.get("particleEffect", "none")).lower() != "none":
        traits.append(f"particleEffect={data.get('particleEffect')}")
    if str(data.get("overhangMascot", "none")).lower() != "none":
        traits.append(f"overhangMascot={data.get('overhangMascot')}")
    if str(data.get("candidateStyle", "chip_all")).lower() != "chip_all":
        traits.append(f"candidateStyle={data.get('candidateStyle')}")
    if str(data.get("fontKind", "default")).lower() != "default":
        traits.append(f"fontKind={data.get('fontKind')}")
    if str(data.get("cornerSticker", "none")).lower() != "none":
        traits.append(f"cornerSticker={data.get('cornerSticker')}")
    if str(data.get("customStickerPath") or "").strip():
        traits.append("customStickerPath(svg)")
    if str(data.get("backdropPattern", "none")).lower() != "none":
        traits.append(f"backdropPattern={data.get('backdropPattern')}")
    if str(data.get("customBackdropPath") or "").strip():
        traits.append(f"customBackdropPath({data.get('customBackdropMode', 'tile')})")
    if str(data.get("spaceBarLabel") or "").strip() or str(data.get("spaceBarTicker") or "").strip():
        traits.append("spaceBarInscription")
    if isinstance(data.get("keyAccents"), dict) and data["keyAccents"]:
        traits.append(f"keyAccents({len(data['keyAccents'])})")
    if isinstance(data.get("darkColors"), dict) and data["darkColors"]:
        traits.append("dualMode(darkColors)")
    key_alpha = _safe_float(data.get("keyCapAlpha"), 1.0)
    if key_alpha < 0.99:
        traits.append(f"keyCapAlpha={key_alpha}")
    if str(data.get("shadowStyle", "hard_rim")).lower() != "hard_rim":
        traits.append(f"shadowStyle={data.get('shadowStyle')}")
    if str(data.get("shaderEffect", "none")).lower() != "none":
        traits.append(f"shaderEffect={data.get('shaderEffect')}")
    s_pitch = _safe_float(data.get("soundPitch"), 1.0)
    s_bright = _safe_float(data.get("soundBrightness"), 1.0)
    if abs(s_pitch - 1.0) > 0.01 or abs(s_bright - 1.0) > 0.01:
        traits.append("acousticTuning(pitch/brightness)")
    non_empty_canvases = [
        vk
        for vk in ("backdropLayers", "spaceBarLayers", "enterKeyLayers", "topOverhangLayers")
        if isinstance(data.get(vk), list)
        and any(isinstance(it, dict) and str(it.get("path") or "").strip() for it in data[vk])
    ]
    if non_empty_canvases:
        traits.append(f"v2VectorLayers({'+'.join(non_empty_canvases)})")
    pack_assets = data.get("packAssets")
    if isinstance(pack_assets, dict) and str(pack_assets.get("packSha256Prefix16") or "").strip():
        traits.append("hybridTfPackArchive")
    colors_obj = data.get("colors")
    if isinstance(colors_obj, dict):
        has_real_grad = False
        for top_k, bot_k in (
            ("keyCapBg", "keyCapBgBottom"),
            ("keyCapSecondaryBg", "keyCapSecondaryBgBottom"),
            ("spaceBarBg", "spaceBarBgBottom"),
            ("accentKeyBg", "accentKeyBgBottom"),
        ):
            r_top = parse_rgb(colors_obj.get(top_k) or colors_obj.get("keyCapBg"))
            r_bot = parse_rgb(colors_obj.get(bot_k))
            if r_bot is not None and r_top != r_bot:
                has_real_grad = True
                break
        if has_real_grad:
            traits.append("keycapMicroGradient(*BgBottom)")
    return traits


def load_json_safe(path: Path) -> Optional[Dict[str, Any]]:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="TypeFree Bazaar PR quality & anti-clone gate")
    parser.add_argument("--repo-root", default=".", help="Path to bazaar repo root")
    parser.add_argument("--targets", nargs="*", default=[], help="Specific changed JSON files to gate")
    parser.add_argument("--all", action="store_true", help="Audit all themes and layouts")
    parser.add_argument("--markdown-out", default="", help="Optional path to write Markdown audit report")
    args = parser.parse_args()

    root = Path(args.repo_root).resolve()
    all_theme_files = sorted((root / "themes").glob("*.json")) if (root / "themes").exists() else []
    all_layout_files = sorted((root / "layouts").glob("*.json")) if (root / "layouts").exists() else []

    all_themes: Dict[str, Tuple[Path, Dict[str, Any]]] = {}
    for p in all_theme_files:
        data = load_json_safe(p)
        if data and data.get("id"):
            all_themes[str(data["id"])] = (p, data)

    if args.all or not args.targets:
        target_files = all_theme_files + all_layout_files
    else:
        target_files = [Path(t).resolve() for t in args.targets if Path(t).exists() and t.endswith(".json")]

    errors: List[str] = []
    warnings: List[str] = []
    md_rows: List[str] = []

    for tf in target_files:
        data = load_json_safe(tf)
        if not data:
            errors.append(f"`{tf.name}`: JSON 无法解析")
            continue

        schema = str(data.get("schema", ""))
        item_id = str(data.get("id", tf.stem))
        item_name = str(data.get("name", item_id))
        desc = str(data.get("description", "")).strip()
        tags = data.get("tags", [])
        rel_path = tf.relative_to(root) if str(tf).startswith(str(root)) else tf

        item_errs: List[str] = []
        item_warns: List[str] = []

        if len(desc) < 10:
            item_warns.append(f"description 偏短（{len(desc)} 字），建议补充设计理念或适用场景（>=10 字）")
        if not isinstance(tags, list) or len(tags) < 1:
            item_warns.append("建议至少填写 1 个 tags 便于集市分类检索")

        if schema in ("typefree.theme.v1", "typefree.theme.v2") or tf.parent.name == "themes":
            traits = theme_sensory_traits(data)
            if len(traits) < 3:
                item_errs.append(
                    f"感官协同维度不足（当前仅 {len(traits)} 项：{', '.join(traits) or '无'}），"
                    "拒绝纯换底色投稿；请至少协同设计 >=3 项（键帽外形/音效/粒子/挂件/候选样式/字体/角标/半透/日夜双色）"
                )

            # Anti-clone distance check against all other themes
            nearest_id = ""
            nearest_dist = 999.0
            nearest_same_signature = False
            cur_sig = (
                str(data.get("shapeKind", "rounded")).lower(),
                str(data.get("soundPackId", "system")).lower(),
                str(data.get("overhangMascot", "none")).lower(),
                str(data.get("candidateStyle", "chip_all")).lower(),
            )
            for other_id, (other_path, other_data) in all_themes.items():
                if other_path.resolve() == tf.resolve():
                    continue
                if other_id == item_id:
                    item_errs.append(f"与 `{other_path.name}` 存在重复 id: `{item_id}`")
                    continue
                d = palette_distance(data, other_data)
                if d is not None and d < nearest_dist:
                    nearest_dist = d
                    nearest_id = other_id
                    other_sig = (
                        str(other_data.get("shapeKind", "rounded")).lower(),
                        str(other_data.get("soundPackId", "system")).lower(),
                        str(other_data.get("overhangMascot", "none")).lower(),
                        str(other_data.get("candidateStyle", "chip_all")).lower(),
                    )
                    nearest_same_signature = (other_sig == cur_sig)

            if nearest_id:
                if nearest_dist < CLONE_ERROR_THRESHOLD and nearest_same_signature:
                    item_errs.append(
                        f"疑似与已有皮肤 `{nearest_id}` 高度撞款（核心色盘加权欧氏距离 {nearest_dist:.1f} < {CLONE_ERROR_THRESHOLD} 且形态/音效/挂件/候选样式完全相同）"
                    )
                elif nearest_dist < CLONE_WARN_THRESHOLD:
                    item_warns.append(
                        f"与已有皮肤 `{nearest_id}` 色盘较接近（加权距离 {nearest_dist:.1f}），人工终审将重点核对视觉区分度"
                    )

            status = "❌ FAIL" if item_errs else ("⚠️ WARN" if item_warns else "✅ PASS")
            md_rows.append(
                f"| `{rel_path}` | {item_name} | 皮肤 | {len(traits)} 项 | {nearest_dist:.1f} ({nearest_id or '-'}) | {status} |"
            )

        elif schema == "typefree.layout.v1" or tf.parent.name == "layouts":
            mode = "2D自由坐标" if data.get("positionedKeys") else "N行权重阵列"
            if len(desc) < 12:
                item_errs.append("自定义配列必须填写 >=12 字的 description，说明针对的手感或人体工学场景")
            status = "❌ FAIL" if item_errs else ("⚠️ WARN" if item_warns else "✅ PASS")
            md_rows.append(
                f"| `{rel_path}` | {item_name} | 配列({mode}) | - | - | {status} |"
            )

        for e in item_errs:
            errors.append(f"`{rel_path}`: {e}")
        for w in item_warns:
            warnings.append(f"`{rel_path}`: {w}")

    lines: List[str] = [
        "### TypeFree Bazaar 自动化质量与防撞款体检报告",
        "",
        "| 文件 | 名称 | 类型 | 感官协同 | 最近色盘距离 | 结果 |",
        "| :--- | :--- | :--- | :---: | :---: | :---: |",
        *md_rows,
        "",
    ]
    if errors:
        lines.append("#### ❌ 阻塞项（需修改后重新推送）")
        for e in errors:
            lines.append(f"- {e}")
        lines.append("")
    if warnings:
        lines.append("#### ⚠️ 提示项（人工终审参考）")
        for w in warnings:
            lines.append(f"- {w}")
        lines.append("")
    if not errors:
        lines.append("✅ 自动化质检通过！请确认 PR 描述中已附 **2 张真机实拍截图**（普通打字态 + 候选词/语音/军师态），维护者将在 48 小时内完成终审。")

    report = "\n".join(lines)
    print(report)

    if args.markdown_out:
        Path(args.markdown_out).write_text(report, encoding="utf-8")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
