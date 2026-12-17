# ComfyUI H3 D Relay · English guide

[Download the viewer package](https://github.com/RogoAI-Takeji/ComfyUI-H3-D-Relay/raw/refs/heads/main/H3_D_Relay.zip) · [日本語](README.md) · [SHA-256](https://github.com/RogoAI-Takeji/ComfyUI-H3-D-Relay/blob/main/SHA256.txt)

This is Method D from the RogoAI video comparison. Use P-Image to edit a still, then generate a silent **1024 × 576, 24 fps** MP4 with MiniMax H3 FL2VA. A single run can produce 1–6 segments of five seconds each.

**Try one segment first.** The workflow ships with six enabled. Set **04 → segments** to **1** before your first run. In the video, setup begins at 17:31, the short test at 21:45, the full run at 23:15 and the example at 24:48.

## Install

1. Download and extract **H3_D_Relay.zip** using the link above. The green Code menu downloads a repository snapshot that also contains this package.
2. Review the Python code before installing it. Copy the extracted `ComfyUI-H3-D-Relay` folder into `ComfyUI/custom_nodes/`. Check that the file is at `ComfyUI/custom_nodes/ComfyUI-H3-D-Relay/__init__.py`. Avoid nested or duplicate installations.
3. Supply the six files listed below. See [MODELS.txt](MODELS.txt) for the tested paths relative to `ComfyUI/models/`. If your paths differ, select the matching file in each loader. Model weights, input images, audio and example videos are not included.
4. Restart ComfyUI, reload your browser and open [P_Image_H3_D_30s.json](P_Image_H3_D_30s.json) on the canvas.

Tested on Windows with ComfyUI 0.46.0 and an RTX 4060 Ti 16 GB. The workflow uses the built-in PH3ImageConditioning, MiniMaxH3ImageToVideo, MiniMaxH3SigmaShift and sampling nodes. MP4 export requires PyAV with libx264 support.

## Run

| Node | What to change |
|---|---|
| 01 | Upload your own image, preferably 16:9. `your_cafe.png` is a placeholder. |
| 02 | Keep `Edit <Picture 1>.` and replace the rest of **instruction** with your edit. |
| 04 | In **motion**, describe the subject, scene and camera movement. Replace all details from the sample scene. |
| 04 | Set **segments** to **1** and run. Inspect the first 120 frames. Set it to **6** and run again for 720 frames. |
| 05 | Leave the individual **segment** values at 2, 3, 4, 5 and 6. These are sequence numbers. |

Example edit

```text
Edit <Picture 1>. Change only the sweater to a red crew neck knit. Keep the face, hair, pose and background unchanged.
```

Example motion

```text
summary: A steady camera shot.
detailed_description: The subject blinks once, nods slightly and returns to the original pose. Keep the lighting and background steady.
```

Find `H3_D_05s_*.mp4` or `H3_D_30s_*.mp4` under `output/H3_D/`. The edited still is saved as `P_Image_*.png`. Image routing extensions may move the PNG. The full run starts over and took about 45 minutes on the test computer. Runtime and results vary.

## How Method D works

P-Image produces a 1536 × 864 still. The first handoff uses an 8-bit image and the H3 video VAE. Later segments use the previous **video latents** directly. Each segment generates 124 frames and retains the first 120. Latent positions 33, 34 and 35 guide the next segment at −8, −4 and 0. The workflow locks its first latent and reuses the initial image as a reference. The video seeds run from 4201 to 4206 with 12 steps and CFG 1. The timing is specific to this workflow.

## Troubleshooting

- **Red nodes** — Check startup logs, the folder layout and native H3 support. The package registers RogoPH3Edit, RogoH3DStart, RogoH3DNext and RogoH3DSave.
- **Value not in list** — Select the six local model files again. Check that the video model is FL2VA.
- **Out of memory** — Close other heavy workloads. One segment reduces test time but still requires enough VRAM for a full segment. Six segments need roughly 1.2 GiB of host RAM just for the output frames.
- **No MP4 yet** — Watch the console for H3 D Relay progress. Encoding happens after all requested segments finish. Interrupted runs cannot resume.

## Model sources

Review the applicable terms on each model page. This independent workflow does not redistribute model weights.

| Model | File on Hugging Face |
|---|---|
| P-Image | [p-h3-image_w4a8.safetensors](https://huggingface.co/PrunaAI/P-Image-OSS-Comfy/blob/main/diffusion_models/p-h3-image_w4a8.safetensors) |
| P-Image | [p-h3-image_text_encoder_w4a8.safetensors](https://huggingface.co/PrunaAI/P-Image-OSS-Comfy/blob/main/text_encoders/p-h3-image_text_encoder_w4a8.safetensors) |
| P-Image | [p-h3-image_vae_bf16.safetensors](https://huggingface.co/PrunaAI/P-Image-OSS-Comfy/blob/main/vae/p-h3-image_vae_bf16.safetensors) |
| H3 FL2VA | [minimax_h3_fl2va_pruned_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors) |
| H3 FL2VA | [qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors) |
| H3 FL2VA | [minimax_h3_video_vae_fp16.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/vae/minimax_h3_video_vae_fp16.safetensors) |
