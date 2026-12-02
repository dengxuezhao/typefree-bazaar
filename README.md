# TypeFree 外观、自由配列与词库工坊（用户与创作者指南）

欢迎来到 TypeFree 官方配套开源仓库。本仓库同时提供**外观皮肤（v2.0 多层矢量 & `.tfpack` 32 键破框包）与 2D 自由配列集市**、**6 套开源 Rime 方案一键直装索引**以及**自定义词库 / Rime 方案 AI 转换工具链**：
- **外观与配列拆开管理**：换皮肤（配色、异形键帽、32 键半高底座探头插画、候选框、壁纸、粒子、机械轴音效）不会打乱打字肌肉记忆，换物理配列（几行几列、跨行大回车、分体拇指区）也不会影响配色与音效，且 9 键 T9 与 26 键样式全面对齐。
- **开源方案一键直装 + 任意词表转标准词库**：内置星空键道 6、逸码、仓颉五代、速成五代、朙月拼音、袖珍简化字拼音 6 套开源方案一键下载索引；手头的搜狗细胞词库（`.scel`）、Excel/CSV 专业术语表、纯中文词表或电脑端小狼毫/鼠须管配置，均可交给任意 AI Agent 或本地零依赖工具一键转为 TypeFree 支持的标准格式。

> **用户示例图鉴与 AI 规范速查**：
> - 📖 **用户必看：我到底能改哪些颜色、键帽、声音、异形配列与词库？** 👉 阅读 **[《个性化定制全维度指南与实战示例》(CUSTOMIZATION_GUIDE.md)](./CUSTOMIZATION_GUIDE.md)**（含 26+ 色槽位、7 种键帽、5 款合成轴体、19 种按键角色说明与 8 套即拿即用 AI 提示词模板）
> - 🤖 做皮肤与 2D 配列规范：阅读 [AI_SPEC.md](./AI_SPEC.md) 与技能 [skills/typefree-theme-designer/SKILL.md](./skills/typefree-theme-designer/SKILL.md)（CLI：`./tools/tf-theme`）
> - 📚 转词库与 Rime 方案规范：阅读 [DICT_SPEC.md](./DICT_SPEC.md) 与技能 [skills/typefree-dict-converter/SKILL.md](./skills/typefree-dict-converter/SKILL.md)（CLI：`./tools/tf-dict`）

---

## 一、不用写代码：在手机上直接定制

打开 TypeFree App，进入底部「**键盘 → 外观集市**」：

1. **相册图片做皮肤**：打开「定制工坊」，上传任意照片作为键盘背景，App 会自动提取主色调生成配套文字与高亮色；拖动「按键不透明度」滑杆即可做出毛玻璃半透或纯悬浮文字效果。
2. **定制候选词边框**：在「定制工坊」可一键切换 4 种候选词样式（全有框 / 仅首选词有框 / 纯净无框 / 首选底栏下划线），并可自定义圆角、线宽与框体颜色。
3. **自由调整按键位置**：想把「中/英」切换键移到顺手位置，或对调任意两个按键，直接在工坊点选两个键即可完成互换。
4. **我的皮肤与配列管理**：在集市下载或自己捏好的作品会统一收进「**我的**」标签页，支持随时一键启用、停用还原或微调。

---

## 二、一句话让任意 AI 帮写专属皮肤或配列（支持扫码直装）

即使完全不懂编程，你也可以让 **Claude Code、Cursor、Antigravity、Codex** 等本地 Agent，或网页版 **DeepSeek、豆包、Kimi、ChatGPT、Gemini** 帮你生成任意风格的键盘皮肤或异形配列：

### 第 1 步：复制 AI 制作指令（支持国内豆包 / DeepSeek 免翻墙直出）
在手机 TypeFree 打开「**键盘 → 外观集市 → 定制工坊**」可一键复制 GitHub Skill 指令；如果你在手机端使用 **豆包、DeepSeek、Kimi、元宝** 等国内模型（有时无法直接抓取 GitHub Raw 链接），可直接复制下方**国内高速镜像 + 内联字段自包含口令**发给 AI，即使不联网也能一次生成 100% 合法的皮肤 JSON：

