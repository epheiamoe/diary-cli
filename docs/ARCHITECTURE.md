# Diary CLI 架构文档

## 概述

Diary CLI 是一个模块化的命令行日记管理工具，采用分层架构设计，确保代码的可维护性和可扩展性。

## 架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        CLI Layer                             │
│                    (diary/cli.py)                            │
│              Click-based command interface                   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Core Modules                            │
├─────────────┬─────────────┬─────────────┬───────────────────┤
│   Config    │    Repo     │   Crypto    │      Editor       │
│  (config)   │   (repo)    │  (crypto)   │     (editor)      │
├─────────────┼─────────────┼─────────────┼───────────────────┤
│   Git       │    Tags     │  Attachments│      Search       │
│   (git)     │   (tags)    │(attachments)│    (search)       │
└─────────────┴─────────────┴─────────────┴───────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Storage Layer                           │
│         Filesystem / Git / Encrypted Files                   │
└─────────────────────────────────────────────────────────────┘
```

## 模块说明

### 1. CLI 层 (diary/cli.py)

使用 Click 库构建的命令行接口，负责：
- 命令解析和参数验证
- 用户交互和输出格式化
- 调用核心模块执行业务逻辑

主要命令组：
- `init`, `switch`, `cd`, `repos` - 仓库管理
- `list`, `add`, `new`, `edit`, `cat`, `show` - 日记操作
- `session`, `logout` - 会话管理
- `tag` - 标签管理
- `remote`, `pull`, `push`, `status`, `log` - Git 操作
- `config` - 配置管理
- `attach` - 附件管理
- `grep` - 搜索

### 2. 配置模块 (diary/config.py)

管理全局和仓库级别的配置：

```python
class Config:
    - _global_config: Dict  # 全局配置
    - _repo_config: Dict    # 仓库配置
    - get(key) -> Any       # 获取配置值
    - set_global(key, value)# 设置全局配置
    - set_repo(key, value)  # 设置仓库配置
```

配置优先级：仓库配置 > 全局配置 > 默认值

配置文件位置：
- 全局: `~/.diary/config.json`
- 仓库: `<repo>/.diary/config.json`

### 3. 仓库模块 (diary/repo.py)

管理多仓库：

```python
class Repository:
    - name: str
    - path: Path
    - _work_dir: Path
    - init()                # 初始化仓库
    - get_diary_path() -> Path
    - set_work_dir()

class RepoManager:
    - _repos: Dict[str, Repository]
    - _current_repo: str
    - _session: Dict
    - add_repo() -> Repository
    - get_repo() -> Repository
    - switch_repo()
    - unlock()/is_unlocked()/logout()
```

仓库注册表: `~/.diary/repos.json`

### 4. 加密模块 (diary/crypto.py)

实现 AES-256-GCM 加密：

```python
# Key derivation (PBKDF2)
derive_key(key_file_data, password) -> (key, salt)

# Encryption/Decryption
encrypt_data(plaintext, key) -> ciphertext
decrypt_data(ciphertext, key) -> plaintext

