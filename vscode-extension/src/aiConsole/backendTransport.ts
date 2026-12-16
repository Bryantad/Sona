import { spawn } from "child_process";
import { spawnSupervisedPython, SupervisorControl, terminateSupervisedTree } from "../processSupervisor";
import { AgentRequest, AgentResponse, DeveloperIntelligenceTransport } from "./providers";
import { localizeForLocale, MessageKey } from "../localizationCore";

interface TaskResultEnvelope {
  status?: unknown;
  summary?: unknown;
  diagnostics?: Array<{ message?: unknown }>;
}

const MAX_TASK_RESPONSE_BYTES = 2 * 1024 * 1024;

export class CliDeveloperIntelligenceTransport implements DeveloperIntelligenceTransport {
  constructor(
    private readonly pythonPath: string,
    private readonly workspacePath: string | undefined,
    private readonly timeoutMs: number = 30000,
    private readonly spawnProcess: typeof spawn = spawn,
    private readonly localizeMessage?: (
      key: MessageKey,
      values?: Record<string, string | number>
    ) => string,
    private readonly runtimeLocale?: string
  ) {}

  private message(key: MessageKey, values?: Record<string, string | number>): string {
    return this.localizeMessage?.(key, values) ?? localizeForLocale("en", key, values);
  }

  execute(request: AgentRequest, providerId?: string): Promise<AgentResponse> {
    if (!isDeveloperTask(request)) {
      return Promise.resolve({
        agentId: request.agentId,
        status: "error",
        text: this.message("aiConsole.unsupportedTask")
      });
    }
    return new Promise(resolve => {
      const payload = {
        schema_version: 1,
        task_type: request.taskType || "suggest",
        instruction: request.prompt,
        provider_id: providerId,
        target_files: request.context.currentFile ? [request.context.currentFile] : [],
        context: {
          active_file: request.context.currentFile,
          selected_text: request.context.selection,
          diagnostics: request.context.diagnostics || [],
          workspace_summary: request.context.workspaceName,
          language_id: request.context.languageId,
          origin: "vscode"
        },
        constraints: {
          read_only: true,
          allow_file_writes: false,
          allow_shell: false,
          allow_network: Boolean(providerId)
        }
      };
      const env = { ...process.env };
      delete env.PYTHONPATH;
      if (this.runtimeLocale) env.SONA_LOCALE = this.runtimeLocale;
      const child = spawnSupervisedPython(
        this.pythonPath,
        ["-m", "sona", "ai", "task", "--request", "-", "--format", "json"],
        { cwd: this.workspacePath, env },
        this.spawnProcess
      );
      let stdout = "";
      let capturedBytes = 0;
      let finished = false;
      let aborting = false;
      let abortResponse: AgentResponse | undefined;
      let cleanupTimer: NodeJS.Timeout | undefined;
      let timer: NodeJS.Timeout | undefined;
      const finish = (response: AgentResponse) => {
        if (finished) return;
        finished = true;
        if (timer) clearTimeout(timer);
        if (cleanupTimer) clearTimeout(cleanupTimer);
        resolve(response);
      };
      const abort = (response: AgentResponse): void => {
        if (finished || aborting) return;
        aborting = true;
        abortResponse = response;
        try {
          terminateSupervisedTree(child, supervisor);
        } catch {
          abortResponse = {
            agentId: request.agentId,
            status: "error",
            text: this.message("extension.commandTreeCleanupFailed")
          };
        }
        cleanupTimer = setTimeout(() => finish({
          agentId: request.agentId,
          status: "error",
          text: this.message("extension.commandTreeCleanupFailed")
        }), 2000);
      };
      const supervisor = new SupervisorControl(child, () => capturedBytes, () => {
        abort({
          agentId: request.agentId,
          status: "error",
          text: this.message("aiConsole.backendLaunchFailed")
        });
      });
      timer = setTimeout(() => abort({
        agentId: request.agentId,
        status: "error",
        text: this.message("aiConsole.backendTimedOut", { timeout: this.timeoutMs })
      }), this.timeoutMs);
      const captureChunk = (stream: "stdout" | "stderr", value: Buffer | string): void => {
        if (finished || aborting) return;
        const bytes = Buffer.isBuffer(value) ? value.byteLength : Buffer.byteLength(value, "utf8");
        if (capturedBytes + bytes > MAX_TASK_RESPONSE_BYTES) {
          abort({
            agentId: request.agentId,
            status: "error",
            text: this.message("aiConsole.backendOutputLimit", {
              limit: MAX_TASK_RESPONSE_BYTES
            })
          });
          return;
        }
        capturedBytes += bytes;
        const text = Buffer.isBuffer(value) ? value.toString("utf8") : value;
        if (stream === "stdout") stdout += text;
        supervisor.tryRelease();
      };
      child.stdout?.on("data", value => captureChunk("stdout", value));
      child.stderr?.on("data", value => captureChunk("stderr", value));
      child.on("error", () => finish({
        agentId: request.agentId,
        status: "error",
        text: this.message("aiConsole.backendLaunchFailed")
      }));
      child.on("close", code => {
        if (aborting) {
          finish(abortResponse ?? {
            agentId: request.agentId,
            status: "error",
            text: this.message("extension.commandTreeCleanupFailed")
          });
          return;
        }
        if (supervisor.failure || !supervisor.completion) {
          finish({
            agentId: request.agentId,
            status: "error",
            text: this.message("aiConsole.backendLaunchFailed")
          });
          return;
        }
        code = supervisor.completion.code;
        if (code !== 0) {
          finish({
            agentId: request.agentId,
            status: "error",
            text: this.message("aiConsole.backendExited", { code: code ?? -1 })
          });
          return;
        }
        try {
          const data = JSON.parse(stdout) as TaskResultEnvelope;
          if (!["ok", "proposed", "approval_required", "denied", "unavailable", "failed"].includes(String(data.status))) {
            finish({
              agentId: request.agentId,
              status: "error",
              text: this.message("aiConsole.backendResponseInvalid")
            });
            return;
          }
          const unavailable = data.status === "unavailable" || data.status === "approval_required";
          const taskFailed = data.status === "failed" || data.status === "denied";
          const summary = typeof data.summary === "string" ? data.summary
            : typeof data.diagnostics?.[0]?.message === "string" ? data.diagnostics[0].message
            : "";
          if (!summary) {
            finish({
              agentId: request.agentId,
              status: "error",
              text: this.message("aiConsole.backendNoSummary")
            });
            return;
          }
          finish({
            agentId: request.agentId,
            status: unavailable ? "not_configured" : taskFailed ? "error" : "ok",
            text: summary
          });
        } catch {
          finish({
            agentId: request.agentId,
            status: "error",
            text: this.message("aiConsole.backendResponseInvalid")
          });
        }
      });
      child.stdin?.write(JSON.stringify(payload));
      child.stdin?.end();
    });
  }
}

export function isDeveloperTask(request: AgentRequest): boolean {
  if (request.context.currentFile || request.context.selection || (request.context.diagnostics || []).length) {
    return true;
  }
  return /\b(code|function|class|module|test|bug|error|diagnos|refactor|implement|sona|python|typescript|javascript|compile|runtime|parser|api|algorithm|recursion|stack|trace|lint|repository|file)\b/i.test(request.prompt);
}
