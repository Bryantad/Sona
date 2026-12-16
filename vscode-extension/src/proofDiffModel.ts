// Validate the CLI's projection only. The extension never reads receipts or compares events.
type Side = { receipt_hash: string; execution_status: "ok" | "failed"; exit_code: number };
type Delta = {
  scope: string | null; operation: string | null; effect: string; support: string | null;
  outcome: string; before: number; after: number; delta: number;
};
export type ProofDiff = {
  status: "ok"; before: Side; after: Side; changed: boolean;
  context_changed: boolean; context_changes: string[]; execution_changed: boolean;
  output: { stdout_changed: boolean; stderr_changed: boolean };
  capabilities: { name: string; before: boolean; after: boolean }[];
  effects: {
    sequence_changed: boolean; first_difference: number | null; order_only: boolean;
    unclassified_counts_changed: boolean; deltas: Delta[];
  };
  limitations: string[];
};
type Failure = {
  status: "invalid" | "error"; side: "before" | "after" | null;
  diagnostic: { diagnostic_id: string; code: string | null };
};

const grants = ["console", "filesystem_read", "filesystem_write", "network", "process", "environment"];
const contexts = [
  "program.kind", "program.source", "program.container", "sona_version", "engine",
  "engine.native_binary", "engine.source_revision", "guardian_bound"
];
const required = ["guardian_trust_not_checked", "instrumented_effects_only", "targets_not_comparable"];
const notices = [...required, "binary_identity_missing", "source_revision_missing", "unclassified_effects"];
// Wire allowlist from sona.proof.EFFECT_CLASSIFICATIONS, not a classification fallback.
const known = new Set([
  "filesystem|fs.read_text|FS.READ|SUPPORTED",
  "filesystem|fs.exists|FS.READ|PARTIAL",
  "filesystem|fs.is_file|FS.READ|PARTIAL",
  "filesystem|fs.is_dir|FS.READ|PARTIAL",
  "filesystem|fs.write_text|FS.WRITE|PARTIAL",
  "filesystem|fs.append_text|FS.APPEND|SUPPORTED",
  "filesystem|fs.create_dir|FS.CREATE|SUPPORTED",
  "filesystem|fs.remove|FS.DELETE|SUPPORTED",
  "filesystem|fs.rename.source|FS.RENAME|SUPPORTED",
  "filesystem|fs.rename.destination|FS.RENAME|SUPPORTED",
  "filesystem|fs.copy.source|FS.READ|SUPPORTED",
  "filesystem|fs.copy.destination|FS.WRITE|PARTIAL",
  "filesystem|fs.list_dir|FS.LIST|SUPPORTED",
  "console|print|STDOUT.WRITE|PARTIAL",
  "console|io.write_stdout|STDOUT.WRITE|PARTIAL",
  "console|io.write_stderr|STDERR.WRITE|PARTIAL",
  "console|io.flush|CONSOLE.FLUSH|PARTIAL",
  "stdin|read|STDIN.READ|SUPPORTED",
  "network|http.get|NET.REQUEST|UNAVAILABLE",
  "network|http.post|NET.REQUEST|UNAVAILABLE",
  "network|http.put|NET.REQUEST|UNAVAILABLE",
  "network|http.patch|NET.REQUEST|UNAVAILABLE",
  "network|http.delete|NET.REQUEST|UNAVAILABLE",
  "clock|date.today|CLOCK.READ|SUPPORTED",
  "clock|time.now|CLOCK.READ|SUPPORTED",
  "clock|time.timestamp|CLOCK.READ|SUPPORTED",
  "clock|time.monotonic|CLOCK.READ|SUPPORTED",
  "clock|time.sleep|CLOCK.SLEEP|SUPPORTED",
  "random|random.float|RANDOM.READ|SUPPORTED",
  "random|random.integer|RANDOM.READ|SUPPORTED",
  "random|random.choice|RANDOM.READ|SUPPORTED",
  "random|random.shuffle|RANDOM.READ|SUPPORTED",
  "random|random.seed|RANDOM.SEED|SUPPORTED",
]);

function check(condition: unknown): asserts condition {
  if (!condition) throw new Error("Invalid Proof Diff response");
}

function fields(value: unknown, names: string): void {
  const keys = names.split(" ");
  check(value && typeof value === "object" && !Array.isArray(value)
    && Object.keys(value).length === keys.length && keys.every(k => Object.hasOwn(value, k)));
}

function sortedSubset(values: string[], allowed: string[]): void {
  check(Array.isArray(values) && values.every((v, i) =>
    allowed.includes(v) && (i === 0 || values[i - 1] < v)));
}

