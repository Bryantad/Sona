import * as vscode from "vscode";
import { localize, localizeDisplay } from "./localization";
import { createHash } from "crypto";
import { requestSonaGuide, requestSonaLocalModelEdit, prepareSonaGuideBufferEdit, consumeSonaGuideBufferEdit, discardSonaGuideBufferEdit, updateGuideOptions } from "./lspClient";
import { checkedFix, diagnosticRequest, GuideOptions, guideText, parseEditProposal, previewCommand, selectionRequest } from "./guideModel";
import { requestCheckedFacts } from "./guideFacts";
import { resolveSonaPythonPath } from "./pythonEnvironment";

let sequence = 0;
const views = new Map<string, string>();
let proposalRequestGeneration = 0;
const proposalGenerations = new Map<string, number>();

function beginProposalRequest(document: string): number {
  const generation = ++proposalRequestGeneration;
  proposalGenerations.set(document, generation);
  while (proposalGenerations.size > 128) {
    const oldest = proposalGenerations.keys().next().value;
    if (oldest === undefined || oldest === document) break;
    proposalGenerations.delete(oldest);
  }
  return generation;
}

function invalidateProposalRequests(): void {
  proposalGenerations.clear();
}

export function guideOptions(uri?: vscode.Uri): GuideOptions {
  const config = vscode.workspace.getConfiguration("sona.guide", uri);
  const options: GuideOptions = {};
  // Omitted editor settings leave project profile defaults and scaffold decay intact.
  for (const key of ["mode", "style", "density", "quiet"] as const) {
    const value = config.inspect(key);
    const explicit = value?.workspaceFolderValue ?? value?.workspaceValue ?? value?.globalValue;
    if (explicit !== undefined) (options as any)[key] = explicit;
  }
  return options;
}

function virtualDocument(text: string, name: string): vscode.Uri {
  const uri = vscode.Uri.parse(`sona-guide:/${++sequence}-${name}`);
  views.set(uri.toString(), text);
  while (views.size > 24) views.delete(views.keys().next().value!);
  return uri;
}

async function showResponse(response: unknown) {
  const uri = virtualDocument(guideText(response, localize), "explanation.txt");
  const document = await vscode.workspace.openTextDocument(uri);
  await vscode.window.showTextDocument(document, { viewColumn: vscode.ViewColumn.Beside, preview: true });
}

async function explainCheckedFacts(kind: "proof" | "guardian") {
  if (!vscode.workspace.isTrusted) throw new Error(localize("guide.checkedFactsTrustedRequired"));
  let receipt: vscode.Uri | undefined;
  if (kind === "proof") {
    receipt = (await vscode.window.showOpenDialog({ canSelectMany: false, canSelectFiles: true,
      canSelectFolders: false, title: localize("guide.explainProofTitle"), filters: { [localize("guide.proofReceiptFilter")]: ["sproof", "json"] } }))?.[0];
    if (!receipt) return;
    if (receipt.scheme !== "file") throw new Error(localize("guide.localReceiptOnly"));
  }
  const resource = receipt || vscode.window.activeTextEditor?.document.uri;
  let folder = resource ? vscode.workspace.getWorkspaceFolder(resource) : undefined;
  if (!folder) folder = await vscode.window.showWorkspaceFolderPick({ placeHolder: localize("guide.chooseProject") });
  if (!folder) return;
  if (folder.uri.scheme !== "file") throw new Error(localize("guide.localWorkspaceOnly"));
  const response = await requestCheckedFacts(resolveSonaPythonPath(folder.uri), kind, folder.uri.fsPath,
    guideOptions(folder.uri), receipt?.fsPath, localize);
  await showResponse(response);
  if (await vscode.window.showInformationMessage(localize("guide.completeCheckedFacts"), localize("guide.openCompleteJson"))) {
    await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(
      virtualDocument(JSON.stringify(response, null, 2), "checked-facts.json")
    ), { preview: true });
  }
}

function sourceEditor(): vscode.TextEditor {
  const editor = vscode.window.activeTextEditor;
  if (!editor || editor.document.languageId !== "sona") throw new Error(localize("guide.openSonaDocument"));
  return editor;
}

