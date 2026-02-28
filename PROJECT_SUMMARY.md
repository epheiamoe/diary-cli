# Diary CLI 项目总结

## 项目概述

Diary CLI 是一个功能强大的命令行日记管理工具，使用 Python 3.8+ 开发，支持 Markdown 格式、AES-256-GCM 加密、Git 版本控制和多仓库管理。

## 已实现功能

### 核心功能

1. **多仓库管理**
   - ✅ 默认仓库创建（~/diary）
   - ✅ 命名仓库初始化
   - ✅ 仓库切换（diary switch）
   - ✅ 工作目录切换（diary cd）
   - ✅ 路径解析（repo:path 语法）
   - ✅ 私密日记前缀（.s/）

2. **加密系统**
   - ✅ AES-256-GCM 加密算法
   - ✅ PBKDF2 密钥派生
   - ✅ 密钥文件 + 密码双重保护
   - ✅ 会话管理（解锁/超时/退出）
   - ✅ 安全临时文件处理

3. **Git 集成**
   - ✅ 自动提交（创建/编辑/删除/移动）
   - ✅ 私密日记统一提交信息
   - ✅ 手动提交（diary commit）
   - ✅ 远程仓库管理
   - ✅ Pull/Push 操作
   - ✅ 状态查看（diary status）
   - ✅ 历史查看（diary log）

4. **日记操作**
   - ✅ 快速添加（diary add -m）
   - ✅ 创建并编辑（diary new）
   - ✅ 编辑（diary edit）
   - ✅ 查看（diary cat/show）
   - ✅ 列出（diary list）
   - ✅ 删除（diary rm）
   - ✅ 移动/重命名（diary mv）
   - ✅ 复制（diary cp）

5. **标签系统**
   - ✅ YAML frontmatter 格式
   - ✅ 添加标签（diary tag add）
   - ✅ 移除标签（diary tag remove）
   - ✅ 列出标签（diary tag list）
   - ✅ 按标签过滤

6. **搜索功能**
   - ✅ 内容搜索（diary grep）
   - ✅ Python 实现（跨平台）
   - ✅ 系统 grep/findstr 支持
   - ✅ 忽略大小写选项
   - ✅ 递归搜索

7. **附件管理**
   - ✅ 添加附件（diary attach）
   - ✅ 自动生成 Markdown 链接
   - ✅ 支持图片/视频/文件
   - ✅ 唯一文件名生成

8. **配置管理**
   - ✅ 全局配置（~/.diary/config.json）
   - ✅ 仓库配置（.diary/config.json）
   - ✅ 配置优先级
   - ✅ 编辑器配置
   - ✅ 会话超时配置
   - ✅ Git 自动提交配置

9. **辅助功能**
   - ✅ 依赖检查（diary doctor）
   - ✅ 版本信息（diary version）
   - ✅ 帮助系统
   - ✅ 跨平台支持

## 项目结构

```
diary-cli/
├── diary/                  # 主包
│   ├── __init__.py
│   ├── cli.py             # CLI 入口（所有命令）
│   ├── config.py          # 配置管理
│   ├── repo.py            # 仓库管理
│   ├── crypto.py          # 加密模块
│   ├── git.py             # Git 集成
│   ├── tags.py            # 标签管理
│   ├── attachments.py     # 附件管理
│   ├── search.py          # 搜索功能
│   ├── editor.py          # 编辑器集成
│   └── doctor.py          # 依赖检查
├── tests/                  # 测试
│   ├── __init__.py
│   ├── test_crypto.py
│   └── test_tags.py
├── docs/                   # 文档
│   ├── ARCHITECTURE.md    # 架构文档
│   └── QUICKSTART.md      # 快速入门
├── setup.py               # 安装配置
├── requirements.txt       # 依赖
├── requirements-dev.txt   # 开发依赖
├── Makefile              # 构建脚本
├── install.sh            # 安装脚本
├── README.md             # 项目说明
├── LICENSE               # 许可证
└── MANIFEST.in           # 分发配置
```

## 技术栈

- **CLI 框架**: Click 8.0+
- **加密**: cryptography (AES-256-GCM, PBKDF2)
- **YAML 解析**: PyYAML
- **Git 操作**: subprocess (git 命令)
- **路径处理**: pathlib
- **测试**: pytest

## 安全特性

1. **加密安全**
   - AES-256-GCM 算法
   - 密钥文件 + 密码双重保护
   - 派生密钥不持久化
   - 会话超时机制

2. **临时文件安全**
   - 使用 tempfile 模块
   - 安全删除（覆盖+删除）

3. **Git 安全**
   - 私密日记提交信息统一化
   - .gitignore 忽略敏感文件

## 跨平台支持

- ✅ Linux (Bash)
- ✅ Windows (PowerShell 7)
- ✅ Termux (Android)

## 使用方法

### 安装

```bash
cd diary-cli
pip install -e .
```

### 基本使用

```bash
# 初始化仓库
diary init

# 添加日记
diary add -m "今天学习了 Python"

# 查看日记
diary list
diary cat 2026/02/27.md

# 标签管理
diary tag add 2026/02/27.md python

# 搜索
diary grep "Python"
```

### 加密日记

```bash
# 生成密钥
openssl rand -base64 32 > ~/my.key

# 解锁
diary session --key ~/my.key

# 创建私密日记
diary new .s/private.md

# 退出
diary logout
```

## 测试

```bash
# 运行测试
pytest tests/ -v

# 检查依赖
diary doctor
```

## 扩展性

项目采用模块化设计，易于扩展：

1. **添加新命令**: 在 `cli.py` 中添加函数
2. **添加新加密算法**: 在 `crypto.py` 中实现
3. **添加新模板**: 创建 `templates/` 目录

## 已知限制

1. 私密日记不支持标签操作
2. 附件不支持私密日记
3. Windows Edit 命令需要额外模块

## 未来改进

1. 插件系统
2. 模板引擎
3. 日记导出（PDF/HTML）
4. 统计和可视化
5. 云同步集成

## 许可证

MIT License
