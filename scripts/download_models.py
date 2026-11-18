# -*- coding: utf-8 -*-
"""下载 Qwen-Image 2.1 Turbo 所需的三个模型文件。

用法：
    python scripts/download_models.py                  # 默认国内镜像 hf-mirror
    python scripts/download_models.py --source official # Hugging Face 官方源
    python scripts/download_models.py --concurrency 8    # 多线程分片（部分网络更快）

特点：路径来自 core.config（相对工程根），支持断点续传；**每个文件下载前后都校验大小**，
残缺文件不会被当成"已下载完成"而静默跳过。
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

# Content-Length 小于该值一律视为不可信（可能是错误页 / HTML 跳转页，而非模型）。
MIN_TRUST_SIZE = 100 * 1024 * 1024


def host_of(source):
    return "https://hf-mirror.com" if source == "mirror" else "https://huggingface.co"


def resolve_url(host, repo, filename):
    return f"{host}/{repo}/resolve/main/{filename}"


def http_length(url):
    """用 curl 取 Content-Length（HEAD 跟随重定向）；只 trusting 大于 100MB 的值。"""
    try:
        r = subprocess.run(["curl", "-sIL", "--max-time", "40", url],
                           capture_output=True, text=True)
    except FileNotFoundError:
        return None
    lengths = []
    for line in r.stdout.splitlines():
        if line.lower().startswith("content-length:"):
            try:
                v = int(line.split()[1].strip())
                if v >= MIN_TRUST_SIZE:
                    lengths.append(v)
            except Exception:
                pass
    # 多次重定向会打印多组响应头，取最大的那个（即最终文件的长度）。
    return max(lengths) if lengths else None


def gb(n):
    return f"{n / 1e9:.2f} GB"


def clear_parts(out):
    """删除遗留的分片文件，避免旧分片污染新的下载。"""
    for p in Path(str(out)).parent.glob(Path(str(out)).name + ".part*"):
        try:
            p.unlink()
        except OSError:
            pass


def download_chunk(job):
    url, start, end, part = job
    expected = end - start + 1
    if os.path.exists(part) and os.path.getsize(part) == expected:
        return
    subprocess.run(
        ["curl", "-sL", "-r", f"{start}-{end}", "--retry", "10",
         "--retry-delay", "3", "--retry-all-errors", "-o", part, url],
        check=True)
    if not os.path.exists(part) or os.path.getsize(part) != expected:
        raise RuntimeError(f"分片大小不符：{part}")


def download_simple(url, dest):
    subprocess.run(
        ["curl", "-L", "--retry", "10", "--retry-delay", "3",
         "--retry-all-errors", "-C", "-", "-o", str(dest), url], check=True)


def finalize_simple(url, out, total, name):
    """单流下载收尾：大小不符时从零重下一次，仍不符则明确报错。"""
    actual = out.stat().st_size if out.is_file() else 0
    if actual == total:
        print(f"[OK] {name} {gb(actual)}", flush=True)
        return
    print(f"[重下] {name} 大小不符（现有 {gb(actual)}，预期 {gb(total)}），从零重新下载。",
          flush=True)
    out.unlink(missing_ok=True)
    download_simple(url, out)
    actual = out.stat().st_size if out.is_file() else 0
    if actual != total:
        raise SystemExit(
            f"[错误] {name} 下载后大小仍不符（{actual} != {total}）。\n"
            "请检查网络或换源后重试：python scripts/download_models.py --source official")
    print(f"[OK] {name} {gb(actual)}", flush=True)


def main():
    ap = argparse.ArgumentParser(description="下载 SwiftCanvas 所需模型（约 12.5GB）")
    ap.add_argument("--source", choices=["mirror", "official"], default="mirror",
                    help="下载源：mirror=国内镜像（默认），official=Hugging Face 官方")
    ap.add_argument("--concurrency", type=int, default=1,
                    help="分片并发数（默认 1，最稳）；网速慢时可试 8，是否有效取决于 CDN")
    args = ap.parse_args()

    host = host_of(args.source)
    print(f"[源] {host}\n[目录] {MODELS_DIR}\n", flush=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    jobs = []       # ("simple", url, out, total|None, name) 或 ("chunk", job, None, None, None)
    metas = []      # (out, parts, total, name)
    skipped = []
    for item in MODEL_SOURCES:
        name = item.get("name") or Path(item["filename"]).name
        dest_dir = MODELS_DIR / item["dest"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        out = dest_dir / name
        url = resolve_url(host, item["repo"], item["filename"])
        total = http_length(url)
        if not total:
            print(f"[警告] {name} 无法获取可信的远端大小（可能网络异常或源站返回错误页）。", flush=True)

        if out.is_file():
            actual = out.stat().st_size
            if total and actual == total:
                print(f"[跳过] {name} 已完整（{gb(actual)}）", flush=True)
                skipped.append(name)
                continue
            if total and actual > total:
                print(f"[重下] {name} 文件比预期大（{gb(actual)} > {gb(total)}），删除后重新下载。",
                      flush=True)
                out.unlink()
                clear_parts(out)
            elif total:
                print(f"[续传] {name} 现有 {gb(actual)} / {gb(total)}，继续下载。", flush=True)
            else:
                print(f"[跳过] {name} 已存在（{gb(actual)}，无法校验完整性）。"
                      "如需强制重下请先手动删除该文件。", flush=True)
                skipped.append(name)
                continue

        if not total:
            jobs.append(("simple", url, out, None, name))
            continue
        if args.concurrency <= 1:
            print(f"[单流] {name}（{gb(total)}）", flush=True)
            jobs.append(("simple", url, out, total, name))
            continue
        n = max(4, min(16, total // (500 * 1024 * 1024) + 1))
        chunk = total // n
        parts = []
        clear_parts(out)
        for i in range(n):
            s = i * chunk
            e = total - 1 if i == n - 1 else s + chunk - 1
            part = Path(str(out) + f".part{i:02d}")
            parts.append(part)
            jobs.append(("chunk", (url, s, e, str(part)), None, None, None))
        print(f"[分片] {name}（{gb(total)}，{n} 片）", flush=True)
        metas.append((out, parts, total, name))

    if not jobs and not metas:
        print(f"\n[完成] {len(skipped)} 个模型均已就位，无需下载。")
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
        if size != total:
            out.unlink(missing_ok=True)
            raise SystemExit(f"[错误] {name} 合并后大小不符（{size} != {total}），已清理，请重试。")
        print(f"[OK] {name} {gb(size)}", flush=True)

    for job in jobs:
        if job[0] == "simple" and job[3]:
            finalize_simple(job[1], job[2], job[3], job[4])
        elif job[0] == "simple":
            print(f"[警告] {job[4]} 已下载但无法校验大小，请确认文件可正常加载。", flush=True)

    print(f"\n[完成] 总用时 {int(time.time() - t0)}s。模型目录：{MODELS_DIR}")


if __name__ == "__main__":
    main()
