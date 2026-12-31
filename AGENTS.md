# Tela Workspace

## MCP

Start the workspace and use its MCP tools directly. Click **Agent** to copy the [HTTP or stdio configuration](docs/guide.md#agent). The default Streamable HTTP URL is `http://127.0.0.1:17861/mcp`. Use the built-in CLI below if your client cannot call MCP. Both support waiting without custom scripts.

1. Call `tela_status` for the project ID (`pid`), revision (`rev`) and active jobs. Check the queue before submitting.
2. Use `tela_read` with `resource="draft"` and `paths=["prompt","refs"]` to read only what you need. List `assets` before using `tela_import` for new media.
3. Send the current `pid` and `rev` with writes. For draft edits, use `tela_write` with `operation="edit"` and only changed fields in `data.changes`. Use the returned revision or refresh with `tela_status`. On conflict, reread affected fields and preserve user edits.
4. Put proposed draft fields in `data.changes`. Use `operation="check"` to validate them without saving. Only when the user requests generation, use `operation="render"` to validate, save and submit. Omit changes to use the current draft. Save the returned job ID. Assign a unique `data.requestId` per submission and retry with the same request ID and payload. The `history` and `tasks` resources list uncleared jobs in the current project.
5. Call `tela_wait` with the project `pid` and job `id` or segment `group`. Set `seconds` below the client's tool timeout. On timeout or reconnect, resume with the same ID and original project `pid`. Stopping a wait leaves rendering active.

For reference edits set `forceAudio=true` to keep the original audio. An explicit `pro.audioFile` selects the soundtrack. To start a new take at clip 3, pass `cutBefore:[2]` at the top level of the segment start data. Read the returned task or group `status` and `error` even when the MCP call succeeds.

If your client only supports text parameters for `tela_write`, pass the JSON string as `dataJson` instead of `data`. For segment settings, call `tela_read` with `resource="guide"` and `path="en.segments"` or `path="en.merge"`. Check `state.flowColor` before enabling motion-guided color. Keep local state, logs and private media confidential.

## CLI

Run from the workspace directory. Replace `Studio` with your client name for Activity, and `JOB_ID` with the ID from `submit`. For a segment group use `--group GROUP_ID` in place of `--id JOB_ID`.

```sh
python -X utf8 -B ui/desk.py --help
python -X utf8 -B ui/desk.py status --agent Studio
python -X utf8 -B ui/desk.py wait --id JOB_ID --seconds 600
```

Pass `--agent Studio --project PROJECT_ID --rev REVISION` with changes. Use `assets`, `preview`, `use` and `import` to manage references. Send changed fields to `stage` as UTF-8 JSON on standard input, or plain text to `prompt`. Preflight with `check` before an authorized `submit`.

## 中文

优先直连工作台 MCP。点击顶部 **Agent** 复制 [Streamable HTTP 或 stdio 配置](docs/guide.zh-CN.md#agent)。客户端无法调用 MCP 时，使用上面的内置命令行，无需另写提交或等待脚本。

1. 先用 `tela_status` 查看项目 `pid`、版本 `rev` 和队列。用 `tela_read` 传 `resource="draft"` 和 `paths=["prompt","refs"]` 即可一起读取提示词和参考素材。缺少的素材用 `tela_import` 导入。
2. 写入时附上最新的 `pid` 和 `rev`。用 `tela_write` 的 `edit` 只修改变化的字段。发生冲突时重读相关字段，保留用户修改。
3. 草稿改动放在 `data.changes` 中，省略时使用当前草稿。`check` 只预检，保留原草稿。用户要求生成时用 `render`，预检通过后更新草稿并提交。每次提交可设置唯一字符串 `data.requestId` 防止重复生成，重试时沿用原请求编号和参数。`history` 和 `tasks` 只列出当前项目未清除的记录。
4. 用 `tela_wait` 传入所属项目 `pid` 和任务 `id` 或分段组 `group`。将 `seconds` 设为小于客户端工具超时的值。等待超时或断线后，沿用原编号和原项目 `pid` 继续等待。停止等待不会取消生成。

参考替换用 `forceAudio=true` 沿用原声，指定的 `pro.audioFile` 优先。第 3 段需要切镜时，在分段 start 的 data 顶层传 `cutBefore:[2]`。MCP 调用成功后，仍需检查任务或分段组的 `status` 和 `error`。

如果客户端无法传递 `data` 对象，可改用 `dataJson` 传入 JSON 字符串。分段与合成参数可用 `tela_read` 查询 `resource="guide"`，路径为 `zh.segments` 或 `zh.merge`。开启光流局部校色前请检查 `state.flowColor`。请勿分享本地状态文件、日志或私人素材。

命令行修改需传 `--agent 客户端名 --project 项目编号 --rev 版本号`。通过标准输入向 `stage` 传入只含变化字段的 UTF-8 JSON，或向 `prompt` 传入纯文本。用 `check` 预检，经用户授权后用 `submit` 提交。
