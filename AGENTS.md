# Tela Workspace local client

Run commands from the workspace directory with the UI running. Use your own short client name in place of Studio. It identifies changes in Activity, it is not a login.

```powershell
python -X utf8 -B ui/desk.py status --agent Studio
python -X utf8 -B ui/desk.py --help
```

1. Read the current project `pid`, revision `rev` and draft from `status`. Check existing jobs first.
2. Use `assets` to list available files. Use `preview` to view a file and `use` to add it as a reference. Use `import` for a new file.
3. Pass `--agent Studio --project PROJECT_ID --rev REVISION` with changes. Send only changed fields as UTF-8 JSON on standard input to `stage`. Use `prompt` for plain text. Read the latest revision after changes. On a conflict, reload status and preserve the user's edits.
4. Run `check` to preview the command. Use `submit` only when a render is requested. Inspect progress with `status`, `log` and `history`. Use `note` for short progress messages.
5. Keep the local state folder, logs and media private. Use the client for shared edits so the browser can show the changes.

## 中文

在工作台运行期间，从仓库根目录执行上方命令。将 Studio 换成自己的客户端名，用户就能在操作记录中区分来源。

先用 `status` 获取当前项目和版本号，`assets` 查看素材。用 `preview` 预览，`use` 加入参考，`import` 导入文件。修改时传入客户端名、项目编号和最新版本号。用 `stage` 分步更新草稿，`prompt` 写入提示词。遇到冲突先重新读取状态，保留用户修改。

用 `check` 预检，仅在用户要求生成时执行 `submit`。通过 `status`、`log`、`history` 查看进度。请勿分享本地状态文件、日志或私人素材。

## Segment operations

Read the relevant MCP guide only when needed. Use `tela_read` with `resource="guide"` and path `en.segments` for video or image inputs and multi-frame continuation, or `en.merge` for repairs and motion-guided color. Chinese paths are `zh.segments` and `zh.merge`. The README includes a 15-second example. Check `state.flowColor` before enabling the optional correction. Rendering and repairing use the GPU.