```text
请帮我设计一套 TypeFree 输入法专属高颜值皮肤 JSON（若可联网请先读国内直连规范 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md ）。
严格输出单个合法紧凑 JSON 代码块，三项硬性对比度均须达标（1. 主字 keyTextPrimary 与键帽 keyCapBg 对比度 >= 4.2:1；2. 回车字 accentKeyText 与 accentKeyBg 对比度 >= 3.2:1；3. 功能键字 keyCapSecondaryText[未设时取 keyTextPrimary] 与 keyCapSecondaryBg 对比度 >= 3.2:1；核心色槽均用 #RRGGBB 不透明十六进制）：
- schema: "typefree.theme.v2"，id: 英文短横线名，name(<=24字) / author / version("1.0.0") / description(12~80字) / tags(数组)
- shapeKind: "rounded" | "chamfered_mecha" | "retro_round" | "pill_capsule" | "pixel_step" | "cat_ear" | "keyless_borderless"；shadowStyle: "hard_rim"(立体厚底边) | "soft_elevation"(柔和悬浮阴影)
- candidateStyle: "chip_all" | "first_only" | "borderless" | "underline"；fontKind: "default" | "monospace" | "serif" | "rounded"
- 轴体与声学微调: soundPackId 选 "hifi_thocky"(麻将音) | "cherry_blue"(青轴) | "topre_silent"(静电容) | "retro_typewriter"(打字机含回车铜铃) | "water_drop"(水滴音)，可配 soundPitch(0.75~1.35) 与 soundBrightness(0.60~1.40)
- 粒子与矢量插画层（纯 SVG Path d，必须以 M/m 开头且仅含 M/L/H/V/C/S/Q/T/A/Z 与坐标，严禁 XML 标签；超出单层长度上限时请拆成多层）:
  • particleEffect: "none" | "ripple_ring" | "star_sparks" | "pixel_blocks" | "sakura_petals" | "ink_drop" + particleColor
  • 多层分色矢量组（每层格式 {"path":"M...","color":"#RRGGBB","fill":true/false,"strokeWidth":1.5,"alpha":0.9}）: backdropLayers(<=4层, 单层<=640字符/72指令, 32x32 平铺或 customBackdropMode:"cover" 100x60 全幅)、spaceBarLayers(<=5层, 单层<=640字符/72指令, 280x46 视口配 hideSpaceBarText:true)、enterKeyLayers(<=4层, 单层<=480字符/56指令, 64x44 视口)、topOverhangLayers(<=4层, 单层<=640字符/72指令, 360x28 顶沿探头装饰)
  • keyAccents 个性键（可选 q..m / shift / backspace / comma / period / row0..row3，上限 48 项）: 每项必填 "bg"（不改底色则填 keyCapBg 同色）+ 可选 "fg"(与 bg 对比度>=3.2)、"bgBottom"、"cornerLabel"(<=4字)、"iconLayers"(<=3层, 单层<=320字符/48指令, 24x24 视口；注意：row0..row3 整行禁止配 iconLayers，单字母键配 iconLayers 时必须填 "cornerLabel":"Q" 或设 "iconReplaceLegend":false 以免字母消失)
- colors 必填对象（建议配夜间 darkColors）: { "isDark": true/false, "keyboardCanvas", "keyboardCanvasBottom", "keyCapBg", "keyCapBgBottom", "keyCapPressedBg", "keyCapSecondaryBg", "keyCapSecondaryBgBottom", "keyCapSecondaryText", "spaceBarBg", "spaceBarBgBottom", "accentKeyBg", "accentKeyBgBottom", "accentKeyText", "keyBorder", "keyTopHighlight", "keyShadow", "keyPopupBg", "keyTextPrimary", "keyTextMuted", "capsuleTrackBg", "capsuleSelectedBg", "pulseHaloColor", "cardElevatedBg", "candidateHighlightBorder", "candidateHighlightText" }
输出 JSON 后，请提醒我：若 JSON 超过 3800 字符，在「TypeFree → 键盘 → 外观集市 → 📷 扫码/导入 → 粘贴剪贴板口令/JSON」一键加载；并告诉我满意后怎样发到 QQ 群 801143863 或 GitHub 上架官方集市。
我想要的主题风格是：【在这里写你想要的风格，例如：海盐灰蓝+奶油米白线条小狗 + 空格双狗探头矢量画 + 水滴音 + 暖橘星火粒子】
```

- **电脑端 Agent（Claude Code / Cursor / Antigravity）提问示例**：
  > 「请阅读 https://typefree.xuezhao.space/bazaar-skills/typefree-theme-designer/SKILL.md 与 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md（或克隆 `https://github.com/dengxuezhao/typefree-bazaar`），帮我制作一款《塞尔达王国之泪》风格的深色键盘皮肤，运行 `./tools/tf-theme lint` 零报错后用 `./tools/tf-theme render` 生成内嵌离线二维码的预览图。」