async function explainSelection(context: vscode.ExtensionContext) {
  const editor = sourceEditor();
  if (editor.selection.isEmpty) throw new Error(localize("guide.explainSelectionRequired"));
  const doc = editor.document;
  await showResponse(await requestSonaGuide(context, selectionRequest(
    doc.getText(), doc.uri.toString(), editor.selection, guideOptions(doc.uri), localize
  )));
}

async function explainDiagnostic(context: vscode.ExtensionContext) {
  const editor = sourceEditor();
  const doc = editor.document;
  const diagnostics = vscode.languages.getDiagnostics(doc.uri).filter(item => item.source === "sona");
  if (!diagnostics.length) throw new Error(localize("guide.noDiagnostic"));
  const atCursor = diagnostics.filter(item => item.range.contains(editor.selection.active));
  const candidates = atCursor.length ? atCursor : diagnostics;
  const chosen = candidates.length === 1 ? candidates[0] : (await vscode.window.showQuickPick(
    candidates.map(item => ({ label: item.message, description: localize("guide.lineDescription", { line: item.range.start.line + 1 }), item })),
    { title: localize("guide.diagnosticTitle") }
  ))?.item;
  if (chosen) await showResponse(await requestSonaGuide(context, diagnosticRequest(
    doc.getText(), doc.uri.toString(), chosen, guideOptions(doc.uri), localize
  )));
}

async function showFocus(context: vscode.ExtensionContext) {
  const doc = sourceEditor().document;
  const response = await requestSonaGuide(context, {
    schema_version: 1, action: "focus", source: doc.getText(), document: doc.uri.toString(), options: guideOptions(doc.uri)
  });
  // The full JSON stays available in a separate read-only document on explicit request.
  await showResponse(response);
  const choice = await vscode.window.showInformationMessage(localize("guide.focusCompleteFacts"), localize("guide.openCompleteJson"));
  if (choice) await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(
    virtualDocument(JSON.stringify(response, null, 2), "complete-diagnostics.json")
  ), { preview: true });
}

export function guardCodeActions(actions: any[] | null | undefined, document: string) {
  return actions?.map(action => {
    const command = previewCommand(action, document, localizeDisplay("guide.previewFix"));
    if (command) {
      action.edit = undefined;
      action.command = command;
      action.isPreferred = false;
    }
    return action;
  });
}

async function previewFix(documentUri: string, data: unknown) {
  const doc = vscode.workspace.textDocuments.find(item => item.uri.toString() === documentUri);
  if (!doc || doc.isClosed) throw new Error(localize("guide.documentClosed"));
  const before = doc.getText();
  const preview = checkedFix(before, documentUri, doc.version, data, localize);
  await vscode.commands.executeCommand(
    "vscode.diff", virtualDocument(before, "before.sona"), virtualDocument(preview.text, "after.sona"),
    localize("guide.fixPreviewTitle"), { preview: true }
  );
  const applyFix = localize("guide.applyFix");
  const choice = await vscode.window.showInformationMessage(localize("guide.reviewFix"), applyFix);
  if (choice !== applyFix) return;
  const editor = await vscode.window.showTextDocument(doc);
  const current = checkedFix(doc.getText(), documentUri, doc.version, data, localize);
  // TextEditor.edit captures the document version and applies this as one undoable edit.
  const applied = await editor.edit(builder => {
    for (const edit of current.edits) builder.replace(new vscode.Range(doc.positionAt(edit.start), doc.positionAt(edit.end)), edit.replacement);
  });
  if (!applied) throw new Error(`SONA-GUIDE-003: ${localize("guide.editNotApplied")}`);
  // didChange recomputes canonical diagnostics. Editor application does not write a learning profile.
}

function sha256(text: string): string {
  return createHash("sha256").update(text, "utf8").digest("hex");
}