# File operations
encrypt_file(input_path, output_path, key)
decrypt_file(input_path, output_path, key)
secure_delete(path)  # Secure file deletion
```

加密流程：
1. 加载密钥文件 (32 bytes)
2. 用户输入密码
3. PBKDF2 派生最终密钥
4. AES-256-GCM 加密/解密

### 5. Git 模块 (diary/git.py)

封装 Git 操作：

```python
init_repo(path)
add_file(repo_path, file_path)
commit(repo_path, message) -> bool
auto_commit(repo_path, files, operation, is_private)
get_status(repo_path) -> str
get_log(repo_path) -> str
pull(repo_path, remote, branch)
push(repo_path, remote, branch)
add/remove/set_remote_url()
```

自动提交规则：
- 私密日记: "Updated private diary"
- 普通日记: "created/edited/deleted/moved <path>"

### 6. 标签模块 (diary/tags.py)

YAML frontmatter 标签管理：

```python
parse_frontmatter(content) -> (frontmatter, remaining)
get_tags(file_path) -> List[str]
add_tag(file_path, tag) -> bool
remove_tag(file_path, tag) -> bool
list_tags(repo_path) -> Set[str]
```

Frontmatter 格式：
```yaml
---
tags: [tag1, tag2]
date: 2025-03-21
---
```

### 7. 附件模块 (diary/attachments.py)

附件管理：

```python
attach_file(source, repo_path, diary_path) -> (dest_path, markdown)
insert_attachment_into_diary(diary_path, markdown)
list_attachments(repo_path) -> List[Dict]
```

附件存储: `<repo>/.attachments/<filename>_<uuid>.ext`

### 8. 搜索模块 (diary/search.py)

跨平台搜索：

```python
python_grep(repo_path, pattern) -> Iterator[(path, line_num, line)]
system_grep(repo_path, pattern) -> Iterator[(path, line_num, line)]
grep(repo_path, pattern) -> Iterator[(path, line_num, line)]
find_files(repo_path, **filters) -> Iterator[Path]
```

搜索策略：
- 配置为 `python`: 使用 Python 实现
- 配置为 `system`: 使用系统 grep/findstr
- 配置为 `auto`: 优先系统工具，失败时回退到 Python

### 9. 编辑器模块 (diary/editor.py)

编辑器集成：

```python
open_editor(file_path, editor, line)
edit_content(initial_content) -> str
edit_encrypted_file(encrypted_path, key) -> bool
```

支持编辑器：
- vim, vi, nvim
- nano
- emacs
- Windows Edit (PowerShell)

### 10. Doctor 模块 (diary/doctor.py)

依赖检查：

```python
run_all_checks() -> List[CheckResult]
print_check_results(results) -> bool
```

检查项：
- Python 版本 (>=3.8)
- Git
- cryptography
- PyYAML
- Click
- 编辑器
- OpenSSL (可选)

## 数据流

### 创建日记

```
CLI -> Repo.get_diary_path() -> Editor.edit_content()
                                    |
                                    v
                              File System
                                    |
                                    v
                              Git.auto_commit()
```

### 编辑加密日记

```
CLI -> Repo.get_encrypted_path() -> Crypto.decrypt_data()
                                         |
                                         v
                                   Editor.open_editor()
                                         |
                                         v
                                   Crypto.encrypt_data()
                                         |
                                         v
                                   Git.auto_commit()
```

### 搜索

```
CLI -> Search.grep() -> Python/System implementation
                              |
                              v
                        File System
                              |
                              v
                        Output results
```

## 安全设计

### 加密安全

1. **密钥管理**
   - 密钥文件由用户保管
   - 密码每次输入，不存储
   - 派生密钥仅在内存中

2. **会话管理**
   - 派生密钥存储在 session 文件（base64 编码）
   - 支持超时自动锁定
   - logout 命令立即清除密钥

3. **临时文件**
   - 使用 tempfile 模块
   - 编辑完成后安全删除（覆盖+删除）

### Git 安全

1. **私密日记**
   - 提交信息统一为 "Updated private diary"
   - 不泄露文件路径

2. **.gitignore**
   - 忽略 `.diary/session`
   - 忽略 `*.key` 文件

## 扩展点

### 添加新命令

在 `diary/cli.py` 中添加：

```python
@cli.command()
@click.argument("arg")
def new_command(arg):
    """Command description."""
    # Implementation
```

### 添加新加密算法

在 `diary/crypto.py` 中：

```python
def encrypt_data_algo(plaintext, key) -> bytes:
    # Implementation

def decrypt_data_algo(ciphertext, key) -> bytes:
    # Implementation
```

### 添加新模板

创建 `diary/templates/` 目录，实现模板加载逻辑。

## 测试策略

- 单元测试: `tests/test_*.py`
- 集成测试: 命令行调用测试
- 覆盖率目标: >80%

## 构建和发布

```bash
# 开发安装
pip install -e .

# 运行测试
pytest tests/ -v

# 构建
python setup.py sdist bdist_wheel

# 发布
twine upload dist/*
```
