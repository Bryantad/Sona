import { createHash } from "node:crypto";
import * as vscode from "vscode";
import { localize } from "./localization";
import { limits, parseSimulation, Simulation, Snapshot } from "./multiverseModel";

type Dispatch = (args: string[], token: vscode.CancellationToken) =>
  Promise<{ success: boolean; exitCode: number; output: string; error?: string }>;

function snapshot(doc: vscode.TextDocument): Snapshot | "limit_exceeded" | undefined {
  if (doc.isClosed || doc.isDirty || doc.isUntitled || doc.uri.scheme !== "file"
    || doc.uri.authority || doc.languageId !== "sona" || !/\.sona$/i.test(doc.fileName)
    || /[\x00-\x1f\x7f\u2028\u2029\u202a-\u202e\u2066-\u2069]/.test(doc.fileName)) return;
  if (doc.lineCount > limits.source_bytes + 1
    || doc.offsetAt(doc.lineAt(doc.lineCount - 1).range.end) > limits.source_bytes) return "limit_exceeded";
  const bytes = Buffer.from(doc.getText(), "utf8");
  if (bytes.length > limits.source_bytes) return "limit_exceeded";
  return { bytes: bytes.length, sha256: "sha256:" + createHash("sha256").update(bytes).digest("hex") };
}

function preview(doc: vscode.TextDocument, source: Snapshot): string {
  return [doc.fileName, localize("multiverse.snapshot", { bytes: source.bytes, digest: source.sha256 }),
    localize("multiverse.scope"), localize("multiverse.preview"),
    localize("multiverse.limits", {
      source: limits.source_bytes, tokens: limits.tokens, depth: limits.nesting,
      steps: limits.expression_steps, files: limits.files, data: limits.file_bytes,
      string: limits.string_bytes, stdout: limits.stdout_bytes, events: limits.events,
      instructions: limits.instructions, time: limits.elapsed_ms, transport: limits.transport_bytes
    })].join("\n\n");
}

function format(report: Simulation): string {
  const lines = ["Sona Multiverse  |  SIMULATED  |  save-game", localize("multiverse.scope")];
  for (const [i, world] of report.worlds.entries()) {
    lines.push("", localize("multiverse.summary", {
      profile: world.profile,
      status: localize(`multiverse.${world.reason ?? "completed"}`),
      grant: localize(world.grants.filesystem_write ? "multiverse.granted" : "multiverse.denied"),
      size: world.stdout.bytes
    }));
    if (!i) continue;
    const index = report.comparisons[i - 1].first_difference;
    if (index === null) lines.push(localize("multiverse.same"));
    else {
      const event = (which: number) => {
        const e = report.worlds[which].events[index - 1];
        return e ? `${e.operation} (${e.outcome})` : localize("multiverse.end");
      };
      lines.push(localize("multiverse.first", { index, before: event(0), after: event(i) }));
    }
  }
  return lines.join("\n");
}

export class MultiverseController implements vscode.Disposable {
  private pending?: vscode.CancellationTokenSource;
  private output?: vscode.OutputChannel;

  private disposed = false;

  constructor(private readonly dispatch: Dispatch, private readonly transportCap: number,
    private readonly timeout: number) {}

  protected trusted(): boolean { return vscode.workspace.isTrusted; }
  protected selected(): vscode.TextDocument | undefined { return vscode.window.activeTextEditor?.document; }
  protected async confirm(detail: string): Promise<boolean> {
    const action = localize("multiverse.title");
    return await vscode.window.showInformationMessage(
      "Sona Multiverse · SIMULATED · save-game", { modal: true, detail }, action
    ) === action;
  }
  protected show(text: string): void {
    this.output ??= vscode.window.createOutputChannel("Sona Multiverse · SIMULATED");
    this.output.replace(text);
    this.output.show(true);
  }
  protected error(text: string): void {
    void vscode.window.showWarningMessage("SIMULATED · " + text);
  }

