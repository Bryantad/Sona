//! Save-game simulation. The worker accepts a bounded byte snapshot, never a path.
use super::*;
use serde_json::{json, Value as Json};
use sona_lexer::{lex, TokenKind};
use sona_source::SourceFile;
use std::sync::{
    atomic::{AtomicBool, Ordering},
    Arc,
};
use std::time::Duration;

const MAX_SOURCE: usize = 8192;
const MAX_TOKENS: usize = 512;
const MAX_NESTING: usize = 8;
const MAX_EXPRESSION_STEPS: usize = 64;
const MAX_STRING: usize = 65_536;
const MAX_MS: u64 = 5_000;
const MAX_TRANSPORT: usize = 262_144;
const GREETING: &str = concat!("Sona simulation-worker/1 ", env!("CARGO_PKG_VERSION"), "\n");

#[derive(Clone)]
pub(super) struct Budget {
    started: Instant,
    cancelled: Arc<AtomicBool>,
}

impl Budget {
    pub(super) fn new() -> Self {
        Self {
            started: Instant::now(),
            cancelled: Arc::new(AtomicBool::new(false)),
        }
    }

    fn check(&self) -> Result<(), Stop> {
        if self.cancelled.load(Ordering::Acquire) {
            Err(Stop::Cancelled)
        } else if self.started.elapsed() >= Duration::from_millis(MAX_MS) {
            Err(Stop::LimitExceeded)
        } else {
            Ok(())
        }
    }
}

// Use actual tokens, not source characters: string contents and comments cannot
// masquerade as delimiters. Total operators also bound left-deep compiler walks.
fn compile_snapshot(bytes: &[u8], budget: &Budget) -> Result<BytecodeProgram, Stop> {
    budget.check()?;
    if bytes.len() > MAX_SOURCE {
        return Err(Stop::LimitExceeded);
    }
    let text = std::str::from_utf8(bytes).map_err(|_| Stop::InvalidSource)?;
    let source = SourceFile::new(0, "simulation.sona", text);
    let tokens = lex(&source).map_err(|_| Stop::InvalidSource)?;
    if tokens.len() > MAX_TOKENS + 1 {
        return Err(Stop::LimitExceeded);
    }
    let mut closers = Vec::new();
    let mut steps = 0;
    for token in tokens {
        budget.check()?;
        match token.kind {
            TokenKind::Keyword(ref s) if s == "func" => return Err(Stop::Unsupported),
            TokenKind::Keyword(ref s) if matches!(s.as_str(), "not" | "and" | "or") => steps += 1,
            TokenKind::Number(ref n) => {
                if n.contains('.') {
                    if !n.parse::<f64>().is_ok_and(f64::is_finite) {
                        return Err(Stop::InvalidSource);
                    }
                } else if n.parse::<i64>().is_err() {
                    return Err(Stop::InvalidSource);
                }
            }
            TokenKind::Symbol('(') => {
                closers.push(')');
                steps += 1;
            }
            TokenKind::Symbol('{') => closers.push('}'),
            TokenKind::Symbol('[' | ':') => return Err(Stop::Unsupported),
            TokenKind::Symbol(c @ (')' | '}' | ']')) if closers.pop() != Some(c) => {
                return Err(Stop::InvalidSource)
            }
            TokenKind::Symbol('.') | TokenKind::Operator(_) => steps += 1,
            _ => {}
        }
        if closers.len() > MAX_NESTING || steps > MAX_EXPRESSION_STEPS {
            return Err(Stop::LimitExceeded);
        }
    }
    if !closers.is_empty() {
        return Err(Stop::InvalidSource);
    }
    budget.check()?;
    let ast = sona_parser::parse_source(&source).map_err(|_| Stop::InvalidSource)?;
    budget.check()?;
    let ir = sona_ir::lower(ast).map_err(|_| Stop::InvalidSource)?;
    let program = sona_bytecode::compile(ir, Some(source.text)).map_err(|_| Stop::InvalidSource)?;
    budget.check()?;
    Ok(program)
}

