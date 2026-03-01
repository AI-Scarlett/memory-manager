#!/usr/bin/env python3
"""
Memory Cleanup - 记忆清理脚本

每日自动清理过期记忆
支持 P0/P1/P2 生命周期管理
"""

import os
import sys
from datetime import datetime

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from memory_manager import MemoryManager

def main():
    """清理入口"""
    workspace = os.getenv("OPENCLAW_WORKSPACE", "/home/admin/.openclaw/workspace")
    
    print(f"🧹 Memory Cleanup - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"=" * 50)
    print(f"工作空间：{workspace}")
    print()
    
    mm = MemoryManager(workspace=workspace)
    
    # 预览模式
    print("📋 预览模式...")
    preview_stats = mm.cleanup(dry_run=True)
    for f in preview_stats['files']:
        print(f"  {f}")
    print()
    
    # 实际清理
    print("🔥 执行清理...")
    stats = mm.cleanup(dry_run=False)
    
    print()
    print(f"✅ 清理完成!")
    print(f"   删除：{stats['deleted']} 个")
    print(f"   降级：{stats['downgraded']} 个")
    
    # 更新索引
    mm.update_abstract()
    print(f"   索引已更新")


if __name__ == "__main__":
    main()
