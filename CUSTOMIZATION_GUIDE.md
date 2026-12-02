# TypeFree 个性化定制全维度指南与实战示例

本文档面向普通用户与创作者，用直观的例子说明在 TypeFree 中**哪些外观、手感、声音、按键位置与词库可以自由定制**，以及如何直接把需求发给任意 AI（Claude Code、Cursor、Antigravity、Codex、豆包、DeepSeek、Kimi、ChatGPT 等）一键生成并通过扫码或复制立即生效。

---

## 一、先看全景：你一共能改哪些东西？

TypeFree 把定制能力拆成互不干扰的 **3 个独立模块**（换皮肤不会弄乱键位，换键位不会影响配色，导词库不会覆盖外观）：

| 定制模块 | 你可以改的具体内容 | 上机方式 |
| :--- | :--- | :--- |
| **1. 外观、多层矢量与 `.tfpack` 破框皮肤（`.tftheme.json` / `.tfpack`）** | 26+ 项独立色槽与球帽上下微渐变（`*BgBottom`）、v2.0 四大区域多层分色矢量插画（底板/空格/回车/顶沿探头挂件）、`.tfpack` 32 键半高底座探头破框插画包 + 描边气泡角标、毛玻璃折射/全息闪卡着色器、日夜双色盘、7 种键帽轮廓、5 款合成机械轴体音（支持音高/明亮度微调）或自定义采样音频 | `📷 扫码（TF2: / TFPACK:）` / 手机复制顶栏一键试戴 / 定制工坊导入 `.tfpack` |
| **2. 物理按键配列（`.tflayout.json`）** | 3~7 行任意行高比例、任意按键两键互换、单键宽度权重、分裂键盘留白、2D 自由坐标（跨两行大回车、中置大退格、左右双空格、单手扇形聚拢）、19 种功能键角色、每个键独立的上滑与长按字符 | `📷 扫码（TFL2:）` / 手机复制顶栏一键启用 / `+ 导入` |
| **3. 个人词库、变长顶功方案与语音热词** | 星空键道6 / 五笔86 / 虎码字词 / 虎码单字 / 逸码 / 仓颉5 / 速成5 / 朙月拼音 / 袖珍简拼一键部署（官方完整版支持全部一键下载，纯开源版内置前 4 款并支持 `.zip` 导入）、全拼/九键/6 种双拼共享行业词库（搜狗 `.scel`、CSV/TXT 转 `.dict.yaml`）、桌面端 Rime 自愈方案包（`.zip`，原生兼容 `PUSH_TOPUP_CODE` 1~6 码变长顶功）、AI 语音同音纠错热词（`.hotwords.txt`） | `键盘 → 词库` / `语音与 AI → 个人词典` |

---

## 二、皮肤能改什么？（7 大视觉与感官维度详解）

### 1. 26 个精细色彩槽位 + 四区撞色与个性跳色键
不只是“换个背景色”，键盘上几乎每一个部件都能单独调色：
- **键盘底板上下渐变**：`keyboardCanvas`（顶）→ `keyboardCanvasBottom`（底），可做纯黑 OLED、宣纸米黄或深海渐变。
- **四区键帽独立撞色**：普通字母键（`keyCapBg` + 文字 `keyTextPrimary` + 按下变色 `keyCapPressedBg`）、两侧功能键（`keyCapSecondaryBg` + **独立功能键文字色 `keyCapSecondaryText`**，例如象牙白字母键配深墨绿金字 Shift/退格）、右下角主强调键（`accentKeyBg` + 文字 `accentKeyText`）以及**独立空格键底色与文字色**（`spaceBarBg` / `spaceBarText`）。
- **单键个性键帽、矢量小图与整行渐变（`keyAccents`）**：支持单独指定多达 `48` 枚个性键（`q`..`m`、`shift`、`backspace`、`comma`、`period` 或整行 `"row0"`..`"row3"`；每项必填 `"bg"`，支持 `bgBottom` 球帽渐变、`iconLayers` 24×24 多层矢量小插画与 `cornerLabel` 描边角标；空格与回车则通过独立的 `spaceBarBg`+`spaceBarLayers`、`accentKeyBg`+`enterKeyLayers` 定制）。
- **物理光影三件套**：键帽外描边（`keyBorder`）、暗色键帽顶部的 `1px` 反光倒角线（`keyTopHighlight`）、键帽底部的立体阴影厚边（`keyShadow`）。
- **候选词栏 6 项精调**：普通候选词胶囊背景/边框/文字（`candidateChipBg` / `candidateChipBorder` / `candidateText`）与**首选词独立背景/发光边框或底线/文字色**（`candidateHighlightBg` / `candidateHighlightBorder` / `candidateHighlightText`）。
- **半透明毛玻璃键帽**：把 `keyCapAlpha` 设为 `0.35 ~ 0.75`（在手机「定制工坊」选一张相册照片做背景，调节 `wallpaperDimAlpha` 压暗度），即可做出相册壁纸透光毛玻璃效果。

