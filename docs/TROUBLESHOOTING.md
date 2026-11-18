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

**能。** 纯 CPU 出图已实测可行，只是慢（512×512 四步约数分钟）。

1. 安装时加 `--cpu`：`python scripts/install.py --cpu`（装 CPU 版 PyTorch，不用显卡驱动）。
2. 启动用 `python app.py --cpu`，或 Windows 双击 `启动_CPU.bat`。
3. 先用 **512×512** 试跑，别一上来就 1024×1024（CPU 会更慢、更吃内存）。
4. 内存建议 ≥16GB：文本编码器约 9GB + 扩散模型约 3GB 常驻内存。内存不足会被系统换页，极慢甚至失败。

如果用 `install.py` 时没加 `--cpu`，也别急：CPU 版和 CUDA 版 PyTorch 可共存于不同环境，最省事是删掉 `.venv` 重建后加 `--cpu` 重装。手动改的话，卸载现有 torch 后执行：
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
- 镜像单连接限速时，用分片并发：`python scripts/download_models.py --concurrency 8`
- 脚本支持断点续传，中断后重新运行会接着下载，已完整的文件自动跳过。
- 下载完成后会校验文件大小；若提示大小不符，删除该文件重新下载。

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

## 如何确认 Web 加载的是最新代码

改过源码后需重启 `python app.py`。如果浏览器显示旧界面，强制刷新（Ctrl+F5）或清理浏览器缓存。