fn rendered_len(value: &Value) -> usize {
    match value {
        Value::String(s) => s.len(),
        _ => value.to_string().len(),
    }
}

impl World {
    pub(crate) fn before_instruction(
        &mut self,
        op: &Instruction,
        stack: &[Value],
    ) -> SonaResult<()> {
        if let Err(stop) = self.budget.check() {
            return Err(self.stop(stop));
        }
        match op {
            Instruction::DefineFunction(_)
            | Instruction::BuildMap(_)
            | Instruction::BuildList(_) => return Err(self.stop(Stop::Unsupported)),
            Instruction::GetMember(name)
                if !matches!(name.as_str(), "write_text" | "read_text" | "exists") =>
            {
                return Err(self.stop(Stop::Unsupported))
            }
            Instruction::Negate if matches!(stack.last(), Some(Value::Int(i64::MIN))) => {
                return Err(self.stop(Stop::LimitExceeded))
            }
            Instruction::Add => {
                let overflow = match stack {
                    [.., a, b]
                        if matches!(a, Value::String(_)) || matches!(b, Value::String(_)) =>
                    {
                        rendered_len(a) + rendered_len(b) > MAX_STRING
                    }
                    [.., Value::Int(a), Value::Int(b)] => a.checked_add(*b).is_none(),
                    [.., Value::Int(i), Value::Bool(true)]
                    | [.., Value::Bool(true), Value::Int(i)] => *i == i64::MAX,
                    _ => false,
                };
                if overflow {
                    return Err(self.stop(Stop::LimitExceeded));
                }
            }
            _ => {}
        }
        Ok(())
    }
}

fn world_json(obs: &Observation) -> Result<Json, Stop> {
    let profile = match obs.profile {
        Normal => "normal",
        WriteDenied => "write_denied",
        StorageFull => "storage_full",
    };
    let reason = match obs.terminal {
        Ok(()) => None,
        Err(Stop::Denied) => Some("write_denied"),
        Err(Stop::Failed) => Some("program_error"),
        Err(Stop::StorageFull) => Some("storage_full"),
        Err(other) => return Err(other),
    };
    let events: Vec<_> = obs.events.iter().map(|e| json!({
        "sequence": e.sequence, "scope": e.scope, "operation": e.operation, "outcome": e.outcome
    })).collect();
    Ok(json!({
        "profile": profile,
        "grants": {"console": true, "filesystem_read": true, "filesystem_write": obs.write_granted},
        "fault": (obs.profile == StorageFull).then_some("storage_full"),
        "terminal": if reason.is_none() { "completed" } else { "program_failed" },
        "reason": reason, "events": events,
        "stdout": {"bytes": obs.stdout_bytes, "sha256": obs.stdout_digest}
    }))
}

// Count serialized UTF-8 before publication, including the terminating LF.
// Writing into a counter avoids allocating a second, possibly oversized copy.
struct FrameBudget(usize);

impl std::io::Write for FrameBudget {
    fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
        self.0 = self
            .0
            .checked_sub(bytes.len())
            .ok_or_else(|| std::io::Error::other("simulation response limit"))?;
        Ok(bytes.len())
    }

    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}

fn check_frame(value: &Json) -> Result<(), Stop> {
    serde_json::to_writer(FrameBudget(MAX_TRANSPORT - GREETING.len() - 1), value)
        .map_err(|_| Stop::LimitExceeded)
}