### 2. 7 种键帽轮廓 + 立体键程几何
通过 `shapeKind` 与几何参数，可以把同一套配色捏成截然不同的器物感：
- **`rounded`（经典圆角）**：现代清爽，调大 `cornerRadiusDp: 14` 像鹅卵石，调小 `cornerRadiusDp: 3` 像硬朗铝坨坨。
- **`chamfered_mecha`（八角斜切机甲/石板）**：四角做 45° 直线切角，适合机甲、终端、古石碑风格。
- **`retro_round`（复古圆形键帽）**：老式蒸汽朋克打字机圆键。
- **`pill_capsule`（饱满胶囊）**：高圆润度糖果/奶油风键帽。
- **`pixel_step`（8-Bit 像素阶梯）**：红白机 / GameBoy 锯齿像素边角。
- **`cat_ear`（猫耳键帽）**：每个字母键顶部带一对小巧猫耳轮廓。
- **`keyless_borderless`（纯净无框悬浮）**：隐藏全部键帽框线与阴影，仅留字符悬浮在背景之上。
- **手感厚度微调**：`bottomRimDp`（`0 ~ 4.0dp`，控制键帽底部 3D 立体裙边有多厚）、`borderWidthDp`（`0 ~ 2.5dp`，描边粗细）、`pressDepthDp`（`0 ~ 3.0dp`，手指按下时键帽真实向下沉陷的物理距离）。

**对比示例（给 AI 的一句话描述 → 对应参数）：**
```json
// 示例 A：厚重复古客制化 PBT 键帽（厚底座 + 深按压行程 + 衬线字体）
{
  "shapeKind": "rounded",
  "cornerRadiusDp": 5.5,
  "bottomRimDp": 2.6,
  "borderWidthDp": 0.8,
  "pressDepthDp": 2.0,
  "fontKind": "serif"
}
```
```json
// 示例 B：极简纯净无框悬浮字（零边框 + 等宽极客字体）
{
  "shapeKind": "keyless_borderless",
  "bottomRimDp": 0.0,
  "borderWidthDp": 0.0,
  "fontKind": "monospace"
}
```

### 3. 4 种候选词框样式
通过 `candidateStyle` 改变顶部候选词的视觉重心：
- `"chip_all"`：每个候选词都有独立圆角小卡片。
- `"first_only"`：**仅第 1 个首选词带高亮背景框**，其余候选词清爽无框（最适合日常高速盲打一眼确认首选）。
- `"underline"`：无背景框，**首选词底部亮起一条彩色发光横线**（由 `candidateHighlightBorder` 控制颜色，`candidateBorderWidthDp` 控制粗细）。
- `"borderless"`：全无框纯文字排版，仅用首选文字色区分。

