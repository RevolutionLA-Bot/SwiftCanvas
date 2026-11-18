<div align="center">

# SwiftCanvas · 疾速画布

**本地运行的 AI 图片生成工作台 —— 基于 Qwen-Image 2.1 Turbo 四步蒸馏，中文原生友好，开箱即用。**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)](#)

</div>

---

## 为什么做这个项目

Qwen-Image 2.1 Turbo 是四步蒸馏模型，出图快、中文理解好，但直接用 ComfyUI 原版部署有三个痛点：

1. **门槛高** —— 要自己找节点、拼工作流、配低显存参数；
2. **中文提示词没指导** —— 很多人套用 Stable Diffusion 的"逗号关键词"写法，效果反而差；
3. **没有顺手的界面** —— 每次调参都要在节点图上点来点去。

SwiftCanvas 把这些封装成一个**专注出图的小工具**：打开网页、写一句话、点生成。同时保留命令行接口，方便批量和脚本化。

## 特性

- ⚡ **四步出图**：默认 4 步 / CFG=1.0，针对 Turbo 蒸馏调优，无需盲目加大步数。
- 🀄 **中文原生**：编码器原生支持中文，界面和提示词示例全中文，30–80 字自然语言即可。
- 💾 **低显存友好**：文本编码器走 CPU/内存，仅扩散模型上 GPU，**6GB 显存可跑**。
- 🖥️ **双界面**：深色 Gradio 网页 + 命令行工具，同一套后端。
- 📦 **开箱即用**：安装脚本自动准备 ComfyUI 与插件，模型下载支持国内镜像与断点续传。
- 🔒 **纯本地**：图片在你自己的机器上生成，不上传任何提示词或数据。

## 效果预览

> 界面为深色卡片式布局：左侧参数、右侧画廊，一屏铺满，提示词框自动吸收剩余高度。

## 快速开始

### 1. 环境要求

- Python **3.10+**（推荐 3.12）
- 显卡：NVIDIA，显存 **≥ 6GB**（低显存模式）；显存越大越快
- 磁盘：**≥ 15GB** 可用空间（三个模型合计约 12.5GB）
- 系统：Windows / Linux / macOS

### 2. 安装

```bash
# 克隆本项目
git clone https://gitcode.com/<你的用户名>/SwiftCanvas.git
cd SwiftCanvas

# （推荐）创建虚拟环境
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

# 安装 Python 依赖
pip install -r requirements.txt

# 一键准备 ComfyUI + GGUF 插件（需已安装 Git）
python scripts/install.py
```

> **NVIDIA 显卡用户**：ComfyUI 需要 PyTorch。若 `pip install -r ComfyUI/requirements.txt` 未自动装好 CUDA 版本，请到 [PyTorch 官网](https://pytorch.org/get-started/locally/) 选择匹配你驱动的 CUDA 版本安装。

### 3. 下载模型（约 12.5GB）

```bash
# 国内网络（默认走 hf-mirror 镜像）
python scripts/download_models.py

# 海外 / 可直连 Hugging Face
python scripts/download_models.py --source official

# 镜像单连接限速时，用 8 路分片并发提速
python scripts/download_models.py --concurrency 8
```

脚本支持**断点续传**和下载后**大小校验**；已存在且完整的模型会自动跳过。三个文件说明见 [模型清单](#模型清单)。

### 4. 启动

```bash
python app.py
```

浏览器打开 **<http://127.0.0.1:7871>** 即可。首次生成会加载约 9GB 文本编码器到内存，需要 1–3 分钟，之后每张图约几十秒到两分钟（取决于显存与尺寸）。

Windows 用户也可直接双击 `启动.bat`（会自动探测 Python 并释放被占用端口）；停止用 `停止.bat`。

## 使用说明

### 网页界面

- **正向提示词**：写自然语言句子，中英文皆可，中文 30–80 字最稳。
- **尺寸**：默认 1024×1024；显存紧张可选 768×768 或 512×512。
- **步数**：保持 4 即可，加大收益很小。
- **CFG**：**保持 1.0**，这是 Turbo 模型的推荐值，调大反而掉画质。
- **随机种子**：开启则每次随机；关闭可填固定种子复现结果。
- **反向提示词**：CFG=1 时基本无效，想要"不要的东西"请改写为正向描述。

提示词写法详见 [PROMPTING.md](docs/PROMPTING.md)。

### 命令行出图

```bash
python scripts/generate_cli.py "一只橘猫趴在窗边木桌上，清晨柔光，浅景深"

# 指定尺寸与固定种子
python scripts/generate_cli.py "a snowy mountain at dawn" --size 768x768 --seed 42

# 显存充足时关闭低显存模式以加速
python scripts/generate_cli.py "现代极简客厅" --no-lowvram
```

图片默认保存到 `outputs/`，文件名取自提示词并附时间戳，不会互相覆盖。

### 自检

```bash
python scripts/smoke_test.py
```

生成一张 512×512 测试图验证整条链路是否通畅。

## 模型清单

| 组件 | 文件 | 来源 | 大小 | 位置 |
|---|---|---|---|---|
| 扩散模型 | `qwen_image_2.1_turbo_Q3_K_M.gguf` | Abiray/Qwen-Image-2.1-viggle-4-steps-turbo-GGUF | ≈3.2 GB | `ComfyUI/models/diffusion_models/` |
| 文本编码器 | `qwen3vl_8b_int8_convrot.safetensors` | Comfy-Org/Qwen-Image-2.1 | ≈8.7 GB | `ComfyUI/models/text_encoders/` |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` | Comfy-Org/Qwen-Image-2.1 | ≈0.64 GB | `ComfyUI/models/vae/` |

> 模型文件**不包含在本仓库中**，由下载脚本获取。请遵守各模型自身的许可证与使用条款。

## 项目结构

```
SwiftCanvas/
├── app.py                      # Gradio 网页界面
├── core/
│   ├── config.py               # 路径 / 端口 / 模型配置（环境变量可覆盖）
│   ├── workflow.py             # ComfyUI 工作流构建
│   ├── backend.py              # 后端生命周期 + 生成逻辑（UI 无关）
│   ├── theme.css               # 深色主题样式
│   └── __init__.py
├── scripts/
│   ├── install.py              # 一键安装 ComfyUI + 插件
│   ├── download_models.py      # 模型下载（镜像 / 断点续传 / 分片）
│   ├── generate_cli.py         # 命令行出图
│   └── smoke_test.py           # 端到端自检
├── docs/
│   ├── PROMPTING.md            # 提示词写作指南
│   └── TROUBLESHOOTING.md      # 常见问题
├── 启动.bat / 停止.bat          # Windows 一键脚本（纯 ASCII）
├── start.sh                    # Linux / macOS 启动脚本
├── requirements.txt
└── LICENSE
```

## 配置

所有配置都可通过环境变量覆盖，无需改代码：

| 变量 | 作用 | 默认值 |
|---|---|---|
| `SWIFTCANVAS_COMFY_DIR` | 外部 ComfyUI 目录 | `./ComfyUI` |
| `SWIFTCANVAS_OUTPUT_DIR` | 图片输出目录 | `./outputs` |
| `SWIFTCANVAS_COMFY_PORT` | 后端端口 | `8191` |
| `SWIFTCANVAS_GRADIO_PORT` | 网页端口 | `7871` |
| `SWIFTCANVAS_DIFFUSION` | 扩散模型文件名 | `qwen_image_2.1_turbo_Q3_K_M.gguf` |
| `SWIFTCANVAS_TEXTENC` | 文本编码器文件名 | `qwen3vl_8b_int8_convrot.safetensors` |
| `SWIFTCANVAS_VAE` | VAE 文件名 | `qwen_image_2.1_vae_bf16.safetensors` |

也可通过命令行参数调整端口与显存模式：`python app.py --port 7871 --comfy-port 8191 --no-lowvram`。

## 常见问题

见 [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)，涵盖端口占用、显存不足、下载慢、ComfyUI 前端版本警告等。

## 致谢

- [Qwen-Image](https://github.com/QwenLM/Qwen-Image) —— 通义千问图像生成模型
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) —— 强大的模块化生成后端
- [ComfyUI-GGUF](https://github.com/calcitis/ComfyUI-GGUF) —— GGUF 量化加载节点
- 4 步蒸馏 Turbo 权重作者 Abiray 及 Comfy-Org 提供的模型文件

## 许可证

SwiftCanvas 自身代码采用 [MIT License](LICENSE)。第三方模型与组件的许可证以其各自声明为准。

---

<div align="center">
如果这个项目帮到了你，欢迎点个 Star ⭐
</div>
