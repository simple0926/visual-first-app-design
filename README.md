# visual-first-app-design

一套在真实重构三款独立 Android App（离线记账、本地阅读器、本地视频播放器）过程中踩坑打磨并沉淀下来的 **AI 视觉优先 App UI & Logo 工艺 Skill**，适用于 Antigravity、Codex、Claude Code 等支持 `SKILL.md` 的 Agent 环境。

## 解决什么问题

用 AI 做 App UI 和图标时，最常见的翻车现场有两种：

1. **代码盲写变后台仪表盘**：先查一套纯文字配色表，直接写 HTML/CSS 换皮，产出满屏“盒子套盒子”、厚重边框、粗糙圆点和网页表单感。
2. **纯矢量图标像默认工具**：限制纯平涂 3 色线框，产出像 Word 文档折角、字母方块或“方框+三角形”的廉价图标。

本 Skill 把工作流彻底反转，强制执行**三段式视觉优先工艺**：

```text
阶段一：先出 3–4 张旗舰视觉标尺图（串行生图 + 强制逐张目检）→ 用户看图定调
  ↓
阶段二：脱离模板手工精修纯离线交互原型 → 通过 UI 精细度自检清单与自动化门禁
  ↓
阶段三：按产品价值生成 3D 材质/光感/立体 1024×1024 主图 → 配套 Android 13+ 单色安全区矢量
```

## 目录结构

```text
visual-first-app-design/
├── SKILL.md                           # 核心三段式工作流与硬约束规则
├── references/
│   └── ui-craft-checklist.md          # 6 大维度 UI 精细度自检清单
├── scripts/
│   └── verify_mono_safe_zone.py       # Android 13+ 单色图标 66dp 安全圆数学校验脚本
├── LICENSE                            # MIT License
└── README.md
```

## 快速安装

### 方式 1：安装到项目工作区（推荐）

将整个 `visual-first-app-design/` 文件夹复制到项目根目录的 `.agents/skills/` 下：

```bash
mkdir -p .agents/skills
cp -R visual-first-app-design .agents/skills/
```

并在项目 `AGENTS.md` 中加入一行引导：

```markdown
凡在本项目开展 App UI 或图标设计时，默认遵循 `.agents/skills/visual-first-app-design/SKILL.md`：
先出视觉标尺图看图定调 → 手工精修交互原型并通过精细度自检清单 → 产出 3D 材质/光感主图与单色安全区矢量。
```

### 方式 2：安装到全局个人 Skills 目录

- **Antigravity**：复制到 `~/.gemini/config/skills/visual-first-app-design/`
- **Codex / 通用 Agent**：复制到 `~/.agents/skills/visual-first-app-design/` 或 `~/.codex/skills/visual-first-app-design/`

## 运行单色图标安全区校验脚本

```bash
python3 scripts/verify_mono_safe_zone.py path/to/your-icon-mono.svg
```

脚本会校验：
- XML 合法且 `viewBox="0 0 1024 1024"`；
- 纯 `#000000` 闭合路径（无描边、无透明度、无背景 `<rect>`）；
- 对所有直线与三次/二次贝塞尔曲线精细采样，确保最远点半径 `R_max < 312.89px`，完全位于 Android 108dp 自适应图标的 66dp 安全圆内。

## License

MIT © 2026 simple0926
