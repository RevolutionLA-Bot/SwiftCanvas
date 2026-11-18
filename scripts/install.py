# -*- coding: utf-8 -*-
"""一键安装：克隆 ComfyUI（指定版本）+ ComfyUI-GGUF 节点，并给出 Python 依赖安装指引。

用法：
    python scripts/install.py            # 只装 ComfyUI 与节点（不下载模型）
    python scripts/install.py --models   # 连同模型一起下载（约 12.5GB，较慢）

说明：Python/torch 依赖建议在虚拟环境中安装，见 README「快速开始」。
"""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import COMFY_DIR, ROOT  # noqa: E402

# 与本项目工作流兼容的版本（TextEncodeQwenImage21 等节点需要较新的 ComfyUI）
COMFY_REPO = "https://github.com/comfyanonymous/ComfyUI.git"
COMFY_REF = "v0.40.0"
GGUF_REPO = "https://github.com/leejet/ComfyUI-GGUF.git"


def run(cmd, cwd=None):
    print("\n$", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)


def git_available():
    try:
        subprocess.run(["git", "--version"], capture_output=True, check=True)
        return True
    except Exception:
        return False


def clone_or_update(repo, dest, ref=None):
    if (dest / ".git").exists():
        print(f"[已有] {dest} —— 跳过克隆（如需更新请手动 git pull）")
        return
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"[错误] {dest} 非空但非 git 仓库，请先清空或换目录（SWIFTCANVAS_COMFY_DIR）")
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["git", "clone", "--depth", "1"]
    if ref:
        cmd += ["--branch", ref]
    cmd += [repo, str(dest)]
    try:
        run(cmd)
    except subprocess.CalledProcessError:
        if ref:
            print(f"[提示] 未找到标签 {ref}，改为克隆默认分支（建议手动 checkout 到 {ref}）")
            run(["git", "clone", "--depth", "1", repo, str(dest)])


def pip_install(args_list, desc):
    """真正执行 pip 安装，失败给出清晰提示。"""
    print(f"\n[pip] {desc}", flush=True)
    try:
        run([sys.executable, "-m", "pip", "install", *args_list])
    except subprocess.CalledProcessError:
        raise SystemExit(f"[错误] 安装失败：{desc}。请检查网络后重试，或手动执行上方 pip 命令。")


def main():
    ap = argparse.ArgumentParser(description="安装 SwiftCanvas 运行所需的 ComfyUI 环境")
    ap.add_argument("--models", action="store_true", help="同时下载模型文件")
    ap.add_argument("--skip-comfy", action="store_true", help="跳过 ComfyUI 克隆（已有外部 ComfyUI 时）")
    ap.add_argument("--cpu", action="store_true",
                    help="纯 CPU 环境：安装 CPU 版 torch（无 NVIDIA 显卡时必加，可省约 2GB 下载）")
    args = ap.parse_args()

    if sys.version_info < (3, 10):
        raise SystemExit("[错误] 需要 Python 3.10 或更高版本（推荐 3.12）")
    if not args.skip_comfy:
        if not git_available():
            raise SystemExit("[错误] 未找到 git，请先安装 Git：https://git-scm.com/")
        print(f"[1/4] 克隆 ComfyUI {COMFY_REF} → {COMFY_DIR}", flush=True)
        clone_or_update(COMFY_REPO, COMFY_DIR, COMFY_REF)
        node_dir = COMFY_DIR / "custom_nodes" / "ComfyUI-GGUF"
        print(f"[2/4] 克隆 ComfyUI-GGUF 节点 → {node_dir}", flush=True)
        clone_or_update(GGUF_REPO, node_dir)
    else:
        print("[1-2/4] 跳过 ComfyUI 克隆（使用现有目录）", flush=True)

    # [3/4] 安装依赖——真正执行，不再只打印让新手自己敲。
    # torch 单独处理：CPU 用户装 CPU 版（体积小、无需 CUDA），GPU 用户走 ComfyUI requirements。
    print("\n[3/4] 安装 Python 依赖…", flush=True)
    pip_install(["-r", str(ROOT / "requirements.txt")], "SwiftCanvas 依赖（gradio/requests）")

    if args.cpu:
        # 无显卡：官方 CPU wheel 源，避免默认拉 CUDA 版（2GB+）且无需驱动。
        pip_install(["torch", "torchvision", "--index-url",
                     "https://download.pytorch.org/whl/cpu"], "CPU 版 torch/torchvision")
        # ComfyUI 的 requirements 里 torch 已是 CPU 版，逐个装其余依赖（跳过 torch*）。
        _install_comfy_reqs_skip_torch()
    else:
        pip_install(["-r", str(COMFY_DIR / "requirements.txt")], "ComfyUI 依赖（含 torch）")

    # GGUF 节点自身的运行依赖（本机共享环境早装过，纯净环境必须装，否则节点加载失败）。
    gguf_req = COMFY_DIR / "custom_nodes" / "ComfyUI-GGUF" / "requirements.txt"
    if gguf_req.is_file():
        pip_install(["-r", str(gguf_req)], "ComfyUI-GGUF 节点依赖（gguf 等）")

    # [4/4] 模型。
    if args.models:
        print("\n[4/4] 开始下载模型…", flush=True)
        run([sys.executable, str(ROOT / "scripts" / "download_models.py")])
    else:
        print("\n[4/4] 跳过模型下载。", flush=True)

    print("\n[完成] 安装完毕。下一步：")
    if not args.models:
        print("  1. python scripts/download_models.py   # 下载模型（约 12.5GB）")
    print(f"  2. python app.py{' --cpu' if args.cpu else ''}   # 打开 http://127.0.0.1:7871")


def _install_comfy_reqs_skip_torch():
    """CPU 模式下安装 ComfyUI 依赖，但跳过 torch（已装 CPU 版）。"""
    req = COMFY_DIR / "requirements.txt"
    lines = []
    for line in req.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        name = s.split("==")[0].split(">=")[0].split("<=")[0].split("~=")[0].lower()
        if name in ("torch", "torchvision", "torchsde"):
            continue
        lines.append(s)
    # 分批安装，避免命令行过长。
    for i in range(0, len(lines), 12):
        pip_install(lines[i:i + 12], f"ComfyUI 依赖（第 {i // 12 + 1} 批）")


if __name__ == "__main__":
    main()
