// Starts the local research service and the web workspace, and supervises both.
// Prints "QUANTEVO_URL <url>" once the window can load. Ends when stdin closes.
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const packaged = existsSync(join(here, "python", "python.exe"));
const repo = join(here, "..", "..");
const paths = {
  web: join(here, "web"),
  research: packaged ? join(here, "research") : repo,
  python: packaged ? join(here, "python", "python.exe") : join(repo, ".build", "python", "python.exe"),
  extension: join(here, "extension", "quantevo.ts"),
};

const home = process.env.QUANTEVO_HOME || join(process.env.LOCALAPPDATA || join(homedir(), "AppData", "Local"), "QuantEvo");
const dirs = { data: join(home, "data"), agent: join(home, "agent"), workspace: join(home, "研究空间"), logs: join(home, "logs") };
for (const dir of Object.values(dirs)) mkdirSync(dir, { recursive: true });

const logFile = join(dirs.logs, "desktop.log");
if (existsSync(logFile) && statSync(logFile).size > 5_000_000) renameSync(logFile, `${logFile}.1`);
const token = randomBytes(24).toString("hex");
const access = randomBytes(24).toString("hex");
const log = (line) => appendFileSync(logFile, `${new Date().toISOString()} ${String(line).replaceAll(token, "***").replaceAll(access, "***").trimEnd()}\n`);

const readJson = (file, fallback) => { try { return JSON.parse(readFileSync(file, "utf8")); } catch { return fallback; } };

/** The remembered port keeps browser storage (theme, sidebar) across restarts; a busy one is skipped. */
async function freePort(preferred) {
  const tryPort = (port) => new Promise((resolve) => {
    const server = createServer();
    server.once("error", () => resolve(0));
    server.listen(port, "127.0.0.1", () => {
      const chosen = server.address().port;
      server.close(() => resolve(chosen));
    });
  });
  return (await tryPort(preferred)) || (await tryPort(0));
}

const portsFile = join(home, "ports.json");
const remembered = readJson(portsFile, { web: 30271, service: 30272 });
const webPort = await freePort(remembered.web);
const servicePort = await freePort(remembered.service === webPort ? 0 : remembered.service);
writeFileSync(portsFile, JSON.stringify({ web: webPort, service: servicePort }));
const serviceUrl = `http://127.0.0.1:${servicePort}`;

// Pi configuration: its only model provider is our budget gateway, so no chat call can skip the ledger.
const s = { model: "deepseek-ai/DeepSeek-V4.1-Flash", price_input: 2, price_output: 8, max_output_tokens: 4096, context_window: 131072, temperature: 0.3, ...readJson(join(dirs.data, "settings.json"), {}) };
writeFileSync(join(dirs.agent, "models.json"), JSON.stringify({
  providers: {
    quantevo: {
      baseUrl: `${serviceUrl}/v1`,
      api: "openai-completions",
      apiKey: "$QUANTEVO_TOKEN",
      compat: { supportsDeveloperRole: false, supportsStore: false, maxTokensField: "max_tokens" },
      models: [{
        id: s.model, name: s.model.split("/").pop(), reasoning: false, input: ["text"],
        contextWindow: s.context_window, maxTokens: s.max_output_tokens,
        cost: { input: s.price_input, output: s.price_output, cacheRead: s.price_input, cacheWrite: 0 },
      }],
    },
  },
}, null, 2));
const settingsFile = join(dirs.agent, "settings.json");
writeFileSync(settingsFile, JSON.stringify({
  ...readJson(settingsFile, {}),
  defaultProvider: "quantevo",
  defaultModel: s.model,
  defaultTools: [],
  extensions: [paths.extension, "-builtin:mcp", "-builtin:codemode", "-builtin:tool-search", "-builtin:llama.cpp"],
  // One transport retry at most: every attempt is a billed request.
  retry: { enabled: true, maxRetries: 1, provider: { maxRetries: 0 } },
  enableInstallTelemetry: false,
  quietStartup: true,
}, null, 2));

const env = {
  ...process.env,
  QUANTEVO_TOKEN: token,
  PYTHONPATH: paths.research,
  PYTHONUTF8: "1",
  PYTHONDONTWRITEBYTECODE: "1",
};
for (const key of Object.keys(env)) if (/^(P05[A-Z]_|LLM_API_KEY|QUANTEVO_SECRET_ENV)/i.test(key)) delete env[key];

let stopping = false;
const children = new Set();
function supervise(name, command, args, options) {
  let restarts = 0;
  const run = () => {
    const child = spawn(command, args, { ...options, windowsHide: true, stdio: ["ignore", "pipe", "pipe"] });
    children.add(child);
    child.stdout.on("data", (d) => log(`[${name}] ${d}`));
    child.stderr.on("data", (d) => log(`[${name}] ${d}`));
    child.on("error", (error) => log(`[${name}] ${error.message}`));
    child.on("exit", (code) => {
      children.delete(child);
      if (stopping) return;
      log(`[${name}] exited ${code}`);
      if (++restarts > 5) { console.log(`QUANTEVO_ERROR ${name} 服务反复退出，请查看日志 ${logFile}`); return; }
      setTimeout(run, restarts * 1000);
    });
  };
  run();
}

function stop() {
  if (stopping) return;
  stopping = true;
  // Research workers are children of the service; take the whole tree.
  for (const child of children) spawn("taskkill", ["/pid", String(child.pid), "/t", "/f"], { windowsHide: true, stdio: "ignore" });
  setTimeout(() => process.exit(0), 1500);
}
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
process.stdin.on("end", stop).on("close", stop).resume();

supervise("service", paths.python, ["-m", "apps.server.desktop", "--port", String(servicePort), "--data-dir", dirs.data], { cwd: paths.research, env });
supervise("web", process.execPath, [join(paths.web, "node_modules", "next", "dist", "bin", "next"), "start", "-H", "127.0.0.1", "-p", String(webPort)], {
  cwd: paths.web,
  env: {
    ...env,
    NODE_ENV: "production",
    NEXT_TELEMETRY_DISABLED: "1",
    PI_CODING_AGENT_DIR: dirs.agent,
    PI_WEB_APP_NAME: "QuantEvo",
    PI_WEB_SKIP_VERSION_CHECK: "1",
    PI_WEB_IDLE_TIMEOUT_MS: "1800000",
    PI_WEB_DISABLE_MCP: "1",
    PI_OFFLINE: "1",
    QUANTEVO_ACCESS: access,
    QUANTEVO_SERVICE_URL: serviceUrl,
  },
});

async function ready(url, headers) {
  for (let i = 0; i < 240 && !stopping; i++) {
    try {
      if ((await fetch(url, { headers })).ok) return true;
    } catch { /* not listening yet */ }
    await new Promise((r) => setTimeout(r, 500));
  }
  return false;
}

const origin = `http://127.0.0.1:${webPort}`;
if (await ready(`${serviceUrl}/api/health`) && await ready(`${origin}/api/home`, { cookie: `qe_access=${access}` })) {
  console.log(`QUANTEVO_URL ${origin}/?qe=${access}&cwd=${encodeURIComponent(dirs.workspace)}`);
} else {
  console.log(`QUANTEVO_ERROR 启动超时，请查看日志 ${logFile}`);
}
