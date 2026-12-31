# Tela Workspace user guide

[Back to home](../README.md) | [简体中文](guide.zh-CN.md)

<a id="setup"></a>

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

**Engine setup** checks `TELA_HOME`, the workspace root and `runtime/tela/` for `bin/tela.exe` or `bin/tela`. Linux also checks PATH and `~/.local`. If needed, the launcher downloads the [pinned official build](../ui/tela_versions.py), verifies SHA-256 and installs it under `runtime/tela/`. For offline setup, place the matching [official archive](https://github.com/sfumato-ai/tela/releases) beside the launcher without renaming it. Missing Python dependencies are installed under `runtime/python/`. Models are separate.

**Optional mirrors** Set `TELA_GITHUB_MIRROR` or put a trusted HTTPS prefix in `github-mirror.txt` beside the launcher. The launcher appends the full GitHub URL and falls back to GitHub on connection or checksum failure. Model mirror links open the third-party site hf-mirror.com. Use the official site for gated weights.

<a id="server"></a>

**Linux without a desktop** supports `./start.sh --headless`. Connect from your computer with `ssh -N -L 17861:127.0.0.1:17861 user@server`, then use the local URL above. Enter absolute paths on the server. Linux uses `gio trash` or `trash-put` for recycling. If port 17861 is busy, set `TELA_UI_PORT` and use the same port for the browser, SSH tunnel and local clients.

The interface follows your browser language. Chinese locales use Simplified Chinese. Other locales use English.

<a id="models"></a>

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

On Tela 0.6.3 or later, open **Active range** and choose **Split into two stages** to give the same LoRA two strengths. Higher sigma runs first. Setting sigma switches the adapter to **Branch**. **Blocks** accepts single indices and ranges such as `0,5..12`. Leave it blank for all eligible blocks.

The two starting intervals are `0.76..1` and `0..0.75`. Both endpoints count. Steps outside those intervals skip the adapter. Ranges on the same block must not overlap. **Fold** accepts a block filter only. **Ref** has no range controls.

To change where Tela writes caches, create a folder such as `local-ui/cache/` and select it in **Settings → Paths → Cache folder**. Leave the field blank for the engine default. New jobs use the new location. Existing caches stay where they are.

The workspace checks the engine’s supported options at startup. Restart the workspace after changing Tela versions.

<details>
<summary>Performance and memory settings</summary>

![Settings showing VRAM, RAM and sampling cache controls](images/settings-en.png)

</details>

## Updates

At startup, Workspace compares the installed WebUI and Tela Engine versions with their latest stable GitHub releases. Local edits and new commits on main do not trigger update notices. **Update now** opens the workspace download or the engine release page. **Remind me later** shows the notice again on the next launch. **Skip this version** hides it until a newer version appears. You can still check either project in **Settings → About**.

The engine and the WebUI release independently. Some new engine features may need a later WebUI release. Older engines continue to use the options they support.

<details>
<summary>Startup update notice</summary>

![Engine update notice in the sample workspace](images/updates-en.png)

</details>

<a id="images"></a>

## Generate an image

Open **Images** and choose Ideogram 4.6, H3 Image, or **H3 still**. If you already have H3 video weights, use H3 still to try a composition. Add references in **Image edit** or paint a mask in **Inpaint**. Press **Ctrl+Enter** to generate. Available options depend on the model and engine version.

Text to image, reference editing, inpainting and each video mode save their own prompts. Switching modes restores the corresponding text. Clearing a prompt affects only the current mode.

The **History** panel at the bottom of both Image and Video supports filmstrip and list views. Filters and clearing apply only to the current page. Monitors start blank when you open or reload the workspace. Select a thumbnail to review an image, then click the image to open a lightbox. Click the backdrop or press Esc to close it. In the monitor, scroll to zoom, drag while zoomed in and double-click to reset.

![Image generation with prompts and parameters on the left, preview and history on the right](images/image-en.png)

Enable **Live preview** at the bottom of **Parameters**. With Tela 0.6.3, the model service can preview H3 images, Ideogram images and H3 videos. The workspace indicates when a separate render is required. If a video progress stream disconnects, the workspace reconnects to the same job.

Select **Keep model loaded** in **Settings → Service** and click **Apply**. When the queue is idle, click **Load model** to the left of **Free VRAM** on the bottom bar to preload the current checkpoint and LoRAs. You can edit the draft while the model loads. You can also load or unload the model in the **Model status** row in Service settings. If the prompt cache misses, Tela may unload the checkpoint to make room for text encoding and reload it afterward.

<a id="video"></a>

## Make a clip

1. Start in General mode or choose a project next to Agent. Drop in your media. Click a thumbnail to preview it and use **+** to add a reference.
2. Choose a mode below the monitor and enter a prompt. Select the checkpoint and sampling options on the right. Enter the duration in seconds to see its frame count.
3. To extend a video with multiple sources, choose the extension mode and click **Add continuation** under **Shot**. Set the start, frame count and mute option for each source.
4. Check the command with the terminal icon. Click **Generate** or press **Ctrl+Enter**. While a render is running, the button reads **Add to queue**.
5. Select a job in the left **Task queue** to review its submitted references and prompt without changing your draft. **Render next** moves a waiting job to the front without interrupting the current render.
6. Open **History** at the bottom to switch between filmstrip and list views. Hover for a muted preview or click to view the output. The badge shows the clip length. The timestamp and elapsed time below it show when the job finished and how long it took. Date filters use the local completion date.

Type `@` in the main or clip prompt to pick an asset, or click `@` on a reference thumbnail. Open **H3 template** and describe the whole image under Picture. Select **Create subject** to name a person, setting or object and specify the features to keep. One picture can supply several subjects, and one subject can draw on multiple pictures. Type `@` in a shot to insert a subject or reference.

Review references on the left, edit subjects in the middle and write shots on the right. Click a picture or video to enlarge it. Click outside or press Esc to return. The video pauses at the current position. **Prompt preview** updates as you edit. Drag the divider to resize the preview or double-click to reset it. In text-only mode the preview sits on the right.

With references, edit **Summary** and **Retention** on the left of the preview and review the full prompt on the right.

Expand **Presets** below a picture or shot description. Combine composition, framing, angle, movement, focus and a cut. Choose another option in the same group to replace it. **Save as preset** stores your text across projects in this browser. Pictures and shots have separate lists. Edit or delete entries under **My presets**.

Place the cursor in a shot and click a name or picture number to insert it. Set **Video duration** in the upper right. The first shot starts at zero. Choose **Add shot** and enter a cut time. A cut at or beyond the end automatically leaves one second for the last shot. **Apply** saves the timing and prompt together. In a free sequence, this resizes just the current clip. For source video, move cuts on the timeline.

Click the magnifier to enter **Inspect mode**. Scroll to zoom at the pointer, drag to pan, and double-click or click the zoom percentage to reset. These controls work during playback and in full screen. **Save as** saves a copy using the browser’s download settings if a file picker is unavailable.

### Check timing and resource use

Click the GPU readout at the bottom right to see the last minute of GPU, VRAM, system RAM and CPU usage. Click again to collapse the panel. In **Logs**, select a job to see reported stage times, peak VRAM and errors. A reused service can still reload the checkpoint. Choose **Raw log** for individual lines. The copy button always copies the full job log.

<a id="projects"></a>

## Manage projects

You can generate without creating a project. General mode saves files under `output/category/date/` by default, with a model name, date and sequence number in the filename. Change these patterns in **Settings → Output**. Use a project to keep drafts, media and renders together.

Click a project name to switch projects or its folder icon to browse files. To continue on another computer, wait for jobs to finish and copy the entire project folder. Choose **Open project** and select the folder containing `project.tela`. This file tracks the draft, media references and render history. Configure models on the new computer and transfer any legacy files stored outside the project separately.

**Remove project** moves the entry to **Deleted**, where you can restore it. **Delete permanently** removes the workspace entry by default. You can still reopen the folder. Check the path before opting to recycle the folder, as this includes any other files you placed inside.

H3 and Ideogram can each keep a model loaded. If VRAM is tight, choose to unload the model after generation in **Settings → Service**.

<a id="clips"></a>

## Render clips

In **Video → Parameters → Segments**, choose **Freeform**. Start with a prompt alone or add a shared image in reference mode. Set the total duration and timeline FPS, enter a clip duration and click **Split**. For example, split 15 seconds into four 3.75-second clips. Changing the total duration adjusts the last clip. Workspace asks for confirmation if shortening the timeline would remove clips.

Select a clip in the monitor to edit its prompt and reference images below. Each card shows whether it uses the main prompt or a clip prompt. The monitor shows up to three clips. Use the arrows to move one clip at a time.

**From video**　Open the source in the library or history, then choose **Parameters → Segments → From video**. Choose **Source** to match its frame rate. Split by seconds and drag cuts to fine-tune timing.

Each clip receives its own range of the original video and keeps auxiliary references. Leave a clip prompt blank to inherit the main prompt. **Overlap** gives adjacent clips a shared span for a smart cut or dissolve. Faces and motion can still change across a cut.

For video edits, choose **Keep audio** to reuse the original sound or **Audio track** to select a different video or audio file. Each clip receives its own range. The merge uses the full soundtrack once. A selected track takes precedence over the main audio switches.

For a camera or action change, select the incoming clip while planning a sequence and check **Hard cut before clip**. This clip starts at the cut with its own references. Later clips continue as configured. **Latent continuation** decodes each continuous take separately.

**Multi-frame** keeps the reference images and uses the end of the preceding clip. At 24 fps, 1.625 seconds of overlap gives 39 frames. The overlap appears only once in the final video. If motion jumps, select the clip after the join and click **Repair join**. Preview it and check **Apply on merge** to use the new transition. The original clips remain available.

Click **Render all** to process clips in order. Retry individual clips, select the takes you want and set the output frame rate, encoder and quality. Click **Merge**. While previewing the source or result, click **Back to clips** or press **Esc** to return to the selected clip.

After a restart, open the unfinished sequence in **History** and click **Resume**. If the task queue is paused, resume it too. Existing takes stay available. Clearing history alone keeps the file links needed for merging. To move the project to another computer, copy the entire project folder.

Enter the audio lock on the full timeline. The H3 template converts it to clip time, including overlap. If scene detection changes the start of a clip, the prompt uses the actual cut when rendering.

To restore sound on an existing sequence, open it from History, select **Merge audio → Source** and click **Merge**. Your previous output stays available.

Enable **Motion-guided color** when merging segments to reduce local brightness and color jumps near cuts. This runs on the CPU and needs no extra model or rerender. If NumPy or OpenCV is missing, run `start.bat --install-flow` on Windows or `./start.sh --install-flow` on Linux from the workspace directory, then restart the workspace.

![Three clip monitors with prompt and overlap controls for the selected clip](images/segments-en.png)

[Watch the color comparison](../README.md#flower-demo)

<a id="compare"></a>

## Upscale and compare

Open a replacement result in the monitor and choose **Compare videos**. The workspace looks for the original video. You can also select both videos manually. When comparing an individual segment, playback starts at the matching point in the original.

**Upscale** accepts images and videos. RelayVSR 2× and 4× each require matching weights and a VAE. The selected model determines the scale. SeedVR2 offers adjustable scaling. Click **Compare** to inspect details. Scroll to zoom, drag while zoomed in and double-click to reset.

Videos support **Wipe**, **Side by side** and **Stacked** layouts. Click **Export** to select the frame rate, encoder, CRF and pixel format for the MP4. Wipe exports keep the current divider position. The export ends with the shorter clip and uses audio from the original when available, otherwise from the result.

![Synchronized comparison with a draggable divider](images/compare-en.png)

The screenshots use a sample project. The comparison shows two resolutions of an illustration to demonstrate the controls. It is not a model benchmark.

<a id="agent"></a>

## Files and automation

Start the workspace. Click **Agent** to copy the HTTP or stdio configuration for your local client.

- **Streamable HTTP** — Use the workspace URL. The default is `http://127.0.0.1:17861/mcp`.
- **stdio** — Set the command to Python 3.10+ (`python` on Windows or `python3` on Linux). Set the arguments to `["-X","utf8","-B","/absolute/path/to/ui/tela_mcp.py","--agent","Studio"]`. Substitute the absolute script path and your client name. For a custom port, set `TELA_UI_PORT` in the client environment.
- **CLI without MCP** — Use [`ui/desk.py`](../AGENTS.md#cli) from the workspace directory. For example, `python -X utf8 -B ui/desk.py wait --id JOB_ID` waits for a submitted job.

Verify the connection with `tela_status`. It returns the current project, revision and queue. Keep a browser tab open for `tela_ui` controls.

- **Read** — Call `tela_read` with `resource="draft"` and `paths=["prompt","refs"]` to get both fields together. History and tasks show uncleared jobs in the current project.
- **Render** — Call `tela_write` with `pid`, `rev` and any proposed draft fields in `data.changes`. Use `operation="check"` to validate without saving. For authorized generation, `operation="render"` applies changes after validation and queues the job. Set a unique `data.requestId` per submission and reuse the same ID and parameters on retries.
- **Wait** — Pass the project `pid` and job `id` or segment `group` to `tela_wait`. A timeout ends only the wait. Resume with the same ID and original project `pid`.

For clip and merge options, call `tela_read` with `resource="guide"` and path `en.segments` or `en.merge`.

- New projects default to `projects/`. Each contains `project.tela`, `素材/` (media) and `成片/` (renders). Choose a project root in **Settings → Output**.
- `local-ui/` stores workspace settings, the project index, jobs and logs. Review prompts, history and media before sharing a project.
- To follow another client in **Activity**, see the [local client guide](../AGENTS.md). The server listens on loopback. Keep it private.