  cancel(): void { this.pending?.cancel(); }
  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.cancel();
    this.output?.dispose();
  }

  private transportError(message?: string): string {
    const safe = [
      localize("extension.commandOutputLimit", { limit: this.transportCap }),
      localize("extension.commandTimedOut", { timeout: String(this.timeout) }),
      localize("extension.commandTreeCleanupFailed"),
      localize("extension.cliLaunchFailed")
    ];
    return safe.find(value => value === message) ?? localize("multiverse.internal_error");
  }

  async run(): Promise<void> {
    if (this.disposed) return;
    this.cancel();
    this.output?.clear();
    const doc = this.selected();
    if (!doc || !this.trusted()) return this.error(localize("multiverse.select"));
    const source = snapshot(doc);
    if (source === "limit_exceeded") return this.error("MULTIVERSE-005: " + localize("multiverse.limit_exceeded"));
    if (!source) return this.error(localize("multiverse.select"));
    const version = doc.version;
    const uri = doc.uri.toString();
    const request = new vscode.CancellationTokenSource();
    this.pending = request;
    const current = () => this.pending === request && !request.token.isCancellationRequested
      && this.trusted() && this.selected() === doc && doc.version === version
      && doc.uri.toString() === uri && sameSource();
    const sameSource = () => {
      const now = snapshot(doc);
      return typeof now === "object" && now.sha256 === source.sha256;
    };
    const listeners = [
      vscode.workspace.onDidGrantWorkspaceTrust(() => request.cancel()),
      vscode.workspace.onDidChangeTextDocument(e => { if (e.document === doc) request.cancel(); }),
      vscode.workspace.onDidCloseTextDocument(closed => { if (closed === doc) request.cancel(); }),
      vscode.workspace.onDidChangeWorkspaceFolders(() => request.cancel()),
      vscode.workspace.onDidChangeConfiguration(e => {
        if (["sona.cli.pythonPath", "sona.pythonPath", "sona.cli.timeout"]
          .some(key => e.affectsConfiguration(key, doc.uri))) request.cancel();
      }),
      vscode.window.onDidChangeActiveTextEditor(editor => { if (editor?.document !== doc) request.cancel(); })
    ];
    // VS Code exposes a grant event, but not a symmetric trust-loss event.
    const monitor = setInterval(() => { if (!this.trusted()) request.cancel(); }, 100);
    try {
      if (!await this.confirm(preview(doc, source)) || !current()) return;
      await vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification, title: localize("multiverse.title"), cancellable: true
      }, async (_, token) => {
        const listener = token.onCancellationRequested(() => request.cancel());
        try {
          if (token.isCancellationRequested || !current()) return;
          const probe = await this.dispatch(["--version"], request.token);
          if (!current()) return;
          if (probe.exitCode === -1) return this.error(this.transportError(probe.error));
          const parts = /^Sona ((0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*))$/.exec(probe.output.trim());
          if (!probe.success || probe.exitCode !== 0 || !parts
            || !parts.slice(2).every(p => Number.isSafeInteger(Number(p)))
            || (parts[2] === "0" && Number(parts[3]) < 17)) {
            return this.error(localize("multiverse.upgrade"));
          }
          const result = await this.dispatch(["multiverse", "run", "--json", "--scenario",
            "save-game", "--expect-source-sha256", source.sha256, "--", doc.uri.fsPath], request.token);
          if (!current()) return;
          if (result.exitCode === -1) return this.error(this.transportError(result.error));
          if (result.success !== (result.exitCode === 0)) return this.error(localize("multiverse.internal_error"));
          const report = parseSimulation(result.output, result.exitCode, source, parts[1]);
          if (report.status === "error") {
            const { diagnostic_id, reason } = report.diagnostic;
            return this.error(diagnostic_id + ": " + localize(`multiverse.${reason}`));
          }
          this.show(format(report));
        } finally {
          listener.dispose();
        }
      });
    } catch {
      if (current()) this.error(localize("multiverse.internal_error"));
    } finally {
      clearInterval(monitor);
      listeners.forEach(listener => listener.dispose());
      if (this.pending === request) this.pending = undefined;
      request.dispose();
    }
  }
}
