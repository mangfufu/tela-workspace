# Tela Workspace

English | [简体中文](README.zh-CN.md)

A local Windows and Linux interface for [Tela](https://github.com/sfumato-ai/tela). Generate images and videos, split long clips into segments, and upscale images or videos. The browser and the optional command-line client share drafts and a render queue.

[Watch the clip rendering and color correction demo](#flower-demo)

![Workspace with project folders, a clip preview, reference images and render history](docs/images/workspace-en.png)

## Get started

Use Windows x64 or Linux x86_64 with a compatible NVIDIA GPU and driver, Python 3.10+ and a recent browser. Put `ffmpeg` and `ffprobe` on PATH for video, audio and comparison exports.

1. Extract the [Workspace release](https://github.com/mangfufu/tela-workspace/releases/latest) for your system into a writable directory, or clone the repository.
2. On **Windows**, double-click **start.bat**. On **Linux**, run `./start.sh` in the workspace directory. If your archive tool dropped executable permissions, use `sh start.sh`.
3. Open [the workspace](http://127.0.0.1:17861/). Keep the terminal open and press Ctrl+C to stop the service. Running the launcher again opens the existing instance.

For example, on Ubuntu 24.04 you can install the dependencies and start from source.

```sh
sudo apt install git python3 python3-venv python3-tk ffmpeg xdg-utils libglib2.0-bin
git clone https://github.com/mangfufu/tela-workspace.git
cd tela-workspace
./start.sh
```

**Engine setup** checks `TELA_HOME`, the workspace root and `runtime/tela/` for `bin/tela.exe` or `bin/tela`. Linux also checks PATH and `~/.local`. If needed, the launcher downloads the [pinned official build](ui/tela_versions.py), verifies SHA-256 and installs it under `runtime/tela/`. For offline setup, place the matching [official archive](https://github.com/sfumato-ai/tela/releases) beside the launcher without renaming it. Missing Python dependencies are installed under `runtime/python/`. Models are separate.

**Optional mirrors** Set `TELA_GITHUB_MIRROR` or put a trusted HTTPS prefix in `github-mirror.txt` beside the launcher. The launcher appends the full GitHub URL and falls back to GitHub on connection or checksum failure. Model mirror links open the third-party site hf-mirror.com. Use the official site for gated weights.

**Linux without a desktop** supports `./start.sh --headless`. Connect from your computer with `ssh -N -L 17861:127.0.0.1:17861 user@server`, then use the local URL above. Enter absolute paths on the server. Linux uses `gio trash` or `trash-put` for recycling. If port 17861 is busy, set `TELA_UI_PORT` and use the same port for the browser, SSH tunnel and local clients.

The interface follows your browser language. Chinese locales use Simplified Chinese. Other locales use English.

## Connect your models

In **Settings → Paths**, choose the model folder containing `diffusion_models`, `text_encoders`, `vae` and `loras`. An existing ComfyUI model folder works without running ComfyUI. By default the workspace scans `models/` or the folder set in `TELA_UI_MODELS`.

Upscaling searches `diffusion_models/` and `upscale_models/` for weights and `vae/` for decoders, including subfolders. For renamed files or multiple copies, select each file under **Settings → Upscale models** within the model folder. Clear a field to restore detection.

Check **Models → Local models** and click **Rescan** after adding files. **Recommended** provides download links. A video job needs a checkpoint, text encoder, video VAE and audio VAE. Some presets also need a LoRA.

Place H3 checkpoints under `diffusion_models/`. The workspace uses weight metadata, folder names and filenames to identify models. Subfolders are supported. Check the relative path when filenames match, and choose a model compatible with your task.

| Task | Suggested checkpoint |
| --- | --- |
| Text to video, first and last frames | Ref2VA or FL2VA |
| References, dubbing | Ref2VA |
| Video extension | FL2VA |

Choose a LoRA under **Parameters**. Use the next row to add another and adjust each strength independently. Choose **Branch** for INT4 or NVFP4 H3 checkpoints. Tela servers that support per-request LoRAs can also switch adapters stored in subfolders. Changing the checkpoint or startup options may still reload the model.

To change where Tela writes caches, create a folder such as `local-ui/cache/` and select it in **Settings → Paths → Cache folder**. Leave the field blank for the engine default. New jobs use the new location. Existing caches stay where they are.

The workspace checks the engine’s supported options at startup. Restart the workspace after changing Tela versions.

<details>
<summary>Performance and memory settings</summary>

![Settings showing VRAM, RAM and sampling cache controls](docs/images/settings-en.png)

</details>

## Updates

At startup, Workspace compares the installed WebUI and Tela Engine versions with their latest stable GitHub releases. Local edits and new commits on main do not trigger update notices. **Update now** opens the workspace download or the engine release page. **Remind me later** shows the notice again on the next launch. **Skip this version** hides it until a newer version appears. You can still check either project in **Settings → Updates**.

The engine and the WebUI release independently. Some new engine features may need a later WebUI release. Older engines continue to use the options they support.

<details>
<summary>Startup update notice</summary>

![Engine update notice in the sample workspace](docs/images/updates-en.png)

</details>

## Generate an image

Open **Images** and choose Ideogram 4.6, H3 Image, or **H3 still**. If you already have H3 video weights, use H3 still to try a composition. Add references in **Image edit** or paint a mask in **Inpaint**. Press **Ctrl+Enter** to generate. Available options depend on the model and engine version.

Text to image, reference editing, inpainting and each video mode save their own prompts. Switching modes restores the corresponding text. Clearing a prompt affects only the current mode.

Monitors start blank when you open or reload the workspace. History thumbnails remain visible. Select a thumbnail to review an image, then click the image to open a lightbox. Click the backdrop or press Esc to close it. In the monitor, scroll to zoom, drag while zoomed in and double-click to reset.

![Image generation with prompts and parameters on the left, preview and history on the right](docs/images/image-en.png)

Video, Images and Upscale each show their own progress and results. Enable H3 live previews at the bottom of **Parameters**. Previewing can load a separate model and use more VRAM. Ideogram shows sampling progress. Once jobs finish, click **Free VRAM** in the status bar to unload models while keeping the workspace open.

## Make a clip

1. Start in General mode or choose a project next to Agent. Drop in your media. Click a thumbnail to preview it and use **+** to add a reference.
2. Choose a mode below the monitor and enter a prompt. Select the checkpoint and sampling options on the right. Enter the duration in seconds to see its frame count.
3. To extend a video with multiple sources, choose the extension mode and click **Add continuation** under **Shot**. Set the start, frame count and mute option for each source.
4. Check the command with the terminal icon. Click **Generate** or press **Ctrl+Enter**. While a render is running, the button reads **Add to queue**.
5. Click media or a history entry to view it in the monitor. During generation, selections open in an overlay. Click outside or press Esc to close it.

Click the magnifier to enter **Inspect mode**. Scroll to zoom at the pointer, drag to pan, and double-click or click the zoom percentage to reset. These controls work during playback and in full screen. **Save as** saves a copy using the browser’s download settings if a file picker is unavailable.

## Manage projects

You can generate without creating a project. General mode saves files under `output/category/date/` by default, with a model name, date and sequence number in the filename. Change these patterns in **Settings → Output**. Use a project to keep drafts, media and renders together.

Click a project name to switch projects or its folder icon to browse files. To continue on another computer, wait for jobs to finish and copy the entire project folder. Choose **Open project** and select the folder containing `project.tela`. This file tracks the draft, media references and render history. Configure models on the new computer and transfer any legacy files stored outside the project separately.

**Remove project** moves the entry to **Deleted**, where you can restore it. **Delete permanently** removes the workspace entry by default. You can still reopen the folder. Check the path before opting to recycle the folder, as this includes any other files you placed inside.

H3 and Ideogram can each keep a model loaded. If VRAM is tight, choose to unload the model after generation in **Settings → Service**.

## Render clips

Open a video from the library or history and click **Clips** in the monitor. Pick a timeline frame rate or choose **Source** to match the original. Split by seconds and drag cuts to fine-tune timing. The monitor shows up to three clips. Use the arrows to move one clip at a time.

Each clip receives its own range of the original video and keeps auxiliary references. Leave a clip prompt blank to inherit the main prompt. **Overlap** gives adjacent clips a shared span for a smart cut or dissolve. Faces and motion can still change across a cut.

Click **Render all** to process clips in order. Retry individual clips, select the takes you want and set the output frame rate, encoder and quality. Click **Merge**, then switch between **Film** and **Clips** to review the result.

Enable **Motion-guided color** when merging segments to reduce local brightness and color jumps near cuts. This runs on the CPU and needs no extra model or rerender. If NumPy or OpenCV is missing, run `start.bat --install-flow` on Windows or `./start.sh --install-flow` on Linux from the workspace directory, then restart the workspace.

![Three clip monitors with prompt and overlap controls for the selected clip](docs/images/segments-en.png)

<a id="flower-demo"></a>

### Demo — Make a 15-second flower arrangement video from one image

**[Download the 15-second comparison at normal speed (MP4, 11.4 MB)](https://github.com/mangfufu/tela-workspace/releases/download/v0.5.0/Tela-Workspace-Flower-Demo.mp4)**

All three versions use the same clips. The orange line marks joins at 3.00, 7.29 and 11.04 seconds. The GIF shows the second join. Use the MP4 to compare subtle color changes in the petals and tabletop.

[![Second join in the flower video, from left to right: uncorrected, basic and motion-guided color](docs/images/segments-flower.gif)](https://github.com/mangfufu/tela-workspace/releases/download/v0.5.0/Tela-Workspace-Flower-Demo.mp4)

1. In the video workspace, add a portrait as an image reference. Try this prompt “Daylight, locked close shot. A woman at a wooden table sorts white daisies, puts one in a blue vase and gently turns the vase. Soft window light, relaxed movements, one continuous take.”
2. Click **Clips** in the monitor. If a sequence is already open, click **New from images**. Set **Total seconds** to `15` and **Timeline FPS** to `24`. Enter `3.75` and click **Split by seconds** for four clips.
3. Choose **Multi-frame**, enable **Overlap** and set it to `1.625` seconds (39 frames). Turn off **Auto merge** and click **Render all**. Every clip keeps the portrait. Later clips also use the previous ending. Overlap counts only once in the final video.
4. Choose **Smart cut**. Keep the same takes and cuts and click **Merge** once per row below. Watch the petals, skin and tabletop around 3.75, 7.5 and 11.25 seconds. Smart cuts can land earlier within the overlaps.

| Version | Color match | Seam correction | Motion-guided color |
| --- | ---: | ---: | :---: |
| Uncorrected | 0% | 0% | Off |
| Basic | 100% | 100% | Off |
| Motion-guided | 100% | 100% | On |

If the hand jumps, select the clip **after** the join and click **Repair join**. Try 12 frames (0.5 seconds), preview the transition and check **Apply on merge** to keep it. Repair generates new motion. Color correction changes brightness and color only. Motion-guided correction skips applied repairs, dissolves and detected scene changes.

<details>
<summary>Run this example through MCP</summary>

Prepare the same reference and prompt. Before each `tela_write`, get the current `pid` and `rev` from `tela_status`. Set `operation="segments"` and send the following `data` objects separately. The first starts rendering.

```json
{"act":"start","imageOnly":true,"lengths":[90,90,90,90],"options":{"timelineFps":"24","carry":"multi","anchor":true,"overlap":39,"auto":false}}
```

Pass the returned `segments.id` as `group` to `tela_wait`. After all four clips succeed, check `resource="state", path="flowColor"` via `tela_read`. If available, merge with the following data and wait for the same group again.

```json
{"act":"merge","join":"smart","options":{"match":100,"seamMatch":100,"flowColor":true}}
```

For more options, use `tela_read` with `resource="guide"` and path `en.segments` or `en.merge`.

</details>

## Upscale and compare

Open a replacement result in the monitor and choose **Compare**. The workspace looks for the original video. You can also select both videos manually. When comparing an individual segment, playback starts at the matching point in the original.

**Upscale** accepts images and videos. RelayVSR 2× and 4× each require matching weights and a VAE. The selected model determines the scale. SeedVR2 offers adjustable scaling. Click **Compare** to inspect details. Scroll to zoom, drag while zoomed in and double-click to reset.

Videos support **Wipe**, **Side by side** and **Stacked** layouts. Click **Export** to select the frame rate, encoder, CRF and pixel format for the MP4. Wipe exports keep the current divider position. The export ends with the shorter clip and uses audio from the original when available, otherwise from the result.

![Synchronized comparison with a draggable divider](docs/images/compare-zh.png)

The screenshots use a sample project. The comparison shows two resolutions of an illustration to demonstrate the controls. It is not a model benchmark.

## Files and automation

Click **Agent** to copy the MCP address. Connect a local client to `http://127.0.0.1:17861/mcp` using Streamable HTTP. Start with `tela_status` to get the project and revision. Use `tela_wait` for long jobs. Keep a workspace tab open for browser controls.

- New projects default to `projects/`. Each contains `project.tela`, `素材/` (media) and `成片/` (renders). Choose a project root in **Settings → Output**.
- `local-ui/` stores workspace settings, the project index, jobs and logs. Review prompts, history and media before sharing a project.
- To follow another client in **Activity**, see the [local client guide](AGENTS.md). The server listens on loopback. Keep it private.

## License

Tela Workspace is licensed under the [Apache License, Version 2.0](LICENSE).

Copyright 2026 mangfufu

This is an independent interface. The Tela engine and model weights are separate downloads. [Tela's license](https://github.com/sfumato-ai/tela/blob/v0.5.25/LICENSE) applies to the engine. Each model has its own terms.

## Community

[LINUX DO](https://linux.do/)
