//! Dedicated, opt-in protocol worker. Never dispatch to the ordinary CLI.
use std::io::{self, Write};

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args == ["--version"] {
        println!("Sona simulation-worker/1 {}", env!("CARGO_PKG_VERSION"));
        return;
    }
    if args != ["--snapshot-v1", "save-game"] {
        std::process::exit(2);
    }
    let mut out = io::stdout().lock();
    // The launcher checks this actual process before sending any source.
    if writeln!(
        out,
        "Sona simulation-worker/1 {}",
        env!("CARGO_PKG_VERSION")
    )
    .and_then(|_| out.flush())
    .is_err()
    {
        std::process::exit(1);
    }
    let code = sona_vm::serve_snapshot(io::stdin().lock(), &mut out).unwrap_or(1);
    if out.flush().is_err() {
        std::process::exit(1);
    }
    std::process::exit(code);
}
