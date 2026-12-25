# Pi Web 上游与本地修改

| 项 | 值 |
|---|---|
| 仓库 | https://github.com/agegr/pi-web |
| 版本 | 0.25.0 |
| Commit | `9e1f32bed86f9b2c9f0bfb98d66d37d00fe628ff`（2026-12-25） |
| Pi 运行时 | `@earendil-works/pi-*` 1.11.0 |
| 许可证 | MIT，原文见 `web/LICENSE` |

并入时去掉了 `.git`、`.github`、`demo/`、`site/`、`e2e/`、`docs/screenshots/`。

## 本地修改

新增文件：

| 路径（`web/` 下） | 作用 |
|---|---|
| `components/quantevo/*` | 导航栏、研究库、结果面板、图表、设置 |
| `app/quantevo.css` | 界面样式；隐藏编程类控件 |
| `app/api/quant/[...path]/route.ts` | 同源代理到本地研究服务 |
| `lib/quantevo-guard.ts` | 桌面模式的路由限制 |

改动的上游文件：

| 文件 | 改动 |
|---|---|
| `proxy.ts` | 启动密钥校验，关闭终端、插件、技能、MCP 写入等路由 |
| `lib/agent-session-wrapper.ts` | 禁用 `bash` 命令和工具切换 |
| `lib/rpc-manager.ts` | 工具集固定跟随 `settings.json` |
| `app/page.tsx` | 外层套 `Workbench` |
| `components/ChatWindow.tsx`、`PiWebTitle.tsx`、`AppShell.tsx` | 品牌与首页示例 |
| `app/layout.tsx`、`app/manifest.webmanifest/route.ts`、`lib/i18n/messages/*` | 产品名与输入框提示 |
| 费用显示的几个文件 | 货币符号由 $ 改为 ¥ |
| `package.json` | 新增 `echarts@5.6.0` |

## 跟进上游

在上游两个版本间取 diff，对 `web/` 打补丁，冲突只会出现在上表的改动文件。
