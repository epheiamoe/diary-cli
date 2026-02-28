# Diary CLI - 强大的日记管理工具

Diary CLI 是一个功能丰富的命令行日记管理工具，支持 Markdown 格式、AES-256-GCM 加密、Git 版本控制和多仓库管理。

> 这是一个AI开发的程序

## 功能特性

- **多仓库管理**: 支持多个日记仓库，可在不同仓库间自由切换
- **双重加密**: 使用 AES-256-GCM 算法，密钥文件+密码双重保护
- **Git 集成**: 自动提交、远程同步、版本历史
- **标签系统**: YAML frontmatter 格式的标签管理
- **附件管理**: 支持图片、视频等附件
- **跨平台**: 支持 Windows PowerShell 7、Linux、Termux

## 安装

### 从源码安装

```bash
git clone https://github.com/epheiamoe/diary-cli.git
cd diary-cli
pip install -e .
```

### 依赖检查

安装后运行以下命令检查依赖：

```bash
diary doctor
```

## 快速开始

### 1. 初始化仓库

```bash
# 初始化默认仓库（~/diary）
diary init

# 初始化命名仓库
diary init --repo work ~/work_diary
```

### 2. 创建日记

```bash
# 快速添加日记
diary add -m "今天学习了 Python"

# 创建并编辑日记
diary new 2025/03/21.md

# 快速记录今日日记（交互式）
diary today
# 然后输入内容，输入 /done 结束

# 快速记录今日日记（非交互式）
diary today -m "今天学习了 Python"

# 查看今日日记
diary today cat

# 编辑今日日记
diary today edit
```

### 3. 查看日记

```bash
# 列出所有日记
diary list

# 查看日记内容
diary cat 2025/03/21.md

# 格式化显示
diary show 2025/03/21.md
```

### 4. 加密日记

```bash
# 生成密钥文件
openssl rand -base64 32 > ~/my_diary.key

# 解锁仓库
diary session --key ~/my_diary.key

# 创建私密日记（.s/ 前缀）
diary new .s/private/note.md

# 查看私密日记
diary cat .s/private/note.md

# 退出登录
diary logout
```

## 命令参考

### 仓库管理

| 命令                                    | 描述     |
| ------------------------------------- | ------ |
| `diary init [--repo <name>] [<path>]` | 初始化新仓库 |
| `diary switch <reponame>`             | 切换默认仓库 |
| `diary cd <reponame:path>`            | 切换工作目录 |

### 日记操作

| 命令                                       | 描述                 |
| ---------------------------------------- | ------------------ |
| `diary add -m <message> [--path <path>]` | 快速添加日记             |
| `diary today [-m <message>]`             | 快速记录今日日记（交互式或非交互式） |
| `diary today add [-m <message>]`         | 添加日记到今日日记          |
| `diary today cat [dates...]`             | 查看每日日记             |
| `diary today edit [-d date] [-e editor]` | 编辑每日日记             |
| `diary new [<path>] [--template <name>]` | 创建并编辑日记            |
| `diary edit <path>`                      | 编辑日记               |
| `diary cat <path>`                       | 输出日记内容             |
| `diary show <path>`                      | 格式化显示日记            |
| `diary rm <path>`                        | 删除日记               |
| `diary mv <source> <dest>`               | 移动/重命名             |
| `diary cp <source> <dest>`               | 复制日记               |
| `diary pwd`                              | 显示当前工作目录           |

### 搜索与标签

| 命令                                  | 描述   |
| ----------------------------------- | ---- |
| `diary list [<path>] [--tag <tag>]` | 列日记  |
| `diary grep <pattern>`              | 搜索内容 |
| `diary tag add <path> <tag>`        | 添加标签 |
| `diary tag remove <path> <tag>`     | 移除标签 |
| `diary tag list [<path>]`           | 列出标签 |

### Git 操作

| 命令                           | 描述     |
| ---------------------------- | ------ |
| `diary commit [<message>]`   | 手动提交   |
| `diary pull [--repo <name>]` | 拉取更新   |
| `diary push [--repo <name>]` | 推送提交   |
| `diary status`               | 查看状态   |
| `diary log [<path>]`         | 查看历史   |
| `diary remote <subcommand>`  | 管理远程仓库 |

### 加密与会话

| 命令                              | 描述   |
| ------------------------------- | ---- |
| `diary session --key <keyfile>` | 解锁仓库 |
| `diary logout`                  | 退出登录 |

### 其他

| 命令                                 | 描述   |
| ---------------------------------- | ---- |
| `diary attach <file> --to <diary>` | 添加附件 |
| `diary config <key> <value>`       | 配置管理 |
| `diary doctor`                     | 检查依赖 |
| `diary help [command]`             | 显示帮助 |

## 配置

全局配置文件位于 `~/.diary/config.json`：

```json
{
  "editor": "vim",
  "session_timeout": 3600,
  "git_auto_commit": true,
  "encryption": {
    "algorithm": "aes-256-gcm"
  }
}
```

### 配置项

- `editor`: 编辑器命令（默认: vim）
- `session_timeout`: 会话超时秒数（0 表示不超时，默认: 0）
- `git_auto_commit`: 是否自动提交（默认: true）
- `encryption.algorithm`: 加密算法（默认: aes-256-gcm）

## 每日日记

每日日记存储在仓库的 `.daily/` 目录下，以 `YYYY-MM-DD.md` 格式命名。每条记录自动添加时间戳，多条约记录之间用 `---` 分隔。

### 快速记录

```bash
# 交互式模式
diary today
# 输入内容，输入 /done 结束

# 非交互式模式
diary today -m "今天学习了 Python"
```

### 查看日记

```bash
# 查看今天
diary today cat

# 查看指定日期
diary today cat 2026-02-27

# 查看多个日期
diary today cat 2026-02-27 2026-02-28

# 显示最近 3 条
diary today cat -n 3

# 显示前 5 条
diary today cat --head 5

# 显示后 3 条
diary today cat --tail 3

# 按时间段查看
diary today cat --start-time 09:00 --end-time 12:00
```

### 编辑日记

```bash
# 编辑今天的日记
diary today edit

# 编辑指定日期
diary today edit -d 2026-02-27

# 使用指定编辑器
diary today edit -e vim
diary today edit -e "code -w"
```

## 路径语法

- `path/to/diary.md`: 相对于当前工作目录
- `/path/to/diary.md`: 相对于仓库根目录
- `repo:path/to/diary.md`: 指定仓库
- `.s/path/to/diary.md`: 私密日记（加密存储）

## 加密说明

Diary CLI 使用 AES-256-GCM 算法进行加密：

1. **密钥文件**: 存储随机生成的 32 字节密钥
2. **密码**: 用户每次解锁时输入
3. **密钥派生**: 使用 PBKDF2 将密码和密钥文件派生为最终加密密钥

私密日记存储在 `.private/` 目录下，文件名以 `.enc` 结尾。

## 许可证

MIT License