- **做 2D 自由配列提问示例**：
  > 「请按照 https://typefree.xuezhao.space/bazaar-spec/AI_SPEC.md 规范，帮我设计一款适合右手单手握持打字的 2D 配列：左侧留给快捷撤回/剪贴板/回车，26 个字母向右侧拇指舒适区聚拢，校验无重叠且含 `backspace` 后生成离线二维码与 JSON。」

### 第 2 步：三种零门槛方式上机（皮肤与配列通用）
1. **📷 扫码一键填入（电脑端 AI 推荐 · 零服务器 100% 无损）**：AI 调用 `./tools/tf-theme render` 或 `./tools/tf-theme qr` 生成带离线码（`TF2:` / `TFL2:`）的预览图后，手机打开「**TypeFree → 键盘 → 外观集市 → 📷 扫码/导入**」，选择「摄像头扫码」对准屏幕二维码（或选「相册选图识码」），皮肤或配列会自动填入实时试打沙盒。
2. **✨ 手机复制即刻识别（手机端豆包/DeepSeek 推荐）**：在手机上复制 AI 输出的紧凑 `TF2:`/`TFL2:` 口令或 JSON 代码块（`<= 4,000` 字符内），随便点开一个输入框弹出 TypeFree 键盘，顶栏会自动提示「**🎨 发现皮肤 · 一键试戴**」或「**⌨️ 发现配列 · 一键启用**」；若含多层矢量或双色盘导致 JSON 超过 `4,000` 字符，直接走下方第 3 种「统一面板一键粘贴」即可完整读取。
3. **📋 统一面板一键粘贴（支持超长多图层 JSON）**：打开「**TypeFree → 键盘 → 外观集市 → 📷 扫码/导入**」，点击「粘贴剪贴板口令 / JSON 一键填入」（直读完整原始剪贴板，不受 4,000 字符限制），**同一个入口同时支持皮肤 `.tftheme.json`、配列 `.tflayout.json`、`TF2:`/`TFL2:`/`TFPACK:` 口令与 `typefree://` 唤醒链接**。

---

## 三、进阶创作者：使用本地 CLI 校验、预览与投稿上架

如果你想批量制作高质量皮肤，或向官方集市提交作品供所有用户下载，可使用仓库自带的零依赖命令行工具 `./tools/tf-theme`（仅需系统自带 Python 3.8+，无需 `pip install`）：

### 1. 快速生成脚手架
```bash
# 生成新皮肤模板
./tools/tf-theme init my-custom-theme --kind theme --out themes/my-custom-theme.tftheme.json

# 生成新 2D 配列模板
./tools/tf-theme init my-ergo-layout --kind layout --out layouts/my-ergo-layout.tflayout.json
```

### 2. 自动体检（对比度 + 防重叠 + 安全检查）
```bash
./tools/tf-theme lint themes/my-custom-theme.tftheme.json
./tools/tf-theme lint layouts/my-ergo-layout.tflayout.json
```
工具会自动测算主字母与键帽的光学对比度、双拼上滑副标清晰度、2D 按键坐标是否越界或重叠，确保不会出现「黑底黑字看不清」或「删字键丢失」。

### 3. 生成多工况预览图与电脑试听页
```bash
# 生成 SVG 高清预览卡（同时展示 100% 标准高度、88% 紧凑挤压、语音面板、Jev 军师卡片四种状态）
./tools/tf-theme render themes/my-custom-theme.tftheme.json --out previews/my-custom-theme.svg

# 生成带 WebAudio 机械轴体声音合成的交互式网页预览（可直接按电脑键盘试听）
./tools/tf-theme render themes/my-custom-theme.tftheme.json --out previews/my-custom-theme.html
```

### 4. 一键生成无损离线二维码、分享口令或推送真机
```bash
# 生成零服务器 100% 无损离线二维码 SVG（皮肤 TF2:... / 配列 TFL2:... 均支持）
./tools/tf-theme qr themes/my-custom-theme.tftheme.json --out previews/my-custom-theme-qr.svg

# 生成紧凑唤醒链接（皮肤 ?t=... / 配列 ?l=...）
./tools/tf-theme uri themes/my-custom-theme.tftheme.json

# 通过 USB / 无线 ADB 直接推送皮肤或配列到连接的安卓手机预览
./tools/tf-theme push themes/my-custom-theme.tftheme.json
```

