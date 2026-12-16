import * as path from "path";
import * as vscode from "vscode";

import { ProofDiff } from "./proofDiffModel";
import { ProofModeModel, ValidProofModeModel } from "./proofModeModel";
import { localize } from "./localization";

type ExplorerState =
  | { kind: "comparing"; request: symbol }
  | { kind: "comparison"; report: ProofDiff }
  | { kind: "idle" }
  | { kind: "running"; programLabel: string }
  | {
      kind: "receipt";
      receipt: vscode.Uri;
      programLabel?: string;
      model: ProofModeModel;
    }
  | { kind: "error"; message: string };

export class ProofModeTreeItem extends vscode.TreeItem {
  constructor(
    label: string,
    collapsibleState = vscode.TreeItemCollapsibleState.None,
    public readonly children: ProofModeTreeItem[] = []
  ) {
    super(label, collapsibleState);
  }
}

function statusItem(label: string, description: string, ok: boolean): ProofModeTreeItem {
  const item = new ProofModeTreeItem(label);
  item.description = description;
  item.iconPath = new vscode.ThemeIcon(ok ? "pass-filled" : "error");
  return item;
}

function group(label: string, children: ProofModeTreeItem[]): ProofModeTreeItem {
  const item = new ProofModeTreeItem(
    label,
    vscode.TreeItemCollapsibleState.Expanded,
    children
  );
  item.description = String(children.length);
  return item;
}

function shortHash(value: string): string {
  const prefix = value.startsWith("sha256:") ? "sha256:" : "";
  const digest = prefix ? value.slice(prefix.length) : value;
  return `${prefix}${digest.slice(0, 12)}…`;
}

function identityLabel(label: string): string {
  const localizedKeys: Record<string, Parameters<typeof localize>[0]> = {
    source: "proofExplorer.source",
    "native binary": "proofExplorer.identityNativeBinary",
    container: "proofExplorer.identityContainer",
    stdout: "proofExplorer.identityStdout",
    stderr: "proofExplorer.identityStderr",
    receipt: "proofExplorer.identityReceipt"
  };
  const key = localizedKeys[label];
  return key ? localize(key) : label;
}

