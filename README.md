# TypeFree 外观、自由配列与词库工坊（用户与创作者指南）

欢迎来到 TypeFree 官方配套开源仓库。本仓库同时提供**外观皮肤与 2D 自由配列集市**以及**自定义词库 / Rime 方案 AI 转换工具链**：
- **外观与配列拆开管理**：换皮肤（配色、异形键帽、候选框、壁纸、粒子、机械轴音效）不会打乱打字肌肉记忆，换物理配列（几行几列、跨行大回车、分体拇指区）也不会影响配色与音效。
- **任意词表转标准词库**：无论手头是搜狗细胞词库（`.scel`）、Excel/CSV 专业术语表、纯中文词表还是电脑端小狼毫/鼠须管配置，都可以交给任意 AI Agent 或本地零依赖工具一键转为 TypeFree 支持的标准格式。

> **用户示例图鉴与 AI 规范速查**：
> - 📖 **用户必看：我到底能改哪些颜色、键帽、声音、异形配列与词库？** 👉 阅读 **[《个性化定制全维度指南与实战示例》(CUSTOMIZATION_GUIDE.md)](./CUSTOMIZATION_GUIDE.md)**（含 25 色槽位、7 种键帽、5 款合成轴体、19 种按键角色说明与 6 套即拿即用 AI 提示词模板）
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

### 第 1 步：一键复制 AI 制作指令
在手机 TypeFree 打开「**键盘 → 外观集市 → 定制工坊**」，点击顶部的「**📋 复制 AI 制作指令**」发给任意 AI（或把本仓库 [`skills/typefree-theme-designer/SKILL.md`](./skills/typefree-theme-designer/SKILL.md) / [`AI_SPEC.md`](./AI_SPEC.md) 链接发给 AI），告诉它你想要的风格或手感。例如：

- **做皮肤提问示例**：
  > 「请阅读 https://github.com/dengxuezhao/typefree-bazaar 里的 `skills/typefree-theme-designer/SKILL.md` 与 `AI_SPEC.md`，帮我制作一款《塞尔达旷野之息》希卡石板风格的深色键盘皮肤：微切角键帽、希卡青蓝发光边框、大师三角金回车键、首选词底部发光下划线、清脆段落轴声音，校验无误后生成带离线二维码的预览图。」
- **做配列提问示例**：
  > 「请按照 `AI_SPEC.md` 规范，帮我设计一款适合右手单手握持手机打字的 2D 配列：左侧留给快捷撤回/剪贴板/回车，26 个字母向右侧拇指舒适区聚拢，校验无重叠后生成离线二维码与 JSON。」

### 第 2 步：三种零门槛方式上机（皮肤与配列通用）
1. **📷 扫码一键填入（电脑端 AI 推荐 · 零服务器 100% 无损）**：AI 调用 `./tools/tf-theme render` 或 `./tools/tf-theme qr` 生成带离线码（`TF2:` / `TFL2:`）的预览图后，手机打开「**TypeFree → 键盘 → 外观集市 → 📷 扫码/导入**」，选择「摄像头扫码」对准屏幕二维码（或选「相册选图识码」），皮肤或配列会自动填入实时试打沙盒。
2. **✨ 手机复制即刻识别（手机端豆包/DeepSeek 推荐）**：在手机上复制 AI 输出的 JSON 代码块或 `TF2:`/`TFL2:` 离线码，随便点开一个输入框弹出 TypeFree 键盘，键盘顶栏会自动提示「**🎨 发现皮肤 · 一键试戴**」或「**⌨️ 发现配列 · 一键启用**」，点一下立即生效，无需进设置。
3. **📋 统一面板一键粘贴**：打开「**TypeFree → 键盘 → 外观集市 → 📷 扫码/导入**」，点击「粘贴剪贴板口令 / JSON 一键填入」，**同一个入口同时支持皮肤 `.tftheme.json`、配列 `.tflayout.json`、`TF2:`/`TFL2:` 离线码与 `typefree://` 唤醒链接**。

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

### 5. 提交 Pull Request 上架官方集市（免更新客户端，合并即全网可见）
1. Fork 本仓库，只需将你的皮肤放入 `themes/<id>.tftheme.json`，或将配列放入 `layouts/<id>.tflayout.json`（**无需手动修改 `bazaar/index.json`**，避免多人投稿冲突）。
2. 运行 `./tools/tf-theme lint <你的文件>` 确认显示 `[PASS ✓]`（0 Error），直接提交 Pull Request。
3. PR 合并进 `main` 分支后，GitHub Actions 会自动重算 SHA-256 生成最新 `bazaar/index.json`，官方反代节点自动同步，全网已安装 TypeFree 的用户打开「外观集市」即可直接看到并一键安装你的作品，无需重新打包更新 App。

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