fn scenario(bytes: &[u8], id: &str, budget: &Budget) -> Result<Json, Stop> {
    if id != "save-game" {
        return Err(Stop::InvalidScenario);
    }
    let program = compile_snapshot(bytes, budget)?;
    let mut worlds = Vec::new();
    let mut comparisons = Vec::new();
    let mut normal: Option<Observation> = None;
    for profile in profiles(&PROFILES)? {
        budget.check()?;
        let (obs, state) = run_with_budget(&program, profile, budget);
        drop(state);
        budget.check()?;
        let row = world_json(&obs)?;
        if let Some(reference) = &normal {
            comparisons.push(json!({
                "profile": row["profile"], "available": true,
                "first_difference": reference.first_difference(&obs),
                "grants_changed": reference.write_granted != obs.write_granted,
                "terminal_changed": reference.terminal != obs.terminal,
                "output_changed": reference.stdout_digest != obs.stdout_digest || reference.stdout_bytes != obs.stdout_bytes
            }));
        } else {
            normal = Some(obs);
        }
        worlds.push(row);
    }
    let reference = normal.ok_or(Stop::Internal)?;
    let report = json!({
        "schema_id": "sona.multiverse.schema-1", "schema_version": 1,
        "origin": reference.origin, "status": "ok",
        "runtime": {"engine": "native", "version": env!("CARGO_PKG_VERSION"), "bytecode_version": program.version},
        "source": {"bytes": bytes.len(), "sha256": reference.program_digest},
        "scenario": {"id": id, "revision": 1, "inputs": ["level-24-v1"]},
        "limits": {
            "source_bytes": MAX_SOURCE, "tokens": MAX_TOKENS, "nesting": MAX_NESTING,
            "expression_steps": MAX_EXPRESSION_STEPS, "worlds": MAX_WORLDS, "files": MAX_FILES,
            "file_bytes": MAX_BYTES, "string_bytes": MAX_STRING, "stdout_bytes": MAX_OUTPUT,
            "events": MAX_EVENTS, "instructions": MAX_STEPS, "elapsed_ms": MAX_MS,
            "transport_bytes": MAX_TRANSPORT
        },
        "worlds": worlds, "comparisons": comparisons
    });
    check_frame(&report)?;
    budget.check()?;
    Ok(report)
}

/// Protocol v1: one length-prefixed UTF-8 snapshot, closed input, one JSON line.
/// A short write or interrupted input cannot execute a valid-looking prefix.
#[cfg(feature = "multiverse-review")]
pub fn serve_snapshot(
    mut input: impl std::io::Read,
    mut output: impl std::io::Write,
) -> std::io::Result<i32> {
    let budget = Budget::new();
    let mut header = [0; 4];
    input.read_exact(&mut header)?;
    let len = u32::from_be_bytes(header) as usize;
    if len > MAX_SOURCE {
        return Err(std::io::ErrorKind::InvalidData.into());
    }
    let mut bytes = vec![0; len];
    input.read_exact(&mut bytes)?;
    if input.read(&mut [0])? != 0 {
        return Err(std::io::ErrorKind::InvalidData.into());
    }
    let report = evaluate(&bytes, "save-game", &budget);
    let code = if report["status"] == "ok" { 0 } else { 1 };
    serde_json::to_writer(&mut output, &report)?;
    output.write_all(b"\n")?;
    Ok(code)
}

fn evaluate(bytes: &[u8], id: &str, budget: &Budget) -> Json {
    scenario(bytes, id, budget).unwrap_or_else(|stop| {
        let (code, reason) = match stop {
            Stop::InvalidSource => ("MULTIVERSE-002", "invalid_source"),
            Stop::InvalidScenario => ("MULTIVERSE-003", "invalid_scenario"),
            Stop::Unsupported => ("MULTIVERSE-004", "unsupported"),
            Stop::LimitExceeded => ("MULTIVERSE-005", "limit_exceeded"),
            Stop::Cancelled => ("MULTIVERSE-006", "cancelled"),
            _ => ("MULTIVERSE-007", "internal_error"),
        };
        json!({
            "schema_id": "sona.multiverse.schema-1", "schema_version": 1,
            "origin": "simulated", "status": "error", "comparisons": null,
            "diagnostic": {"diagnostic_id": code, "reason": reason}
        })
    })
}
