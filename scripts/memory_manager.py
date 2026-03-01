#!/usr/bin/env python3
"""
Memory Manager - 分层记忆管理工具

基于 OpenViking 分层记忆思想
支持 P0/P1/P2 生命周期、shared-memory 共享层、.abstract 索引、自动清理
"""

import os
import json
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
import re

class MemoryManager:
    """记忆管理器"""
    
    def __init__(self, workspace: str = None):
        """
        初始化记忆管理器
        
        Args:
            workspace: OpenClaw 工作空间路径
        """
        self.workspace = workspace or os.getenv("OPENCLAW_WORKSPACE", "/home/admin/.openclaw/workspace")
        self.memory_dir = os.path.join(self.workspace, "memory")
        self.shared_dir = os.path.join(self.workspace, "shared-memory")
        self.abstract_file = os.path.join(self.memory_dir, ".abstract")
        
        # 确保目录存在
        os.makedirs(self.memory_dir, exist_ok=True)
        os.makedirs(self.shared_dir, exist_ok=True)
        
        # 生命周期配置
        self.lifecycle = {
            "P0": {"days": 7, "next": "P1", "label": "活跃"},
            "P1": {"days": 30, "next": "P2", "label": "近期"},
            "P2": {"days": 90, "next": "archive", "label": "归档"}
        }
    
    def create_memory(self, content: str, level: str = "P0", tags: List[str] = None, 
                      filename: str = None) -> str:
        """
        创建记忆
        
        Args:
            content: 记忆内容
            level: 生命周期标签 (P0/P1/P2)
            tags: 标签列表
            filename: 文件名 (默认使用日期)
            
        Returns:
            文件路径
        """
        if filename is None:
            filename = datetime.now().strftime("%Y-%m-%d.md")
        
        filepath = os.path.join(self.memory_dir, filename)
        
        # 构建记忆内容
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tags_str = ", ".join(tags) if tags else ""
        
        memory_content = f"""# {filename.replace('.md', '')}

**创建时间:** {timestamp}
**生命周期:** {level}
**标签:** {tags_str}

---

{content}

---

## 元数据
- Level: {level}
- Tags: {tags_str}
- Created: {timestamp}
"""
        
        # 追加到文件（如果已存在）
        if os.path.exists(filepath):
            with open(filepath, 'a', encoding='utf-8') as f:
                f.write(f"\n\n---\n\n## 新增记忆 ({timestamp})\n\n{content}\n")
        else:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(memory_content)
        
        # 更新索引
        self.update_abstract()
        
        return filepath
    
    def search(self, keyword: str, level: str = None, tags: List[str] = None) -> List[Dict]:
        """
        搜索记忆
        
        Args:
            keyword: 关键词
            level: 生命周期过滤
            tags: 标签过滤
            
        Returns:
            匹配的记忆列表
        """
        results = []
        
        for filename in os.listdir(self.memory_dir):
            if not filename.endswith('.md') or filename.startswith('.'):
                continue
            
            filepath = os.path.join(self.memory_dir, filename)
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 检查关键词
            if keyword and keyword.lower() not in content.lower():
                continue
            
            # 检查生命周期
            if level:
                level_match = re.search(r'\*\*生命周期:\*\*\s*(P\d+)', content)
                if not level_match or level_match.group(1) != level:
                    continue
            
            # 检查标签
            if tags:
                tags_match = re.search(r'\*\*标签:\*\*\s*(.+)', content)
                if tags_match:
                    file_tags = [t.strip() for t in tags_match.group(1).split(',')]
                    if not any(tag in file_tags for tag in tags):
                        continue
            
            results.append({
                "file": filename,
                "path": filepath,
                "preview": content[:200] + "..." if len(content) > 200 else content
            })
        
        return results
    
    def update_abstract(self):
        """更新 .abstract 索引文件"""
        index_content = "# Memory Abstract Index\n\n"
        index_content += f"更新时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        index_content += "| 文件名 | 生命周期 | 大小 | 创建时间 |\n"
        index_content += "|--------|----------|------|----------|\n"
        
        stats = {"P0": 0, "P1": 0, "P2": 0}
        
        for filename in sorted(os.listdir(self.memory_dir)):
            if not filename.endswith('.md') or filename.startswith('.'):
                continue
            
            filepath = os.path.join(self.memory_dir, filename)
            size = os.path.getsize(filepath)
            size_str = f"{size / 1024:.1f}KB" if size > 1024 else f"{size}B"
            
            # 读取生命周期
            level = "P0"  # 默认
            created = filename.replace('.md', '')
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                level_match = re.search(r'\*\*生命周期:\*\*\s*(P\d+)', content)
                if level_match:
                    level = level_match.group(1)
                    stats[level] = stats.get(level, 0) + 1
            
            index_content += f"| {filename} | {level} | {size_str} | {created} |\n"
        
        # 添加统计
        index_content += f"\n## 统计\n\n"
        index_content += f"- P0 活跃：{stats.get('P0', 0)} 个\n"
        index_content += f"- P1 近期：{stats.get('P1', 0)} 个\n"
        index_content += f"- P2 归档：{stats.get('P2', 0)} 个\n"
        index_content += f"- 总计：{sum(stats.values())} 个\n"
        
        with open(self.abstract_file, 'w', encoding='utf-8') as f:
            f.write(index_content)
    
    def cleanup(self, dry_run: bool = False) -> Dict:
        """
        清理过期记忆
        
        Args:
            dry_run: 预览模式（不实际删除）
            
        Returns:
            清理结果统计
        """
        today = datetime.now()
        stats = {"archived": 0, "deleted": 0, "downgraded": 0, "files": []}
        
        for filename in os.listdir(self.memory_dir):
            if not filename.endswith('.md') or filename.startswith('.'):
                continue
            
            filepath = os.path.join(self.memory_dir, filename)
            
            # 解析文件名日期
            try:
                file_date = datetime.strptime(filename.replace('.md', ''), '%Y-%m-%d')
            except ValueError:
                continue
            
            days_old = (today - file_date).days
            
            # 读取当前生命周期
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            level_match = re.search(r'\*\*生命周期:\*\*\s*(P\d+)', content)
            current_level = level_match.group(1) if level_match else "P0"
            
            # 检查是否需要降级或删除
            lifecycle_config = self.lifecycle.get(current_level, {})
            max_days = lifecycle_config.get("days", 90)
            next_level = lifecycle_config.get("next", "archive")
            
            if days_old > max_days:
                if next_level == "archive":
                    # 归档或删除
                    if dry_run:
                        stats["files"].append(f"[预览] 删除 {filename} (已{days_old}天)")
                    else:
                        os.remove(filepath)
                        stats["deleted"] += 1
                        stats["files"].append(f"删除 {filename}")
                else:
                    # 降级
                    if dry_run:
                        stats["files"].append(f"[预览] 降级 {filename} {current_level}→{next_level}")
                    else:
                        self._update_level(filepath, next_level)
                        stats["downgraded"] += 1
                        stats["files"].append(f"降级 {filename} {current_level}→{next_level}")
        
        # 更新索引
        if not dry_run:
            self.update_abstract()
        
        return stats
    
    def _update_level(self, filepath: str, new_level: str):
        """更新文件的生命周期标签"""
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换生命周期
        content = re.sub(
            r'\*\*生命周期:\*\*\s*P\d+',
            f'**生命周期:** {new_level}',
            content
        )
        content = re.sub(
            r'- Level: P\d+',
            f'- Level: {new_level}',
            content
        )
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def init_shared_memory(self):
        """初始化共享记忆层"""
        templates = {
            "global-context.md": "# Global Context\n\n## 系统状态\n\n## 今日重点\n",
            "user-profile.md": "# User Profile\n\n## 基本信息\n\n## 偏好设置\n",
            "project-state.md": "# Project State\n\n## 当前项目\n\n## 待办事项\n",
            "sync-log.md": "# Sync Log\n\n| 时间 | Agent | 操作 |\n|------|-------|------|\n"
        }
        
        for filename, content in templates.items():
            filepath = os.path.join(self.shared_dir, filename)
            if not os.path.exists(filepath):
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
    
    def get_status(self) -> Dict:
        """获取记忆系统状态"""
        self.update_abstract()
        
        stats = {"P0": 0, "P1": 0, "P2": 0, "total": 0}
        total_size = 0
        
        for filename in os.listdir(self.memory_dir):
            if not filename.endswith('.md') or filename.startswith('.'):
                continue
            
            filepath = os.path.join(self.memory_dir, filename)
            stats["total"] += 1
            total_size += os.path.getsize(filepath)
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                level_match = re.search(r'\*\*生命周期:\*\*\s*(P\d+)', content)
                if level_match:
                    level = level_match.group(1)
                    stats[level] = stats.get(level, 0) + 1
        
        return {
            "workspace": self.workspace,
            "memory_dir": self.memory_dir,
            "shared_dir": self.shared_dir,
            "abstract_file": self.abstract_file,
            "stats": stats,
            "total_size": f"{total_size / 1024:.1f}KB",
            "shared_files": os.listdir(self.shared_dir) if os.path.exists(self.shared_dir) else []
        }


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Memory Manager - 分层记忆管理")
    parser.add_argument("--workspace", default="/home/admin/.openclaw/workspace", help="工作空间路径")
    parser.add_argument("action", choices=["status", "add", "search", "cleanup", "init"], help="操作")
    parser.add_argument("content", nargs="?", help="记忆内容或搜索关键词")
    parser.add_argument("--level", default="P0", choices=["P0", "P1", "P2"], help="生命周期")
    parser.add_argument("--tags", nargs="+", help="标签")
    parser.add_argument("--dry-run", action="store_true", help="预览模式")
    
    args = parser.parse_args()
    
    mm = MemoryManager(workspace=args.workspace)
    
    if args.action == "status":
        status = mm.get_status()
        print(f"📊 Memory Manager Status")
        print(f"=" * 40)
        print(f"工作空间：{status['workspace']}")
        print(f"记忆文件：{status['stats']['total']} 个")
        print(f"  P0 活跃：{status['stats']['P0']}")
        print(f"  P1 近期：{status['stats']['P1']}")
        print(f"  P2 归档：{status['stats']['P2']}")
        print(f"总大小：{status['total_size']}")
        print(f"共享记忆：{', '.join(status['shared_files'])}")
    
    elif args.action == "add":
        if not args.content:
            print("❌ 请提供记忆内容")
            return
        filepath = mm.create_memory(args.content, level=args.level, tags=args.tags)
        print(f"✅ 记忆已创建：{filepath}")
    
    elif args.action == "search":
        if not args.content:
            print("❌ 请提供搜索关键词")
            return
        results = mm.search(args.content, level=args.level, tags=args.tags)
        print(f"🔍 找到 {len(results)} 条记忆:")
        for r in results:
            print(f"\n📄 {r['file']}")
            print(f"   {r['preview'][:100]}...")
    
    elif args.action == "cleanup":
        print(f"🧹 清理过期记忆...")
        stats = mm.cleanup(dry_run=args.dry_run)
        print(f"删除：{stats['deleted']} 个")
        print(f"降级：{stats['downgraded']} 个")
        for f in stats['files'][:10]:
            print(f"  - {f}")
    
    elif args.action == "init":
        mm.init_shared_memory()
        mm.update_abstract()
        print("✅ 记忆系统初始化完成")


if __name__ == "__main__":
    main()