### 4. 底板纹理、自定义 AI 矢量底纹/角标、粒子与空格铭文
- **底板纹理与 AI 自定义矢量底纹（`backdropPattern` / `customBackdropPath`）**：除了内置 `"zonai_rings"`（同心星轨）、`"mecha_hex"`（机甲斜甲）、`"dot_matrix"`、`"ink_waves"`、`"star_constellation"`、`"comic_slash"`、`"argyle_plaid"`、`"topo_contour"` 外，**AI 可直接用受控纯 SVG Path `d`（仅 `M/L/H/V/C/S/Q/T/A/Z` 与坐标）绘制任意专属主题底纹**——支持 `"tile"`（`32×32` 无缝平铺纹样）与 `"cover"`（`100×60` 全幅徽章构图），全部可无损压入 `TF2:` 离线二维码。
- **键帽微雕角标与 AI 自定义角标（`cornerSticker` / `customStickerPath`）**：除内置 `"leaf"`、`"star"`、`"paw"`、`"mecha_crosshair"`、`"relic_spiral"`、`"heart"`、`"sparkle"` 外，同样支持用 `24×24` 纯 SVG Path `d`（`customStickerPath` + `customStickerFill`）绘制任意主题小徽标。
- **按键粒子（`particleEffect`）**：每次敲击按键时在指尖绽放轻量动效，可选 `"ripple_ring"`、`"star_sparks"`、`"pixel_blocks"`、`"sakura_petals"`、`"ink_drop"` 或 `"none"`，并可用 `particleColor` 指定发光色。
- **空格键无刻隐藏、专属多行铭文与互动挂件**：
  - `hideSpaceBarText: true` 可彻底关闭原「中文/英文」默认字样，做出客制化纯无刻空白空格；
  - `spaceBarLabel`（支持 `\n` 换行）、`spaceBarFontSizeSp`（`7.5 ~ 16.0` 自定义字号）与 `spaceBarMaxLines`（`1 ~ 3` 行）支持在空格键印制专属台词或双行铭牌，完全替换默认方案名；
  - `overhangMascot` 可选 `"pixel_cat"`、`"cyber_combo"`、`"zen_woodfish"`、`"zonai_pulse"` 随打字连击实时跳字；
  - **v2.0 四大区域多层分色矢量画布（`SvgVectorLayer`，支持无损压入 `TF2:` 离线二维码）**：支持同时绘制底板 `backdropLayers`（`32×32` 平铺或 `100×60` 全幅）、空格插画 `spaceBarLayers`（`280×46`）、回车图腾 `enterKeyLayers`（`64×44`）与键盘顶沿 `28dp` 探头装饰 `topOverhangLayers`（`360×28`，拼写组字时自动避让左上角拼音串）。
- **`.tfpack` 32 键探头破框插画包与光学着色器（`v4.0.1+`）**：
  - 将 `8×4` 雪碧图集放入 `assets/key_atlas.webp`（`packAssets.keyAtlasImage`），配合半高圆润底座 `keyBaseHeightRatio: 0.62`、向上破框留白 `keyArtOverflowTopDp: 5.5` 与自动双层描边气泡角标（`autoCornerLegend: true` + `cornerLabelAlign: "bottom_end"` + `cornerLabelOutlineWidthDp: 2.3`），即可做出每个按键一只独立小动物耳朵/脑袋探出键帽上沿的全异画皮肤（同时兼容 26 键与 9 键 T9）；还支持 `"frosted_refraction"`（玉石毛玻璃折射）与 `"gyro_holo_foil"`（陀螺仪全息闪卡）着色器。

### 5. 机械轴体声音、音调闷脆度微调与采样音效
TypeFree 同时支持**零体积实时声学合成（可压入 `TF2:` 二维码）**与 **`.tfpack` 真实录音采样**：
- **5 款客制化声学合成预设（`soundPackId`）**：
  - `"hifi_thocky"`：**HiFi 麻将音 / 石质闷响**（低通滤波触底瞬态 + `208Hz` 腔体共鸣，空格键独立下潜至 `138Hz` 大键钢丝调校音，适合客制化铝坨坨、石板、国风木石主题）。
  - `"cherry_blue"`：**清脆二段式青轴**（`0ms` 处 `3400Hz` 段落咔哒声 + `9ms` 后触底声，节奏感极强，适合赛博、终端主题）。
  - `"topre_silent"`：**静电容轻柔闷响**（柔和橡胶碗缓冲低频声，适合深夜安静打字或极简商务主题）。
  - `"retro_typewriter"`：**复古机械打字机**（金属字锤敲击声 + **按下回车键时触发真实双频黄铜铃声清脆回响**，适合复古蒸汽、纸张信笺主题）。
  - `"water_drop"`：**灵动水滴气泡音**（向上扫频的清澈水珠声，适合二次元、萌宠、自然清新主题）。
  - `"system"`：跟随系统默认按键音。
  - *(注：每套轴体对普通字母键均自动生成 4 组微差音高采样随机轮播，连续快打自然灵动，不会出现单调的“机关枪重复音”。)*
