# 常见问题排查

## 启动报 `Cannot find empty port in range: 7871` / 端口被占用

上一次运行的进程没退干净，端口仍被占用。

- Windows：双击 `停止.bat`，或运行：
  ```powershell
  Get-NetTCPConnection -LocalPort 7871,8191 -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
  ```
- Linux/macOS：
  ```bash
  lsof -ti:7871 -ti:8191 | xargs -r kill -9
  ```
- 也可换端口：`python app.py --port 7872 --comfy-port 8192`

## 没有 NVIDIA 显卡 / 只有 CPU，能用吗？

**能。** 纯 CPU 出图已实测可行，只是慢：512×512 四步在 8 核机器上约 **17 分钟**，慢一些的机器 **10–30 分钟**都属正常。

1. 安装：`python scripts/install.py` 即可——脚本会检测显卡，没有 NVIDIA 显卡时自动安装 CPU 版 PyTorch（也可显式加 `--cpu`）。全新的空虚拟环境直接跑，不需要先手动 `pip install`。
2. 启动：`python app.py` 同样会自动检测；也可显式 `python app.py --cpu`，或 Windows 双击 `启动_CPU.bat`、Linux/macOS 运行 `./start_cpu.sh`。
3. 先用 **512×512** 试跑，别一上来就 1024×1024（CPU 会更慢、更吃内存）。
4. 内存建议 ≥16GB、推荐 20GB+：文本编码器约 9GB + 扩散模型约 3GB 常驻内存。内存不足会被系统换页，极慢甚至失败。启动脚本会在可用内存偏低时给出警告。
5. 自检：`python scripts/smoke_test.py --cpu`（不带参数也会自动检测）。CPU 自检需要 10–30 分钟，脚本会持续打印状态。
6. 嫌装包慢：CPU 模式可加 `--minimal`，跳过 ComfyUI 的工作流模板/内置文档（约 500MB），不影响出图。

如果用 `install.py` 时误装了 CUDA 版 PyTorch，最省事是删掉 `.venv` 重建后重新运行安装脚本（会自动识别 CPU）。手动改的话，卸载现有 torch 后执行：
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```
启动务必带 `--cpu`，否则 ComfyUI 可能仍尝试找 CUDA。

## 显存不足 / CUDA out of memory

- 保持**低显存模式**（默认开启）：文本编码器走 CPU/内存，只有扩散模型上 GPU。
- 降低尺寸到 `768×768` 或 `512×512`。
- 关闭其他占用显存的程序。
- 确认没有误加 `--no-lowvram`。
- 系统内存建议 ≥ 16GB：低显存模式下约 9GB 文本编码器会加载到内存。

## 首次生成特别慢

正常。首次生成要把约 9GB 文本编码器 + 3GB 扩散模型从磁盘加载到内存/显存，耗时 1–3 分钟。之后每张图会快很多。6GB 显卡上单张图约需 1–2 分钟。

## 下载模型太慢 / 总是断

- 默认走国内镜像 `hf-mirror.com`。海外网络可加 `--source official` 走官方源。
镜像单连接可能只有 ~1MB/s，可试分片并发：`python scripts/download_models.py --concurrency 8`（是否有效取决于 CDN 总带宽策略）。
- 脚本支持断点续传，中断后重新运行会接着下载。
- **每个文件在跳过前都会向源站取 Content-Length 校验**：完整文件才跳过；半截文件会续传，大小异常会从零重下，不会静默跳过。
- 下载完成后仍会复核大小；若提示大小不符并自动重下失败，删掉该文件、换 `--source official` 再试。

## ComfyUI 日志里刷前端版本警告

类似：

```
Installed comfyui-frontend-package version 1.36.14 is lower than the recommended version 1.55.17
```

这是 ComfyUI 自带前端包版本偏旧，**不影响出图**，可忽略。不要为此在共享环境里执行 `pip install -r ComfyUI/requirements.txt` 盲目升级——可能牵连 torch/gradio 等依赖。若确实需要，请在独立虚拟环境中操作。

## 第三方节点导入失败（IMPORT FAILED）

确认已安装 `ComfyUI-GGUF` 节点，且位于：

```
ComfyUI/custom_nodes/ComfyUI-GGUF/
```

若缺失，重新运行 `python scripts/install.py`；或手动克隆：

```bash
git clone https://github.com/leejet/ComfyUI-GGUF.git ComfyUI/custom_nodes/ComfyUI-GGUF
```

## 生成报错找不到模型

检查文件名是否与配置一致：

```bash
python -c "from core.config import model_paths; print(model_paths())"
```

对照 `ComfyUI/models/` 下的实际文件。若用了不同量化版本的文件名，用环境变量覆盖：

```bash
# Windows PowerShell
$env:SWIFTCANVAS_DIFFUSION="你的文件名.gguf"
# Linux/macOS
export SWIFTCANVAS_DIFFUSION="你的文件名.gguf"
```

## 网页打不开 / 提示连接失败

- 确认终端显示 `Running on local URL: http://127.0.0.1:7871`。
- 若系统设置了代理，本地回环已自动放行；如仍异常，可临时关闭代理再试。
- 防火墙/安全软件可能拦截本地端口，放行 7871 与 8191。

## 出图效果不理想

先读 [PROMPTING.md](PROMPTING.md)。最常见的问题是套用了 SD 的关键词堆砌写法——请改写成自然语言句子。另外确认 **步数=4、CFG=1.0**，这两个参数对 Turbo 模型最关键。

## 安装时提示 `ModuleNotFoundError: No module named 'requests'` / `'gradio'`

请确保使用的是仓库最新代码（旧版本 `install.py` 会在依赖装好前导入 backend）。更新后，全新的空虚拟环境直接运行 `python scripts/install.py`（或 `--cpu`）即可，无需先手动装依赖。若仍报错，请确认虚拟环境已激活：

```bash
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate
```

## 安装显示完成，但启动 ComfyUI 报 `No module named 'torchsde'`

旧版本在 CPU 依赖过滤时误把纯 Python 包 `torchsde` 跳过了。更新到最新代码后重新运行 `python scripts/install.py --cpu`；临时应急可手动 `pip install torchsde`。为了避免再空等，新版后端在检测到 ComfyUI 进程提前退出时会立刻打印日志末尾。

## 运行时提示 Gradio `css` 参数将在 6.0 移除

依赖已锁定 `gradio<6`，当前版本不受影响，可忽略。这是 Gradio 自身的弃用提示，不影响功能。

## `git clone` 输出 "redirecting to ... .git"

GitCode 会把仓库地址重定向到带 `.git` 的形式，属正常现象，不影响克隆结果，可忽略。

## 如何确认 Web 加载的是最新代码

改过源码后需重启 `python app.py`。如果浏览器显示旧界面，强制刷新（Ctrl+F5）或清理浏览器缓存。
