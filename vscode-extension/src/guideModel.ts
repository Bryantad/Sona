/** Transport/range handling only. All Sona knowledge and fix rules live in Python. */
import { localizeForLocale } from "./localizationCore";
import type { MessageKey } from "./localizationCore";

export type GuideOptions = {
  mode?: "guided" | "balanced" | "expert";
  style?: "simple" | "visual" | "technical";
  density?: "focused" | "normal" | "complete";
  quiet?: boolean;
};

const MAX_AI_REPLACEMENT_BYTES = 64 * 1024;
const MAX_AI_PROPOSAL_ENVELOPE_BYTES = 66 * 1024;
type GuideLocalizer = (key: MessageKey) => string;
const canonicalEnglish: GuideLocalizer = key => localizeForLocale("en", key);

export function parseEditProposal(responseText: string, localizeMessage: GuideLocalizer = canonicalEnglish): string {
  if (typeof responseText !== "string" || Buffer.byteLength(responseText, "utf8") > MAX_AI_PROPOSAL_ENVELOPE_BYTES) {
    throw new Error(localizeMessage("guide.proposalInvalid"));
  }
  let payload: unknown;
  try {
    payload = JSON.parse(responseText);
  } catch {
    throw new Error(localizeMessage("guide.proposalJsonInvalid"));
  }
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new Error(localizeMessage("guide.proposalShapeInvalid"));
  }
  const record = payload as Record<string, unknown>;
  if (Object.keys(record).length !== 1 || typeof record.replacement !== "string") {
    throw new Error(localizeMessage("guide.proposalReplacementRequired"));
  }
  if (Buffer.byteLength(record.replacement, "utf8") > MAX_AI_REPLACEMENT_BYTES) {
    throw new Error(localizeMessage("guide.replacementTooLarge"));
  }
  return record.replacement;
}

type Position = { line: number; character: number };
type Range = { start: Position; end: Position };

function canonicalPosition(source: string, position: Position, localizeMessage: GuideLocalizer) {
  const line = source.split(/\r?\n/)[position.line];
  if (line === undefined || position.character < 0 || position.character > line.length) {
    throw new Error(localizeMessage("guide.selectionRefresh"));
  }
  return { line: position.line + 1, column: Array.from(line.slice(0, position.character)).length + 1 };
}

export function selectionRequest(source: string, document: string, range: Range, options: GuideOptions, localizeMessage: GuideLocalizer = canonicalEnglish) {
  const start = canonicalPosition(source, range.start, localizeMessage);
  const end = canonicalPosition(source, range.end, localizeMessage);
  return {
    schema_version: 1, action: "selection", source, document, options,
    selection: { start_line: start.line, start_column: start.column, end_line: end.line, end_column: end.column }
  };
}

export function diagnosticRequest(source: string, document: string, item: any, options: GuideOptions, localizeMessage: GuideLocalizer = canonicalEnglish) {
  const start = canonicalPosition(source, item.range.start, localizeMessage);
  const end = canonicalPosition(source, item.range.end, localizeMessage);
  const identifier = typeof item.code === "object" ? item.code.value : item.code;
  const diagnostic = item.data?.diagnostic_id ? item.data : {
    diagnostic_id: identifier, category: "lsp", message: item.message,
    severity: ["error", "warning", "info", "hint"][item.severity], source: "sona-lsp",
    file: document, start_line: start.line, start_column: start.column,
    end_line: end.line, end_column: end.column
  };
  return { schema_version: 1, action: "diagnostic", source, document, diagnostic, options };
}

export function guideText(response: any, localizeMessage: GuideLocalizer = canonicalEnglish): string {
  if (response?.schema_version !== 1) {
    throw new Error(localizeMessage("guide.runtimeContractUnsupported"));
  }
  if (response.status === "unavailable") {
    return `${response.diagnostic?.diagnostic_id || "SONA-GUIDE-002"}: ${response.diagnostic?.message || "Guide unavailable."}\n\n${response.diagnostic?.hint || ""}`;
  }
  if (typeof response.text !== "string" || response.text.length > 1024 * 1024) {
    throw new Error(localizeMessage("guide.responseInvalid"));
  }
  return response.text;
}

function sourceOffset(source: string, lineNumber: number, column: number, localizeMessage: GuideLocalizer): number {
  if (!Number.isInteger(lineNumber) || !Number.isInteger(column) || lineNumber < 1 || column < 1) {
    throw new Error(localizeMessage("guide.editRangeInvalid"));
  }
  const lines = source.split("\n");
  if (lineNumber > lines.length) throw new Error(localizeMessage("guide.editOutsideDocument"));
  const line = lines[lineNumber - 1].replace(/\r$/, "");
  const characters = Array.from(line);
  if (column > characters.length + 1) throw new Error(localizeMessage("guide.editOutsideLine"));
  return lines.slice(0, lineNumber - 1).reduce((total, value) => total + value.length + 1, 0)
    + characters.slice(0, column - 1).join("").length;
}

export function checkedFix(source: string, document: string, version: number, data: any, localizeMessage: GuideLocalizer = canonicalEnglish) {
  if (data?.schema_version !== 1 || data.source !== "sona-guide" || data.document_version !== version) {
    throw new Error(`SONA-GUIDE-003: ${localizeMessage("guide.fixSourceChanged")}`);
  }
  const fixes = data.fix?.edits;
  if (!Array.isArray(fixes) || fixes.length === 0 || fixes.length > 1000) {
    throw new Error(localizeMessage("guide.fixPreviewInvalid"));
  }
  const edits = fixes.map(edit => {
    if (edit.document !== document || typeof edit.expected !== "string" || typeof edit.replacement !== "string") {
      throw new Error(localizeMessage("guide.fixEditInvalid"));
    }
    const start = sourceOffset(source, edit.range.start_line, edit.range.start_column, localizeMessage);
    const end = sourceOffset(source, edit.range.end_line, edit.range.end_column, localizeMessage);
    if (end < start || source.slice(start, end) !== edit.expected) {
      throw new Error(`SONA-GUIDE-003: ${localizeMessage("guide.fixExpectedTextChanged")}`);
    }
    return { start, end, replacement: edit.replacement };
  }).sort((a, b) => a.start - b.start);
  let previousEnd = -1;
  for (const edit of edits) {
    if (edit.start < previousEnd) throw new Error(localizeMessage("guide.fixesOverlap"));
    previousEnd = edit.end;
  }
  let text = source;
  for (const edit of [...edits].reverse()) {
    text = text.slice(0, edit.start) + edit.replacement + text.slice(edit.end);
  }
  return { text, edits };
}

export function previewCommand(action: any, document: string, title: string) {
  if (action.data?.source !== "sona-guide" || action.disabled) return undefined;
  return {
    title, command: "sona.guide.previewFix",
    arguments: [document, action.data]
  };
}
