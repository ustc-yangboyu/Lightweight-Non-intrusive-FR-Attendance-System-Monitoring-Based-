import psutil
import time
import sys
import os

def monitor_memory(limit_mb, check_interval=1):
    """监控内存，超过limit_mb时终止程序"""
    limit_bytes = limit_mb * 1024 * 1024
    process = psutil.Process(os.getpid())  # 获取当前进程
    
    while True:
        # 获取当前内存使用（单位：字节）
        mem_usage = process.memory_info().rss  # 物理内存（ Resident Set Size）
        if mem_usage > limit_bytes:
            print(f"内存使用超过 {limit_mb}MB（当前：{mem_usage/1024/1024:.2f}MB），终止程序。")
            sys.exit(1)
        time.sleep(check_interval)  # 每隔1秒检查一次
