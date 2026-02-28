# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-02-28

### Added

- **每日日记功能**: 新增 `diary today` 命令组，支持快速记录日常日记
  - `diary today` / `diary today add`: 添加日记（交互式或非交互式 `-m`）
  - `diary today cat`: 查看日记，支持多日期、时间范围、条目数量过滤
  - `diary today edit`: 编辑日记，支持指定日期和编辑器
- **`.daily` 目录**: 仓库初始化时自动创建 `.daily/` 目录用于存储每日日记
- **日记格式**: 自动添加时间戳 `[HH:MM:SS]`，多条记录间用 `---` 分隔

### Added (Tests)

- 新增 `tests/test_today.py`: 测试每日日记的解析、过滤、格式化功能
- 新增 `tests/test_cli_commands.py`: 测试 CLI 命令（pwd, doctor, config, repo init）

## [0.1.0] - 2026-02-28

### Added

- 新增 `pwd` 命令用于显示当前工作目录（替代原来的重复 `cd` 命令）

### Fixed

#### 严重问题

- **Windows 编码问题**: 修复 `diary doctor` 在 Windows GBK 编码环境下因 Unicode 字符（✓/✗）导致的崩溃问题，改用 ASCII 字符 `[OK]` / `[FAIL]`
- **cd 命令重复定义**: 修复 CLI 中两个 `cd` 命令定义冲突的问题，将显示当前目录的命令重命名为 `pwd`
- **cp 命令 Git 提交失败**: 修复复制文件后自动提交失败的问题，确保新文件正确添加到 git 暂存区

#### 中等问题

- **.gitignore 不完整**: 添加 `.private/` 目录到 `.gitignore`，防止加密的私密日记被误提交到 Git

#### 测试修复

- **PyYAML 行为兼容性**: 修复 `test_parse_frontmatter` 测试用例，兼容 PyYAML 自动解析日期为 `datetime.date` 对象的行为

#### 文档修复

- **命令用法错误**: 修复 `docs/QUICKSTART.md` 中的配置命令用法，将错误的 `diary config --global` 更正为正确的 `diary config set --global`

### Changed

- 统一检查结果显示格式：`[OK]` / `[FAIL]` 替代 Unicode 对勾/叉号

---

## [0.0.1] - 2026-02-27

### Added

- 初始版本发布
- 多仓库管理：支持多个日记仓库，可在不同仓库间自由切换
- AES-256-GCM 加密：密钥文件+密码双重保护
- Git 集成：自动提交、远程同步、版本历史
- 标签系统：YAML frontmatter 格式的标签管理
- 附件管理：支持图片、视频等附件
- 搜索功能：内容搜索（grep）、按标签过滤
- 配置管理：全局和仓库级别的配置
- 跨平台支持：Windows PowerShell 7、Linux、Termux
