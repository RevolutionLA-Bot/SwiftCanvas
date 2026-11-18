# -*- coding: utf-8 -*-
"""下载 Qwen-Image 2.1 Turbo 所需的三个模型文件。

用法：
    python scripts/download_models.py                 # 默认国内镜像 hf-mirror
    python scripts/download_models.py --source official  # Hugging Face 官方源
    python scripts/download_models.py --concurrency 8     # 多线程分片（镜像单连接限速时用）

特点：路径来自 core.config（相对工程根），支持断点续传、下载后校验文件大小。
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import MODEL_SOURCES, MODELS_DIR  # noqa: E402


def host_of(source):
    return "https://hf-mirror.com" if source == "mirror" else "https://huggingface.co"


def resolve_url(host, repo, filename):
    return f"{host}/{repo}/resolve/main/{filename}"


def http_length(url):
    """用 curl 取 Content-Length（HEAD 跟随重定向）。"""
    try:
        r = subprocess.run(["curl", "-sIL", "--max-time", "40", url],
                           capture_output=True, text=True)
    except FileNotFoundError:
        return None
    length = None
    for line in r.stdout.splitlines():
        if line.lower().startswith("content-length:"):
            try:
                length = int(line.split()[1].strip())
            except Exception:
                pass
    return length


def download_chunk(job):
    url, start, end, part = job
    expected = end - start + 1
    if os.path.exists(part) and os.path.getsize(part) == expected:
        return
    subprocess.run(
        ["curl", "-sL", "-r", f"{start}-{end}", "--retry", "10",
         "--retry-delay", "3", "--retry-all-errors", "-o", part, url],
        check=True)


def download_simple(url, dest):
    subprocess.run(
        ["curl", "-L", "--retry", "10", "--retry-delay", "3",
         "--retry-all-errors", "-C", "-", "-o", str(dest), url], check=True)


def main():
    ap = argparse.ArgumentParser(description="下载 SwiftCanvas 所需模型（约 12.5GB）")
    ap.add_argument("--source", choices=["mirror", "official"], default="mirror",
                    help="下载源：mirror=国内镜像（默认），official=Hugging Face 官方")
    ap.add_argument("--concurrency", type=int, default=1,
                    help="分片并发数（默认 1，最稳）；Xet CDN 常做总带宽限速，并发未必更快")
    args = ap.parse_args()

    host = host_of(args.source)
    print(f"[源] {host}\n[目录] {MODELS_DIR}\n")
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    jobs = []
    metas = []
    for item in MODEL_SOURCES:
        name = item.get("name") or Path(item["filename"]).name
        dest_dir = MODELS_DIR / item["dest"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        out = dest_dir / name
        url = resolve_url(host, item["repo"], item["filename"])
        if out.is_file():
            print(f"[跳过] {name} 已存在（{out.stat().st_size / 1e9:.2f} GB）")
            continue
        total = http_length(url)
        if not total:
            print(f"[单流] {name}（无法获取分片信息，使用断点续传）")
            jobs.append(("simple", url, out))
            continue
        if args.concurrency <= 1:
            print(f"[单流] {name}（{total / 1e9:.2f} GB）")
            jobs.append(("simple", url, out))
            continue
        n = max(4, min(16, total // (500 * 1024 * 1024) + 1))
        chunk = total // n
        parts = []
        for i in range(n):
            s = i * chunk
            e = total - 1 if i == n - 1 else s + chunk - 1
            part = Path(str(out) + f".part{i:02d}")
            parts.append(part)
            jobs.append(("chunk", (url, s, e, str(part)), None))
        metas.append((out, parts, total, name))

    if not jobs and not metas:
        print("\n[完成] 三个模型均已就位，无需下载。")
        return

    t0 = time.time()
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as ex:
        futs = []
        for job in jobs:
            if job[0] == "chunk":
                futs.append(ex.submit(download_chunk, job[1]))
            else:
                futs.append(ex.submit(download_simple, job[1], job[2]))
        for f in as_completed(futs):
            f.result()
            done += 1
            sys.stdout.write(f"\r[进度] 任务 {done}/{len(futs)}  用时 {int(time.time() - t0)}s")
            sys.stdout.flush()
    print()

    for out, parts, total, name in metas:
        with open(out, "wb") as fout:
            for p in parts:
                with open(p, "rb") as fin:
                    fout.write(fin.read())
                p.unlink(missing_ok=True)
        size = out.stat().st_size
        print(f"[{'OK' if size == total else '警告'}] {name} {size / 1e9:.2f} GB"
              + ("" if size == total else f"（预期 {total / 1e9:.2f} GB）"))

    print(f"\n[完成] 总用时 {int(time.time() - t0)}s。模型目录：{MODELS_DIR}")


if __name__ == "__main__":
    main()
