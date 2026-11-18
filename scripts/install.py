# -*- coding: utf-8 -*-
"""一键安装：克隆 ComfyUI（指定版本）+ ComfyUI-GGUF 节点，并安装全部 Python 依赖。

用法：
    python scripts/install.py              # 自动判断有无 NVIDIA 显卡（推荐）
    python scripts/install.py --cpu        # 强制纯 CPU（无显卡机器）
    python scripts/install.py --gpu        # 强制安装 CUDA 版 PyTorch
    python scripts/install.py --models     # 连同模型一起下载（约 12.5GB，较慢）
    python scripts/install.py --minimal    # 跳过 ComfyUI 的模板/文档包（省约 500MB）

说明：config.py 只依赖标准库，因此本脚本可以在**全新、空的虚拟环境**里直接运行。
"""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import COMFY_DIR, ROOT, available_memory_gb, has_nvidia_gpu  # noqa: E402

# 与本项目工作流兼容的版本（TextEncodeQwenImage21 等节点需要较新的 ComfyUI）
COMFY_REPO = "https://github.com/comfyanonymous/ComfyUI.git"
COMFY_REF = "v0.40.0"
GGUF_REPO = "https://github.com/leejet/ComfyUI-GGUF.git"

# 对"只出图"用途无用、但体积很大的可选包（ComfyUI 会在缺失时自动跳过模板路由）。
OPTIONAL_HEAVY = ("comfyui-workflow-templates", "comfyui-embedded-docs")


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


def req_name(line):
    """从 requirements 的一行里取包名（小写）。"""
    s = line.strip()
    for sep in ("==", ">=", "<=", "~=", "!=", ">", "<", "[", " ", ";"):
        s = s.split(sep)[0]
    return s.lower()


def install_comfy_reqs(cpu_mode=False, minimal=False):
    """安装 ComfyUI 依赖；CPU 模式只跳过 torch / torchvision（torchsde 必须装）。"""
    req = COMFY_DIR / "requirements.txt"
    if not req.is_file():
        print(f"[跳过] 未找到 {req}，无法自动安装 ComfyUI 依赖。", flush=True)
        return
    lines = []
    skipped = []
    for line in req.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        name = req_name(s)
        # torch / torchvision 已按 CPU 或 CUDA 版本单独安装，这里必须跳过以免被覆盖。
        if cpu_mode and name in ("torch", "torchvision"):
            skipped.append(name)
            continue
        # 纯出图用不到 ComfyUI 的工作流模板与内置文档（体积大、下载慢）。
        if minimal and any(name.startswith(p) for p in OPTIONAL_HEAVY):
            skipped.append(name)
            continue
        lines.append(s)
    if skipped:
        print(f"[过滤] 跳过：{', '.join(skipped)}", flush=True)
    # 分批安装，避免命令行过长。
    for i in range(0, len(lines), 12):
        pip_install(lines[i:i + 12], f"ComfyUI 依赖（第 {i // 12 + 1} 批）")


def verify_imports():
    """安装收尾自检：缺模块时立刻给出可读错误，而不是等 ComfyUI 启动时崩溃。"""
    print("\n[校验] 检查关键 Python 模块…", flush=True)
    code = (
        "import importlib,sys;"
        "mods=['torch','torchsde','gradio','requests'];"
        "bad=[];\n"
        "for m in mods:\n"
        "    try: importlib.import_module(m)\n"
        "    except Exception as e: bad.append(f'{m}: {e}')\n"
        "print('OK: ' + ', '.join(mods) if not bad else 'MISSING: ' + '; '.join(bad));"
        "sys.exit(1 if bad else 0)"
    )
    try:
        run([sys.executable, "-c", code])
    except subprocess.CalledProcessError:
        raise SystemExit(
            "[错误] 关键依赖导入失败。请在虚拟环境中重新安装："
            "python scripts/install.py --cpu（或 --gpu），再重试。")


