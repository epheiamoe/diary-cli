# Diary CLI 快速入门指南

## 安装

### 从源码安装

```bash
cd diary-cli
pip install -e .
```

### 检查依赖

```bash
diary doctor
```

## 基本使用

### 1. 初始化仓库

```bash
# 创建默认仓库 (~/diary)
diary init

# 创建命名仓库
diary init --repo work ~/work-notes
```

### 2. 创建日记

```bash
# 快速添加
diary add -m "今天学习了 Python 装饰器"

# 使用编辑器创建
diary new 2025/03/21.md

# 使用模板
diary new meeting/weekly.md --template meeting
```

### 3. 查看日记

```bash
# 列出日记
diary list

# 按标签过滤
diary list --tag python

# 查看内容
diary cat 2025/03/21.md

# 格式化显示
diary show 2025/03/21.md
```

### 4. 编辑日记

```bash
# 编辑日记
diary edit 2025/03/21.md

# 删除日记
diary rm 2025/03/21.md

# 移动日记
diary mv 2025/03/21.md archive/2025/03/21.md

# 复制日记
diary cp template/daily.md 2025/03/22.md
```

## 加密日记

### 1. 生成密钥文件

```bash
# 使用 OpenSSL
openssl rand -base64 32 > ~/my_diary.key

# 或使用 Python
python3 -c "import secrets; print(secrets.token_urlsafe(32))" > ~/my_diary.key
```

### 2. 解锁仓库

```bash
diary session --key ~/my_diary.key
# 输入密码
```

### 3. 创建私密日记

```bash
# .s/ 前缀表示私密日记
diary new .s/private/ideas.md
```

### 4. 查看私密日记

```bash
diary cat .s/private/ideas.md
diary show .s/private/ideas.md
```

### 5. 退出登录

```bash
diary logout
```

## 标签管理

```bash
# 添加标签
diary tag add 2025/03/21.md python
diary tag add 2025/03/21.md learning

# 移除标签
diary tag remove 2025/03/21.md python

# 列出所有标签
diary tag list

# 按标签搜索
diary list --tag python
```

## Git 操作

```bash
# 查看状态
diary status

# 查看历史
diary log
diary log 2025/03/21.md

# 手动提交
diary commit "Custom commit message"

# 配置远程仓库
diary remote add origin git@github.com:user/diary.git
diary remote list

# 同步
diary pull
diary push
```

## 多仓库管理

```bash
# 列出仓库
diary repos

# 切换仓库
diary switch work

# 切换工作目录
diary cd work:2025/03

# 查看当前目录
diary cd

# 指定仓库执行命令
diary --repo work list
diary --repo work add -m "Work note"
```

## 搜索

```bash
# 搜索内容
diary grep "python"
diary grep "TODO" -i  # 忽略大小写

# 高级搜索
diary list --created-after 2025-01-01 --tag python
```

## 附件

```bash
# 添加图片
diary attach screenshot.png --to 2025/03/21.md

# 添加文件
diary attach document.pdf --to 2025/03/21.md --description "Reference doc"
```

## 配置

```bash
# 设置编辑器
diary config set --global editor vim
diary config set --global editor nano

# Windows 用户
diary config set --global editor notepad

# 设置超时
diary config set --global session_timeout 3600

# 禁用自动提交
diary config set --global git_auto_commit false

# 查看配置
diary config list
```

## 常用工作流

### 每日日记

```bash
# 创建今日日记
diary new $(date +%Y/%m/%d).md

# 快速添加想法
diary add -m "学习了新的设计模式"

# 添加标签
diary tag add $(date +%Y/%m/%d).md learning
```

### 工作笔记

```bash
# 切换工作仓库
diary switch work

# 创建会议记录
diary new meetings/$(date +%Y%m%d)-standup.md

# 搜索 TODO
diary grep "TODO" meetings/
```

### 私密日记

```bash
# 解锁
diary session --key ~/private.key

# 创建
diary new .s/personal/journal.md

# 完成后退出
diary logout
```

## 故障排除

### 命令未找到

```bash
# 检查安装
which diary
pip show diary-cli

# 重新安装
pip install -e .
```

### 编辑器无法打开

```bash
# 检查编辑器配置
diary config get editor

# 更换编辑器
diary config set --global editor vim
```

### Git 提交失败

```bash
# 检查 Git 状态
diary status

# 手动配置 Git
cd ~/diary
git config user.name "Your Name"
git config user.email "your@email.com"
```

### 加密失败

```bash
# 检查密钥文件
ls -la ~/my_diary.key

# 重新解锁
diary logout
diary session --key ~/my_diary.key
```

## 提示

1. **使用 Tab 补全**: 配置 shell 补全（见 README）
2. **定期备份**: 使用 `diary push` 同步到远程
3. **标签组织**: 使用标签分类日记
4. **模板**: 创建常用模板提高效率
5. **搜索**: 善用 grep 快速查找内容
