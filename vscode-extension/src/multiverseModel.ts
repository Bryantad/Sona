// A projection of the simulation report only. Never treat this as Proof.
export const limits = {
  source_bytes: 8192, tokens: 512, nesting: 8, expression_steps: 64,
  worlds: 3, files: 16, file_bytes: 65536, string_bytes: 65536, stdout_bytes: 16384,
  events: 256, instructions: 10000, elapsed_ms: 5000, transport_bytes: 262144
} as const;

const errors = ["runner_unavailable", "invalid_source", "invalid_scenario", "unsupported",
  "limit_exceeded", "cancelled", "internal_error"] as const;
const profiles = ["normal", "write_denied", "storage_full"] as const;
type Observation = { sequence: number; scope: string; operation: string; outcome: string };
type World = {
  profile: typeof profiles[number]; grants: { filesystem_write: boolean };
  terminal: "completed" | "program_failed";
  reason: "write_denied" | "storage_full" | "program_error" | null;
  events: Observation[]; stdout: { bytes: number; sha256: string };
};
type Comparison = {
  profile: string; available: true; first_difference: number | null;
  grants_changed: boolean; terminal_changed: boolean; output_changed: boolean;
};
export type Simulation = { status: "ok"; worlds: World[]; comparisons: Comparison[] };
type Failure = { status: "error"; diagnostic: { diagnostic_id: string; reason: typeof errors[number] } };
export type Snapshot = { bytes: number; sha256: string };

function check(valid: unknown): asserts valid {
  if (!valid) throw new Error("Invalid Multiverse response");
}

function keys(value: unknown, names: string): void {
  const required = names.split(" ");
  check(value && typeof value === "object" && !Array.isArray(value)
    && Object.keys(value).length === required.length && required.every(k => Object.hasOwn(value, k)));
}

function fixed(value: unknown, expected: Record<string, unknown>): void {
  keys(value, Object.keys(expected).join(" "));
  check(Object.entries(expected).every(([k, v]) => value![k] === v));
}

function validateWorld(world: World & { fault: string | null }, index: number): void {
  keys(world, "profile grants fault terminal reason events stdout");
  check(world.profile === profiles[index] && world.fault === (index === 2 ? "storage_full" : null));
  fixed(world.grants, { console: true, filesystem_read: true, filesystem_write: index !== 1 });
  check(Array.isArray(world.events) && world.events.length <= limits.events);
  let prints = 0;
  for (const [i, event] of world.events.entries()) {
    keys(event, "sequence scope operation outcome");
    const op = event.operation;
    check(event.sequence === i + 1 && ["fs.read_text", "fs.write_text", "fs.exists", "print"].includes(op)
      && event.scope === (op === "print" ? "console" : "filesystem")
      && ["allowed", "denied", "failed"].includes(event.outcome));
    if (op === "print") {
      check(event.outcome === "allowed");
      prints++;
    }
    if (op === "fs.write_text" && index !== 0) check(event.outcome !== "allowed");
    if (event.outcome === "denied") check(index === 1 && op === "fs.write_text");
    if (event.outcome !== "allowed") check(event.sequence === world.events.length);
  }
  const last = world.events.at(-1);
  if (world.terminal === "completed") {
    check(world.reason === null && (!last || last.outcome === "allowed"));
  } else {
    check(world.terminal === "program_failed");
    if (last?.outcome === "denied") check(world.reason === "write_denied");
    else if (world.reason === "storage_full") {
      check(index === 2 && last?.operation === "fs.write_text" && last.outcome === "failed");
    } else check(world.reason === "program_error");
  }
  keys(world.stdout, "bytes sha256");
  const { bytes, sha256 } = world.stdout;
  check(Number.isSafeInteger(bytes) && bytes >= prints && bytes <= limits.stdout_bytes
    && (bytes === 0) === (prints === 0) && typeof sha256 === "string" && /^sha256:[a-f0-9]{64}$/.test(sha256)
    && (bytes === 0) === (sha256 === "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"));
}