| 目标场景 | 标准文件格式 | TypeFree 手机端导入入口 |
| :--- | :--- | :--- |
| **雾凇全拼 / 九键 T9 / 全部 6 种双拼** | `<id>.dict.yaml`（`cn_dicts/user_<id>`） | `键盘 → 词库 → 📥 导入自定义拼音词库` |
| **五笔 86 / 虎码 / 小鹤音形 / 键道 6 子词库** | `<id>.dict.yaml` 或 `.tsv`（`ext/<id>`） | `键盘 → 词库 → 码表进阶管理 → 分类子词库 (ext/)` |
| **完整自定义桌面 Rime 方案迁移** | `<schema_id>.zip` | `键盘 → 词库 → 导入 Rime 方案包 (.zip)` |
| **AI 语音听写专有名词防同音误识** | `<id>.hotwords.txt`（`标准词 = 同音误词`） | `语音与 AI → 个人词典 → 批量导入` |

---

## 五、首发限时共创活动（限量 30 席 TypeFree Pro 永久席位）

为庆祝 TypeFree 外观与自由配列集市上线，首期开放 **14 天限量共创活动**，总计发放 **30 枚 TypeFree Pro 永久席位**（实时更新余量，发完即止）：

| 奖励池 | 名额上限 | 当前剩余 | 发放条件 |
| :--- | :---: | :---: | :--- |
| **精选收录席位（自用）** | 20 席 | 20 席 | 作品 PR 通过审核合并进官方集市 + 完成 1 篇社区作品晒单（每人限领 1 枚，硬核双色皮肤/2D 配列享豁免） |
| **7 日下载人气加码池（可转赠亲友码）** | 10 席 | 10 席 | 活动第 14 天按集市真实 7 日下载榜（匿名去重统计）结算 Top 5–8，额外奖励 1–2 枚可转赠好友的 Pro 亲友码 |

### 入选质量标准（拒绝纯换底色）
1. **自动化机审全绿**：通过 `./tools/tf-theme lint`（0 Error，WCAG 对比度与防重叠达标）及色盘防撞款校验，不与现有集市皮肤高度雷同。
2. **完整感官或工学设计**：皮肤类除配色外，须在**键帽轮廓 / 轴体音效 / 粒子或挂件 / 候选栏样式 / 字体 / 日夜双色**中至少协同设计 **3 项**；配列类须有明确手感或场景定位。
3. **必附 2 张真机实拍截图**：PR 描述中必须贴出实装后的「普通打字态」+「候选词/语音/军师态」截图，确认真机观感清晰无遮挡。

### 社区作品分享说明（晒自己的作品，绝非硬广转发）
- 任选 **酷安 / 小红书 / B 站 / V2EX / 个人博客** 其一，发布自己的作品实机图（或 10–15 秒带键音录屏）与设计思路，写明「在 TypeFree 外观集市搜《作品名》可直接装」即可（**不要求带外链或 QQ 群号**，保护创作者账号不被限流）。
- **硬核创作者豁免**：提交**完整日夜双色盘精品皮肤**或**原创实用 2D 自由坐标配列**的作者，可免社区晒单直接申请自用 Pro 席位（但仅限已发社区展示的作品参与 7 日下载榜亲友码加码）。
- **不会用 GitHub 也能参加**：酷安/小红书用户可在 App「定制工坊」捏好方案后，将作品实机图与 `TF2:` / `typefree://` 口令发到活动帖评论区，每周由维护者挑选优秀作品代整理收录并署名送码。
- **社区礼仪提示**：请尊重各社区规范（V2EX 仅建议分享 2D 配列设计或 AI Skill 制作过程；Linux.do 不作为本次晒单渠道）。

### 防刷与核发说明
- 每人最多领取 **1 枚自用 Pro**（多件作品入选将叠加集市署名与榜单权重）；单账号每周最多提 2 个 PR，连续被拒 2 次冷却 3 天。
- PR 合并后公示 **48 小时**无抄袭或版权异议，由维护者人工核发 Pro 激活码。
