# Tela Workspace

English | [简体中文](README.zh-CN.md)

**A local AI video and image workspace for Windows and Linux.**

Use [Tela](https://github.com/sfumato-ai/tela) in your browser to generate images and videos, repair transitions and compare upscaled results. Reuse your existing ComfyUI models without running ComfyUI.

[Download](https://github.com/mangfufu/tela-workspace/releases/latest) | [Quick start](#quick-start) | [Watch the demo](#flower-demo) | [User guide](#user-guide)

![Workspace with project folders, a clip preview, reference images and render history](docs/images/workspace-en.png)

## Features

| Feature | What you can do |
| --- | --- |
| Video | Generate from text, images, first and last frames or mixed references. Replace subjects, extend clips and dub video. |
| Images | Generate from text, edit with references and paint masks for inpainting. |
| Clips | Set individual durations and prompts, render in sequence, retry clips and choose takes. |
| Transitions | Continue motion across clips, overlap frames, find smart cuts and repair joins. |
| Color | Match colors across clips and correct local changes in brightness at cuts. |
| Upscaling | Use RelayVSR or SeedVR2, compare synchronized results and export comparisons. |
| Models | Discover local weights, stack LoRAs and choose Fold or Branch. |
| Projects | Organize assets, queue renders and keep each project's history and outputs together. |
| Agents | Share drafts, change settings and control the interface through MCP. |

## Render clips

In **Video → Parameters**, choose **Single video**, **Windowed** or **Segments**. Use Windowed to process one long video in overlapping windows. Use Segments to change prompts or reference images between clips, retry individual clips and choose takes before merging.

![Three clip monitors with prompt and overlap controls for the selected clip](docs/images/segments-en.png)

### Smooth transitions

| Method | How it helps |
| --- | --- |
| Multi-frame continuation | Carries motion from the end of the previous clip while keeping your reference images. |
| Overlap | Generates a shared span of time so you can choose where to cut. |
| Smart cut | Finds a point in the overlap where the two clips look similar. |
| Repair join | Uses frames from both sides to regenerate a transition when motion jumps. |
| Motion-guided color | Tracks local motion to reduce brightness and color shifts without regenerating clips. |

<a id="flower-demo"></a>

### A 15-second flower arrangement video from one image

https://github.com/user-attachments/assets/b59c2752-3c58-4422-a274-188b7c0c904a

The same clips appear uncorrected on the left, with basic correction in the middle and motion-guided correction on the right. The orange line marks each cut. Watch the white petals and tabletop.

## Image generation

Choose Ideogram 4.6, H3 Image or H3 still. Try a composition with your video weights, edit with references or paint a mask with a model that supports inpainting. Each mode keeps its own prompt.

![Image generation with prompts and parameters on the left, preview and history on the right](docs/images/image-en.png)

## Upscaling

Upscale images and videos, then drag the divider to inspect the details. Compare videos with a wipe, side by side or stacked vertically. Zoom and pan during playback and export the comparison as an MP4.

![Synchronized comparison with a draggable divider](docs/images/compare-en.png)

<a id="get-started"></a>

## Quick start

You'll need a compatible NVIDIA GPU and driver, Python 3.10+, FFmpeg and FFprobe. Download the package for your system from [Releases](https://github.com/mangfufu/tela-workspace/releases/latest) and extract it to a writable folder.

| Platform | How to start |
| --- | --- |
| Windows x64 | Double-click `start.bat`. |
| Linux x86_64 desktop or WSL2 | Run `./start.sh` in the workspace directory. |
| Headless Linux server | Run `./start.sh --headless` and connect through [SSH forwarding](docs/guide.md#server). |

The launcher installs the Tela engine and Python dependencies if missing. Download models separately. Open the [local workspace](http://127.0.0.1:17861/) and keep the terminal open. Press `Ctrl+C` to stop the service.

### Reuse ComfyUI models

In **Settings → Paths**, select your existing `ComfyUI/models/` directory. Open **Models → Local models** and click **Rescan**.

```text
ComfyUI/models/
├── diffusion_models/
├── text_encoders/
├── vae/
└── loras/
```

## AI agents

Click **Agent** to copy the MCP address. Connect a local client using Streamable HTTP to inspect jobs, manage assets, edit settings and submit renders. Keep a workspace tab open for browser controls.

```text
http://127.0.0.1:17861/mcp
```

## User guide

### Choose an H3 checkpoint

Check **Models → Local models** and click **Rescan** after adding files. **Recommended** provides download links. A video job needs a checkpoint, text encoder, video VAE and audio VAE. Some presets also need a LoRA.

| Task | Suggested checkpoint |
| --- | --- |
| Text to video, first and last frames | Ref2VA or FL2VA |
| References, dubbing | Ref2VA |
| Video extension | FL2VA |

Choose a LoRA under **Parameters**. Use the next row to add another and adjust each strength independently. Choose **Branch** for INT4 or NVFP4 H3 checkpoints. Tela servers that support per-request LoRAs can also switch adapters stored in subfolders. Changing the checkpoint or startup options may still reload the model.

On Tela 0.6.3 or later, open **Active range** and choose **Split into two stages** to give the same LoRA two strengths. Higher sigma runs first. Setting sigma switches the adapter to **Branch**. **Blocks** accepts single indices and ranges such as `0,5..12`. Leave it blank for all eligible blocks.

### Generate your first video

1. Start in General mode or choose a project next to Agent. Drop in your media. Click a thumbnail to preview it and use **+** to add a reference.
2. Choose a mode below the monitor and enter a prompt. Select the checkpoint and sampling options on the right. Enter the duration in seconds to see its frame count.
3. Check the command with the terminal icon. Click **Generate** or press **Ctrl+Enter**. While a render is running, the button reads **Add to queue**.
4. Select a job in the left **Task queue** to review its submitted references and prompt without changing your draft. **Render next** moves a waiting job to the front without interrupting the current render.
5. Open **History** at the bottom to switch between filmstrip and list views. Hover for a muted preview or click to view the output. Filter and clear history here.

### Recreate the flower video in clips

Try the scene from the [demo](#flower-demo). Describe the setting and camera in the main prompt, then repeat those details in any clip-specific prompt that overrides it.

> A fixed close shot in natural daylight by a window. Seated at a wooden table, she sorts white daisies, places one in a blue vase and gently turns the vase. Relaxed movements in one continuous take.

In **Video → Parameters → Segments**, choose **Freeform**. Start with a prompt alone or add a shared image in reference mode. Set the total duration and timeline FPS, enter a clip duration and click **Split**. For example, split 15 seconds into four 3.75-second clips.

Select a clip in the monitor to edit its prompt and reference images below. Each card shows whether it uses the main prompt or a clip prompt. The monitor shows up to three clips. Use the arrows to move one clip at a time.

**From video**　Open the source in the library or history, then choose **Parameters → Segments → From video**. Choose **Source** to match its frame rate. Split by seconds and drag cuts to fine-tune timing.

Each clip receives its own range of the original video and keeps auxiliary references. Leave a clip prompt blank to inherit the main prompt. **Overlap** gives adjacent clips a shared span for a smart cut or dissolve. Faces and motion can still change across a cut.

For the demo, select **Multi-frame**, set the timeline to 24 fps and enable **Overlap** at 1.625 seconds (39 frames). Each subsequent clip uses the previous clip’s final frames. The merged video counts the overlap once.

Click **Render all** to process clips in order. Retry individual clips, select the takes you want and set the output frame rate, encoder and quality. Click **Merge**, then switch between **Preview result** and **Edit clips** to review the result.

**Check the cuts.** Merge with smart cuts first. If the hand jumps, select the clip after the cut, choose **Repair join**, preview it and enable **Apply on merge**. If only the petals or tabletop change brightness, keep the clips and merge again with **Motion-guided color**.

### Latent continuation

With Tela 0.6 or later, choose **Latent continuation** under **Continuity**. Each clip runs separately. Keep the matching `.safetensors` files beside the clips for continuous decoding on merge. Choose multi-frame continuation for manual cuts, join repair or color matching.

In **Video → Tools → Video output**, select Safetensors to skip decoding. MP4 remains the default. Use **Latents** in video continuation to extend an existing file. **Tools → Decode and stitch latents** lets you import, reorder and join clips. Leave overlap blank for automatic detection or enter frames for each join. Choose MP4 for video, PNG for a still, or Safetensors for CPU stitching. MCP clients can read `en.latents`.

**Prefix noise** defaults to zero for multi-frame continuation, latent continuation and pinned windows.

### Generate and edit images

Open **Images** and choose Ideogram 4.6, H3 Image, or **H3 still**. If you already have H3 video weights, use H3 still to try a composition. Add references in **Image edit** or paint a mask in **Inpaint**. Press **Ctrl+Enter** to generate. Available options depend on the model and engine version.

Text to image, reference editing, inpainting and each video mode save their own prompts. Switching modes restores the corresponding text. Clearing a prompt affects only the current mode.

Monitors start blank when you open or reload the workspace. History thumbnails remain visible. Select a thumbnail to review an image, then click the image to open a lightbox. Click the backdrop or press Esc to close it. In the monitor, scroll to zoom, drag while zoomed in and double-click to reset.

### Upscale media and export comparisons

**Upscale** accepts images and videos. RelayVSR 2× and 4× each require matching weights and a VAE. The selected model determines the scale. SeedVR2 offers adjustable scaling. Click **Compare** to inspect details. Scroll to zoom, drag while zoomed in and double-click to reset.

Open a replacement result in the monitor and choose **Compare videos**. The workspace looks for the original video. You can also select both videos manually. When comparing an individual segment, playback starts at the matching point in the original.

Videos support **Wipe**, **Side by side** and **Stacked** layouts. Click **Export** to select the frame rate, encoder, CRF and pixel format for the MP4. Wipe exports keep the current divider position. The export ends with the shorter clip and uses audio from the original when available, otherwise from the result.

### Find your files

You can generate without creating a project. General mode saves files under `output/category/date/` by default, with a model name, date and sequence number in the filename. Change these patterns in **Settings → Output**. Use a project to keep drafts, media and renders together.

New projects default to `projects/`. Each contains `project.tela`, `素材/` (media) and `成片/` (renders). Choose a project root in **Settings → Output**.

Click a project name to switch projects or its folder icon to browse files. To continue on another computer, wait for jobs to finish and copy the entire project folder. Choose **Open project** and select the folder containing `project.tela`. This file tracks the draft, media references and render history. Configure models on the new computer and transfer any legacy files stored outside the project separately.

### More settings

<details>
<summary>Preview and GPU memory</summary>

Enable **Live preview** at the bottom of **Parameters**. With Tela 0.6.3, the model service can preview H3 images, Ideogram images and H3 videos. The workspace indicates when a separate render is required. If a video progress stream disconnects, the workspace reconnects to the same job.

Select **Keep model loaded** in **Settings → Service**. When the queue is idle, click **Load model** on the bottom bar to preload the current checkpoint and LoRAs. You can edit the draft while the model loads. Click **Unload model** to free VRAM. If the prompt cache misses, Tela may unload the checkpoint to make room for text encoding and reload it afterward.

With Tela 0.5.26 or later, the first request loads H3 with the selected LoRAs by default. To load the base model at service startup, turn off **Load on first request** under **Settings → Service**.

H3 and Ideogram can each keep a model loaded. If VRAM is tight, choose to unload the model after generation in **Settings → Service**.

</details>

<details>
<summary>Motion-guided color dependencies and upscale model paths</summary>

Enable **Motion-guided color** when merging segments to reduce local brightness and color jumps near cuts. This runs on the CPU and needs no extra model or rerender. If NumPy or OpenCV is missing, run `start.bat --install-flow` on Windows or `./start.sh --install-flow` on Linux from the workspace directory, then restart the workspace.

Upscaling searches `diffusion_models/` and `upscale_models/` for weights and `vae/` for decoders, including subfolders. For renamed files or multiple copies, select each file under **Settings → Upscale models** within the model folder. Clear a field to restore detection.

</details>

<details>
<summary>Ubuntu setup and remote access</summary>

For example, on Ubuntu 24.04 you can install the dependencies and start from source.

```sh
sudo apt install git python3 python3-venv python3-tk ffmpeg xdg-utils libglib2.0-bin
git clone https://github.com/mangfufu/tela-workspace.git
cd tela-workspace
./start.sh
```

**Linux without a desktop** supports `./start.sh --headless`. Connect from your computer with `ssh -N -L 17861:127.0.0.1:17861 user@server`, then use the local URL above. Enter absolute paths on the server. Linux uses `gio trash` or `trash-put` for recycling. If port 17861 is busy, set `TELA_UI_PORT` and use the same port for the browser, SSH tunnel and local clients.

</details>

<details>
<summary>Offline setup and download mirrors</summary>

**Engine setup** checks `TELA_HOME`, the workspace root and `runtime/tela/` for `bin/tela.exe` or `bin/tela`. Linux also checks PATH and `~/.local`. If needed, the launcher downloads the [pinned official build](ui/tela_versions.py), verifies SHA-256 and installs it under `runtime/tela/`. For offline setup, place the matching [official archive](https://github.com/sfumato-ai/tela/releases) beside the launcher without renaming it. Missing Python dependencies are installed under `runtime/python/`. Models are separate.

**Optional mirrors** Set `TELA_GITHUB_MIRROR` or put a trusted HTTPS prefix in `github-mirror.txt` beside the launcher. The launcher appends the full GitHub URL and falls back to GitHub on connection or checksum failure. Model mirror links open the third-party site hf-mirror.com. Use the official site for gated weights.

</details>

<details>
<summary>Cache location and updates</summary>

To change where Tela writes caches, create a folder such as `local-ui/cache/` and select it in **Settings → Paths → Cache folder**. Leave the field blank for the engine default. New jobs use the new location. Existing caches stay where they are.

The workspace checks the engine’s supported options at startup. Restart the workspace after changing Tela versions.

At startup, Workspace compares the installed WebUI and Tela Engine versions with their latest stable GitHub releases. Local edits and new commits on main do not trigger update notices. **Update now** opens the workspace download or the engine release page. **Remind me later** shows the notice again on the next launch. **Skip this version** hides it until a newer version appears. You can still check either project in **Settings → About**.

The engine and the WebUI release independently. Some new engine features may need a later WebUI release. Older engines continue to use the options they support.

</details>

[Full user guide](docs/guide.md) | [MCP setup](docs/guide.md#agent) | [Local client guide](AGENTS.md)

## Acknowledgements

Thanks to [Sfumato AI](https://github.com/sfumato-ai) for the [Tela](https://github.com/sfumato-ai/tela) inference engine. Tela Workspace is an independently maintained community project.

## License

Tela Workspace is licensed under the [Apache License, Version 2.0](LICENSE).

Copyright 2026 mangfufu

This is an independent interface. The Tela engine and model weights are separate downloads. [Tela's license](https://github.com/sfumato-ai/tela/blob/v0.6.3/LICENSE) applies to the engine. Each model has its own terms.

## Community

[LINUX DO](https://linux.do/)
