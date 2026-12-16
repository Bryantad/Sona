import * as fs from "fs";
import * as path from "path";
import * as vscode from "vscode";

function explicitConfigurationValue(
  configuration: vscode.WorkspaceConfiguration,
  key: string,
  workspaceTrusted: boolean
): string | undefined {
  const inspected = configuration.inspect<string>(key);
  return (workspaceTrusted ? inspected?.workspaceFolderValue ?? inspected?.workspaceValue : undefined)
    ?? inspected?.globalValue;
}

export function resolveSonaPythonPath(resource?: vscode.Uri): string {
  const configuration = vscode.workspace.getConfiguration("sona", resource);
  const workspaceTrusted = vscode.workspace.isTrusted;
  const configured = explicitConfigurationValue(configuration, "cli.pythonPath", workspaceTrusted)
    || explicitConfigurationValue(configuration, "pythonPath", workspaceTrusted);
  if (configured?.trim()) {
    return configured.trim();
  }

  const workspace = workspaceTrusted
    ? resource
      ? vscode.workspace.getWorkspaceFolder(resource)?.uri.fsPath
      : vscode.workspace.workspaceFolders?.[0]?.uri.fsPath
    : undefined;
  if (workspace) {
    const windowsCandidate = path.join(workspace, ".venv", "Scripts", "python.exe");
    const posixCandidate = path.join(workspace, ".venv", "bin", "python");
    if (process.platform === "win32" && fs.existsSync(windowsCandidate)) {
      return windowsCandidate;
    }
    if (process.platform !== "win32" && fs.existsSync(posixCandidate)) {
      return posixCandidate;
    }
  }

  if (!workspaceTrusted) {
    return configuration.inspect<string>("cli.pythonPath")?.globalValue?.trim()
      || configuration.inspect<string>("pythonPath")?.globalValue?.trim()
      || "python";
  }
  return configuration.get<string>("cli.pythonPath")?.trim() || "python";
}
