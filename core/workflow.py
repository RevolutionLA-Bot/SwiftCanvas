# -*- coding: utf-8 -*-
"""构建 ComfyUI API 工作流（Qwen-Image 2.1 Turbo 4 步蒸馏）。

采样参数固定为 euler / simple / denoise=1.0；这是该 Turbo 模型的推荐组合。
"""
from .config import DIFFUSION_MODEL, TEXT_ENCODER, VAE_MODEL


def build_workflow(prompt, negative="", steps=4, cfg=1.0,
                   width=1024, height=1024, seed=0):
    """返回 ComfyUI /prompt 接口所需的 workflow 字典。

    Args:
        prompt: 正向提示词（中英文皆可）。
        negative: 反向提示词（CFG=1.0 时基本无效，仅作保留）。
        steps: 采样步数，Turbo 推荐 4。
        cfg: 引导系数，Turbo 必须为 1.0，调大反而掉画质。
        width, height: 生成尺寸。
        seed: 随机种子。
    """
    return {
        "3": {"class_type": "UnetLoaderGGUF",
              "inputs": {"unet_name": DIFFUSION_MODEL}},
        "4": {"class_type": "CLIPLoader",
              "inputs": {"clip_name": TEXT_ENCODER, "type": "qwen_image"}},
        "5": {"class_type": "VAELoader",
              "inputs": {"vae_name": VAE_MODEL}},
        "6": {"class_type": "TextEncodeQwenImage21",
              "inputs": {"clip": ["4", 0], "prompt": prompt,
                         "negative_prompt": negative or "", "resolution": 1024}},
        "7": {"class_type": "EmptyLatentImage",
              "inputs": {"width": int(width), "height": int(height), "batch_size": 1}},
        "8": {"class_type": "KSampler",
              "inputs": {"model": ["3", 0], "positive": ["6", 0],
                         "negative": ["6", 1], "latent_image": ["7", 0],
                         "seed": int(seed), "steps": int(steps), "cfg": float(cfg),
                         "sampler_name": "euler", "scheduler": "simple",
                         "denoise": 1.0}},
        "9": {"class_type": "VAEDecode",
              "inputs": {"samples": ["8", 0], "vae": ["5", 0]}},
        "10": {"class_type": "SaveImage",
               "inputs": {"images": ["9", 0], "filename_prefix": "SwiftCanvas"}},
    }
