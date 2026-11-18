# -*- coding: utf-8 -*-
"""冒烟测试：启动后端 → 提交 4 步 Turbo 工作流 → 取图并校验。

用法：python scripts/smoke_test.py
（需先完成安装并下载模型；会生成一张 512x512 测试图，约 1-3 分钟）
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import generate, get_manager  # noqa: E402
from core.config import OUTPUT_DIR, missing_models  # noqa: E402


def main():
    print("[1/2] 检查模型文件…", flush=True)
    miss = missing_models()
    if miss:
        print("[失败] 缺少模型：")
        for m in miss:
            print("   -", m)
        sys.exit(1)
    print("    模型齐全。", flush=True)

    print("[2/2] 生成 512x512 测试图（seed=123456）…", flush=True)
    mgr = get_manager()
    t0 = time.time()
    images, msg = generate(
        "a cute orange cat sitting on a wooden desk, soft sunlight, photorealistic",
        size="512x512", steps=4, cfg=1.0, seed_rand=False, seed_value=123456,
        manager=mgr, output_dir=str(Path(OUTPUT_DIR) / "smoke"),
        on_status=lambda s: print("   ", s, flush=True))
    print(msg, flush=True)
    if not images:
        sys.exit(1)
    for p in images:
        size = Path(p).stat().st_size
        print(f"[通过] {p}（{size} bytes，用时 {time.time() - t0:.1f}s）", flush=True)
    print("SMOKE_TEST_PASSED", flush=True)


if __name__ == "__main__":
    main()
