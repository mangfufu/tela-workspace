# Tela Workspace

[English](README.md) | 简体中文

**适用于 Windows 和 Linux 的本地 AI 视频与图像生成工作台。**

在浏览器里使用 [Tela](https://github.com/sfumato-ai/tela) 生成视频和图片、修复片段衔接、对比超分效果。可以直接复用 ComfyUI 模型库，无需启动 ComfyUI。

[下载最新版](https://github.com/mangfufu/tela-workspace/releases/latest)　[快速开始](#快速开始)　[观看演示](#flower-demo)　[使用指南](docs/guide.zh-CN.md)

![工作台主界面，左侧管理素材，中间预览和编写提示词，右侧调整参数，左下回看生成记录](docs/images/workspace-zh.png)

## 功能亮点

| 功能 | 可以做什么 |
| --- | --- |
| 视频生成 | 文生视频、图生视频、首尾帧、多模态参考、视频替换、续写和配音 |
| 图片生成 | 文生图、参考图编辑、手绘蒙版和局部重绘 |
| 分段生成 | 自定义段长和提示词，按顺序渲染，单段重试，选择版本合成 |
| 衔接修复 | 多帧续写、重叠生成、智能切点和双向修复 |
| 色彩一致性 | 颜色匹配、接缝校色和光流局部校色 |
| 超分和对比 | RelayVSR、SeedVR2、同步预览、划线对比和视频导出 |
| 模型管理 | 自动发现本地模型，叠加多个 LoRA，选择 Fold 或 Branch |
| 项目管理 | 素材库、渲染队列、生成记录和独立项目目录 |
| Agent 协作 | 通过 MCP 共享草稿、调整参数、提交任务和操作网页 |

## 分段生成

从一张参考图或一段视频开始。按秒均分或手动拖动切点，给每段写不同的动作。监视器最多同时显示三段，自动跟随渲染进度。哪一段不满意，就单独重试，再从各段的历史版本里挑选成片。

![分段监视器显示三段视频，右侧编辑当前片段的提示词和重叠时长](docs/images/segments-zh.png)

### 让片段自然衔接

| 方法 | 适用场景 |
| --- | --- |
| 多帧续写 | 保留参考图，利用上一段结尾的连续画面延续动作 |
| 重叠生成 | 让两段覆盖一小段相同的时间，给剪辑留出余量 |
| 智能切点 | 在重叠区中寻找画面更接近的位置切换 |
| 双向修复 | 动作跳变时，利用接缝两侧的画面重新生成过渡 |
| 光流局部校色 | 跟踪局部运动，减轻接缝处的明暗和颜色跳变，无需重新生成片段 |

<a id="flower-demo"></a>

### 用一张参考图生成 15 秒插花视频

https://github.com/user-attachments/assets/b59c2752-3c58-4422-a274-188b7c0c904a

从左到右依次为未校色、基础校色和光流局部校色。橙线标记接缝，可对比白花和桌面的明暗变化。

## 图片生成

支持 Ideogram 4.6、H3 Image 和 H3 单帧生成。可以先用视频模型试构图，再添加参考图或在支持重绘的模型上手绘蒙版。各模式分别保留提示词。

![图片页面左侧编写提示词和调整参数，右侧查看图片和历史缩略图](docs/images/image-zh.png)

## 超分高清

放大图片和视频，拖动分界线查看细节。视频支持划线、并排和竖排对比，播放时也能缩放和拖动画面。对比结果可以导出为 MP4。

![超清页面中的原片和结果同步对比](docs/images/compare-zh.png)

<a id="安装和启动"></a>

## 快速开始

准备兼容的 NVIDIA 显卡及驱动、Python 3.10+、FFmpeg 和 FFprobe。从 [Releases](https://github.com/mangfufu/tela-workspace/releases/latest) 下载对应系统的压缩包，解压到可写目录。

| 平台 | 启动方式 |
| --- | --- |
| Windows x64 | 双击 `start.bat` |
| Linux x86_64 桌面或 WSL2 | 在工作台目录运行 `./start.sh` |
| Linux 无桌面服务器 | 运行 `./start.sh --headless`，通过 [SSH 转发](docs/guide.zh-CN.md#server) 访问 |

首次启动会检查 Tela 引擎和 Python 依赖，缺少时自动安装。模型需要另行下载。打开[本机工作台](http://127.0.0.1:17861/)，保留终端窗口，按 `Ctrl+C` 停止服务。

### 复用 ComfyUI 模型

在 **工作台设置 → 路径** 中选择现有的 `ComfyUI/models/` 根目录。在 **模型库 → 本地模型** 点击 **重扫**。

```text
ComfyUI/models/
├── diffusion_models/
├── text_encoders/
├── vae/
└── loras/
```

## AI Agent

点击顶部 **Agent** 复制 MCP 地址。在本机客户端选择 Streamable HTTP，即可让 Agent 查看任务、管理素材、修改参数和提交生成。操作网页时请保持工作台标签页打开。

```text
http://127.0.0.1:17861/mcp
```

## 使用文档

[安装和更新](docs/guide.zh-CN.md#setup)　[模型配置](docs/guide.zh-CN.md#models)　[图片生成](docs/guide.zh-CN.md#images)　[视频生成](docs/guide.zh-CN.md#video)　[项目管理](docs/guide.zh-CN.md#projects)　[分段和修复](docs/guide.zh-CN.md#clips)　[超分和对比](docs/guide.zh-CN.md#compare)　[MCP 接入](docs/guide.zh-CN.md#agent)

## 致谢

感谢 [Sfumato AI](https://github.com/sfumato-ai) 开发 [Tela](https://github.com/sfumato-ai/tela) 推理引擎。Tela Workspace 是独立维护的社区项目。

## 许可

Tela Workspace 工作台采用 [Apache 2.0 许可证](LICENSE)。

Copyright 2026 mangfufu

工作台独立发布，引擎和模型需另行下载。引擎遵循 [Tela 的许可条款](https://github.com/sfumato-ai/tela/blob/v0.5.25/LICENSE)，模型权重遵循各自的许可条款。

## 友链

[LINUX DO](https://linux.do/)