- **音高与闷脆度连续调校（`v4.0+` 新增，支持 `TF2:` 离线码）**：
  - `soundPitch`（`0.75 ~ 1.35`，默认 `1.0`）：调低更深沉厚重，调高更清脆俏皮；
  - `soundBrightness`（`0.60 ~ 1.40`，默认 `1.0`）：控制高频泛音与闷脆质感；
  - `hapticScale`（`0.4 ~ 1.6`，默认 `1.0`）：线性马达震感倍率。
- **`.tfpack` 自定义真实轴体/萌宠采样音频**：若在 `.tfpack` 包内放入 `audio/tap_1.ogg`、`audio/tap_2.ogg`、`audio/space.ogg`、`audio/enter.ogg`（或 `.wav`，单文件 `<= 48 KB`），可直接播放真实录制的客制化轴体或专属音效。

### 6. 日夜双色盘自动切换 & 按 App 自动换肤
- **日夜一体皮肤（`colors` + `darkColors`）**：你可以在同一个皮肤里定义白天用的浅色盘 `colors`（`"isDark": false`）和夜晚用的深色盘 `darkColors`（`"isDark": true`），手机切换系统深色模式时键盘会自动无缝变装。
- **按应用自动换肤（`appPackageRules`）**：在皮肤 JSON 中写入应用包名映射，例如打开微信自动切浅色宣纸皮肤、打开终端 Termux 自动切黑曜极客皮肤：
  ```json
  "appPackageRules": {
    "com.tencent.mm": "xuan-paper-song-ink",
    "com.termux": "oled-zero-void"
  }
  ```

---

## 三、物理配列能改什么？（从小改顺手位到硬核异形键盘）

如果你觉得某几个按键位置别扭，或者想把手机键盘改成客制化分体键盘、单手键盘、代码键盘，可以通过 `.tflayout.json` 修改物理排布：

### 1. 两种配列模式任选
- **行比例模式（`rows`，适合常规多行改造）**：定义 3~7 行，每行设 `rowWeight` 高度比例，每个键设 `widthWeight` 宽度比例；插入 `{"role": "spacer", "widthWeight": 0.8}` 即可在双手拇指中间留出防误触空隙。
- **2D 自由网格坐标模式（`gridCols` + `gridRows` + `positionedKeys`，适合异形键位）**：像拼乐高一样指定每个键的 `(colX, rowY, colSpan, rowSpan)` 精确坐标——可以做出**跨两行竖向 ISO 大回车（`rowSpan: 2.0`）**、**键盘正中央跨两行大退格键**、**左右双空格分裂键盘**或**右手大拇指扇形单手键盘**。

### 2. 19 种内置功能键自由摆放到任意位置
除了 26 个字母/数字/符号键（`"role": "char"`）外，你可以把以下任意功能键摆到你最顺手的位置：
- 核心输入键：`backspace`（退格，必含）、`space_smart`（智能空格：选词/光标滑动/长按语音）、`enter_smart`（智能回车/发送/搜索）、`shift_or_clear`（英文大小写 / 中文一键重输清空）、`language_toggle`（中英切换）、`layer_symbol_emoji`（123 九宫格数字与符号面板）、`comma_smart`（智能逗号/次选）、`period_smart`（智能句号/三选）。
- 效率直达键：**`undo_action`（一键撤回）**、**`clipboard_open`（一键打开剪贴板）**、**`voice_panel_open`（一键打开语音输入）**。
- 程序员专属键：**`tab`**、**`escape`**、**`arrow_left`（←）**、**`arrow_right`（→）**、**`arrow_up`（↑）**、**`arrow_down`（↓）**。