function validateSide(side: Side): void {
  fields(side, "receipt_hash execution_status exit_code");
  check(typeof side.receipt_hash === "string" && /^sha256:[a-f0-9]{64}$/.test(side.receipt_hash));
  check((side.execution_status === "ok" && side.exit_code === 0)
    || (side.execution_status === "failed" && side.exit_code === 1));
}

function validateEffects(e: ProofDiff["effects"], limitations: string[]): void {
  fields(e, "sequence_changed first_difference order_only unclassified_counts_changed deltas");
  check(Array.isArray(e.deltas) && typeof e.sequence_changed === "boolean"
    && typeof e.unclassified_counts_changed === "boolean");
  const first = e.first_difference;
  check(e.sequence_changed ? first !== null && Number.isSafeInteger(first) && first > 0 : first === null);
  const changedCounts = e.deltas.length > 0 || e.unclassified_counts_changed;
  check(!changedCounts || e.sequence_changed);
  check(e.order_only === (e.sequence_changed && !changedCounts));
  check(!e.unclassified_counts_changed || limitations.includes("unclassified_effects"));
  let previous = "";
  for (const row of e.deltas) {
    fields(row, "scope operation effect support outcome before after delta");
    check(Number.isSafeInteger(row.before) && row.before >= 0
      && Number.isSafeInteger(row.after) && row.after >= 0
      && row.delta === row.after - row.before && row.delta !== 0);
    check(["allowed", "denied", "failed", "unavailable"].includes(row.outcome));
    if (row.effect === "UNCLASSIFIED") {
      check(e.unclassified_counts_changed && row.scope === null && row.operation === null && row.support === null);
    } else {
      const parts = [row.scope, row.operation, row.effect, row.support];
      check(parts.every(p => typeof p === "string" && !p.includes("|")) && known.has(parts.join("|")));
    }
    const key = [row.scope, row.operation, row.outcome].join("\0");
    check(key > previous);
    previous = key;
  }
}

export function parseProofDiff(output: string, exitCode: number): ProofDiff | Failure {
  check(Buffer.byteLength(output, "utf8") <= 2 * 1024 * 1024);
  const value = JSON.parse(output);
  // The fixed wire vocabulary contains no separator-space pairs in strings.
  // Accept compact JSON or Python's separators, but never let JSON.parse
  // silently discard a duplicate key or round a non-integral field to an integer.
  check(output.replace(/\r?\n$/, "").replace(/([,:]) /g, "$1") === JSON.stringify(value));
  check(value?.schema_id === "sona.proof-diff.schema-1" && value.schema_version === 1);
  if (value.status !== "ok") {
    fields(value, "schema_id schema_version status side diagnostic");
    fields(value.diagnostic, "diagnostic_id code");
    const { diagnostic_id: id, code } = value.diagnostic;
    check(exitCode === 1);
    if (value.status === "error") {
      check(value.side === null && id === "PROOF-DIFF-001" && code === null);
    } else {
      check(value.status === "invalid" && ["before", "after"].includes(value.side));
      check(typeof id === "string" && /^PROOF-VERIFY-0(?:0[1-9]|[1-3][0-9])$/.test(id));
      check(code === (id.endsWith("001") ? "E0001" : id.endsWith("002") ? "E0601" : "E0600"));
    }
    return value;
  }
  check(exitCode === 0);
  fields(value, "schema_id schema_version status before after changed context_changed context_changes execution_changed output capabilities effects limitations");
  const report: ProofDiff = value;
  validateSide(report.before);
  validateSide(report.after);
  sortedSubset(report.context_changes, contexts);
  check(report.context_changed === (report.context_changes.length !== 0));
  sortedSubset(report.limitations, notices);
  check(required.every(n => report.limitations.includes(n)));
  check(report.execution_changed === (report.before.exit_code !== report.after.exit_code));
  fields(report.output, "stdout_changed stderr_changed");
  const { stdout_changed, stderr_changed } = report.output;
  check(typeof stdout_changed === "boolean" && typeof stderr_changed === "boolean");
  check(Array.isArray(report.capabilities));
  let last = -1;
  for (const row of report.capabilities) {
    fields(row, "name before after");
    const index = grants.indexOf(row.name);
    check(index > last && typeof row.before === "boolean" && row.after === !row.before);
    last = index;
  }
  validateEffects(report.effects, report.limitations);
  check(report.changed === (report.execution_changed || stdout_changed || stderr_changed
    || report.capabilities.length > 0 || report.effects.sequence_changed));
  check(report.before.receipt_hash !== report.after.receipt_hash || (!report.changed && !report.context_changed));
  return report;
}
