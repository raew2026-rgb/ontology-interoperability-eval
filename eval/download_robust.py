#!/usr/bin/env python3
"""
稳健下载脚本：用 urllib 流式下载 Zenodo 大文件，支持断点续传。
解决 curl 在代理环境下反复中断的问题。

用法：python download_robust.py <url> <output_path>
"""

import sys
import os
import time
import urllib.request


def download(url, out_path, expected_size=None, chunk_size=1024 * 256, max_retries=200):
    """流式下载 + 断点续传，读到空连接自动重连，直到文件达到期望大小。"""
    if expected_size is None:
        # 通过 HEAD 或首请求探测总大小
        try:
            req = urllib.request.Request(url, method='HEAD')
            with urllib.request.urlopen(req, timeout=60) as resp:
                expected_size = int(resp.headers.get('Content-Length', 0))
        except Exception:
            expected_size = 0

    print(f"目标大小: {expected_size} 字节 ({expected_size/1024/1024:.1f} MB)")

    retries = 0
    while retries < max_retries:
        existing = os.path.getsize(out_path) if os.path.exists(out_path) else 0
        if expected_size and existing >= expected_size:
            print(f"\n下载完成: {out_path} ({existing} 字节)")
            return True

        try:
            req = urllib.request.Request(url)
            if existing > 0:
                req.add_header('Range', f'bytes={existing}-')
            with urllib.request.urlopen(req, timeout=120) as resp:
                got = resp.headers.get('Content-Range', '')
                mode = 'ab' if existing > 0 else 'wb'
                with open(out_path, mode) as f:
                    downloaded = existing
                    while True:
                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded += len(chunk)
                if expected_size:
                    pct = downloaded / expected_size * 100
                    print(f"  本轮读到 {downloaded} 字节 ({pct:.1f}%)", flush=True)
                # 若服务端在本轮就返回了全部剩余内容，则完成
                if expected_size and downloaded >= expected_size:
                    print(f"\n下载完成: {out_path} ({downloaded} 字节)")
                    return True
                # 否则连接被切断，短暂等待后重连续传
                retries += 1
                time.sleep(2)
        except Exception as e:
            retries += 1
            print(f"[重试 {retries}] 出错: {type(e).__name__}: {e}", flush=True)
            time.sleep(3)

    print(f"\n达到最大重试次数，当前 {os.path.getsize(out_path)}/{expected_size} 字节。")
    return False

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    url = sys.argv[1]
    out = sys.argv[2]
    download(url, out)
