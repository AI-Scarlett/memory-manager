# Memory Manager

🧠 分层记忆管理工具 - 基于 OpenViking 记忆思想

## 功能

- ✅ P0/P1/P2 生命周期管理
- ✅ .abstract 索引文件
- ✅ shared-memory 共享记忆层
- ✅ 自动清理（每日 04:00）
- ✅ 快速检索

## 安装

```bash
cd /home/admin/.openclaw/skills/
git clone https://github.com/AI-Scarlett/memory-manager.git
```

## 快速开始

### Python 调用

```python
from memory_manager import MemoryManager

mm = MemoryManager()

# 创建记忆
mm.create_memory("今天完成了 model-router skill", level="P0", tags=["工作", "技能"])

# 搜索记忆
results = mm.search("skill")

# 查看状态
status = mm.get_status()
print(status)
```

### 命令行

```bash
# 查看状态
python scripts/memory_manager.py status

# 添加记忆
python scripts/memory_manager.py add "记忆内容" --level P0 --tags 工作 技能

# 搜索
python scripts/memory_manager.py search "关键词"

# 清理（预览）
python scripts/cleanup.py --dry-run

# 清理（执行）
python scripts/cleanup.py
```

## 记忆层级

| 层级 | 位置 | 保留期 | 用途 |
|------|------|--------|------|
| L0 瞬时 | 会话上下文 | 会话期间 | 临时对话 |
| L1 短期 | memory/YYYY-MM-DD.md | 7-30 天 | 每日日志 |
| L2 长期 | MEMORY.md | 90 天 + | 核心记忆 |
| L3 共享 | shared-memory/ | 永久 | 跨 Agent 共享 |

## 生命周期

| 标签 | 保留期 | 自动操作 |
|------|--------|----------|
| P0-活跃 | 7 天 | 降级为 P1 |
| P1-近期 | 30 天 | 降级为 P2 |
| P2-归档 | 90 天 | 压缩归档 |

## shared-memory 共享层

| 文件 | 用途 |
|------|------|
| global-context.md | 系统状态/今日重点 |
| user-profile.md | 用户画像/偏好 |
| project-state.md | 项目状态/待办 |
| sync-log.md | 同步日志 |

## 自动清理

Cron 配置（每日 04:00）:

```bash
0 4 * * * cd /home/admin/.openclaw/workspace/skills/memory-manager && python scripts/cleanup.py
```

## 示例

### 创建工作记忆

```python
mm.create_memory(
    content="完成了 github-publisher skill 的创建和上传",
    level="P0",
    tags=["工作", "技能", "GitHub"]
)
```

### 搜索记忆

```python
# 按关键词
results = mm.search("skill")

# 按生命周期
results = mm.search("", level="P0")

# 按标签
results = mm.search("", tags=["工作"])
```

### 查看状态

```python
status = mm.get_status()
print(f"记忆文件：{status['stats']['total']} 个")
print(f"P0 活跃：{status['stats']['P0']}")
print(f"P1 近期：{status['stats']['P1']}")
print(f"P2 归档：{status['stats']['P2']}")
```

## API 参考

### MemoryManager 类

- `create_memory(content, level, tags, filename)` - 创建记忆
- `search(keyword, level, tags)` - 搜索记忆
- `cleanup(dry_run)` - 清理过期记忆
- `update_abstract()` - 更新索引
- `init_shared_memory()` - 初始化共享层
- `get_status()` - 获取状态

## 许可证

MIT License

## 作者

丝佳丽 Scarlett - AI Love World 项目