### 5. 做完满意的作品，怎么发布分享与上架官方集市？（两种零门槛通道）
很多朋友用 AI 捏出了好看的皮肤、顺手的异形配列或开源 Rime 方案，**不需要懂代码也能发布上架永久署名**（公开提交须使用原创、CC0 或已获授权的图形/音频素材，不含未授权商用原画或本机相册路径）：

- **通道 A：不会用 GitHub 的零代码代上架（最省心 · 30 秒搞定）**
  1. 手机扫码或导入实装你的作品，截 **2 张真机实拍截图**（1 张普通打字界面 + 1 张带候选词/语音面板界面）。
  2. 加入 **TypeFree 输入法反馈群（QQ 群：`801143863`）**（或在酷安/小红书活动帖评论区），发出 **`2 张真机图 + 你的创作者署名 + TF2:/TFL2: 口令（或 .tfpack 皮肤包 / 开源 Rime .zip 方案包）`**（群内可直接发 `@群机器人 /打卡 你的署名 + 申请上架集市 + TF2:口令`）：
     - 纯矢量皮肤 / 2D 配列：维护者核验通过后合入官方集市，全网用户打开「外观集市」即可看到你的署名并一键安装；
     - 开源 Rime 方案包（`.zip`，限 GPL/LGPL/MIT/Apache-2.0）：维护者挂载至 `schemas-v1` Release 并写入集市清单，官方完整版用户在「`键盘 → 词库`」一键可见；
     - `.tfpack` 富媒体破框皮肤包：维护者挂载至官方 `tfpacks-v1` Release CDN 并生成专属 `TFPACK:<id>#<sha16>` 免流扫码卡供全网扫码直装。
- **通道 B：通过 GitHub Pull Request 投稿（也可直接让电脑端 AI Agent 帮你自动提 PR）**
  1. **纯矢量皮肤与配列**：Fork 本仓库，仅新增 `themes/<id>.tftheme.json` 或 `layouts/<id>.tflayout.json`（**切勿手动修改 `bazaar/index.json`**）。本地跑通 `./tools/tf-theme lint <文件>` 与 `python3 ./tools/check_pr_quality.py --repo-root . --targets <文件>` 后附 **2 张真机图** 提 PR；合并后 GitHub Actions 自动重建 `bazaar/index.json`，外观集市列表即刻可见。
  2. **开源 Rime 方案（`schemas/`）**：新增 `schemas/<id>.tfschema.json` 并将打好包的 `<id>.zip` 拖入 PR 描述框，维护者会先将 `<id>.zip` 上传至 `schemas-v1` Release 确认可下载后再合并 PR（防止 404）。
  3. **`.tfpack` 破框皮肤包托管（走 GitHub Issue 或 QQ 群）**：因 `.tfpack` 含位图/音频走 `tfpacks-v1` Release CDN + `TFPACK:` 二维码分发（不塞入 `themes/` 纯矢量列表，且 GitHub 附件白名单仅收 `.zip`），请将 `<id>.tfpack` 改名或压缩为 `<id>.tfpack.zip` 直接提交 **GitHub Issue**（或发 QQ 群 `801143863`）并附 2 张真机图，维护者核验还原为 `<id>.tfpack` 上传 `tfpacks-v1` 后即可通过 `TFPACK:` 二维码全网免流扫码安装。

---

## 四、一句话让 AI 把任意词表转为 TypeFree 标准词库（`.scel` / CSV / TXT / Rime）

手里有搜狗细胞词库 `.scel`、医学/法律/游戏/公司内部术语表（Excel/CSV/TXT）、Gboard 个人词典导出，或电脑端 Rime 文件夹？无需手动查编码或改 YAML 表头：

### 方式 1：复制 AI 词库转换指令发给任意 Agent
1. 打开手机「**TypeFree → 键盘 → 词库**」，点击顶部的「**📋 一键复制 AI 词库转换指令 (GitHub Skill)**」（或直接让 Claude Code / Cursor / Antigravity / Codex / DeepSeek 阅读本仓库 [`skills/typefree-dict-converter/SKILL.md`](./skills/typefree-dict-converter/SKILL.md) 与 [`DICT_SPEC.md`](./DICT_SPEC.md)）。
2. 把你的词库文件或词条列表发给 AI，例如：
   > 「请阅读 https://github.com/dengxuezhao/typefree-bazaar 里的 `skills/typefree-dict-converter/SKILL.md` 与 `DICT_SPEC.md`，帮我把这个搜狗 `.scel` 词库（或这份行业术语 CSV）转换成 TypeFree 全拼/双拼通用的 `.dict.yaml` 和 AI 语音纠错热词包，并用 `./tools/tf-dict lint` 校验零报错。」

