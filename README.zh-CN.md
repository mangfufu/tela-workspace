# Tela Workspace

[English](README.md) | 简体中文

Tela Workspace 是 [Tela](https://github.com/sfumato-ai/tela) 的非官方 Windows 本地工作台。你可以按项目整理素材，用 MiniMax H3 生成视频，回看每次生成的结果，再把选中的片段送去超清。浏览器和命令行客户端共用同一份草稿和队列。

![工作台主界面，左侧管理素材，中间预览和编写提示词，右侧调整参数，左下回看生成记录](docs/images/workspace-zh.png)

## 安装和启动

准备好 Windows x64、与 Tela 版本匹配的 NVIDIA 显卡及驱动、Python 3.10 或更高版本，以及新版 Edge 或 Chrome。使用视频超清和音轨处理时，请将 `ffmpeg` 和 `ffprobe` 加入 PATH。

1. [下载工作台](https://github.com/mangfufu/tela-workspace/archive/refs/heads/main.zip)，解压到有写入权限的文件夹。
2. 下载 [Tela v0.5.22 Windows 版](https://github.com/sfumato-ai/tela/releases/tag/v0.5.22)，将完整引擎包解压到工作台目录，确保能找到 `bin/tela.exe` 和配套 DLL。已有 Tela 时，也可以把环境变量 `TELA_HOME` 指向包含 `bin` 的引擎目录。
3. 在工作台目录打开终端，运行 `python -m pip install -r requirements.txt`。
4. 双击 **Tela Workspace.cmd**，使用期间保持终端开启。如果浏览器没有自动打开，访问 [127.0.0.1:17861](http://127.0.0.1:17861/)。

界面跟随浏览器首选语言。中文环境显示简体中文，其他语言环境显示英文。

## 接入模型

打开 **工作台设置 → 路径**，选择包含 `diffusion_models`、`text_encoders`、`vae` 和 `loras` 的模型根目录。可以直接复用 ComfyUI 的模型库，无需启动 ComfyUI。未指定路径时，工作台读取环境变量 `TELA_UI_MODELS`，默认使用工作台下的 `models/`。

在 **模型库** 查看已安装文件和下载链接。生成视频需要主模型、文本编码器、视频 VAE 和音频 VAE，部分方案还需要 LoRA。全能参考和视频配音选 Ref2VA，文生视频、首尾帧和视频续写选 FL2VA。下载后保留原始文件名，方便模型库识别。

<details>
<summary>查看显存预算和采样缓存设置</summary>

![工作台设置中的性能选项](docs/images/settings-zh.png)

</details>

## 生成第一条视频

1. 点击左侧项目名，新建或打开项目。拖入文件夹或单个素材，单击缩略图预览，点加号加入参考。
2. 在预览区下方选择生成模式，写入提示词。右侧选择已安装的方案，调整分辨率和显存预算。时长直接填秒数，面板会按每秒 24 帧显示对应的帧数。
3. 种子可选固定、递增、递减或随机。点击终端图标检查命令。需要查看采样画面时，打开 **实时预览**。
4. 点击 **生成** 或按 **Ctrl+Enter**。有任务正在生成时，按钮会显示 **加入队列**。
5. 成片会自动显示在播放器中。点击 **最新结果** 可随时回看。左下角的 **生成记录** 显示每条任务的耗时，也可以复用参数和参考。清除记录默认保留本地文件，勾选同时回收才会移走成片。

## 超清对比

把 MP4 发送到 **超清** 页面。RelayVSR 固定放大两倍，适配的 SeedVR2 模型可以调整倍率。两者都要准备对应的模型和解码器。处理完成后点击 **对比**，左右拖动分界线。左侧是原片，右侧是超清结果，也可以在属性里换成项目中的其他视频。

![超清页面中的原片和结果同步对比](docs/images/compare-en.png)

截图使用独立演示项目。对比图用同一幅插画的两种分辨率展示操作方式，仅供了解界面。

## 文件和协作

- 成片默认保存在 `outputs/videos/`。在 **工作台设置 → 输出** 修改目录后，已有文件仍在原处。
- `local-ui/` 保存项目、导入素材、任务和日志。迁移工作台时请保留这个目录，分享项目包前请检查素材和提示词。
- 如果希望在 **操作记录** 里看到其他客户端的操作，请查看[本地客户端指南](AGENTS.md)。工作台仅监听本机地址，请勿直接暴露到公网。

## 许可

Tela Workspace 工作台采用 [Apache 2.0 许可证](LICENSE)。

Copyright 2026 mangfufu

工作台独立发布，引擎和模型需另行下载。引擎遵循 [Tela 的许可条款](https://github.com/sfumato-ai/tela/blob/v0.5.22/LICENSE)，模型权重遵循各自的许可条款。