function validReceiptItems(
  model: ValidProofModeModel,
  receipt: vscode.Uri,
  programLabel?: string
): ProofModeTreeItem[] {
  const program = new ProofModeTreeItem(programLabel || localize("proofExplorer.programRedacted"));
  program.description = model.programKind === "sbc"
    ? localize("proofExplorer.bytecodeSource")
    : localize("proofExplorer.source");
  program.iconPath = new vscode.ThemeIcon("file-code");

  const execution = statusItem(
    localize("proofExplorer.execution"),
    localize("proofExplorer.executionDetail", {
      status: localize(model.executionStatus === "ok"
        ? "proofExplorer.executionSuccess"
        : "proofExplorer.executionFailed"),
      code: model.exitCode,
      duration: model.durationMs
    }),
    model.executionStatus === "ok"
  );
  if (model.diagnosticId) {
    execution.tooltip = localize("proofExplorer.runtimeDiagnostic", { id: model.diagnosticId });
  }

  const receiptItem = statusItem(
    localize("proofExplorer.receipt"), localize("proofExplorer.verified"), true
  );
  receiptItem.resourceUri = receipt;
  receiptItem.contextValue = "sonaProofReceipt";
  receiptItem.tooltip = `${path.basename(receipt.fsPath)}\n${model.receiptHash}`;
  receiptItem.command = {
    command: "sona.proofMode.openReceipt",
    title: localize("proofExplorer.openReceipt"),
    arguments: [receipt]
  };

  const runtime = new ProofModeTreeItem(localize("proofExplorer.runtime"));
  runtime.description = `${model.engineLabel} · Sona ${model.sonaVersion}`;
  runtime.iconPath = new vscode.ThemeIcon("server-process");
  if (model.sourceRevision) {
    runtime.tooltip = `Build source revision: ${model.sourceRevision}`;
  }

  const python = statusItem(
    localize("proofExplorer.python"),
    model.pythonInvolved
      ? localize("proofExplorer.involved")
      : localize("proofExplorer.notInvolved"),
    !model.pythonInvolved
  );
  const fallback = statusItem(
    localize("proofExplorer.fallback"),
    model.fallbackUsed ? localize("proofExplorer.used") : localize("proofExplorer.notUsed"),
    !model.fallbackUsed
  );
  const guardian = new ProofModeTreeItem(localize("proofExplorer.guardian"));
  guardian.description = model.guardianBound
    ? localize("proofExplorer.bound")
    : localize("proofExplorer.unbound");
  guardian.iconPath = new vscode.ThemeIcon(model.guardianBound ? "shield" : "shield-x");

  const sourceRevision = model.sourceRevision
    ? new ProofModeTreeItem(localize("proofExplorer.sourceRevision"))
    : undefined;
  if (sourceRevision && model.sourceRevision) {
    sourceRevision.description = model.sourceRevision;
    sourceRevision.tooltip = (
      localize("proofExplorer.provenanceCaveat")
    );
    sourceRevision.iconPath = new vscode.ThemeIcon("git-commit");
  }

  const capabilities = model.capabilities.map(capability => {
    const item = new ProofModeTreeItem(capability.label);
    item.description = capability.granted
      ? localize("proofExplorer.granted")
      : localize("proofExplorer.denied");
    item.iconPath = new vscode.ThemeIcon(capability.granted ? "pass-filled" : "circle-slash");
    item.tooltip = `${capability.key}: ${capability.granted ? "granted" : "denied"}`;
    return item;
  });

  const effects = model.effects.length
    ? model.effects.map(effect => {
        const item = new ProofModeTreeItem(effect.effect);
        const count = `${effect.count} ${localize(effect.count === 1
          ? "proofExplorer.observation"
          : "proofExplorer.observations")}`;
        item.description = `${count} · ${effect.outcome}`;
        item.tooltip = effect.support
          ? `${effect.effect}: ${effect.outcome} (${effect.support})`
          : `${effect.effect}: ${effect.outcome}`;
        item.iconPath = new vscode.ThemeIcon(
          effect.outcome === "allowed" ? "eye" : "warning"
        );
        return item;
      })
    : [new ProofModeTreeItem(localize("proofExplorer.noEffects"))];

  const identities = model.identities.map(identity => {
    const item = new ProofModeTreeItem(identityLabel(identity.label));
    item.description = identity.bytes === undefined
      ? shortHash(identity.sha256)
      : `${identity.bytes} B · ${shortHash(identity.sha256)}`;
    item.tooltip = identity.sha256;
    item.iconPath = new vscode.ThemeIcon("fingerprint");
    return item;
  });

  return [
    program,
    execution,
    receiptItem,
    runtime,
    ...(sourceRevision ? [sourceRevision] : []),
    python,
    fallback,
    guardian,
    group(localize("proofExplorer.capabilities"), capabilities),
    group(localize("proofExplorer.observedEffects"), effects),
    group(localize("proofExplorer.evidenceIdentities"), identities)
  ];
}

function comparisonItems(report: ProofDiff): ProofModeTreeItem[] {
  const item = (text: string) => new ProofModeTreeItem(text);
  const before = localize("proofDiff.before");
  const after = localize("proofDiff.after");
  const pair = (a: string | number, b: string | number) => `${before}: ${a} → ${after}: ${b}`;
  const items = [item(localize(report.changed ? "proofDiff.changed" : "proofDiff.same"))];
  const execution = (s: ProofDiff["before"]) => `${s.execution_status} (${s.exit_code})`;
  items.push(item(pair(execution(report.before), execution(report.after))));
  for (const [label, side] of [[before, report.before], [after, report.after]] as const) {
    const receipt = item(`${label}: ${shortHash(side.receipt_hash)}`);
    receipt.tooltip = side.receipt_hash;
    items.push(receipt);
  }
  const streams = [report.output.stdout_changed && "stdout", report.output.stderr_changed && "stderr"].filter(Boolean);
  items.push(item(streams.length ? localize("proofDiff.streams", { streams: streams.join(", ") })
    : localize("proofDiff.sameOutput")));
  if (report.context_changed) {
    items.push(item(localize("proofDiff.context", { fields: report.context_changes.join(", ") })));
  }
  if (report.capabilities.length) {
    const grant = (value: boolean) => localize(value ? "proofExplorer.granted" : "proofExplorer.denied");
    items.push(group(localize("proofExplorer.capabilities"), report.capabilities.map(row =>
      item(`${row.name} · ${pair(grant(row.before), grant(row.after))}`))));
  }
  const e = report.effects;
  if (e.first_difference !== null) {
    items.push(item(localize("proofDiff.first", { index: e.first_difference })));
    if (e.order_only) items.push(item(localize("proofDiff.order")));
    if (e.unclassified_counts_changed) items.push(item(localize("proofDiff.unknown")));
    if (e.deltas.length) {
      items.push(group(localize("proofExplorer.observedEffects"), e.deltas.map(row => {
        const label = [row.effect, row.operation, row.outcome, row.support].filter(Boolean).join(" · ");
        return item(`${label} · ${pair(row.before, row.after)} (${row.delta > 0 ? "+" : ""}${row.delta})`);
      })));
    }
  }
  items.push(item(localize("proofDiff.limits")));
  const flags = report.limitations.filter(flag =>
    ["binary_identity_missing", "source_revision_missing", "unclassified_effects"].includes(flag));
  if (flags.length) items.push(item(localize("proofDiff.coverage", { flags: flags.join(", ") })));
  return items;
}

