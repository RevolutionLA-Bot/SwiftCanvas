# -*- coding: utf-8 -*-
"""命令行出图：不启动 Web 界面，直接在终端生成图片。

用法：
    python scripts/generate_cli.py "一只橘猫趴在窗边，清晨柔光"
    python scripts/generate_cli.py "a snowy mountain at dawn" --size 768x768 --seed 42
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import generate, get_manager  # noqa: E402
from core.config import DEFAULT_CFG, DEFAULT_SIZE, DEFAULT_STEPS, SIZES, OUTPUT_DIR  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="SwiftCanvas 命令行出图（Qwen-Image 2.1 Turbo）")
    ap.add_argument("prompt", help="正向提示词（中英文皆可）")
    ap.add_argument("--negative", default="", help="反向提示词（CFG=1 时基本无效）")
    ap.add_argument("--size", default=DEFAULT_SIZE, choices=SIZES, help="生成尺寸")
    ap.add_argument("--steps", type=int, default=DEFAULT_STEPS, help="采样步数（推荐 4）")
    ap.add_argument("--cfg", type=float, default=DEFAULT_CFG, help="CFG（Turbo 固定 1.0）")
    ap.add_argument("--seed", type=int, default=0, help="固定种子（0 表示随机）")
    ap.add_argument("--no-lowvram", action="store_true", help="关闭低显存模式")
    ap.add_argument("--cpu", action="store_true", help="纯 CPU 模式：无 NVIDIA 显卡时使用（出图较慢）")
    ap.add_argument("--output-dir", default=str(OUTPUT_DIR), help="输出目录")
    args = ap.parse_args()

    cfg = None
    if args.cpu or args.no_lowvram:
        from core.config import Config
        cfg = Config()
        if args.cpu:
            cfg.cpu_only = True
            cfg.lowvram = False
        else:
            cfg.lowvram = False
    get_manager(cfg)

    def status(msg):
        print(f"[状态] {msg}", flush=True)

    images, msg = generate(
        args.prompt, args.negative, args.size, args.steps, args.cfg,
        seed_rand=(args.seed == 0), seed_value=args.seed,
        on_status=status, output_dir=Path(args.output_dir))
    print(msg, flush=True)
    if not images:
        sys.exit(1)
    for p in images:
        print(str(p))


if __name__ == "__main__":
    main()
