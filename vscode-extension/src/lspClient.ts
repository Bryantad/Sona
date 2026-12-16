import { spawnSync } from "child_process";
import * as vscode from "vscode";
import { LanguageClient } from "vscode-languageclient/node";

import { resolveSonaPythonPath } from "./pythonEnvironment";
import { guardCodeActions, guideOptions } from "./guide";
import { GuideOptions } from "./guideModel";
import { localize } from "./localization";

let client: LanguageClient | undefined;
let started: Promise<void> | undefined;
let outputChannel: vscode.LogOutputChannel | undefined;
let lspStartupBlocked = false;
let lspBlockReason: string | undefined;
let dependencyPromptShown = false;
const MAX_LSP_PREFLIGHT_STREAM_BYTES = 1024 * 1024;

function ensureOutputChannel(): vscode.LogOutputChannel {
  if (!outputChannel) {
    outputChannel = vscode.window.createOutputChannel("Sona LSP", { log: true });
  }
  return outputChannel;
}

function appendOutput(line: string): void {
  ensureOutputChannel().appendLine(line);
}

function showDependencyError(details: string): void {
  if (dependencyPromptShown) {
    return;
  }
  dependencyPromptShown = true;
  // Do not interpolate the configured executable path into a shell command.
  // Workspace settings are untrusted input, and shell quoting is not portable
  // across PowerShell, cmd.exe, and POSIX shells.
  const installCmd = "python -m pip install --upgrade sona-lang";
  const message = localize("lsp.dependencyUnavailable");
  const copyInstallCommand = localize("lsp.copyInstallCommand");
  const openOutput = localize("lsp.openOutput");
  void vscode.window
    .showErrorMessage(message, copyInstallCommand, openOutput)
    .then(choice => {
      if (choice === copyInstallCommand) {
        void vscode.env.clipboard.writeText(installCmd);
        void vscode.window.showInformationMessage(localize("lsp.installCommandCopied"));
        return;
      }
      if (choice === openOutput) {
        ensureOutputChannel().show(true);
      }
    });
  appendOutput(localize("lsp.dependencyCheckFailed", { details }));
  appendOutput(localize("lsp.installWith", { command: installCmd }));
}

function runDependencyPreflight(pythonPath: string): { ok: boolean; reason?: string } {
  try {
    const probe = spawnSync(pythonPath, ["-P", "-c", "import pygls, sona.lsp_server"], {
      encoding: "utf8",
      timeout: 5000,
      maxBuffer: MAX_LSP_PREFLIGHT_STREAM_BYTES,
      windowsHide: true
    });
    if (probe.error) {
      return { ok: false, reason: probe.error.message || String(probe.error) };
    }
    if (typeof probe.status === "number" && probe.status !== 0) {
      const stderr = (probe.stderr || "").trim();
      const stdout = (probe.stdout || "").trim();
      const combined = [stderr, stdout].filter(Boolean).join(" | ");
      return { ok: false, reason: combined || `python exited with status ${probe.status}` };
    }
    return { ok: true };
  } catch (err) {
    return { ok: false, reason: err instanceof Error ? err.message : String(err) };
  }
}

