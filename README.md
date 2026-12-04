<div align="center">

# SwiftCanvas · 疾速画布

**本地运行的 AI 图片生成工作台 —— 基于 Qwen-Image 2.1 Turbo 四步蒸馏，中文原生友好，开箱即用。**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)](#)

<p align="center"><sub>同步维护于 <a href="https://gitcode.com/LLLAAAAA/SwiftCanvas">GitCode</a> 与 <a href="https://github.com/RevolutionLA-Bot/SwiftCanvas">GitHub</a>，两边内容保持一致</sub></p>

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

- Python **3.10+**（推荐 3.12；3.13 也可运行）
- **内存 ≥ 16GB，推荐 20GB+**（文本编码器约 9GB + 扩散模型约 3GB 常驻；内存不足会严重换页，极慢甚至失败）
- 磁盘：**≥ 20GB** 可用空间（三个模型约 12.5GB + 依赖；精简安装可省约 500MB）
- 系统：Windows / Linux / macOS
- 显卡：**二选一**
  - ✅ **有 NVIDIA 显卡**：显存 ≥ 6GB，出图快（每张约几十秒）。默认低显存模式。
  - ✅ **没有显卡（仅 CPU）**：完全可以用！出图慢（512×512 每张约 **10–30 分钟**，实测 8 核约 17 分钟），安装和启动都**会自动识别为 CPU 模式**，无需记参数。

### 2. 安装

```bash
# 克隆本项目
git clone https://gitcode.com/LLLAAAAA/SwiftCanvas.git
cd SwiftCanvas

# （强烈推荐）创建虚拟环境
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 一键安装：自动克隆 ComfyUI + GGUF 节点，并装好全部 Python 依赖
python scripts/install.py

# 没有 NVIDIA 显卡也不用改命令：脚本会自动识别并装 CPU 版 PyTorch。
# 想显式指定时可以加：--cpu（强制 CPU） / --gpu（强制 CUDA）
# python scripts/install.py --cpu
```

`install.py` 会自动完成：探测显卡 → 克隆 ComfyUI（v0.40.0）+ GGUF 节点 → 安装 gradio/requests → 安装 PyTorch → 安装 ComfyUI 依赖与 `gguf` 节点依赖 → **导入自检**。全新虚拟环境直接运行即可，不需要先手动 `pip install`。

> 纯出图用途可加 `--minimal` 跳过 ComfyUI 的工作流模板/内置文档包（省约 500MB，不影响生成），CPU / GPU 模式均可用。

> **NVIDIA 显卡用户**：默认安装 CUDA 版 PyTorch（约 2GB+）。若网络慢或版本不匹配，可自行到 [PyTorch 官网](https://pytorch.org/get-started/locally/) 选匹配驱动的 CUDA 版本预装，再运行 `install.py` 会跳过已装依赖。

### 3. 下载模型（约 12.5GB）

```bash
# 国内网络（默认走 hf-mirror 镜像）
python scripts/download_models.py

# 海外 / 可直连 Hugging Face
python scripts/download_models.py --source official

# 下载慢时可尝试分片并发（是否有效取决于 CDN 的总带宽策略，默认单流最稳）
python scripts/download_models.py --concurrency 8
```

> 三个模型约 12.5GB，下载时间取决于网络。**支持断点续传和大小校验**：中断后重新运行同一条命令即可接着下；若上次留下的是残缺文件，脚本会识别并续传或从零重下，不会把半截文件当成"已完成"。请耐心等待，不要反复重启。

国内用户默认走 `hf-mirror`（官方 `huggingface.co` 在国内常不可达）。镜像单连接可能只有 ~1MB/s，可尝试 `python scripts/download_models.py --concurrency 8`；部分网络能明显提速，另一些 CDN 会做总带宽限速，效果因网络而异。三个文件说明见 [模型清单](#模型清单)。

### 4. 启动

```bash
# 有 NVIDIA 显卡（或让脚本自动检测）：
python app.py

# 没有显卡（仅 CPU）——会自动检测，显式写也行：
python app.py --cpu
```

浏览器打开 **<http://127.0.0.1:7871>** 即可。首次生成会加载约 9GB 文本编码器到内存，需要 1–3 分钟（CPU 机器加载时间可能更久）。

- 有显卡：之后每张图约几十秒到两分钟（取决于显存与尺寸）。
- 仅 CPU：单张 512×512 通常 **10–30 分钟**（8 核实测约 17 分钟），1024×1024 更慢；建议先用 512×512 试跑，属正常现象。

Windows 用户可直接双击 `启动.bat`（自动检测显卡）或 `启动_CPU.bat`（强制 CPU），会自动释放占用端口；停止用 `停止.bat`。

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

# 没有显卡（仅 CPU）：
python scripts/generate_cli.py "一只橘猫" --cpu --size 512x512
```

图片默认保存到 `outputs/`，文件名取自提示词并附时间戳，不会互相覆盖。

### 自检

```bash
# 自动检测显卡：有 NVIDIA 走 GPU，没有则走 CPU
python scripts/smoke_test.py

# 强制纯 CPU / 强制 GPU：
python scripts/smoke_test.py --cpu
python scripts/smoke_test.py --gpu
```

生成一张 512×512 测试图验证整条链路是否通畅。CPU 模式下请预留 **10–30 分钟**；脚本会实时打印状态，不会看起来像卡死。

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
├── 启动.bat / 启动_CPU.bat      # Windows 一键脚本（有显卡 / 仅 CPU）
├── 停止.bat                    # Windows 停止脚本
├── start.sh                    # Linux / macOS 启动脚本（自动检测显卡）
├── start_cpu.sh                # Linux / macOS 纯 CPU 启动脚本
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
| `SWIFTCANVAS_CPU` | 设为 `1` 启用纯 CPU 模式 | 空（GPU 模式） |

命令行参数同样可用：`python app.py --port 7871 --comfy-port 8191 --no-lowvram`。三种方式等价：环境变量 `SWIFTCANVAS_CPU=1`、`app.py --cpu`、双击 `启动_CPU.bat`；不指定时会自动检测，无 NVIDIA 显卡默认 CPU 模式。

## 常见问题

见 [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)，涵盖端口占用、显存不足、下载慢、ComfyUI 前端版本警告等。

## 致谢

- [Qwen-Image](https://github.com/QwenLM/Qwen-Image) —— 通义千问图像生成模型
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) —— 强大的模块化生成后端
- [ComfyUI-GGUF](https://github.com/leejet/ComfyUI-GGUF) —— GGUF 量化加载节点
- 4 步蒸馏 Turbo 权重作者 Abiray 及 Comfy-Org 提供的模型文件

## 找得到我 / Find me

刘昂（RevolutionLA）—— 做本地优先的 AI 工具、开源硬件和昇腾部署。这个项目在 [GitHub](https://github.com/RevolutionLA-Bot/SwiftCanvas) 与 [GitCode](https://gitcode.com/LLLAAAAA/SwiftCanvas) 同步维护。

[GitHub 主页](https://github.com/RevolutionLA-Bot) · [GitCode 主页](https://gitcode.com/LLLAAAAA) · [个人站](https://revolutionla-bot.github.io/) · 公众号《理工男的内心骄傲》

有问题请开 Issue；想聊聊合作，欢迎邮件 [liuang0307@foxmail.com](mailto:liuang0307@foxmail.com)。

## 许可证

SwiftCanvas 自身代码采用 [MIT License](LICENSE)。第三方模型与组件的许可证以其各自声明为准。

---

<div align="center">
如果这个项目帮到了你，欢迎点个 Star ⭐
</div>