### 3. 每个按键独立定制「上滑」与「长按」字符
任何 `"char"` 按键都可以单独改写上滑手势（`swipeUpText`）与长按输入（`longPressText`）：
```json
{
  "role": "char",
  "text": "p",
  "swipeUpText": "0",
  "longPressText": "|",
  "widthWeight": 1.0
}
```

---

## 四、8 个拿来即用的 AI 提问示例（复制发给任意 AI 即可）

> **小贴士**：国内模型（豆包、DeepSeek、Kimi）建议优先给国内高速镜像规范地址 `https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md`（词库用 `DICT_SPEC.md`），免翻墙直连读取最新 `v4.0.1` 字段与示例。

### 示例 1：做一款游戏 / 动漫氛围感皮肤（含轴体与粒子）
> 「请先阅读 https://typefree.xuezhao.space/bazaar-skills/typefree-theme-designer/SKILL.md 与 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md 。帮我设计一款赛博霓虹深色键盘皮肤：午夜紫黑渐变底板，霓虹青紫微渐变键帽（`keyCapBgBottom`），亮黄高对比度回车键，八角斜切键帽（`chamfered_mecha`），首选词底部发光下划线，指尖星火粒子，配清脆二段青轴声音（`cherry_blue`），校验 0 报错后生成带 `TF2:` 离线二维码的预览图发给我。」

### 示例 2：做一款 v2.0 多层矢量手绘萌宠皮肤（空格与顶沿探头插画）
> 「请阅读 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md 第 4.1 与 4.4 节，帮我设计一套海盐灰蓝+奶油米白撞色的原创小狗主题纯矢量皮肤：圆润球帽上下微渐变、疏密圆点底纹（`backdropLayers`）、空格键两只探头小狗多层分色插画（`spaceBarLayers` + `hideSpaceBarText: true`）、键盘顶沿右上方探头挂件（`topOverhangLayers`）、部分字母键配 `24×24` 小狗头 `iconLayers` 与右下描边字母 `cornerLabel`，搭配清脆水滴音（`water_drop`，`soundPitch: 1.08`）和暖橘星火粒子，输出可扫码的 `TF2:` 二维码与 JSON。」

### 示例 3：做一款护眼纸墨风日夜双色皮肤（白天宣纸 + 夜晚古墨）
> 「请按 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md 规范，帮我做一款宋刻本宣纸护眼皮肤：白天（`colors`）用温润米黄宣纸底、浓墨衬线字体（`serif`）、朱砂印章红回车键、水墨晕染粒子（`ink_drop`）；夜晚（`darkColors`）自动切换为徽墨暗黑底配泥金字；声音选用沉稳 HiFi 麻将音（`hifi_thocky`），仅首选词显示胶囊框，生成离线二维码与 JSON。」

### 示例 4：做一款复古打字机圆键皮肤（回车带铜铃声）
> 「请按 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md 帮我捏一款老式机械打字机皮肤：深胡桃木/暗铜底板，黄铜包边象牙白圆形键帽（`retro_round`，加厚立体底边 `bottomRimDp: 2.6`），选用复古打字机音效（`retro_typewriter`，回车带铃声），校验对比度后输出二维码与 JSON。」

### 示例 5：做一款 SSH / 写代码专用的 5 行程序员配列
> 「请阅读 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md 第 2 节配列规范，帮我设计一款适合在手机 Termux 敲命令行的 5 行程序员配列（`.tflayout.json`）：顶部加一行紧凑的 `Esc`、`Tab`、`/`、`-`、`|`、`↑`、`↓`、`←`、`→`，保留完整 26 个字母（Q~P 上滑直接出 1~0）与退格、空格、回车，校验按键不越界不重叠后生成 `TFL2:` 二维码。」

### 示例 6：做一款地铁单手握持手机的右手大拇指 2D 配列
> 「我习惯右手单手拿大屏手机打字，左手够不到最左边。请按 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md 的 2D 坐标模式设计一款右手单手配列：把左侧 `1.8` 列宽留给大尺寸的『撤回』『剪贴板』『中/英』功能键，把 26 个字母整体向右聚拢在右手拇指舒适弧区内，右下角放跨两行竖向大回车，跑过 `tf-theme lint` 防重叠检查后给我 `TFL2:` 扫码图。」