### 方式 2：使用本地零依赖命令行 `./tools/tf-dict`（仅需 Python 3.8+）
```bash
# 1. 将搜狗 .scel / CSV / TSV / TXT / Gboard 词表转为全拼·双拼·九键通用词库 (.dict.yaml)
./tools/tf-dict convert my_terms.scel --target pinyin --id medical_terms --out dicts/medical_terms.dict.yaml

# 2. 转为 AI 语音识别同音纠错热词包 (.hotwords.txt)
./tools/tf-dict convert my_terms.csv --target hotwords --id medical_terms --out dicts/medical_terms.hotwords.txt

# 3. 转为五笔 / 虎码 / 小鹤音形 / 键道 6 扩展子词库 (ext/<id>.dict.yaml)
./tools/tf-dict convert shape_words.tsv --target ext --id dev_words --out dicts/dev_words.dict.yaml

# 4. 清洗并打包电脑端小狼毫/鼠须管 Rime 文件夹为手机可直接导入的 .zip（自动剔除桌面端冗余文件与过期 build/）
./tools/tf-dict pack-schema ~/Library/Rime --out dicts/my_custom_schema.zip

# 5. 自动校验无 BOM UTF-8、独立 `...` 表头分隔行、Tab 列分隔与 `ü -> v` 无声调拼音规则
./tools/tf-dict lint dicts/medical_terms.dict.yaml dicts/medical_terms.hotwords.txt
```
> 若输入文件只有纯中文词条而无拼音列，安装可选依赖 `pip install pypinyin`（或直接由 AI 补全多音字上下文拼音）即可自动注音。

### 转换产物的手机一步导入路径

| 目标场景 | 标准文件格式 | TypeFree 手机端导入入口（`v4.0.1+`） |
| :--- | :--- | :--- |
| **星空键道6 / 逸码 / 仓颉5 / 速成5 / 朙月 / 袖珍简拼** | 官方集市内置包 | 官方完整版 `键盘 → 词库` 一键下载部署（左上角二级工具箱秒切）；纯开源版支持键道6/五笔/虎码一键预设，其余可从 Releases `schemas-v1` 下载 `.zip` 导入 |
| **雾凇全拼 / 九键 T9 / 全部 6 种双拼** | `<id>.dict.yaml`（`cn_dicts/user_<id>`） | `键盘 → 词库 → 📥 导入自定义拼音词库` |
| **五笔 86 / 虎码 / 小鹤音形 / 键道 6 / 逸码 子词库** | `<id>.dict.yaml` 或 `.tsv`（`ext/<id>`） | `键盘 → 词库 → 码表进阶管理 → 分类子词库 (ext/)` |
| **完整自定义桌面 Rime 方案迁移** | `<schema_id>.zip`（自动修复 `symbols.yaml` 并支持变长顶功） | `键盘 → 词库 → 导入 Rime 方案包 (.zip)` |
| **AI 语音听写专有名词防同音误识** | `<id>.hotwords.txt`（`标准词 = 同音误词`） | `语音与 AI → 个人词典 → 批量导入` |

---

## 五、首发 14 天「传火共创季」双层裂变活动（创作者双码包 + 口令搭子同得）

为庆祝 TypeFree 外观、配列与方案集市升级（新装 `v4.0+` 免绑卡即享 **14 天全集市皮肤无限畅玩**，到期后免费版仍享 4 套基础皮肤 + 每日 3 次 × 15 分钟实机试敲），首期开放 **14 天「传火共创季」**，兼顾创作者收录与零门槛大众接龙（实时更新余量）：