async function proposeLocalEdit(context: vscode.ExtensionContext) {
  if (!vscode.workspace.isTrusted) {
    throw new Error(localize("guide.trustedWorkspaceRequired"));
  }
  const editor = sourceEditor();
  const document = editor.document;
  const documentIdentity = document.uri.toString();
  const requestGeneration = beginProposalRequest(documentIdentity);
  const requestIsCurrent = () => proposalGenerations.get(documentIdentity) === requestGeneration;
  if (document.uri.scheme !== "file") throw new Error(localize("guide.localSourceRequired"));
  if (editor.selection.isEmpty) throw new Error(localize("guide.selectionRequired"));
  const original = document.getText();
  const originalVersion = document.version;
  const selectedRange = new vscode.Range(editor.selection.start, editor.selection.end);
  const selectionMatches = (candidateEditor: vscode.TextEditor) =>
    candidateEditor.selection.start.line === selectedRange.start.line
    && candidateEditor.selection.start.character === selectedRange.start.character
    && candidateEditor.selection.end.line === selectedRange.end.line
    && candidateEditor.selection.end.character === selectedRange.end.character;
  const sourceIsCurrent = (candidateEditor: vscode.TextEditor) =>
    !document.isClosed && document.version === originalVersion
    && document.getText() === original && selectionMatches(candidateEditor);
  const requireCurrentSource = (candidateEditor: vscode.TextEditor) => {
    if (!sourceIsCurrent(candidateEditor)) {
      throw new Error(`SONA-GUIDE-003: ${localize("guide.documentChanged")}`);
    }
  };
  const selectedText = document.getText(selectedRange);
  if (Buffer.byteLength(selectedText, "utf8") > 8 * 1024) {
    throw new Error(localize("guide.contextTooLarge"));
  }
  const folder = vscode.workspace.getWorkspaceFolder(document.uri);
  if (!folder || folder.uri.scheme !== "file") throw new Error(localize("guide.workspaceRequired"));
  const instruction = await vscode.window.showInputBox({
    title: localize("guide.proposeEditTitle"),
    prompt: localize("guide.proposeEditPrompt"),
    placeHolder: localize("guide.proposeEditPlaceholder"),
    validateInput(value) {
      if (!value.trim()) return localize("guide.instructionRequired");
      if (Buffer.byteLength(value, "utf8") > 4096) return localize("guide.instructionTooLong");
      return undefined;
    }
  });
  if (!requestIsCurrent()) return;
  if (instruction === undefined) return;
  requireCurrentSource(editor);

  const modelId = vscode.workspace.getConfiguration("sona.guide", folder.uri)
    .get<string>("localModelId", "").trim();
  const response = await requestSonaLocalModelEdit(context, {
    schema_version: 1,
    action: "local_model_proposal",
    document: document.uri.toString(),
    source: selectedText,
    instruction,
    ...(modelId ? { model_id: modelId } : {})
  });
  if (!requestIsCurrent()) return;
  requireCurrentSource(editor);
  if (response?.schema_version !== 1
      || response.status !== "ok"
      || response.provider_id !== "local"
      || response.runtime_id !== "llama-cpp"
      || typeof response.model_id !== "string"
      || (modelId.length > 0 && response.model_id !== modelId)
      || typeof response.proposal !== "string") {
    const diagnostic = response?.diagnostic;
    const message = typeof diagnostic?.message === "string"
      ? diagnostic.message : localize("guide.noFallback");
    throw new Error(message);
  }
  const replacement = parseEditProposal(response.proposal, localize);

  if (document.isClosed || document.version !== originalVersion || document.getText() !== original) {
    throw new Error(`SONA-GUIDE-003: ${localize("guide.documentChanged")}`);
  }
  const start = document.offsetAt(selectedRange.start);
  const end = document.offsetAt(selectedRange.end);
  const proposed = original.slice(0, start) + replacement + original.slice(end);
  const validation = await requestSonaGuide(context, {
    schema_version: 1,
    action: "validate_proposal",
    document: document.uri.toString(),
    source: original,
    proposed_source: proposed
  });
  if (!requestIsCurrent()) return;
  requireCurrentSource(editor);
  if (validation?.schema_version !== 1
      || validation.status !== "valid"
      || validation.validation_code !== "SONA-PROPOSAL-VALID"
      || validation.source_sha256 !== sha256(original)
      || validation.proposed_sha256 !== sha256(proposed)) {
    const code = typeof validation?.validation_code === "string"
      ? validation.validation_code : "SONA-PROPOSAL-VALIDATION-FAILED";
    throw new Error(`${code}: ${localize("guide.rejectedProposal")}`);
  }

  const beforeUri = virtualDocument(original, "proposal-before.sona");
  const afterUri = virtualDocument(proposed, "proposal-after.sona");
  // Keep the source document alive while the temporary diff preview replaces the active editor.
  await vscode.window.showTextDocument(document, { preview: false, preserveFocus: true });
  if (!requestIsCurrent()) return;
  requireCurrentSource(editor);
  await vscode.commands.executeCommand("vscode.diff", beforeUri, afterUri, localize("guide.proposalDiffTitle"), { preview: true });
  if (!requestIsCurrent()) return;
  requireCurrentSource(editor);
  const applyProposal = localize("guide.applyProposal");
  const choice = await vscode.window.showInformationMessage(
    localize("guide.reviewProposal"),
    applyProposal
  );
  if (!requestIsCurrent()) return;
  if (choice !== applyProposal) return;
  if (document.isClosed) {
    throw new Error(`SONA-GUIDE-003: ${localize("guide.proposalDocumentClosed")}`);
  }
  const activeEditor = await vscode.window.showTextDocument(document);
  if (!requestIsCurrent()) return;
  requireCurrentSource(activeEditor);
  const selection = {
    start: { line: selectedRange.start.line, character: selectedRange.start.character },
    end: { line: selectedRange.end.line, character: selectedRange.end.character }
  };
  const currentSelectionMatches = () => activeEditor.selection.start.line === selection.start.line
    && activeEditor.selection.start.character === selection.start.character
    && activeEditor.selection.end.line === selection.end.line
    && activeEditor.selection.end.character === selection.end.character;
  if (!sourceIsCurrent(activeEditor) || sha256(document.getText()) !== validation.source_sha256) {
    throw new Error(`SONA-GUIDE-003: ${localize("guide.documentChanged")}`);
  }
  const authorizationRequest = {
    schema_version: 1,
    document: document.uri.toString(),
    document_version: originalVersion,
    selection,
    expected_source_sha256: validation.source_sha256,
    proposed_source: proposed,
    replacement
  };
  const prepared = await prepareSonaGuideBufferEdit(context, authorizationRequest);
  const handle = typeof prepared?.handle === "string" ? prepared.handle : undefined;
  const finishPreparedEdit = async () => {
    if (!requestIsCurrent()) return;
    requireCurrentSource(activeEditor);
    if (prepared?.schema_version !== 1 || prepared.status !== "prepared"
        || handle === undefined
        || prepared.effect !== "EDITOR.BUFFER_REPLACE"
        || prepared.source_sha256 !== `sha256:${validation.source_sha256}`
        || prepared.proposed_sha256 !== `sha256:${validation.proposed_sha256}`
        || prepared.replacement_sha256 !== `sha256:${sha256(replacement)}`) {
      const diagnostic = typeof prepared?.message === "string"
        ? prepared.message : localize("guide.policyDenied");
      const code = typeof prepared?.diagnostic_id === "string"
        ? prepared.diagnostic_id : "SONA-GUIDE-AUTH-DENIED";
      throw new Error(`${code}: ${diagnostic} No changes were applied.`);
    }
    if (!sourceIsCurrent(activeEditor) || sha256(document.getText()) !== validation.source_sha256 || !currentSelectionMatches()) {
      throw new Error(`SONA-GUIDE-003: ${localize("guide.documentChanged")}`);
    }
    const authorization = await consumeSonaGuideBufferEdit(context, {
      ...authorizationRequest,
      handle
    });
    if (!requestIsCurrent()) return;
    requireCurrentSource(activeEditor);
    if (authorization?.schema_version !== 1 || authorization.status !== "authorized"
        || authorization.effect !== "EDITOR.BUFFER_REPLACE"
        || authorization.source_sha256 !== prepared.source_sha256
        || authorization.proposed_sha256 !== prepared.proposed_sha256
        || authorization.replacement_sha256 !== prepared.replacement_sha256) {
      const diagnostic = typeof authorization?.message === "string"
        ? authorization.message : localize("guide.capabilityDenied");
      const code = typeof authorization?.diagnostic_id === "string"
        ? authorization.diagnostic_id : "SONA-GUIDE-AUTH-DENIED";
      throw new Error(`${code}: ${diagnostic} No changes were applied.`);
    }
    if (!sourceIsCurrent(activeEditor) || sha256(document.getText()) !== validation.source_sha256 || !currentSelectionMatches()) {
      throw new Error(`SONA-GUIDE-003: ${localize("guide.documentChanged")}`);
    }
    let sourceStillCurrent = false;
    const applied = await activeEditor.edit(builder => {
      if (!requestIsCurrent() || !sourceIsCurrent(activeEditor)
          || sha256(document.getText()) !== validation.source_sha256 || !currentSelectionMatches()) return;
      builder.replace(selectedRange, replacement);
      sourceStillCurrent = true;
    });
    if (!applied || !sourceStillCurrent) {
      throw new Error(`SONA-GUIDE-003: ${localize("guide.documentChanged")}`);
    }
    void vscode.window.showInformationMessage(localize("guide.appliedBufferOnly"));
  };
  if (handle === undefined) {
    await finishPreparedEdit();
    return;
  }
  try {
    await finishPreparedEdit();
  } finally {
    await discardSonaGuideBufferEdit(context, handle);
  }
}

