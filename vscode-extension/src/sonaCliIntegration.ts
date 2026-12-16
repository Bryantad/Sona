import * as fs from "fs";
import * as path from "path";
import { spawn } from "child_process";
import { spawnSupervisedPython, SupervisorControl, terminateSupervisedTree } from "./processSupervisor";
import { createHash } from "crypto";
import * as vscode from "vscode";

import { parseProofDiff } from "./proofDiffModel";
import { ProofModeExplorerProvider, ProofModeTreeItem } from "./proofModeExplorer";
import { parseProofModeCliOutput, ProofModeModel } from "./proofModeModel";
import { resolveSonaPythonPath } from "./pythonEnvironment";
import { RuntimeViewProvider } from "./runtimeView";
import { getExtensionLocale, localize, localizeDisplay } from "./localization";

interface SonaConfig {
  pythonPath: string;
  timeout: number;
  autoSetup: boolean;
}

interface CommandResult {
  success: boolean;
  output: string;
  error?: string;
  exitCode: number;
}

type TaskType = "explain" | "suggest" | "review";
type RunPacket = {
  schema_version?: number;
  command?: string;
  status?: string;
  exit_code?: number;
  source_sha256?: string | null;
  source_mapping?: string;
  diagnostic_status?: string;
  diagnostics?: unknown[];
  streams?: {
    stdout?: string;
    stderr?: string;
  };
  truncated?: {
    stdout?: boolean;
    stderr?: boolean;
  };
};

const MAX_CLI_OUTPUT_BYTES = 2 * 1024 * 1024;
// Replaced at bundle time only. Unbundled TypeScript never grants production access.
declare const __SONA_MULTIVERSE_RELEASE__: boolean;

export class SonaCliIntegration {
  private readonly context: vscode.ExtensionContext;
  private readonly config: SonaConfig;
  private readonly outputChannel: vscode.OutputChannel;
  private readonly statusBarItem: vscode.StatusBarItem;
  private readonly proofModeExplorer: ProofModeExplorerProvider;
  private comparison?: vscode.CancellationTokenSource;
  private readonly runtimeView: RuntimeViewProvider;
  private readonly runtimeDiagnosticCollection: vscode.DiagnosticCollection;
  private terminal: vscode.Terminal | undefined;
  private displayPreference: string;

  constructor(context: vscode.ExtensionContext) {
    this.context = context;
    this.config = this.loadConfiguration();
    this.outputChannel = vscode.window.createOutputChannel("Sona");
    this.statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    this.proofModeExplorer = new ProofModeExplorerProvider();
    this.runtimeView = new RuntimeViewProvider(
      () => this.runSonaCommand(["runtime", "status", "--format", "json"])
    );
    this.runtimeDiagnosticCollection = vscode.languages.createDiagnosticCollection("sona-runtime");
    this.displayPreference = this.loadDisplayPreference();
    this.initializeStatusBar();
    this.context.subscriptions.push(
      this.runtimeDiagnosticCollection,
      this.proofModeExplorer,
      this.runtimeView,
      vscode.window.registerTreeDataProvider(
        ProofModeExplorerProvider.viewType,
        this.proofModeExplorer
      ),
      vscode.window.registerTreeDataProvider(
        RuntimeViewProvider.viewType,
        this.runtimeView
      )
    );
    this.registerCommands();
    void this.runtimeView.refresh();
    this.registerRuntimeDiagnosticInvalidation();
    void this.checkSonaInstallation();
  }

  private loadConfiguration(): SonaConfig {
    const config = vscode.workspace.getConfiguration("sona");
    return {
      pythonPath: resolveSonaPythonPath(),
      timeout: config.get<number>("cli.timeout", 30000),
      autoSetup: config.get<boolean>("ai.autoSetup", true)
    };
  }

  private loadDisplayPreference(): string {
    const stored = this.context.globalState.get<string>("sonaDisplayPreference")
      || this.context.globalState.get<string>("sonaUserProfile");
    if (stored) {
      return this.normalizeDisplayPreference(stored);
    }
    const config = vscode.workspace.getConfiguration("sona");
    return this.normalizeDisplayPreference(
      config.get<string>("displayPreference")
        || config.get<string>("userProfile")
        || "standard"
    );
  }

  private normalizeDisplayPreference(value: string): string {
    switch (value) {
      case "focused":
      case "adhd":
        return "focused";
      case "readable":
      case "dyslexia":
        return "readable";
      default:
        return "standard";
    }
  }

  private initializeStatusBar(): void {
    this.statusBarItem.text = "$(rocket) Sona";
    this.statusBarItem.tooltip = localizeDisplay("extension.statusBarTooltip");
    this.statusBarItem.command = "sona.info";
    this.statusBarItem.show();
  }

  private async checkSonaInstallation(): Promise<void> {
    const result = await this.runSonaCommand(["--version"]);
    if (result.success) {
      this.statusBarItem.text = "$(rocket) Sona $(check)";
      this.statusBarItem.tooltip = localize("extension.cliAvailableTooltip", {
        version: result.output.trim()
      });
      this.outputChannel.appendLine(localize("extension.cliDetected", {
        version: result.output.trim()
      }));
      return;
    }
    this.statusBarItem.text = "$(alert) Sona";
    this.statusBarItem.tooltip = localize("extension.cliMissingTooltip");
    this.statusBarItem.command = "sona.help";
    this.outputChannel.appendLine(localize("extension.cliCheckFailed", {
      error: result.error || result.output
    }));
  }

  private getCommandCwd(): string | undefined {
    const active = vscode.window.activeTextEditor?.document;
    if (active) {
      const activeFolder = vscode.workspace.getWorkspaceFolder(active.uri);
      if (activeFolder) {
        return activeFolder.uri.fsPath;
      }
      if (active.uri.scheme === "file" && !active.isUntitled) {
        return path.dirname(active.uri.fsPath);
      }
    }
    return vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
  }