export function startSonaLsp(context: vscode.ExtensionContext): void {
  if (client) {
    return;
  }
  if (lspStartupBlocked) {
    appendOutput(localize("lsp.startSkipped", {
      reason: lspBlockReason || "startup blocked"
    }));
    return;
  }

  const pythonPath = resolveSonaPythonPath();
  ensureOutputChannel();
  appendOutput(localize("lsp.resolvedPythonPath", { path: pythonPath }));
  const preflight = runDependencyPreflight(pythonPath);
  if (!preflight.ok) {
    lspStartupBlocked = true;
    lspBlockReason = preflight.reason;
    showDependencyError(preflight.reason || "missing pygls dependency");
    return;
  }

  appendOutput(localize("lsp.starting", {
    command: `${pythonPath} -P -m sona.lsp_server --stdio`
  }));
  client = new LanguageClient(
    "sona-lsp",
    "Sona Language Server",
    { command: pythonPath, args: ["-P", "-m", "sona.lsp_server", "--stdio"] },
    {
      documentSelector: [{ scheme: "file", language: "sona" }],
      outputChannel: ensureOutputChannel(),
      middleware: {
        async provideCodeActions(document, range, actionContext, token, next) {
          return guardCodeActions(await next(document, range, actionContext, token), document.uri.toString());
        }
      }
    }
  );
  client.onDidChangeState(event => {
    appendOutput(localize("lsp.stateChanged", {
      oldState: String(event.oldState),
      newState: String(event.newState)
    }));
  });
  started = client.start();
  started.then(() => updateGuideOptions(guideOptions(vscode.window.activeTextEditor?.document.uri))).catch(err => {
    lspStartupBlocked = true;
    lspBlockReason = err instanceof Error ? err.message : String(err);
    appendOutput(localize("lsp.startFailed", { reason: lspBlockReason }));
  });
  context.subscriptions.push({
    dispose: () => {
      void stopSonaLsp();
    }
  });
}

export async function requestSonaGuide(context: vscode.ExtensionContext, payload: unknown): Promise<any> {
  startSonaLsp(context);
  if (!client || !started || lspStartupBlocked) throw new Error(localize("lsp.serverUnavailable"));
  await started;
  try { return await client.sendRequest("sona/guide", payload); }
  catch { throw new Error(localize("lsp.guideRequestFailed")); }
}

export async function requestSonaLocalModelEdit(context: vscode.ExtensionContext, payload: unknown): Promise<any> {
  startSonaLsp(context);
  if (!client || !started || lspStartupBlocked) throw new Error(localize("lsp.serverUnavailable"));
  await started;
  try { return await client.sendRequest("sona/guide/local_model_edit", payload); }
  catch { throw new Error(localize("lsp.localInferenceFailed")); }
}

export async function prepareSonaGuideBufferEdit(context: vscode.ExtensionContext, payload: unknown): Promise<any> {
  startSonaLsp(context);
  if (!client || !started || lspStartupBlocked) throw new Error(localize("lsp.serverUnavailable"));
  await started;
  try { return await client.sendRequest("sona/guide/prepare_buffer_edit", payload); }
  catch { throw new Error(localize("lsp.capabilityPreparationFailed")); }
}

export async function consumeSonaGuideBufferEdit(context: vscode.ExtensionContext, payload: unknown): Promise<any> {
  startSonaLsp(context);
  if (!client || !started || lspStartupBlocked) throw new Error(localize("lsp.serverUnavailable"));
  await started;
  try { return await client.sendRequest("sona/guide/consume_buffer_edit", payload); }
  catch { throw new Error(localize("lsp.capabilityConsumptionFailed")); }
}

export async function discardSonaGuideBufferEdit(context: vscode.ExtensionContext, handle: string): Promise<void> {
  try {
    startSonaLsp(context);
    if (!client || !started || lspStartupBlocked) return;
    await started;
    await client.sendRequest("sona/guide/discard_buffer_edit", { schema_version: 1, handle });
  } catch {
    // The capability remains short-lived; cleanup failure must not authorize an edit.
  }
}

export async function updateGuideOptions(options: GuideOptions): Promise<void> {
  if (client?.isRunning()) await client.sendNotification("workspace/didChangeConfiguration", { settings: { sona: { guide: options } } });
}

export async function stopSonaLsp(): Promise<void> {
  if (!client) {
    return;
  }
  const toStop = client;
  client = undefined;
  started = undefined;
  try {
    await toStop.stop();
  } catch (err) {
    appendOutput(localize("lsp.stopFailed", {
      reason: err instanceof Error ? err.message : String(err)
    }));
  }
}
