# Tela Workspace

English | [简体中文](README.zh-CN.md)

A local Windows interface for [Tela](https://github.com/sfumato-ai/tela). Generate images and videos, split long clips into segments, and upscale images or videos. The browser and the optional command-line client share drafts and a render queue.

![Workspace with project folders, a clip preview, reference images and render history](docs/images/workspace-en.png)

## Get started

You'll need Windows x64, an NVIDIA GPU and driver compatible with your Tela build, Python 3.10 or newer, and a recent Edge or Chrome. Install `ffmpeg` and `ffprobe` on PATH for video segmentation, upscaling and audio handling.

1. Clone the repository or [download the workspace](https://github.com/mangfufu/tela-workspace/archive/refs/heads/main.zip) and extract it to a writable folder.

   ```powershell
   git clone https://github.com/mangfufu/tela-workspace.git
   ```

2. Double-click **start.bat** in the repository root. If no engine is installed, the launcher downloads the [newest Tela release verified for this workspace](ui/tela_versions.py) from GitHub, checks its SHA-256 and installs it under `runtime/tela/`. If needed, it installs Pillow in a private environment under `runtime/python/`. Configure models separately.
3. The launcher opens [the workspace](http://127.0.0.1:17861/) in your browser. Keep the console open and press Ctrl+C to stop the service. Launching again opens the running instance.

**Existing installation** Set `TELA_HOME` to a folder containing `bin/tela.exe`. The launcher checks this location, the workspace root and then `runtime/tela/`, keeping existing versions. If the download fails, save the [official ZIP](https://github.com/sfumato-ai/tela/releases) matching the version and filename in the list beside the BAT without renaming it and retry.

The interface follows your browser language. Chinese locales use Simplified Chinese. Other locales use English.

## Connect your models

In **Settings → Paths**, choose the model folder containing `diffusion_models`, `text_encoders`, `vae` and `loras`. An existing ComfyUI model folder works without running ComfyUI. By default the workspace scans `models/` or the folder set in `TELA_UI_MODELS`.

Upscaling scans subfolders automatically. Put SeedVR2 or RelayVSR INT8 weights in `diffusion_models/` and their VAE in `vae/`. Existing files in `SEEDVR2/` also work. For renamed files or multiple copies, select each file under **Settings → Upscale models** within the model folder. Clear a field to restore detection.

Check **Models → Local models** and click **Rescan** after adding files. **Recommended** provides download links. A video job needs a checkpoint, text encoder, video VAE and audio VAE. Some presets also need a LoRA.

Place H3 checkpoints in `diffusion_models`. Both Ref2VA and FL2VA support text-to-video and first or last frames. Choose Ref2VA for references or dubbing and FL2VA for video extension. Include `Ref2VA` or `FL2VA` in custom filenames or subfolders. Check the mode yourself if only the H3 architecture is detected. Start with automatic quantization under **Settings → Precision**. NVFP4 video checkpoints require a compatible Blackwell GPU.

The workspace checks Tela's options on startup and hides or skips unsupported optional flags such as `--spectral` and `--metadata`. On Tela v0.5.23+, resident `serve` mode also switches top-level LoRAs, schedules and Spectral Tracing per request without reloading the model. Restart the workspace after changing engine versions.

<details>
<summary>Performance and memory settings</summary>

![Settings showing VRAM, RAM and sampling cache controls](docs/images/settings-en.png)

</details>

## Updates

At startup, the workspace checks GitHub for WebUI and Tela Engine updates. **Update now** opens the workspace download or the engine release page. **Remind me later** shows the notice again on the next launch. **Skip this version** hides it until a newer version appears. You can still check either project in **Settings → Updates**.

The engine and the WebUI release independently. Some new engine features may need a later WebUI release. Older engines continue to use the options they support.

<details>
<summary>Startup update notice</summary>

![Engine update notice in the sample workspace](docs/images/updates-en.png)

</details>

## Generate an image

Open **Images** and choose Ideogram 4.6, H3 Image, or **H3 still**. If you already have H3 video weights, use H3 still to try a composition. Add references in **Image edit** or paint a mask in **Inpaint**. Press **Ctrl+Enter** to generate. Available options depend on the model and engine version.

Text to image, reference editing, inpainting and each video mode save their own prompts. Switching modes restores the corresponding text. Clearing a prompt affects only the current mode.

Monitors start blank when you open or reload the workspace. History thumbnails remain visible. Click one to review a previous result. Progress and new results appear on the page that started the job. Switching pages keeps the job running. Enable live H3 previews at the bottom of **Parameters**. Ideogram shows sampling progress.

## Make a clip

1. Click the project name next to Agent in the top bar to create or switch projects. Drag in a folder or individual files. Click a thumbnail to preview it, then use **+** to add a reference.
2. Choose a mode under the viewer, enter a prompt and select an installed preset. Set the resolution and memory budget. Enter the duration in seconds. The panel shows the corresponding frame count at 24 fps.
3. Choose a fixed, increasing, decreasing or random seed. Use the terminal icon to check the command. Choose a LoRA under **Parameters**. The next selector lists the remaining compatible weights. Edit the storyboard, reference settings and other tools in the right panel.
4. Click **Generate** or press **Ctrl+Enter**. While a render is running, the button reads **Add to queue**.
5. Click an asset or a finished clip in **History** to view it in the main monitor. While generating, those clicks open an overlay with browser media controls. Click outside or press Esc to close it.

Click the magnifier to enter **Inspect mode**. Scroll to zoom at the pointer, drag to pan, and double-click or click the zoom percentage to reset. These controls work during playback and in full screen. **Save as** saves a copy using the browser’s download settings if a file picker is unavailable.

## Manage projects

You can generate without creating a project. General mode saves files under `output/category/date/` by default, with a model name, date and sequence number in the filename. Change these patterns in **Settings → Output**. Use a project to keep drafts, media and renders together.

Click a project name to switch projects or its folder icon to browse files. To continue on another computer, wait for jobs to finish and copy the entire project folder. Choose **Open project** and select the folder containing `project.tela`. This file tracks the draft, media references and render history. Configure models on the new computer and transfer any legacy files stored outside the project separately.

**Remove project** moves the entry to **Deleted**, where you can restore it. **Delete permanently** removes the workspace entry by default. You can still reopen the folder. Check the path before opting to recycle the folder, as this includes any other files you placed inside.

Supported engines keep models resident by default. Resident jobs default to no sampling preview. For live preview, set the preview mode to `linear`. The next job will use a single render process.

## Render clips

Open a video from the library or history and click **Clips** in the monitor. Split by seconds and drag the cuts to fine-tune timing. The monitor shows up to three clips at once. Use the arrows to move one clip at a time.

Select a clip to write a separate prompt. Blank prompts inherit the main prompt. **Render all** processes clips in order. Retry individual clips as needed, choose a take for each, then click **Merge**. Switch between **Film** and **Clips** to review the result.

![Three clip monitors with prompt and overlap controls for the selected clip](docs/images/segments-en.png)

## Compare videos

Open a replacement result in the monitor and choose **Compare**. The workspace looks for the original video. You can also select both videos manually. When comparing an individual segment, playback starts at the matching point in the original.

**Compare** is also available in **Upscale**. RelayVSR uses fixed 2× scaling. Supported SeedVR2 models offer adjustable scaling. Each needs its own weights and decoder.

Choose **Wipe** to drag the divider. Choose **Side by side** or **Stacked** and click **Export** to save an MP4. The original appears on the left or top. The export ends with the shorter video and uses audio from the original when available, otherwise from the result.

![Synchronized comparison with a draggable divider](docs/images/compare-zh.png)

The screenshots use a sample project. The comparison shows two resolutions of an illustration to demonstrate the controls. It is not a model benchmark.

## Files and automation

Click **Agent** to copy the MCP address. Connect a local client to `http://127.0.0.1:17861/mcp` using Streamable HTTP. Start with `tela_status` to get the project and revision. Use `tela_wait` for long jobs. Keep a workspace tab open for browser controls.

- New projects default to `projects/`. Each contains `project.tela`, `素材/` (media) and `成片/` (renders). Choose a project root in **Settings → Output**.
- `local-ui/` stores workspace settings, the project index, jobs and logs. Review prompts, history and media before sharing a project.
- To follow another client in **Activity**, see the [local client guide](AGENTS.md). The server listens on loopback. Keep it private.

Linux support is planned. The current launcher supports Windows only.

## License

Tela Workspace is licensed under the [Apache License, Version 2.0](LICENSE).

Copyright 2026 mangfufu

This is an independent interface. The Tela engine and model weights are separate downloads. [Tela's license](https://github.com/sfumato-ai/tela/blob/v0.5.24/LICENSE) applies to the engine. Each model has its own terms.

## Community

[LINUX DO](https://linux.do/)