  private runSonaCommand(args: string[], input?: string, comparison?: vscode.CancellationToken): Promise<CommandResult> {
    return new Promise(resolve => {
      if (comparison && (comparison.isCancellationRequested || !vscode.workspace.isTrusted)) {
        resolve({ success: false, output: "", exitCode: -1 });
        return;
      }
      const commandArgs = ["-P", "-m", "sona", ...args];
      // Comparison paths and raw error bodies do not belong in the output log.
      if (!comparison) this.outputChannel.appendLine(localize("extension.cliCommandRunning", {
        command: `${this.config.pythonPath} ${commandArgs.join(" ")}`
      }));
      const cwd = this.getCommandCwd();
      const env = { ...process.env };
      delete env.PYTHONPATH;
      env.SONA_LOCALE = getExtensionLocale();

      let child: ReturnType<typeof spawn>;
      try {
        child = spawnSupervisedPython(this.config.pythonPath, commandArgs, { cwd, env });
      } catch {
        const error = localize("extension.cliLaunchFailed");
        this.outputChannel.appendLine(localize("extension.cliCommandFailed", { error }));
        resolve({ success: false, output: "", error, exitCode: -1 });
        return;
      }

      let stdout = "";
      let stderr = "";
      let capturedBytes = 0;
      let finished = false;
      let aborting = false;
      let abortResult: CommandResult | undefined;
      let cleanupTimeout: NodeJS.Timeout | undefined;
      let timeoutHandle: NodeJS.Timeout | undefined;
      let cancellation: vscode.Disposable | undefined;

      const finish = (result: CommandResult): void => {
        if (finished) return;
        finished = true;
        cancellation?.dispose();
        if (timeoutHandle) clearTimeout(timeoutHandle);
        if (cleanupTimeout) clearTimeout(cleanupTimeout);
        if (!comparison) this.outputChannel.appendLine(result.success
          ? localize("extension.cliCommandSucceeded")
          : localize("extension.cliCommandFailed", { error: String(result.error ?? "") }));
        // Never hand a partial comparison or simulation to an editor consumer.
        resolve(comparison && result.exitCode === -1 ? { ...result, output: "" } : result);
      };

      const abort = (result: CommandResult): void => {
        if (finished || aborting) return;
        aborting = true;
        abortResult = result;
        try {
          terminateSupervisedTree(child, supervisor);
        } catch {
          abortResult = {
            success: false,
            output: stdout,
            error: localize("extension.commandTreeCleanupFailed"),
            exitCode: -1
          };
        }
        cleanupTimeout = setTimeout(() => finish({
          success: false,
          output: stdout,
          error: localize("extension.commandTreeCleanupFailed"),
          exitCode: -1
        }), 2000);
      };

      const supervisor = new SupervisorControl(child, () => capturedBytes, () => {
        abort({
          success: false,
          output: stdout,
          error: localize("extension.cliLaunchFailed"),
          exitCode: -1
        });
      });

      cancellation = comparison?.onCancellationRequested(() => {
        abort({ success: false, output: "", exitCode: -1 });
      });
      timeoutHandle = setTimeout(() => abort({
        success: false,
        output: stdout,
        error: localize("extension.commandTimedOut", {
          timeout: String(this.config.timeout)
        }),
        exitCode: -1
      }), this.config.timeout);

      const captureChunk = (stream: "stdout" | "stderr", chunk: Buffer | string): void => {
        if (finished || aborting) return;
        const bytes = Buffer.isBuffer(chunk) ? chunk.byteLength : Buffer.byteLength(chunk, "utf8");
        if (capturedBytes + bytes > MAX_CLI_OUTPUT_BYTES) {
          abort({
            success: false,
            output: stdout,
            error: localize("extension.commandOutputLimit", {
              limit: String(MAX_CLI_OUTPUT_BYTES)
            }),
            exitCode: -1
          });
          return;
        }
        capturedBytes += bytes;
        const text = Buffer.isBuffer(chunk) ? chunk.toString("utf8") : chunk;
        if (stream === "stdout") stdout += text;
        else stderr += text;
        supervisor.tryRelease();
      };
      child.stdout?.on("data", chunk => captureChunk("stdout", chunk));
      child.stderr?.on("data", chunk => captureChunk("stderr", chunk));
      child.on("error", () => {
        finish({
          success: false,
          output: stdout,
          error: localize("extension.cliLaunchFailed"),
          exitCode: -1
        });
      });
      child.on("close", code => {
        if (aborting) {
          finish(abortResult ?? {
            success: false,
            output: stdout,
            error: localize("extension.commandTreeCleanupFailed"),
            exitCode: -1
          });
          return;
        }
        // Structured requests require one clean reply and a matching outer exit.
        if (supervisor.failure || !supervisor.completion
          || (comparison && (code !== supervisor.completion.code
            || capturedBytes !== supervisor.completion.bytes || stderr.length !== 0))) {
          finish({
            success: false,
            output: stdout,
            error: localize("extension.cliLaunchFailed"),
            exitCode: -1
          });
          return;
        }
        const exitCode = supervisor.completion.code;
        const success = exitCode === 0;
        finish({
          success,
          output: stdout,
          error: success
            ? undefined
            : stderr || stdout || localize("extension.commandExitCode", { code: String(exitCode) }),
          exitCode: code === null ? -1 : exitCode
        });
      });
      if (child.stdin) {
        if (input) child.stdin.write(input);
        child.stdin.end();
      }
    });
  }
  private registerCommands(): void {
    // A context key affects discovery only; it cannot authorize activation.
    const released = typeof __SONA_MULTIVERSE_RELEASE__ !== "undefined" && __SONA_MULTIVERSE_RELEASE__;
    if (released || this.context.extensionMode === vscode.ExtensionMode.Development
      || this.context.extensionMode === vscode.ExtensionMode.Test) {
      const { MultiverseController } = require("./multiverseController") as typeof import("./multiverseController");
      const multiverse = new MultiverseController(
        (args, token) => this.runSonaCommand(args, undefined, token), MAX_CLI_OUTPUT_BYTES, this.config.timeout
      );
      this.context.subscriptions.push(
        multiverse,
        vscode.commands.registerCommand("sona.multiverse.run", () => multiverse.run()),
        { dispose: () => { void vscode.commands.executeCommand("setContext", "sona.multiverseAvailable", false); } }
      );
      void vscode.commands.executeCommand("setContext", "sona.multiverseAvailable", true);
    }
    this.context.subscriptions.push(
      vscode.commands.registerCommand("sona.welcome", () => this.showWelcome()),
      vscode.commands.registerCommand("sona.setup.azure", () => this.setupAzure()),
      vscode.commands.registerCommand("sona.setup.manual", () => this.setupManual()),
      vscode.commands.registerCommand("sona.selectUserProfile", () => this.selectDisplayPreference()),
      vscode.commands.registerCommand("sona.run", () => this.runCurrentFile()),
      vscode.commands.registerCommand(
        "sona.proofMode.compareReceipts",
        candidate => this.compareReceipts(candidate)
      ),
      vscode.commands.registerCommand("sona.proofMode.run", () => this.runWithProofMode()),
      vscode.commands.registerCommand(
        "sona.proofMode.verifyReceipt",
        candidate => this.verifyProofModeReceipt(candidate)
      ),
      vscode.commands.registerCommand(
        "sona.proofMode.inspectReceipt",
        candidate => this.inspectProofModeReceipt(candidate)
      ),
      vscode.commands.registerCommand(
        "sona.proofMode.openReceipt",
        candidate => this.openProofModeReceipt(candidate)
      ),
      vscode.commands.registerCommand("sona.proofMode.refresh", () => this.refreshProofModeReceipt()),
      vscode.commands.registerCommand("sona.runtime.refresh", () => this.runtimeView.refresh()),
      vscode.commands.registerCommand(
        "sona.proofMode.explainWithGuardian",
        candidate => this.explainProofModeWithGuardian(candidate)
      ),
      vscode.commands.registerCommand("sona.transpile", () => this.transpileCurrentFile()),
      vscode.commands.registerCommand("sona.repl", () => this.startRepl()),
      vscode.commands.registerCommand("sona.check", () => this.checkCurrentFile()),
      vscode.commands.registerCommand("sona.format", () => this.formatCurrentFile()),
      vscode.commands.registerCommand("sona.explain", () => this.explainSelection()),
      vscode.commands.registerCommand("sona.suggest", () => this.getSuggestions()),
      vscode.commands.registerCommand("sona.profile", () => this.profileCurrentFile()),
      vscode.commands.registerCommand("sona.benchmark", () => this.benchmarkCurrentFile()),
      vscode.commands.registerCommand("sona.info", () => this.showInfo()),
      vscode.commands.registerCommand("sona.help", () => this.showHelp()),
      vscode.commands.registerCommand("sona.checkAIConnection", () => this.checkAIConnection()),
      vscode.commands.registerCommand("sona.aiPlanSelection", () => this.planSelection()),
      vscode.commands.registerCommand("sona.aiReviewSelection", () => this.reviewSelection())
    );
  }

