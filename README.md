# rename-draft

文件夹与文件分级编号重命名工具。会按层级给未编号的目录/文件加上类似 `1-1`、`1-1-2` 的编号前缀，并保留原名；已编号条目会自动跳过，但仍会进入子目录继续处理。

## 安装（Homebrew）

需要先安装 [Homebrew](https://brew.sh)。

```bash
brew install karicms/tap/rename-draft
```

安装后即可使用命令：

```bash
rename-draft
# 或指定根目录
rename-draft "/path/to/your/folder"
```

升级：

```bash
brew upgrade rename-draft
```

卸载：

```bash
brew uninstall rename-draft
```

## 不通过 Homebrew 直接运行

本机已有 Python 3 时：

```bash
python3 rename_draft.py
# 或
python3 rename_draft.py "/path/to/your/folder"
```

## 使用说明

启动后按提示操作即可：

1. **根目录**：命令行传入，或运行后输入要处理的文件夹路径。
2. **模式选择**
   - `1` 简易模式：快速重命名，可选用全局关键词或逐层关键词。
   - `2` 复杂模式：每一层列出子项，输入关键词后预览该层改名结果，确认后再继续。
3. **排序关键词**：多个关键词用空格分隔；直接回车则按自然排序（数字按数值大小）。
4. **起始编号**：例如 `1-1` 或 `1-2-3`（最后一段必须是数字）。
5. **最终确认**：预览计划后，回车执行；输入 `n` 取消。

### 编号规则简述

- 未编号名称会变成：`编号 + 空格 + 原名`，例如 `项目A` → `1-1 项目A`。
- 已识别为编号开头的名称（如 `1-2 材料`）会跳过重命名。
- 根目录下的文件默认不编号；子目录内的文件会参与编号。
- 若目标名称已存在，会自动加 `_副本` 避免覆盖。

## 环境要求

- macOS + Homebrew（推荐安装方式）
- 本机已有 `python3`（Homebrew **不会**再强制下载 Python；用系统里现成的即可）
- 仅使用 Python 标准库，无需额外 pip 依赖

若提示找不到 `python3`，可自行安装：

```bash
brew install python
```

## 许可证

MIT
