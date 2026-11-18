# -*- coding: utf-8 -*-
"""全局配置：所有路径基于工程根目录，端口/模型可通过环境变量覆盖。

设计目标：换台机器、换个盘符都能直接跑，不含任何硬编码绝对路径。
"""
import functools
import os
import subprocess
from pathlib import Path

# 工程根目录（core/config.py 的上一级）
ROOT = Path(__file__).resolve().parent.parent

# ComfyUI 目录：默认在工程内的 ComfyUI/，可用 SWIFTCANVAS_COMFY_DIR 指向外部已有的 ComfyUI
COMFY_DIR = Path(os.environ.get("SWIFTCANVAS_COMFY_DIR") or (ROOT / "ComfyUI")).expanduser().resolve()
MODELS_DIR = COMFY_DIR / "models"

# 输出目录
OUTPUT_DIR = Path(os.environ.get("SWIFTCANVAS_OUTPUT_DIR") or (ROOT / "outputs")).expanduser().resolve()

# 端口（避开常见的 7860/8188，也避开同类工具的 7870/8190）
COMFY_PORT = int(os.environ.get("SWIFTCANVAS_COMFY_PORT", "8191"))
GRADIO_PORT = int(os.environ.get("SWIFTCANVAS_GRADIO_PORT", "7871"))
COMFY_URL = f"http://127.0.0.1:{COMFY_PORT}"

# 模型文件名：必须与 models/ 下实际文件名一致。可用环境变量替换（例如换量化版）。
DIFFUSION_MODEL = os.environ.get("SWIFTCANVAS_DIFFUSION", "qwen_image_2.1_turbo_Q3_K_M.gguf")
TEXT_ENCODER = os.environ.get("SWIFTCANVAS_TEXTENC", "qwen3vl_8b_int8_convrot.safetensors")
VAE_MODEL = os.environ.get("SWIFTCANVAS_VAE", "qwen_image_2.1_vae_bf16.safetensors")

# 模型下载源（Hugging Face 仓库 + 文件名 + 目标子目录）
MODEL_SOURCES = [
    {
        "repo": "Abiray/Qwen-Image-2.1-viggle-4-steps-turbo-GGUF",
        "filename": DIFFUSION_MODEL,
        "dest": "diffusion_models",
        "size_gb": 3.2,
    },
    {
        "repo": "Comfy-Org/Qwen-Image-2.1",
        "filename": "text_encoders/" + TEXT_ENCODER,
        "dest": "text_encoders",
        "name": TEXT_ENCODER,
        "size_gb": 8.7,
    },
    {
        "repo": "Comfy-Org/Qwen-Image-2.1",
        "filename": "vae/" + VAE_MODEL,
        "dest": "vae",
        "name": VAE_MODEL,
        "size_gb": 0.64,
    },
]

# 默认生成参数（4 步蒸馏 Turbo 的推荐值）
DEFAULT_SIZE = "1024x1024"
SIZES = ["1024x1024", "768x768", "512x512", "1024x768", "768x1024", "832x1024", "1024x832"]
DEFAULT_STEPS = 4
DEFAULT_CFG = 1.0

# 低显存模式：文本编码器约 9GB 走 CPU/RAM，仅扩散模型上 GPU（6GB 卡可用）
LOWVRAM_DEFAULT = True

# 纯 CPU 模式：无 NVIDIA 显卡时强制所有计算走 CPU（慢，但能出图）。
# 三种开启方式等价：环境变量 SWIFTCANVAS_CPU=1、app.py --cpu、启动_CPU.bat。
# 另外会自动探测：检测不到可用的 nvidia-smi 时默认走 CPU，避免新手在纯 CPU 机器上
# 忘记加 --cpu 而卡住。显式 --no-cpu / --gpu 可覆盖自动探测（见 install.py）。
CPU_FORCED = os.environ.get("SWIFTCANVAS_CPU", "").strip().lower() in ("1", "true", "yes", "on")


@functools.lru_cache(maxsize=1)
def has_nvidia_gpu():
    """检测系统是否有可用的 NVIDIA 显卡（只调用 nvidia-smi，不加载任何模型）。"""
    try:
        kwargs = {"capture_output": True, "text": True, "timeout": 10}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], **kwargs)
        return r.returncode == 0 and bool(r.stdout.strip())
    except Exception:
        return False


CPU_ONLY = CPU_FORCED or not has_nvidia_gpu()


def available_memory_gb():
    """返回当前**可用**物理内存（GB）；探测失败返回 None。仅用于提示，不阻塞启动。"""
    try:
        if os.name == "nt":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return stat.ullAvailPhys / (1024 ** 3)
        if Path("/proc/meminfo").is_file():
            info = Path("/proc/meminfo").read_text(encoding="utf-8")
            for line in info.splitlines():
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / (1024 ** 2)
        return None
    except Exception:
        return None


def model_paths():
    """返回三个模型的完整路径。"""
    return {
        "diffusion": MODELS_DIR / "diffusion_models" / DIFFUSION_MODEL,
        "text_encoder": MODELS_DIR / "text_encoders" / TEXT_ENCODER,
        "vae": MODELS_DIR / "vae" / VAE_MODEL,
    }


def missing_models():
    """返回缺失模型的说明列表（用于启动前友好提示）。"""
    labels = {"diffusion": "扩散模型", "text_encoder": "文本编码器", "vae": "VAE"}
    return [f"{labels[k]}: {p}" for k, p in model_paths().items() if not p.is_file()]


class Config:
    """把常用配置打包成对象，方便传给 core 各函数。"""

    def __init__(self, cpu_only=None, lowvram=None):
        """cpu_only / lowvram 可显式覆盖（自检与 CLI 用），默认自动检测显卡。"""
        self.root = ROOT
        self.comfy_dir = COMFY_DIR
        self.models_dir = MODELS_DIR
        self.output_dir = OUTPUT_DIR
        self.comfy_port = COMFY_PORT
        self.gradio_port = GRADIO_PORT
        self.comfy_url = COMFY_URL
        self.auto_cpu = CPU_ONLY and not CPU_FORCED
        self.cpu_only = CPU_ONLY if cpu_only is None else bool(cpu_only)
        if lowvram is None:
            self.lowvram = LOWVRAM_DEFAULT and not self.cpu_only
        else:
            self.lowvram = bool(lowvram) and not self.cpu_only

    def __repr__(self):
        return (f"Config(comfy_dir={self.comfy_dir}, output_dir={self.output_dir}, "
                f"comfy_port={self.comfy_port}, gradio_port={self.gradio_port}, "
                f"cpu_only={self.cpu_only}, lowvram={self.lowvram})")