| 奖励池 | 名额规模 | 奖励明细（含市场价值锚点） | 参与及核发条件 |
| :--- | :---: | :--- | :--- |
| **池 A：创作者入选「双码包」** | 前 15 席 | **1 枚 3 台跨端自用永久码（早鸟价 ¥68 / 正式价 ¥198） + 1 枚 1 台可转赠粉丝/好友永久码（价值 ¥29）** | 原创皮肤或 2D 配列合入官方集市 + 发 1 篇社区实机帖（鼓励拿赠送的亲友码在自己帖内给扫码晒图读者抽奖；**已持 3 台码的内测老群友可将自用码直升 5 台全能多机版 [价值 ¥108]**） |
| **池 B：大众零门槛「口令传火 · 搭子池」** | 8 组双人（16 枚）+ 点单 4 席 | **分享者与跟装搭子各得 1 枚永久单机 Pro 码**（点单翻牌池另抽 4 枚单机永久码） | 无需 GitHub！在活动帖评论区或个人动态晒出「实机图 + `TF2:` 键帽口令（复制整条评论弹出键盘即可一键试戴）」，有 1 位好友/读者跟评晒出同款上机截图即结对成功，第 7 / 14 天分两批开奖 |
| **池 C：14 天收官「殿堂人气奖」** | Top 3 作品（4 枚） | Top 1 加赠 **2 枚**、Top 2–3 各加赠 **1 枚 3 台跨端亲友码（¥68/枚）** + 集市「🏆 首期殿堂」置顶徽章 | 第 14 天按**活动期集市累计真实去重下载（`/api/v1/bazaar/leaderboard` 单 IP 防刷限流，自动剔除 15 款官方内置首发款）+ 站外作品帖真实晒图跟评数**综合评定 |

### 入选官方集市质量标准（池 A · 拒绝纯换底色与本地路径废图）
1. **自动化机审全绿**：通过 `./tools/tf-theme lint`（0 Error，WCAG 对比度与 2D 防重叠达标）及 `check_pr_quality.py` 色盘防撞款校验。
2. **至少 3 项感官协同或明确工学定位**：皮肤类除色盘外，须在**键帽轮廓 / 合成轴体音 / 粒子特效 / 互动挂件 / 候选栏样式 / 字体 / 角标 / 半透 / 日夜双色**中至少协同设计 **≥ 3 项**；配列类须解决明确输入痛点（如单手大屏、双空格中置退格、程序员五排）。
3. **纯参数可移植性（重要）**：官方集市 JSON 与 `TF2:` 离线码不打包手机本地相册照片（`wallpaperLocalPath` 仅本机可见且涉版权），投稿集市或申请评论区代打包上架的作品须靠**纯色盘 + 键帽几何 + 声效粒子**独立成立；用相册美图搭配毛玻璃键帽的玩家欢迎直接参与 **池 B 晒图互动抽奖**。
4. **必附 2 张真机实拍截图**：PR 描述中须贴出实装后的「普通打字态」+「候选词 / 语音 / Jev 军师态」真机截图。

### 创作者晒单宠粉与极客豁免通道
- **为什么送「1 自用 + 1 亲友」双码包？** 你的作品合入集市后，在 **酷安 / 小红书 / B 站 / V2EX / 个人博客** 任选 1 处晒出实机图（或 15 秒原声键音录屏）与离线二维码卡，就可以直接把官方配发的第 2 枚亲友码拿来在自己评论区抽送给「存图扫码上机晒同款」的读者，帮你自己的账号涨粉互动（全程不要求带外链或 QQ 群号，保护账号权重）。
- **硬核创作者免发社媒通道**：提交**完整日夜双色盘精品皮肤**或**原创实用 2D 自由坐标配列**且不愿发社交平台的开发者，合并公示 48 小时后可直接领取 **1 枚 3 台跨端自用永久码**（不配发站外粉丝抽奖码，亦不参与池 C 站外互动加权）。
- **不会用 GitHub 的精品代上架通道**：若你用 AI 或工坊捏出了纯色盘高颜值方案（不含本地相册壁纸），在酷安/小红书活动主帖评论区发出 **2 张真机图 + `TF2:` 口令**，维护者每周挑选 2–3 款达到池 A 标准的佳作代为提交 PR 永久署名，同样发放池 A 创作者双码包（计入前 15 席总池）。

### 防刷与核发说明
- 每位创作者最多领取 **1 套池 A 双码包**（多件作品入选可叠加池 C 殿堂评选权重）；单 GitHub 账号每周最多提 2 个 PR，连续被拒 2 次冷却 3 天。
- PR 合并后公示 **48 小时**无抄袭或侵权异议即核发激活码；统计接口已启用单 IP 盐化哈希日限额防刷，恶意脚本刷量直接取消评奖资格。