// Revision 1 has identical inputs and no profile-dependent operation before a write.
function validateSaveGame([normal, denied, full]: World[]): void {
  const first = normal.events.findIndex(e => e.operation === "fs.write_text");
  const outputMatches = (other: World) => other.stdout.bytes === full.stdout.bytes
    && other.stdout.sha256 === full.stdout.sha256;
  check(outputMatches(denied));
  if (first < 0) {
    check(outputMatches(normal));
    for (const other of [denied, full]) {
      check(other.terminal === normal.terminal && other.reason === normal.reason
        && other.events.length === normal.events.length);
    }
  } else {
    // Even an empty print adds one LF after the shared pre-write output.
    const laterPrints = normal.events.slice(first + 1).filter(e => e.operation === "print").length;
    if (laterPrints) check(normal.stdout.bytes >= full.stdout.bytes + laterPrints);
    else check(outputMatches(normal));
    if (normal.events[first].outcome === "allowed") {
      check(denied.reason === "write_denied" && full.reason === "storage_full");
    } else check(full.reason === "program_error");
  }
  for (const other of [denied, full]) {
    if (first >= 0) check(other.events.length === first + 1
      && other.events[first].operation === "fs.write_text");
    for (let i = 0; i < (first < 0 ? normal.events.length : first); i++) {
      check(other.events[i].operation === normal.events[i].operation
        && other.events[i].outcome === normal.events[i].outcome);
    }
  }
}

export function parseSimulation(raw: string, exit: number, source: Snapshot, version: string): Simulation | Failure {
  check(Buffer.byteLength(raw) <= limits.transport_bytes);
  const data = JSON.parse(raw);
  // The coordinator emits compact ASCII with fixed keys and integer values only.
  // Reject duplicate keys, unexpected framing and non-canonical numbers.
  check(JSON.stringify(data) === raw.replace(/\r?\n$/, "") && /^[\x20-\x7e]+$/.test(raw.trimEnd()));
  check(data.schema_id === "sona.multiverse.schema-1" && data.schema_version === 1
    && data.origin === "simulated");
  if (data.status === "error") {
    keys(data, "schema_id schema_version origin status comparisons diagnostic");
    check(exit === 1 && data.comparisons === null);
    keys(data.diagnostic, "diagnostic_id reason");
    const index = errors.indexOf(data.diagnostic.reason);
    check(index !== -1 && data.diagnostic.diagnostic_id === "MULTIVERSE-00" + (index + 1));
    return data;
  }
  keys(data, "schema_id schema_version origin status runtime source scenario limits worlds comparisons");
  check(exit === 0 && data.status === "ok");
  fixed(data.runtime, { engine: "native", version, bytecode_version: 1 });
  fixed(data.source, source);
  fixed(data.limits, limits);
  keys(data.scenario, "id revision inputs");
  check(data.scenario.id === "save-game" && data.scenario.revision === 1
    && Array.isArray(data.scenario.inputs) && data.scenario.inputs.length === 1
    && data.scenario.inputs[0] === "level-24-v1");
  check(Array.isArray(data.worlds) && data.worlds.length === 3
    && Array.isArray(data.comparisons) && data.comparisons.length === 2);
  data.worlds.forEach(validateWorld);
  validateSaveGame(data.worlds);
  const normal: World = data.worlds[0];
  for (const [i, diff] of data.comparisons.entries()) {
    const alt: World = data.worlds[i + 1];
    keys(diff, "profile available first_difference grants_changed terminal_changed output_changed");
    check(diff.available === true && diff.profile === alt.profile
      && diff.grants_changed === (normal.grants.filesystem_write !== alt.grants.filesystem_write)
      && diff.terminal_changed === (normal.terminal !== alt.terminal || normal.reason !== alt.reason)
      && diff.output_changed === (normal.stdout.bytes !== alt.stdout.bytes || normal.stdout.sha256 !== alt.stdout.sha256));
    // Check the claimed boundary, never substitute an editor-computed result.
    const first = diff.first_difference;
    const length = Math.max(normal.events.length, alt.events.length);
    check(first === null || (Number.isSafeInteger(first) && first > 0 && first <= length));
    for (let n = 0; n < (first ?? length); n++) {
      const a = normal.events[n], b = alt.events[n];
      const same = !!a && !!b && a.operation === b.operation && a.outcome === b.outcome;
      check(same === (n + 1 !== first));
    }
  }
  return data;
}
