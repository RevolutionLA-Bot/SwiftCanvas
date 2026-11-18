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
GGUF_REPO = "https://github.com/calcitis/ComfyUI-GGUF.git"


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


def main():
    ap = argparse.ArgumentParser(description="安装 SwiftCanvas 运行所需的 ComfyUI 环境")
    ap.add_argument("--models", action="store_true", help="同时下载模型文件")
    ap.add_argument("--skip-comfy", action="store_true", help="跳过 ComfyUI 克隆（已有外部 ComfyUI 时）")
    args = ap.parse_args()

    if sys.version_info < (3, 10):
        raise SystemExit("[错误] 需要 Python 3.10 或更高版本（推荐 3.12）")
    if not args.skip_comfy:
        if not git_available():
            raise SystemExit("[错误] 未找到 git，请先安装 Git：https://git-scm.com/")
        print(f"[1/3] 克隆 ComfyUI {COMFY_REF} → {COMFY_DIR}")
        clone_or_update(COMFY_REPO, COMFY_DIR, COMFY_REF)
        node_dir = COMFY_DIR / "custom_nodes" / "ComfyUI-GGUF"
        print(f"[2/3] 克隆 ComfyUI-GGUF 节点 → {node_dir}")
        clone_or_update(GGUF_REPO, node_dir)
    else:
        print("[1-2/3] 跳过 ComfyUI 克隆（使用现有目录）")

    print("\n[3/3] Python 依赖：请在虚拟环境中执行")
    print(f'    "{sys.executable}" -m pip install -r "{ROOT / "requirements.txt"}"')
    print(f'    "{sys.executable}" -m pip install -r "{COMFY_DIR / "requirements.txt"}"')

    if args.models:
        print("\n开始下载模型…")
        run([sys.executable, str(ROOT / "scripts" / "download_models.py")])

    print("\n[完成] 安装脚本执行完毕。下一步：")
    print("  1. 安装 Python 依赖（见上方两条 pip 命令）")
    print("  2. python scripts/download_models.py   # 若上面未下载")
    print("  3. python app.py                       # 打开 http://127.0.0.1:7871")


if __name__ == "__main__":
    main()
