//! Virtual Native host.
use super::*;

mod scenario;
#[cfg(feature = "multiverse-review")]
pub use scenario::serve_snapshot;
use scenario::Budget;

const MAX_WORLDS: usize = 3;
const PROFILES: [&str; MAX_WORLDS] = ["normal", "write_denied", "storage_full"];
const INITIAL: &[(&str, &str)] = &[("save.txt", "Level 24")];
const MAX_FILES: usize = 16;
const MAX_BYTES: usize = 64 * 1024;
const MAX_OUTPUT: usize = 16 * 1024;
const MAX_EVENTS: usize = 256;
const MAX_STEPS: usize = 10_000;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Profile {
    Normal,
    WriteDenied,
    StorageFull,
}

use Profile::*;

// Resolve the entire fixture before starting any VM, including the last profile.
fn profiles(ids: &[&str]) -> Result<Vec<Profile>, Stop> {
    if ids.len() > MAX_WORLDS {
        return Err(Stop::LimitExceeded);
    }
    if ids.is_empty() {
        return Err(Stop::Failed);
    }
    let mut result = Vec::new();
    for id in ids {
        let profile = match *id {
            "normal" => Normal,
            "write_denied" => WriteDenied,
            "storage_full" => StorageFull,
            _ => return Err(Stop::Unsupported),
        };
        if result.contains(&profile) {
            return Err(Stop::Failed);
        }
        result.push(profile);
    }
    Ok(result)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Event {
    sequence: usize,
    scope: &'static str,
    operation: &'static str,
    outcome: &'static str,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Stop {
    StorageFull,
    Denied,
    Failed,
    Unsupported,
    LimitExceeded,
    Cancelled,
    InvalidSource,
    InvalidScenario,
    Internal,
}

#[derive(Debug, PartialEq, Eq)]
struct Observation {
    origin: &'static str,
    program_digest: String,
    profile: Profile,
    write_granted: bool,
    terminal: Result<(), Stop>,
    events: Vec<Event>,
    stdout_digest: String,
    stdout_bytes: usize,
}

impl Observation {
    fn first_difference(&self, other: &Self) -> Option<usize> {
        let n = self.events.len().min(other.events.len());
        self.events
            .iter()
            .zip(&other.events)
            .position(|(a, b)| a != b)
            .or_else(|| (self.events.len() != other.events.len()).then_some(n))
            .map(|i| i + 1)
    }
}

pub(super) struct World {
    budget: Budget,
    files: HashMap<String, String>,
    write: bool,
    full: bool,
    stdout: String,
    events: Vec<Event>,
    stopped: Option<Stop>,
}

fn valid_name(name: &str) -> bool {
    !matches!(name, "" | "." | "..") && !name.contains(['/', '\\', ':', '\0'])
}

impl World {
    fn new(profile: Profile) -> Self {
        Self::from_files(profile, INITIAL).expect("valid save-game fixture")
    }

    fn from_files(profile: Profile, initial: &[(&str, &str)]) -> Result<Self, Stop> {
        if initial.len() > MAX_FILES {
            return Err(Stop::LimitExceeded);
        }
        let mut files = HashMap::new();
        let mut remaining = MAX_BYTES;
        for &(name, contents) in initial {
            if !valid_name(name) || files.contains_key(name) {
                return Err(Stop::Failed);
            }
            remaining = remaining
                .checked_sub(contents.len())
                .ok_or(Stop::LimitExceeded)?;
            files.insert(name.to_owned(), contents.to_owned());
        }
        Ok(Self {
            budget: Budget::new(),
            files,
            write: profile != WriteDenied,
            full: profile == StorageFull,
            stdout: String::new(),
            events: vec![],
            stopped: None,
        })
    }

    fn stop(&mut self, reason: Stop) -> DiagnosticList {
        self.stopped = Some(reason);
        type_error("Simulated operation stopped.")
    }

    pub(super) fn import(&mut self, name: &str) -> SonaResult<Binding> {
        if name != "fs" {
            return Err(self.stop(Stop::Unsupported));
        }
        Ok(Binding {
            value: Value::Module {
                name: "fs".into(),
                // Do not inherit new host functions or compatibility aliases.
                exports: HashMap::from([
                    ("exists".into(), Value::NativeFunction("fs.exists")),
                    ("read_text".into(), Value::NativeFunction("fs.read_text")),
                    ("write_text".into(), Value::NativeFunction("fs.write_text")),
                ]),
            },
            is_const: true,
        })
    }

    pub(super) fn call(&mut self, op: &'static str, args: &[Value]) -> SonaResult<Value> {
        if let Some(reason) = self.stopped {
            return Err(self.stop(reason));
        }
        if self.events.len() >= MAX_EVENTS {
            return Err(self.stop(Stop::LimitExceeded));
        }
        let result = self.dispatch(op, args);
        let outcome = match result {
            Ok(_) => "allowed",
            Err(Stop::Denied) => "denied",
            Err(Stop::Failed | Stop::StorageFull) => "failed",
            Err(stop) => return Err(self.stop(stop)),
        };
        self.events.push(Event {
            sequence: self.events.len() + 1,
            scope: if op == "print" {
                "console"
            } else {
                "filesystem"
            },
            operation: op,
            outcome,
        });
        result.map_err(|why| self.stop(why))
    }

    fn dispatch(&mut self, op: &str, args: &[Value]) -> Result<Value, Stop> {
        if op == "print" {
            let line = args.first().map(ToString::to_string).unwrap_or_default();
            if self.stdout.len() + line.len() + 1 > MAX_OUTPUT {
                return Err(Stop::LimitExceeded);
            }
            self.stdout.push_str(&line);
            self.stdout.push('\n');
            return Ok(Value::Null);
        }
        let (min, max) = match op {
            "fs.write_text" => (2, 3),
            "fs.read_text" => (1, 2),
            "fs.exists" => (1, 1),
            _ => return Err(Stop::Unsupported),
        };
        if !(min..=max).contains(&args.len()) {
            return Err(Stop::Failed);
        }
        if op == "fs.write_text" && !self.write {
            return Err(Stop::Denied);
        }
        if let Some(encoding) = args.get(min) {
            match encoding {
                Value::Null => {}
                Value::String(v)
                    if v.eq_ignore_ascii_case("utf-8") || v.eq_ignore_ascii_case("utf8") => {}
                _ => return Err(Stop::Failed),
            }
        }
        let Value::String(name) = &args[0] else {
            return Err(Stop::Failed);
        };
        if !valid_name(name) {
            return Err(Stop::Failed);
        }
        match op {
            "fs.exists" => Ok(Value::Bool(self.files.contains_key(name))),
            "fs.read_text" => self
                .files
                .get(name)
                .cloned()
                .map(Value::String)
                .ok_or(Stop::Failed),
            "fs.write_text" => {
                let Value::String(text) = &args[1] else {
                    return Err(Stop::Failed);
                };
                if self.full {
                    return Err(Stop::StorageFull);
                }
                let previous = self.files.get(name);
                if (previous.is_none() && self.files.len() >= MAX_FILES)
                    || self.used() - previous.map_or(0, String::len) + text.len() > MAX_BYTES
                {
                    return Err(Stop::LimitExceeded);
                }
                self.files.insert(name.clone(), text.clone());
                Ok(Value::Int(text.chars().count() as i64))
            }
            _ => Err(Stop::Unsupported),
        }
    }

    fn used(&self) -> usize {
        self.files.values().map(String::len).sum()
    }
}

fn run_with_budget(
    program: &BytecodeProgram,
    profile: Profile,
    budget: &Budget,
) -> (Observation, World) {
    let mut vm = Vm::new(None);
    vm.config.limits.max_instructions = vm.config.limits.max_instructions.min(MAX_STEPS);
    let mut world = World::new(profile);
    world.budget = budget.clone();
    vm.world = Some(world);
    let result = vm.execute(program);
    assert!(vm.take_proof_evidence().is_none());
    let mut world = vm.world.take().unwrap();
    let terminal = result.map(|_| ()).map_err(|_| {
        if vm.instruction_count > vm.config.limits.max_instructions {
            Stop::LimitExceeded
        } else {
            world.stopped.unwrap_or(Stop::Failed)
        }
    });
    let observation = Observation {
        origin: "simulated",
        program_digest: sha256_label(&Sha256::digest(
            program.source_text.as_ref().unwrap().as_bytes(),
        )),
        profile,
        write_granted: world.write,
        terminal,
        events: std::mem::take(&mut world.events),
        stdout_digest: sha256_label(&Sha256::digest(world.stdout.as_bytes())),
        stdout_bytes: world.stdout.len(),
    };
    (observation, world)
}