  private registerRuntimeDiagnosticInvalidation(): void {
    this.context.subscriptions.push(
      vscode.workspace.onDidChangeTextDocument(event => {
        this.runtimeDiagnosticCollection.delete(event.document.uri);
      }),
      vscode.workspace.onDidCloseTextDocument(document => {
        this.runtimeDiagnosticCollection.delete(document.uri);
      })
    );
  }

  private activeSavedFile(requiredLanguage?: string): vscode.TextDocument | undefined {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showErrorMessage(localize("extension.openFileFirst"));
      return undefined;
    }
    if (requiredLanguage && editor.document.languageId !== requiredLanguage) {
      vscode.window.showErrorMessage(localize("extension.openSonaFile", { extension: requiredLanguage }));
      return undefined;
    }
    if (editor.document.isUntitled) {
      vscode.window.showErrorMessage(localize("extension.saveFileFirst"));
      return undefined;
    }
    return editor.document;
  }

  private async resolveWorkspaceRoot(): Promise<string | undefined> {
    const active = vscode.window.activeTextEditor?.document;
    if (active) {
      const activeFolder = vscode.workspace.getWorkspaceFolder(active.uri);
      if (activeFolder) {
        return activeFolder.uri.fsPath;
      }
      if (active.uri.scheme === "file" && !active.isUntitled) {
        return path.dirname(active.uri.fsPath);
      }
    }
    const firstFolder = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
    if (firstFolder) {
      return firstFolder;
    }
    const picked = await vscode.window.showOpenDialog({
      canSelectFiles: false,
      canSelectFolders: true,
      canSelectMany: false,
      openLabel: localize("setup.useFolder"),
      title: localize("setup.chooseFolderTitle")
    });
    return picked?.[0]?.fsPath;
  }

  private async openWorkspaceEnvFile(workspaceRoot: string): Promise<void> {
    const envUri = vscode.Uri.joinPath(vscode.Uri.file(workspaceRoot), ".env");
    const doc = await vscode.workspace.openTextDocument(envUri);
    await vscode.window.showTextDocument(doc);
  }

  private async promptAzureSetupInput(): Promise<string | undefined> {
    const endpoint = await vscode.window.showInputBox({
      prompt: localize("setup.azureEndpoint"),
      placeHolder: "https://your-resource.openai.azure.com/",
      ignoreFocusOut: true
    });
    if (!endpoint) {
      return undefined;
    }
    const apiKey = await vscode.window.showInputBox({
      prompt: localize("setup.azureApiKey"),
      password: true,
      ignoreFocusOut: true
    });
    if (!apiKey) {
      return undefined;
    }
    const deployment = await vscode.window.showInputBox({
      prompt: localize("setup.azureDeployment"),
      placeHolder: "gpt-4o-mini",
      value: "gpt-4o-mini",
      ignoreFocusOut: true
    });
    return `${endpoint.trim()}\n${apiKey.trim()}\n${(deployment || "gpt-4o-mini").trim()}\n`;
  }

  private async promptManualSetupInput(): Promise<string | undefined> {
    const provider = await vscode.window.showQuickPick(
      [
        {
          label: localize("setup.providerLocal"),
          description: localize("setup.providerLocalDescription"),
          value: "local"
        },
        {
          label: localize("setup.providerAzure"),
          description: localize("setup.providerAzureDescription"),
          value: "azure"
        }
      ],
      { placeHolder: localize("setup.providerPlaceholder"), ignoreFocusOut: true }
    );
    if (!provider) {
      return undefined;
    }
    if (provider.value === "local") {
      const model = await vscode.window.showInputBox({
        prompt: localize("setup.ollamaModel"),
        placeHolder: "qwen2.5-coder:7b",
        ignoreFocusOut: true
      });
      return model === undefined ? undefined : `local\n${model.trim()}\n`;
    }
    return this.promptAzureSetupInput();
  }

  private async setupAzure(): Promise<void> {
    const workspaceRoot = await this.resolveWorkspaceRoot();
    const setupInput = workspaceRoot ? await this.promptAzureSetupInput() : undefined;
    if (!workspaceRoot || !setupInput) {
      return;
    }
    const result = await this.runSonaCommand(["setup", "azure", "--manual", "--workspace", workspaceRoot], setupInput);
    if (result.success) {
      this.outputChannel.show();
      this.outputChannel.appendLine(`\n--- ${localize("setup.outputAzureTitle")} ---`);
      this.outputChannel.appendLine(result.output);
      await this.openWorkspaceEnvFile(workspaceRoot);
      vscode.window.showInformationMessage(localize("setup.completed"));
      return;
    }
    vscode.window.showErrorMessage(
      localize("setup.azureFailed", { error: String(result.error ?? "") })
    );
  }

  private async setupManual(): Promise<void> {
    const workspaceRoot = await this.resolveWorkspaceRoot();
    const setupInput = workspaceRoot ? await this.promptManualSetupInput() : undefined;
    if (!workspaceRoot || !setupInput) {
      return;
    }
    const result = await this.runSonaCommand(["setup", "manual", "--workspace", workspaceRoot], setupInput);
    if (result.success) {
      this.outputChannel.show();
      this.outputChannel.appendLine(`\n--- ${localize("setup.outputManualTitle")} ---`);
      this.outputChannel.appendLine(result.output);
      await this.openWorkspaceEnvFile(workspaceRoot);
      vscode.window.showInformationMessage(localize("setup.completed"));
      return;
    }
    vscode.window.showErrorMessage(
      localize("setup.manualFailed", { error: String(result.error ?? "") })
    );
  }

  private async selectDisplayPreference(): Promise<void> {
    const selected = await vscode.window.showQuickPick(
      [
        {
          label: localize("display.standard"),
          description: localize("display.standardDescription"),
          value: "standard"
        },
        {
          label: localize("display.focused"),
          description: localize("display.focusedDescription"),
          value: "focused"
        },
        {
          label: localize("display.readable"),
          description: localize("display.readableDescription"),
          value: "readable"
        }
      ],
      { placeHolder: localize("display.preferencePlaceholder") }
    );
    if (selected) {
      this.displayPreference = selected.value;
      await this.context.globalState.update("sonaDisplayPreference", this.displayPreference);
      await this.context.globalState.update("sonaUserProfile", undefined);
      vscode.window.showInformationMessage(
        localize("display.preferenceSet", { preference: selected.label })
      );
    }
  }

  private async runCurrentFile(): Promise<void> {
    if (!this.requireTrustedWorkspace("extension.workspaceActionRun")) {
      return;
    }
    const doc = this.activeSavedFile("sona");
    if (!doc) {
      return;
    }
    await doc.save();
    const version = doc.version;
    const text = doc.getText();
    const sourceSha256 = this.normalizedSourceSha256(text);
    const result = await this.runSonaCommand(["run", doc.fileName, "--json"]);
    const packet = this.parseRunPacket(result.output);
    if (!packet) {
      this.runtimeDiagnosticCollection.delete(doc.uri);
      this.showCommandResult(
        localize("extension.runOutputTitle"),
        result,
        localize("extension.runFailurePrefix")
      );
      return;
    }
    this.showRunPacket(packet, result);
    this.publishRuntimeDiagnostics(doc, version, sourceSha256, packet);
    if (!result.success && (!packet.diagnostics || packet.diagnostics.length === 0)) {
      vscode.window.showErrorMessage(localize("extension.runFailed"));
    }
  }

  private requireTrustedWorkspace(action: Parameters<typeof localize>[0]): boolean {
    if (vscode.workspace.isTrusted) {
      return true;
    }
    void vscode.window.showWarningMessage(
      localize("extension.workspaceUntrusted", { action: localize(action) })
    );
    return false;
  }

  private async pickProofModeReceipt(
    candidate: unknown,
    title: string
  ): Promise<vscode.Uri | undefined> {
    if (candidate instanceof vscode.Uri) {
      return candidate;
    }
    if (candidate instanceof ProofModeTreeItem && candidate.resourceUri) {
      return candidate.resourceUri;
    }
    const picked = await vscode.window.showOpenDialog({
      canSelectFiles: true,
      canSelectFolders: false,
      canSelectMany: false,
      title,
      openLabel: title,
      filters: {
        [localize("proofExplorer.receiptFileFilter")]: ["sproof", "json"],
        [localize("proofExplorer.allFilesFilter")]: ["*"]
      }
    });
    return picked?.[0];
  }

  private comparisonTrusted(): boolean {
    return vscode.workspace.isTrusted;
  }

  private async compareReceipts(candidate?: unknown): Promise<void> {
    this.comparison?.cancel();
    const source = new vscode.CancellationTokenSource();
    this.comparison = source;
    const request = Symbol();
    const view = this.proofModeExplorer;
    view.beginComparison(request);
    // Revocation must invalidate the request even if trust is restored
    // before a picker or child returns. VS Code only emits a grant event.
    const monitor = setInterval(() => {
      if (!this.comparisonTrusted() || !view.isComparing(request)) source.cancel();
    }, 100);
    const regrant = vscode.workspace.onDidGrantWorkspaceTrust(() => source.cancel());
    const current = () => view.isComparing(request) && !source.token.isCancellationRequested
      && this.comparisonTrusted();
    const fail = (message: string) => {
      if (!current()) return;
      view.showError(message);
      void this.notifyComparisonError(message);
    };
    try {
      if (!this.requireTrustedWorkspace("proofDiff.title")) return;
      const before = await this.pickProofModeReceipt(candidate, localize("proofDiff.before"));
      if (!before || !current()) return;
      const after = await this.pickProofModeReceipt(undefined, localize("proofDiff.after"));
      if (!after || !current()) return;
      if ([before, after].some(uri => uri.scheme !== "file" || uri.authority
        || !/\.(sproof|json)$/i.test(uri.fsPath))) {
        return fail(localize("proofDiff.failed"));
      }
      await vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification, title: localize("proofDiff.title"), cancellable: true
      }, async (_, token) => {
        const listener = token.onCancellationRequested(() => source.cancel());
        try {
          if (!current() || token.isCancellationRequested) return;
          const version = await this.runSonaCommand(["--version"], undefined, source.token);
          if (!current()) return;
          const parts = /^Sona (0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.exec(version.output.trim());
          if (!version.success || version.exitCode !== 0 || !parts
            || !parts.slice(1).every(n => Number.isSafeInteger(Number(n)))
            || (parts[1] === "0" && Number(parts[2]) < 17)) {
            return fail(localize("proofDiff.upgrade"));
          }
          const result = await this.runSonaCommand(
            ["proof", "diff", "--json", "--", before.fsPath, after.fsPath], undefined, source.token
          );
          if (!current()) return;
          if (result.exitCode === -1) {
            const safeErrors = [
              localize("extension.commandTimedOut", { timeout: String(this.config.timeout) }),
              localize("extension.commandOutputLimit", { limit: String(MAX_CLI_OUTPUT_BYTES) }),
              localize("extension.commandTreeCleanupFailed")
            ];
            return fail(safeErrors.find(error => error === result.error) || localize("proofDiff.failed"));
          }
          if (result.success !== (result.exitCode === 0)) return fail(localize("proofDiff.failed"));
          const report = parseProofDiff(result.output, result.exitCode);
          if (report.status !== "ok") {
            const side = report.side ? localize(report.side === "before" ? "proofDiff.before" : "proofDiff.after") : "";
            const { diagnostic_id, code } = report.diagnostic;
            return fail([localize("proofDiff.failed"), side, diagnostic_id, code].filter(Boolean).join(" · "));
          }
          await this.revealProofModeExplorer();
          if (current()) view.endComparison(request, report);
        } finally {
          listener.dispose();
        }
      });
    } catch {
      fail(localize("proofDiff.failed"));
    } finally {
      clearInterval(monitor);
      regrant.dispose();
      view.endComparison(request);
      if (this.comparison === source) this.comparison = undefined;
      source.dispose();
    }
  }

  private notifyComparisonError(message: string): void {
    void vscode.window.showErrorMessage(message);
  }

  private async revealProofModeExplorer(): Promise<void> {
    await vscode.commands.executeCommand(`${ProofModeExplorerProvider.viewType}.focus`);
  }

  private appendProofModeOutput(title: string, result: CommandResult): void {
    this.outputChannel.appendLine(`\n--- ${title} ---`);
    if (result.output.trim()) {
      this.outputChannel.appendLine(result.output.trimEnd());
    }
    if (result.error && result.error !== result.output) {
      this.outputChannel.appendLine(result.error.trimEnd());
    }
  }

  private showProofModeModel(
    receipt: vscode.Uri,
    model: ProofModeModel,
    programLabel?: string
  ): void {
    this.proofModeExplorer.showReceipt(receipt, model, programLabel);
    void this.revealProofModeExplorer();
  }

  private async inspectProofModeReceiptPath(
    receipt: vscode.Uri,
    programLabel?: string,
    announce = true
  ): Promise<ProofModeModel> {
    const result = await this.runSonaCommand([
      "proof",
      "inspect",
      receipt.fsPath,
      "--json"
    ]);
    this.appendProofModeOutput(localize("proofExplorer.outputInspection"), result);
    const model = parseProofModeCliOutput(result.output);
    this.showProofModeModel(receipt, model, programLabel);

    if (!announce) {
      return model;
    }
    if (model.state === "valid") {
      void vscode.window.showInformationMessage(localize("proofExplorer.notifyReceiptValid"));
    } else if (model.state === "invalid") {
      void vscode.window.showWarningMessage(
        localize("proofExplorer.notifyReceiptInvalid", {
          id: model.diagnosticId || "Proof Mode verifier"
        })
      );
    } else {
      void vscode.window.showErrorMessage(
        localize("proofExplorer.notifyInspectionUnavailable")
      );
    }
    return model;
  }

  private async runWithProofMode(): Promise<void> {
    if (!this.requireTrustedWorkspace("extension.workspaceActionProof")) {
      return;
    }
    const document = this.activeSavedFile("sona");
    if (!document) {
      return;
    }
    await document.save();

    const parsed = path.parse(document.fileName);
    const receipt = await vscode.window.showSaveDialog({
      title: localize("proofExplorer.saveReceiptTitle"),
      saveLabel: localize("proofExplorer.createReceiptLabel"),
      defaultUri: vscode.Uri.file(path.join(parsed.dir, `${parsed.name}.sproof`)),
      filters: { [localize("proofExplorer.receiptFileFilter")]: ["sproof"] }
    });
    if (!receipt) {
      return;
    }
    if (fs.existsSync(receipt.fsPath)) {
      void vscode.window.showWarningMessage(
        localize("proofExplorer.receiptAlreadyExists")
      );
      return;
    }

    const programLabel = path.basename(document.fileName);
    this.proofModeExplorer.showRunning(programLabel);
    await this.revealProofModeExplorer();
    const result = await this.runSonaCommand([
      "proof",
      document.fileName,
      "--receipt",
      receipt.fsPath,
      "--engine",
      "native",
      "--summary"
    ]);
    this.appendProofModeOutput(localize("proofExplorer.outputRun"), result);
    if (!result.success) {
      this.proofModeExplorer.showError(localize("proofExplorer.nativeExecutionFailed"));
      void vscode.window.showErrorMessage(
        localize("proofExplorer.executionFailedOpenOutput")
      );
      return;
    }

    const model = await this.inspectProofModeReceiptPath(receipt, programLabel, false);
    if (model.state === "valid") {
      void vscode.window.showInformationMessage(
        localize("proofExplorer.executionCompleted", { program: programLabel })
      );
    } else {
      void vscode.window.showWarningMessage(
        localize("proofExplorer.executionCompletedUnverified")
      );
    }
  }

  private async verifyProofModeReceipt(candidate?: unknown): Promise<void> {
    const receipt = await this.pickProofModeReceipt(
      candidate,
      localize("proofExplorer.chooseVerifyReceipt")
    );
    if (!receipt) {
      return;
    }
    const result = await this.runSonaCommand([
      "proof",
      "verify",
      receipt.fsPath,
      "--json"
    ]);
    this.appendProofModeOutput(localize("proofExplorer.outputVerification"), result);
    const model = parseProofModeCliOutput(result.output);
    this.showProofModeModel(receipt, model);
    if (model.state === "valid") {
      void vscode.window.showInformationMessage(localize("proofExplorer.notifyReceiptVerified"));
    } else if (model.state === "invalid") {
      void vscode.window.showWarningMessage(
        localize("proofExplorer.notifyReceiptVerificationFailed", {
          id: model.diagnosticId || "Proof Mode verifier"
        })
      );
    } else {
      void vscode.window.showErrorMessage(
        localize("proofExplorer.notifyVerificationOutputUnavailable")
      );
    }
  }

  private async inspectProofModeReceipt(candidate?: unknown): Promise<void> {
    const receipt = await this.pickProofModeReceipt(
      candidate,
      localize("proofExplorer.chooseInspectReceipt")
    );
    if (receipt) {
      await this.inspectProofModeReceiptPath(receipt);
    }
  }

  private async openProofModeReceipt(candidate?: unknown): Promise<void> {
    const receipt = candidate
      ? await this.pickProofModeReceipt(candidate, localize("proofExplorer.chooseOpenReceipt"))
      : this.proofModeExplorer.getCurrentReceipt()
        || await this.pickProofModeReceipt(undefined, localize("proofExplorer.chooseOpenReceipt"));
    if (!receipt) {
      return;
    }
    try {
      const document = await vscode.workspace.openTextDocument(receipt);
      await vscode.window.showTextDocument(document, { preview: true });
    } catch {
      void vscode.window.showErrorMessage(localize("proofExplorer.notifyOpenReceiptUnavailable"));
    }
  }

  private async refreshProofModeReceipt(): Promise<void> {
    const receipt = this.proofModeExplorer.getCurrentReceipt();
    if (receipt) {
      await this.inspectProofModeReceiptPath(receipt, undefined, false);
      return;
    }
    await this.inspectProofModeReceipt();
  }

  private async explainProofModeWithGuardian(candidate?: unknown): Promise<void> {
    if (!this.requireTrustedWorkspace("extension.workspaceActionGuardian")) {
      return;
    }
    const receipt = candidate
      ? await this.pickProofModeReceipt(candidate, localize("proofExplorer.chooseGuardianReceipt"))
      : this.proofModeExplorer.getCurrentReceipt()
        || await this.pickProofModeReceipt(undefined, localize("proofExplorer.chooseGuardianReceipt"));
    if (!receipt) {
      return;
    }
    const workspaceFolder = vscode.workspace.getWorkspaceFolder(receipt);
    const projectRoot = workspaceFolder?.uri.fsPath
      || this.getCommandCwd()
      || path.dirname(receipt.fsPath);
    const result = await this.runSonaCommand([
      "guardian",
      "proof",
      "review",
      "--project-root",
      projectRoot,
      "--receipt",
      receipt.fsPath
    ]);
    this.appendProofModeOutput(localize("proofExplorer.outputGuardianExplanation"), result);
    this.outputChannel.show(true);
    if (result.success) {
      void vscode.window.showInformationMessage(
        localize("proofExplorer.notifyGuardianExplainSuccess")
      );
    } else {
      void vscode.window.showWarningMessage(
        localize("proofExplorer.notifyGuardianExplainUnavailable")
      );
    }
  }

  private async transpileCurrentFile(): Promise<void> {
    const doc = this.activeSavedFile("sona");
    if (!doc) {
      return;
    }
    await doc.save();
    const outputPath = doc.fileName.replace(/\.sona$/i, ".py");
    const result = await this.runSonaCommand(["transpile", doc.fileName, outputPath]);
    if (result.success) {
      vscode.window.showInformationMessage(localize("extension.transpiledTo", { path: outputPath }));
      const outDoc = await vscode.workspace.openTextDocument(outputPath);
      await vscode.window.showTextDocument(outDoc);
      return;
    }
    vscode.window.showErrorMessage(
      localize("extension.transpilationFailed", { error: String(result.error ?? "") })
    );
  }

  private startRepl(): void {
    if (!this.terminal || this.terminal.exitStatus) {
      this.terminal = vscode.window.createTerminal({
        name: "Sona REPL",
        shellPath: this.config.pythonPath,
        shellArgs: ["-m", "sona", "repl"]
      });
    }
    this.terminal.show();
  }

  private async checkCurrentFile(): Promise<void> {
    const doc = this.activeSavedFile("sona");
    if (!doc) {
      return;
    }
    await doc.save();
    const result = await this.runSonaCommand(["check", doc.fileName]);
    if (result.success) {
      vscode.window.showInformationMessage(localize("extension.syntaxCheckPassed"));
      return;
    }
    vscode.window.showErrorMessage(
      localize("extension.syntaxErrorsFound", { error: String(result.error ?? "") })
    );
  }

  private async formatCurrentFile(): Promise<void> {
    const doc = this.activeSavedFile("sona");
    if (!doc) {
      return;
    }
    await doc.save();
    const result = await this.runSonaCommand(["format", doc.fileName]);
    if (result.success) {
      vscode.window.showInformationMessage(localize("extension.fileFormatted"));
      await vscode.commands.executeCommand("workbench.action.files.revert");
      return;
    }
    vscode.window.showErrorMessage(
      localize("extension.formattingFailed", { error: String(result.error ?? "") })
    );
  }

  private async runDeveloperTask(taskType: TaskType, instruction: string, selectedText?: string): Promise<CommandResult> {
    const doc = vscode.window.activeTextEditor?.document;
    const request = {
      schema_version: 1,
      task_type: taskType,
      instruction,
      target_files: doc && !doc.isUntitled ? [doc.fileName] : [],
      context: {
        active_file: doc && !doc.isUntitled ? doc.fileName : undefined,
        selected_text: selectedText,
        origin: "vscode"
      }
    };
    return this.runSonaCommand(["ai", "task", "--request", "-", "--format", "json"], JSON.stringify(request));
  }

  private async explainSelection(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.selection.isEmpty) {
      vscode.window.showErrorMessage(localize("extension.selectCodeToExplain"));
      return;
    }
    if (editor.document.isUntitled) {
      vscode.window.showErrorMessage(localize("extension.saveBeforeExplain"));
      return;
    }
    await editor.document.save();
    const selectedText = editor.document.getText(editor.selection);
    const result = await this.runDeveloperTask("explain", "Explain the selected developer code.", selectedText);
    if (result.success) {
      this.showHtmlPanel(
        localize("extension.codeExplanationTitle"),
        this.getExplanationHtml(selectedText, result.output)
      );
      return;
    }
    vscode.window.showErrorMessage(
      localize("extension.explanationFailed", { error: String(result.error ?? "") })
    );
  }

  private async getSuggestions(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.document.isUntitled) {
      vscode.window.showErrorMessage(localize("extension.saveBeforeSuggestions"));
      return;
    }
    await editor.document.save();
    const prompt = await vscode.window.showInputBox({
      placeHolder: localize("extension.suggestionTaskPlaceholder"),
      prompt: localize("extension.suggestionTaskPrompt")
    });
    if (!prompt) {
      return;
    }
    const result = await this.runDeveloperTask("suggest", prompt);
    if (result.success) {
      this.showHtmlPanel(
        localize("extension.suggestionsTitle"),
        this.getSuggestionsHtml(prompt, result.output)
      );
      return;
    }
    vscode.window.showErrorMessage(
      localize("extension.suggestionsFailed", { error: String(result.error ?? "") })
    );
  }

  private async planSelection(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.selection.isEmpty) {
      vscode.window.showErrorMessage(localize("extension.planSelectionRequired"));
      return;
    }
    const text = editor.document.getText(editor.selection).slice(0, 4000);
    const result = await this.runDeveloperTask("suggest", "Create a development plan for the selected code.", text);
    this.showJsonResult(localize("extension.planTitle"), result);
  }

  private async reviewSelection(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.selection.isEmpty) {
      vscode.window.showErrorMessage(localize("extension.reviewSelectionRequired"));
      return;
    }
    const text = editor.document.getText(editor.selection).slice(0, 6000);
    const result = await this.runDeveloperTask("review", "Review the selected developer code.", text);
    this.showJsonResult(localize("extension.reviewTitle"), result);
  }

  private async profileCurrentFile(): Promise<void> {
    const doc = this.activeSavedFile("sona");
    if (!doc) {
      return;
    }
    await doc.save();
    this.showCommandResult(
      localize("extension.profileTitle"),
      await this.runSonaCommand(["profile", doc.fileName]),
      localize("extension.profileFailed")
    );
  }

  private async benchmarkCurrentFile(): Promise<void> {
    const doc = this.activeSavedFile("sona");
    if (!doc) {
      return;
    }
    await doc.save();
    this.showCommandResult(
      localize("extension.benchmarkTitle"),
      await this.runSonaCommand(["benchmark", doc.fileName]),
      localize("extension.benchmarkFailed")
    );
  }

  private async showInfo(): Promise<void> {
    const result = await this.runSonaCommand(["info"]);
    if (result.success) {
      vscode.window.showInformationMessage(result.output, { modal: false });
      this.showCommandResult(
        localize("extension.systemInfoTitle"),
        result,
        localize("extension.systemInfoFailed")
      );
      return;
    }
    vscode.window.showErrorMessage(
      localize("extension.systemInfoFailed") + `: ${String(result.error ?? "")}`
    );
  }

  private async showHelp(): Promise<void> {
    this.showCommandResult(
      localize("extension.helpTitle"),
      await this.runSonaCommand(["--help"]),
      localize("extension.helpFailed")
    );
  }

  private async checkAIConnection(): Promise<void> {
    const result = await this.runSonaCommand(["model", "health"]);
    if (result.success) {
      vscode.window.showInformationMessage(localize("setup.registryReachable"));
      return;
    }
    const choice = await vscode.window.showWarningMessage(
      localize("setup.registryCheckFailed"),
      localize("setup.actionAzure"),
      localize("setup.actionManual"),
      localize("setup.actionHelp")
    );
    if (choice === localize("setup.actionAzure")) {
      await this.setupAzure();
    } else if (choice === localize("setup.actionManual")) {
      await this.setupManual();
    } else if (choice === localize("setup.actionHelp")) {
      await this.showHelp();
    }
  }

  private showCommandResult(title: string, result: CommandResult, failurePrefix: string): void {
    if (result.success) {
      this.outputChannel.show();
      this.outputChannel.appendLine(`\n--- ${title} ---`);
      this.outputChannel.appendLine(result.output);
      return;
    }
      vscode.window.showErrorMessage(`${failurePrefix}: ${result.error}`);
  }

  private parseRunPacket(output: string): RunPacket | undefined {
    try {
      const packet = JSON.parse(output);
      if (packet?.schema_version === 1 && packet.command === "run") {
        return packet;
      }
    } catch {
      return undefined;
    }
    return undefined;
  }

  private normalizedSourceSha256(text: string): string {
    const normalized = text.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
    return `sha256:${createHash("sha256").update(normalized, "utf8").digest("hex")}`;
  }

  private showRunPacket(packet: RunPacket, result: CommandResult): void {
    this.outputChannel.show();
    this.outputChannel.appendLine(`\n--- ${localize("extension.runOutputTitle")} ---`);
    const stdout = packet.streams?.stdout || "";
    const stderr = packet.streams?.stderr || "";
    if (stdout) {
      this.outputChannel.append(stdout);
      if (!stdout.endsWith("\n")) {
        this.outputChannel.appendLine("");
      }
    }
    if (stderr) {
      this.outputChannel.append(stderr);
      if (!stderr.endsWith("\n")) {
        this.outputChannel.appendLine("");
      }
    }
    if (packet.truncated?.stdout || packet.truncated?.stderr) {
      this.outputChannel.appendLine(localize("extension.runTruncatedWarning"));
    }
    if (packet.source_mapping && packet.source_mapping !== "original") {
      this.outputChannel.appendLine(localize("extension.runTransformedSourceWarning"));
    }
    if (!result.success && !stderr && !stdout) {
      this.outputChannel.appendLine(result.error || localize("extension.commandExitCode", {
        code: result.exitCode
      }));
    }
  }

  private publishRuntimeDiagnostics(
    document: vscode.TextDocument,
    version: number,
    sourceSha256: string,
    packet: RunPacket
  ): void {
    if (packet.source_mapping !== "original" || packet.source_sha256 !== sourceSha256 || document.version !== version) {
      this.runtimeDiagnosticCollection.delete(document.uri);
      return;
    }
    const diagnostics = Array.isArray(packet.diagnostics)
      ? packet.diagnostics.map(item => this.runtimeDiagnosticFromCanonical(document, item)).filter((item): item is vscode.Diagnostic => !!item)
      : [];
    this.runtimeDiagnosticCollection.set(document.uri, diagnostics);
  }

  private runtimeDiagnosticFromCanonical(document: vscode.TextDocument, item: unknown): vscode.Diagnostic | undefined {
    if (!item || typeof item !== "object") {
      return undefined;
    }
    const diagnostic = item as any;
    const startLine = Number(diagnostic.start_line);
    const startColumn = Number(diagnostic.start_column);
    const endLine = Number(diagnostic.end_line || diagnostic.start_line);
    const endColumn = Number(diagnostic.end_column || diagnostic.start_column);
    if (![startLine, startColumn, endLine, endColumn].every(Number.isInteger)) {
      return undefined;
    }
    try {
      const range = new vscode.Range(
        this.positionFromCanonical(document, startLine, startColumn),
        this.positionFromCanonical(document, endLine, endColumn)
      );
      const message = typeof diagnostic.message === "string" ? diagnostic.message : "Sona runtime diagnostic.";
      const rendered = new vscode.Diagnostic(range, message, this.diagnosticSeverity(diagnostic.severity));
      rendered.source = "sona";
      const identifier = typeof diagnostic.diagnostic_id === "string" ? diagnostic.diagnostic_id : "SONA-RUNTIME";
      rendered.code = identifier;
      (rendered as any).data = diagnostic;
      return rendered;
    } catch {
      return undefined;
    }
  }

  private positionFromCanonical(document: vscode.TextDocument, lineNumber: number, column: number): vscode.Position {
    if (lineNumber < 1 || lineNumber > document.lineCount || column < 1) {
      throw new Error("Runtime diagnostic range is outside the document.");
    }
    const line = document.lineAt(lineNumber - 1).text;
    const prefix = Array.from(line).slice(0, column - 1).join("");
    if (column > Array.from(line).length + 1) {
      throw new Error("Runtime diagnostic column is outside the line.");
    }
    return new vscode.Position(lineNumber - 1, prefix.length);
  }

  private diagnosticSeverity(value: unknown): vscode.DiagnosticSeverity {
    switch (value) {
      case "warning":
        return vscode.DiagnosticSeverity.Warning;
      case "info":
        return vscode.DiagnosticSeverity.Information;
      case "hint":
        return vscode.DiagnosticSeverity.Hint;
      default:
        return vscode.DiagnosticSeverity.Error;
    }
  }

  private showJsonResult(title: string, result: CommandResult): void {
    if (!result.success) {
      vscode.window.showErrorMessage(
        localize("extension.commandFailed", { title, error: String(result.error ?? "") })
      );
      return;
    }
    let body = result.output.trim();
    if (!body.startsWith("{") && !body.startsWith("[")) {
      body = JSON.stringify({ raw: body }, null, 2);
    }
    this.showHtmlPanel(title, `<html><body><pre>${this.escapeHtml(body)}</pre></body></html>`);
  }

  private showHtmlPanel(title: string, html: string): void {
    const panel = vscode.window.createWebviewPanel("sonaResult", title, vscode.ViewColumn.Beside, {
      enableScripts: false
    });
    panel.webview.html = html;
  }

  private showWelcome(): void {
    const panel = vscode.window.createWebviewPanel(
      "sonaWelcome",
      localize("welcome.title"),
      vscode.ViewColumn.One,
      {
      enableScripts: true
      }
    );
    panel.webview.html = this.getWelcomeHtml();
    panel.webview.onDidReceiveMessage(async message => {
      if (message.command === "setupAzure") {
        await this.setupAzure();
      } else if (message.command === "setupManual") {
        await this.setupManual();
      } else if (message.command === "selectProfile") {
        await this.selectDisplayPreference();
      }
    }, undefined, this.context.subscriptions);
  }

  private escapeHtml(value: string): string {
    return value
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  private getWelcomeHtml(): string {
    return `<!DOCTYPE html>
<html>
<body>
  <h1>${this.escapeHtml(localize("welcome.title"))}</h1>
  <p>${this.escapeHtml(localize("welcome.description"))}</p>
  <button onclick="vscode.postMessage({command: 'setupAzure'})">${this.escapeHtml(localize("welcome.setupAzure"))}</button>
  <button onclick="vscode.postMessage({command: 'setupManual'})">${this.escapeHtml(localize("welcome.setupManual"))}</button>
  <button onclick="vscode.postMessage({command: 'selectProfile'})">${this.escapeHtml(localize("welcome.displayPreference"))}</button>
  <script>const vscode = acquireVsCodeApi();</script>
</body>
</html>`;
  }

  private getExplanationHtml(code: string, explanation: string): string {
    return `<!DOCTYPE html>
<html>
<body>
  <h2>${this.escapeHtml(localize("extension.codeExplanationTitle"))}</h2>
  <h3>${this.escapeHtml(localize("extension.selectedCode"))}</h3>
  <pre>${this.escapeHtml(code)}</pre>
  <h3>${this.escapeHtml(localize("extension.explanation"))}</h3>
  <pre>${this.escapeHtml(explanation)}</pre>
</body>
</html>`;
  }

  private getSuggestionsHtml(prompt: string, suggestions: string): string {
    return `<!DOCTYPE html>
<html>
<body>
  <h2>${this.escapeHtml(localize("extension.suggestionsTitle"))}</h2>
  <h3>${this.escapeHtml(localize("extension.yourRequest"))}</h3>
  <p>${this.escapeHtml(prompt)}</p>
  <h3>${this.escapeHtml(localize("extension.suggestedResult"))}</h3>
  <pre>${this.escapeHtml(suggestions)}</pre>
</body>
</html>`;
  }

  dispose(): void {
    this.comparison?.cancel();
    this.statusBarItem.dispose();
    this.outputChannel.dispose();
    this.runtimeDiagnosticCollection.dispose();
    this.terminal?.dispose();
  }
}

export function activate(context: vscode.ExtensionContext): void {
  const sonaIntegration = new SonaCliIntegration(context);
  context.subscriptions.push({ dispose: () => sonaIntegration.dispose() });
}

export function deactivate(): void {
  // Cleanup is handled by registered disposables.
}
