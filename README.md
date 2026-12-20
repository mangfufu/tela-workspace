# Tela Workspace

English | [简体中文](README.zh-CN.md)

**A local AI video and image workspace for Windows and Linux.**

Use [Tela](https://github.com/sfumato-ai/tela) in your browser to generate images and videos, repair transitions and compare upscaled results. Reuse your existing ComfyUI models without running ComfyUI.

[Download](https://github.com/mangfufu/tela-workspace/releases/latest) | [Quick start](#quick-start) | [Watch the demo](#flower-demo) | [User guide](docs/guide.md)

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

Start with a reference image or video. Split by seconds or drag the cuts, then describe the action for each clip. The monitor shows up to three clips and follows the active render. Retry just the clip you want to change and pick your favorite take for each part.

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

## Documentation

[Setup and updates](docs/guide.md#setup) | [Models](docs/guide.md#models) | [Images](docs/guide.md#images) | [Video](docs/guide.md#video) | [Projects](docs/guide.md#projects) | [Clips and repairs](docs/guide.md#clips) | [Upscaling](docs/guide.md#compare) | [MCP](docs/guide.md#agent)

## Acknowledgements

Thanks to [Sfumato AI](https://github.com/sfumato-ai) for the [Tela](https://github.com/sfumato-ai/tela) inference engine. Tela Workspace is an independently maintained community project.

## License

Tela Workspace is licensed under the [Apache License, Version 2.0](LICENSE).

Copyright 2026 mangfufu

This is an independent interface. The Tela engine and model weights are separate downloads. [Tela's license](https://github.com/sfumato-ai/tela/blob/v0.5.25/LICENSE) applies to the engine. Each model has its own terms.

## Community

[LINUX DO](https://linux.do/)