def main():
    ap = argparse.ArgumentParser(description="安装 SwiftCanvas 运行所需的 ComfyUI 环境")
    ap.add_argument("--models", action="store_true", help="同时下载模型文件")
    ap.add_argument("--skip-comfy", action="store_true", help="跳过 ComfyUI 克隆（已有外部 ComfyUI 时）")
    cpu_group = ap.add_mutually_exclusive_group()
    cpu_group.add_argument("--cpu", action="store_true",
                           help="强制纯 CPU：安装 CPU 版 torch（无 NVIDIA 显卡时必加，可省约 2GB 下载）")
    cpu_group.add_argument("--gpu", action="store_true", help="强制 CUDA 版 torch（即使未检测到显卡）")
    ap.add_argument("--minimal", action="store_true",
                    help="精简安装：跳过 ComfyUI 的工作流模板/内置文档包（省约 500MB，不影响出图）")
    args = ap.parse_args()

    if sys.version_info < (3, 10):
        raise SystemExit("[错误] 需要 Python 3.10 或更高版本（推荐 3.12）")

    gpu_found = has_nvidia_gpu()
    cpu_mode = args.cpu or (not args.gpu and not gpu_found)
    mode_text = "纯 CPU" if cpu_mode else "GPU（CUDA）"
    print(f"[环境] 检测到 NVIDIA 显卡：{'是' if gpu_found else '否'} → 本次按【{mode_text}】模式安装", flush=True)
    if args.cpu and gpu_found:
        print("[提示] 已按你的要求强制使用 CPU 模式。", flush=True)
    if not cpu_mode and not gpu_found:
        print("[提示] 未检测到显卡，已自动切换 CPU 模式（无需手动加 --cpu）。", flush=True)
    avail = available_memory_gb()
    if avail and avail < 16:
        print(f"[警告] 当前可用内存约 {avail:.1f}GB，低于建议的 16GB；"
              "文本编码器约 9GB + 扩散模型约 3GB 常驻内存，内存不足会极慢甚至失败。", flush=True)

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

    # [3/4] 安装依赖——先装本项目依赖，再装 torch 与 ComfyUI 其余依赖。
    print("\n[3/4] 安装 Python 依赖…", flush=True)
    pip_install(["-r", str(ROOT / "requirements.txt")], "SwiftCanvas 依赖（gradio/requests）")

    if cpu_mode:
        # 无显卡：官方 CPU wheel 源，避免默认拉 CUDA 版（2GB+）且无需驱动。
        pip_install(["torch", "torchvision", "--index-url",
                     "https://download.pytorch.org/whl/cpu"], "CPU 版 torch/torchvision")
        # CPU 模式下 ComfyUI 的 requirements 逐项安装；torchsde 是纯 Python 包，
        # ComfyUI 的 comfy/k_diffusion/sampling.py 顶层无条件导入它，绝不能跳过。
        install_comfy_reqs(cpu_mode=True, minimal=args.minimal)
    elif args.minimal:
        # 精简模式：torch 单独装，其余逐项装但跳过模板/文档大包。
        pip_install(["torch", "torchvision"], "GPU 版 torch/torchvision")
        install_comfy_reqs(cpu_mode=False, minimal=True)
    else:
        pip_install(["-r", str(COMFY_DIR / "requirements.txt")], "ComfyUI 依赖（含 torch）")

    # GGUF 节点自身的运行依赖（纯净环境必须装，否则节点加载失败）。
    gguf_req = COMFY_DIR / "custom_nodes" / "ComfyUI-GGUF" / "requirements.txt"
    if gguf_req.is_file():
        pip_install(["-r", str(gguf_req)], "ComfyUI-GGUF 节点依赖（gguf 等）")

    verify_imports()

    # [4/4] 模型。
    if args.models:
        print("\n[4/4] 开始下载模型…", flush=True)
        run([sys.executable, str(ROOT / "scripts" / "download_models.py")])
    else:
        print("\n[4/4] 跳过模型下载（约 12.5GB）。", flush=True)

    print("\n[完成] 安装完毕。下一步：")
    if not args.models:
        print("  1. python scripts/download_models.py   # 下载模型（约 12.5GB）")
    print(f"  2. python app.py{' --cpu' if cpu_mode else ''}   # 打开 http://127.0.0.1:7871")
    if cpu_mode:
        print("  小提示：纯 CPU 出图很慢，建议先用 512x512、4 步试跑。")


if __name__ == "__main__":
    main()