export class ProofModeExplorerProvider implements vscode.TreeDataProvider<ProofModeTreeItem> {
  public static readonly viewType = "sona.proofModeExplorer";

  private readonly changed = new vscode.EventEmitter<ProofModeTreeItem | undefined>();
  private state: ExplorerState = { kind: "idle" };

  public readonly onDidChangeTreeData = this.changed.event;

  getTreeItem(element: ProofModeTreeItem): vscode.TreeItem {
    return element;
  }

  getChildren(element?: ProofModeTreeItem): ProofModeTreeItem[] {
    if (element) {
      return element.children;
    }
    if (this.state.kind === "comparing") return [];
    if (this.state.kind === "comparison") return comparisonItems(this.state.report);
    if (this.state.kind === "running") {
      const item = new ProofModeTreeItem(localize("proofExplorer.running", {
        program: this.state.programLabel
      }));
      item.description = localize("runtime.proofMode");
      item.iconPath = new vscode.ThemeIcon("loading~spin");
      return [item];
    }
    if (this.state.kind === "error") {
      const item = statusItem(
        localize("proofExplorer.command"), localize("proofExplorer.failed"), false
      );
      item.tooltip = this.state.message;
      return [item];
    }
    if (this.state.kind === "receipt") {
      const { model, receipt, programLabel } = this.state;
      if (model.state === "valid") {
        return validReceiptItems(model, receipt, programLabel);
      }
      const receiptItem = statusItem(
        localize("proofExplorer.receipt"),
        localize(model.state === "invalid"
          ? "proofExplorer.invalid"
          : "proofExplorer.unavailable"),
        false
      );
      receiptItem.resourceUri = receipt;
      receiptItem.contextValue = "sonaProofReceipt";
      receiptItem.command = {
        command: "sona.proofMode.openReceipt",
        title: localize("proofExplorer.openReceipt"),
        arguments: [receipt]
      };
      const message = new ProofModeTreeItem(
        model.state === "invalid" && model.diagnosticId
          ? model.diagnosticId
          : localize("proofExplorer.detailsUnavailable")
      );
      message.tooltip = model.message;
      return [receiptItem, message];
    }

    const welcome = new ProofModeTreeItem(localize("proofExplorer.noReceipt"));
    welcome.description = localize("proofExplorer.runOrInspect");
    welcome.iconPath = new vscode.ThemeIcon("shield");
    welcome.command = {
      command: "sona.proofMode.inspectReceipt",
      title: localize("proofExplorer.inspectReceipt")
    };
    return [welcome];
  }

  beginComparison(request: symbol): void {
    this.state = { kind: "comparing", request };
    this.changed.fire(undefined);
  }

  isComparing(request: symbol): boolean {
    return this.state.kind === "comparing" && this.state.request === request;
  }

  endComparison(request: symbol, report?: ProofDiff): void {
    if (!this.isComparing(request)) return;
    this.state = report ? { kind: "comparison", report } : { kind: "idle" };
    this.changed.fire(undefined);
  }

  getCurrentReceipt(): vscode.Uri | undefined {
    return this.state.kind === "receipt" ? this.state.receipt : undefined;
  }

  showRunning(programLabel: string): void {
    this.state = { kind: "running", programLabel };
    this.changed.fire(undefined);
  }

  showReceipt(receipt: vscode.Uri, model: ProofModeModel, programLabel?: string): void {
    const retainedLabel = this.state.kind === "receipt"
      && this.state.receipt.toString() === receipt.toString()
      ? this.state.programLabel
      : undefined;
    this.state = {
      kind: "receipt",
      receipt,
      model,
      programLabel: programLabel || retainedLabel
    };
    this.changed.fire(undefined);
  }

  showError(message: string): void {
    this.state = { kind: "error", message };
    this.changed.fire(undefined);
  }

  dispose(): void {
    this.changed.dispose();
  }
}
