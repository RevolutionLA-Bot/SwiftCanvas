# -*- coding: utf-8 -*-
"""SwiftCanvas Web 界面（Gradio）。

启动：python app.py  （可选 --port 7871 --comfy-port 8191 --no-lowvram）
"""
import argparse
import os
from pathlib import Path

# 放行本地回环地址通过系统代理（避免 Gradio 自检走代理 502），不清空用户代理配置
_no_proxy = ",".join(filter(None, [os.environ.get("NO_PROXY", ""), "localhost,127.0.0.1"]))
os.environ["NO_PROXY"] = _no_proxy
os.environ["no_proxy"] = _no_proxy.lower()

import gradio as gr

from core import Config, generate, get_manager, missing_models
from core.config import DEFAULT_CFG, DEFAULT_SIZE, DEFAULT_STEPS, SIZES

CSS = (Path(__file__).resolve().parent / "core" / "theme.css").read_text(encoding="utf-8")

PROMPT_PLACEHOLDER = "例：一只橘猫趴在窗边木桌上，清晨柔光，浅景深（中文亦可）"

REF_TABLE = (
    "| 维度 | 中文示例 |\n"
    "|---|---|\n"
    "| **画风** | 写实摄影照片、二次元动漫插画、中国传统水墨画、油画、3D 渲染、复古旅行海报、电影剧照 |\n"
    "| **主体** | 一只橘色小猫、银发少女、蓝色护肤精华瓶、雪山与湖泊、古老城堡、机械机器人、一碗热拉面 |\n"
    "| **动作** | 趴在窗边、展翅飞翔、站在樱花树下、端坐沉思、回头微笑、奔跑、正在沏茶 |\n"
    "| **位置** | 窗边木质书桌上、盛开的樱花树下、画面正中央、左侧前景、在…后面、背景是浩瀚星空 |\n"
    "| **构图** | 全身构图、特写镜头、广角构图、俯视视角、三分法、浅景深、对称构图 |\n"
    "| **材质/光影** | 清晨柔和侧光、85mm 人像镜头、玻璃材质反光、金属质感、柔和粉色天空、电影感色调、环形打光 |"
)


def build_ui():
    with gr.Blocks(css=CSS, title="SwiftCanvas · 疾速画布") as demo:
        with gr.Row(elem_id="main-row", equal_height=True):
            with gr.Column(scale=1, min_width=380, elem_id="left-col"):
                prompt = gr.Textbox(
                    label="正向提示词（中英文皆可）", lines=1,
                    elem_id="prompt-box", placeholder=PROMPT_PLACEHOLDER)
                with gr.Accordion("提示词结构参考（点开看示例）", open=False):
                    gr.Markdown(
                        "💡 中文 30–80 字最稳；属性贴着对象写，不堆逗号标签；图片按提示词命名。",
                        elem_id="ref-hint")
                    gr.Markdown(REF_TABLE, elem_id="ref-table")
                with gr.Row():
                    size = gr.Dropdown(choices=SIZES, value=DEFAULT_SIZE,
                                       label="尺寸", min_width=0)
                with gr.Row():
                    steps = gr.Slider(1, 10, value=DEFAULT_STEPS, step=1,
                                      label="步数(4)", scale=1, min_width=0)
                    cfg = gr.Slider(0, 3, value=DEFAULT_CFG, step=0.1,
                                    label="CFG(1.0)", scale=1, min_width=0)
                with gr.Row():
                    seed_rand = gr.Checkbox(value=True, label="随机种子",
                                            elem_classes=["seed-cb"], scale=1, min_width=0)
                    seed_val = gr.Number(value=0, label="固定种子", precision=0,
                                         scale=1, min_width=0)
                with gr.Row():
                    btn = gr.Button("开始生成", variant="primary", elem_id="gen-btn")
                    stop = gr.Button("停止后端", elem_id="stop-btn")
                status = gr.Textbox(label="状态", interactive=False, lines=1,
                                    max_lines=2, elem_id="status-box", show_label=False)
                with gr.Accordion("高级（反向提示词基本无效）", open=False):
                    negative = gr.Textbox(
                        label="反向提示词", lines=2,
                        placeholder="CFG=1 时负面分支不引导采样，基本无效；想要“不要的东西”请改用正向描述。")
            with gr.Column(scale=2):
                out_gallery = gr.Gallery(label="生成结果", show_label=True,
                                         height="100%", elem_id="gallery")

        def run(prompt, negative, size, steps, cfg, seed_rand, seed_val, progress=gr.Progress()):
            def on_status(msg):
                progress(0.5, msg)

            images, msg = generate(prompt, negative, size, steps, cfg,
                                   seed_rand, seed_val, on_status=on_status)
            progress(1.0)
            return images, msg

        btn.click(run,
                  inputs=[prompt, negative, size, steps, cfg, seed_rand, seed_val],
                  outputs=[out_gallery, status],
                  concurrency_limit=1, api_name="generate")
        stop.click(lambda: (get_manager().stop(), "已停止 ComfyUI 后端")[1],
                   outputs=[status])
    return demo


def main():
    ap = argparse.ArgumentParser(description="SwiftCanvas · 疾速画布（本地 Qwen-Image 2.1 Turbo 生图）")
    ap.add_argument("--port", type=int, default=None, help="Web 界面端口（默认 7871）")
    ap.add_argument("--comfy-port", type=int, default=None, help="ComfyUI 后端端口（默认 8191）")
    ap.add_argument("--no-lowvram", action="store_true", help="关闭低显存模式（显存充足时可加速）")
    ap.add_argument("--cpu", action="store_true", help="纯 CPU 模式：无 NVIDIA 显卡时使用（出图较慢）")
    ap.add_argument("--share", action="store_true", help="生成 Gradio 公网临时链接（注意隐私）")
    ap.add_argument("--host", default="127.0.0.1", help="监听地址，默认仅本机")
    args = ap.parse_args()

    cfg = Config()
    if args.port:
        cfg.gradio_port = args.port
    if args.comfy_port:
        cfg.comfy_port = args.comfy_port
    if args.cpu:
        cfg.cpu_only = True
        cfg.lowvram = False
    if args.no_lowvram and not args.cpu:
        cfg.lowvram = False
    get_manager(cfg)

    demo = build_ui()
    miss = missing_models()
    if miss:
        print("[提示] 检测到缺少模型文件，生成前请先运行下载脚本：")
        for m in miss:
            print("   -", m)
    mode = "纯CPU" if cfg.cpu_only else ("低显存" if cfg.lowvram else "全GPU")
    print(f"SwiftCanvas 启动中：Web http://127.0.0.1:{cfg.gradio_port}  后端端口 {cfg.comfy_port}  模式={mode}")
    if cfg.cpu_only:
        print("[提示] " + ("未检测到 NVIDIA 显卡，已自动启用 CPU 模式。" if cfg.auto_cpu
                           else "纯 CPU 模式已启用。") +
              "首次生成需加载约 9GB 文本编码器到内存，"
              "单张 512x512 约需 10-30 分钟，请确保内存 ≥16GB（推荐 20GB+）。")
    demo.launch(server_name=args.host, server_port=cfg.gradio_port,
                share=args.share, prevent_thread_lock=False)


if __name__ == "__main__":
    main()
