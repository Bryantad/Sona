import * as vscode from "vscode";
import { localizeForLocale, MessageKey, resolveExtensionLocale, SonaLocale } from "./localizationCore";

export function getExtensionLocale(): SonaLocale {
  const configuration = vscode.workspace.getConfiguration("sona");
  const inspected = configuration.inspect<string>("locale");
  const workspace = inspected?.workspaceFolderValue ?? inspected?.workspaceValue;
  return resolveExtensionLocale(workspace, inspected?.globalValue, vscode.env.language);
}

export function localize(key: MessageKey, values: Record<string, string | number> = {}): string {
  return localizeForLocale(getExtensionLocale(), key, values);
}

export function localizeDisplay(key: MessageKey, values: Record<string, string | number> = {}): string {
  return localizeForLocale(
    resolveExtensionLocale(undefined, undefined, vscode.env.language),
    key,
    values
  );
}