### 示例 7：把搜狗细胞词库或行业词表转成全拼/双拼词库 + 语音热词
> 「请阅读 https://typefree.xuezhao.space/bazaar-skills/typefree-dict-converter/SKILL.md 与 https://typefree.xuezhao.space/bazaar-spec/DICT_SPEC.md ，帮我把附件里的搜狗 `.scel` 词库（或下面这批医学/法律/二次元专有名词）同时转换成 TypeFree 全拼·九键·双拼通用的 `.dict.yaml` 词库和 AI 语音识别纠错热词 `.hotwords.txt`，注意多音字与 `ü -> v` 规则并用 `tf-dict lint` 校验通过。」

### 示例 8：把电脑端小狼毫 / 鼠须管自定义方案（含声笔/魔改顶功）打包迁移到手机
> 「请阅读 https://typefree.xuezhao.space/bazaar-spec/DICT_SPEC.md 第 4 节，帮我把这个桌面端 Rime 方案文件夹清洗打包成 TypeFree 可一键导入的 `.zip`：自动剔除桌面冗余配置、自愈缺失的 `symbols.yaml` / `essay.txt`，如果属于变长顶功方案请在方案根目录写入完整的 `typefree.toml`（`PUSH_TOPUP_CODE` + `max_code_length = 0` 等），最后运行 `tf-dict lint` 确认 0 Error 并告诉我手机导入步骤。」

---

## 五、做好了满意的作品，怎么发布到官方集市？（新手零代码也能发）

很多朋友用 AI 做出了满意的皮肤、顺手的配列或整理了开源方案，想分享给其他用户却不知道怎么提交。其实你有 **2 条非常简单的上架路径**（公开上架前请确认：文字看得清、至少搭配了 3 项外观/音效/插画特性而非纯换底色、且使用原创/CC0/已获授权素材，不含未授权商用游戏动漫原图或手机本地相册壁纸）：

### 路径 1：完全不用懂 GitHub · 群内 30 秒代上架（推荐大多数普通用户）
1. **手机装好截 2 张图**：把作品扫码或导入手机 TypeFree 后，截 **1 张普通打字键盘图** + **1 张带候选词或语音面板的图**。
2. **发群署名即可**：加入 **TypeFree 输入法反馈群（QQ 群：`801143863`）**（或在酷安/小红书官方活动帖评论区），直接发出：
   - **2 张真机实拍截图**
   - **你想展示的创作者署名**
   - **`TF2:` / `TFL2:` 口令字符串**（若是 `.tfpack` 破框皮肤包或开源协议 Rime `.zip` 方案包，直接发文件并附开源许可说明）
   - 群内可直接艾特机器人登记：`@群机器人 /打卡 你的署名 + 申请上架集市 + TF2:口令`
3. 维护者核验通过后：纯矢量皮肤与配列会直接合入「外观集市」列表展示你的署名；开源 Rime 方案会合入「词库集市」；`.tfpack` 破框皮肤包会挂载至官方 `tfpacks-v1` Release CDN 并生成专属 `TFPACK:` 免流扫码卡供全网扫码安装！

### 路径 2：让电脑端 AI Agent 自动帮你提 GitHub PR（适合 Claude Code / Cursor / Antigravity 用户）
如果你在电脑上用 AI Agent 做好了纯矢量皮肤（`themes/<id>.tftheme.json`）或配列（`layouts/<id>.tflayout.json`），直接对 AI 说下面这句话即可（若是 `.tfpack` 破框包，请让 AI 改名为 `<id>.tfpack.zip` 直接在 `dengxuezhao/typefree-bazaar` 提 GitHub Issue 托管至 `tfpacks-v1`）：
> 「这套作品我已经手机扫码试打满意了，创作者署名填『你的名字』。请按 `typefree-bazaar` 投稿规范帮我跑一遍 `tf_theme.py lint` 和 `check_pr_quality.py` 质检，通过后 Fork `https://github.com/dengxuezhao/typefree-bazaar` 提交 Pull Request（不要改 `bazaar/index.json`），然后把 PR 链接发给我，我把两张手机实拍截图拖进去！」
