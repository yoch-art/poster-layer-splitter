# Poster Layer Splitter

海报智能分层拆解 Skill。

## 包含内容

- `SKILL.md`：Skill 主指令，描述完整拆层流程、边界、质量检查与 Photoshop 导入方法。
- `scripts/build_layers.py`：将已经抠好的同尺寸透明 PNG 图层批量组装为 PSD、预览图、图层清单和 ZIP。

## 使用方式

把整个 `poster-layer-splitter` 文件夹放入你的 Agent / Codex Skills 目录，使目录结构如下：

```text
skills/
└── poster-layer-splitter/
    ├── SKILL.md
    ├── README.md
    └── scripts/
        └── build_layers.py
```

随后在对话中调用：

> 使用 poster-layer-splitter，把这张海报拆成同尺寸透明 PNG，保持原位，并生成 PSD。

## 依赖

- Python 3
- Pillow
- ImageMagick（用于写出多图层 PSD）

安装 Python 依赖：

```bash
python -m pip install Pillow
```

安装 ImageMagick 后，确保 `magick` 或 `convert` 命令可以从终端调用。

## 对已有分层 PNG 执行打包

```bash
python scripts/build_layers.py /path/to/layers --out /path/to/output
```

文件名请使用数字前缀，按从底到顶排列，例如 `01_背景.png`、`02_主体.png`、`03_标题.png`。

每张 PNG 必须是同尺寸 RGBA，并已完成透明背景抠图。脚本负责尺寸检查、合成预览、PSD 组装、图层清单和 ZIP 打包；它不会自动理解并分割任意扁平海报。扁平图的语义分割与抠图按 `SKILL.md` 的流程完成。