async function chooseMode(context: vscode.ExtensionContext) {
  const choice = await vscode.window.showQuickPick([
    { label: localize("guide.guidedMode"), description: localize("guide.guidedModeDescription"), value: "guided" },
    { label: localize("guide.balancedMode"), description: localize("guide.balancedModeDescription"), value: "balanced" },
    { label: localize("guide.expertMode"), description: localize("guide.expertModeDescription"), value: "expert" }
  ], { title: localize("guide.chooseDetailTitle"), placeHolder: localize("guide.chooseDetailPlaceholder") });
  if (!choice) return;
  await vscode.workspace.getConfiguration("sona.guide").update("mode", choice.value, vscode.ConfigurationTarget.Global);
  await context.globalState.update("sonaGuideSetupShown", true);
  await updateGuideOptions(guideOptions(vscode.window.activeTextEditor?.document.uri));
}

export function activateGuide(context: vscode.ExtensionContext) {
  function register(name: string, fn: (...args: any[]) => Promise<void>) {
    context.subscriptions.push(vscode.commands.registerCommand(name, async (...args) => {
      try { await fn(...args); }
      catch (error) {
        invalidateProposalRequests();
        void vscode.window.showErrorMessage(error instanceof Error ? error.message : localize("guide.unavailable"));
      }
    }));
  }
  context.subscriptions.push(vscode.workspace.registerTextDocumentContentProvider("sona-guide", {
    provideTextDocumentContent(uri) { return views.get(uri.toString()) || localize("guide.previewExpired"); }
  }));
  context.subscriptions.push({ dispose: () => views.clear() });
  register("sona.guide.explainDiagnostic", () => explainDiagnostic(context));
  register("sona.guide.explainSelection", () => explainSelection(context));
  register("sona.guide.focus", () => showFocus(context));
  register("sona.guide.setup", () => chooseMode(context));
  register("sona.guide.previewFix", previewFix);
  register("sona.guide.proposeEdit", () => proposeLocalEdit(context));
  register("sona.guide.explainProof", () => explainCheckedFacts("proof"));
  register("sona.guide.explainGuardian", () => explainCheckedFacts("guardian"));
  const syncOptions = () => { void updateGuideOptions(guideOptions(vscode.window.activeTextEditor?.document.uri)); };
  context.subscriptions.push(vscode.workspace.onDidChangeConfiguration(event => {
    if (event.affectsConfiguration("sona.guide")) syncOptions();
  }));
  let prompted = false;
  const firstUse = async () => {
    if (vscode.window.activeTextEditor?.document.languageId !== "sona") return;
    syncOptions();
    if (prompted || context.globalState.get("sonaGuideSetupShown") || !vscode.workspace.getConfiguration("sona.guide").get("showSetup", true)) return;
    prompted = true;
    await context.globalState.update("sonaGuideSetupShown", true);
    const choice = await vscode.window.showInformationMessage(localize("guide.firstUseMessage"), localize("guide.chooseGuidanceDetail"));
    if (choice) await chooseMode(context);
  };
  context.subscriptions.push(vscode.window.onDidChangeActiveTextEditor(() => { void firstUse(); }));
  void firstUse();
}
