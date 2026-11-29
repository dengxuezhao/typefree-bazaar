# TypeFree 外观与自由配列集市（用户与创作者指南）

欢迎来到 TypeFree 官方外观与自由配列仓库。TypeFree 将**外观皮肤（配色、异形键帽、候选框、壁纸、粒子、机械轴音效）**与**物理配列（按键位置、几行几列、跨行大回车、分体拇指区）**拆开管理：换皮肤不会打乱你的打字肌肉记忆，换配列也不会影响你喜欢的配色和音效。

> 如果你是 AI 助手或需要查阅完整 JSON 字段规范，请直接阅读 [AI_SPEC.md](./AI_SPEC.md) 或本地技能 [skills/typefree-theme-designer/SKILL.md](./skills/typefree-theme-designer/SKILL.md)。
>
> 📦 **配套工具一键下载（[GitHub Releases](https://github.com/dengxuezhao/typefree-bazaar/releases/latest)）**：提供打包好的零依赖 CLI 创作者套件 `typefree-theme-kit-*.zip`、可直接装入 Claude Code / Cursor / Codex / Antigravity 的独立技能包 `typefree-theme-designer-skill-*.zip` 以及单文件 `AI_SPEC.md`。

---

## 一、不用写代码：在手机上直接定制

打开 TypeFree App，进入底部「**键盘 → 外观集市**」：

1. **相册图片做皮肤**：打开「定制工坊」，上传任意照片作为键盘背景，App 会自动提取主色调生成配套文字与高亮色；拖动「按键不透明度」滑杆即可做出毛玻璃半透或纯悬浮文字效果。
2. **定制候选词边框**：在「定制工坊」可一键切换 4 种候选词样式（全有框 / 仅首选词有框 / 纯净无框 / 首选底栏下划线），并可自定义圆角、线宽与框体颜色。
3. **自由调整按键位置**：想把「中/英」切换键移到顺手位置，或对调任意两个按键，直接在工坊点选两个键即可完成互换。
4. **我的皮肤与配列管理**：在集市下载或自己捏好的作品会统一收进「**我的**」标签页，支持随时一键启用、停用还原或微调。

---

## 二、一句话让任意免费 AI 帮写专属皮肤或配列

即使完全不懂编程，你也可以让网页版 **DeepSeek、豆包、Kimi、ChatGPT、Claude、Gemini** 帮你生成任意风格的键盘皮肤或异形配列：

### 第 1 步：把 AI 说明书发给 AI
下载本仓库根目录的 [`AI_SPEC.md`](./AI_SPEC.md)（或直接复制它的全文粘贴到聊天框），然后对 AI 说出你的想法。例如：

- **做皮肤提问示例**：
  > 「请严格按照这份 `AI_SPEC.md` 规范，帮我制作一款《塞尔达旷野之息》希卡石板风格的深色键盘皮肤：微切角键帽、希卡青蓝发光边框、大师三角金回车键、首选词底部发光下划线、清脆段落轴声音，输出纯 JSON。」
- **做配列提问示例**：
  > 「请严格按照这份 `AI_SPEC.md` 规范，帮我设计一款适合右手单手握持手机打字的 2D 配列：左侧留给快捷撤回/剪贴板/回车，26 个字母向右侧拇指舒适区聚拢，输出纯 JSON。」

### 第 2 步：导入 TypeFree 立即生效
1. 复制 AI 输出的 JSON 内容。
2. 打开手机 TypeFree「**键盘 → 外观集市 → + 导入**」，粘贴文本并点击导入。
3. 你可以在顶部的实时试打沙盒中直接敲字试听轴体声音、查看候选框效果，满意后点击启用。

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

### 4. 一键生成分享口令或推送真机
```bash
# 生成紧凑唤醒链接 typefree://theme-preview?t=...
./tools/tf-theme uri themes/my-custom-theme.tftheme.json

# 通过 USB / 无线 ADB 直接推送到连接的安卓手机预览
./tools/tf-theme push themes/my-custom-theme.tftheme.json
```

### 5. 提交 Pull Request 上架官方集市（免更新客户端，合并即全网可见）
1. Fork 本仓库，只需将你的皮肤放入 `themes/<id>.tftheme.json`，或将配列放入 `layouts/<id>.tflayout.json`（**无需手动修改 `bazaar/index.json`**，避免多人投稿冲突）。
2. 运行 `./tools/tf-theme lint <你的文件>` 确认显示 `[PASS ✓]`（0 Error），直接提交 Pull Request。
3. PR 合并进 `main` 分支后，GitHub Actions 会自动重算 SHA-256 生成最新 `bazaar/index.json`，官方反代节点自动同步，全网已安装 TypeFree 的用户打开「外观集市」即可直接看到并一键安装你的作品，无需重新打包更新 App。
