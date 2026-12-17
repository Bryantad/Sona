# Sona

Sona is a simple programming language designed for software that can provide
evidence of what it did.

**Proof Mode** records privacy-conscious execution evidence such as program
identity, capabilities, observable effects, runtime identity, output identity,
and execution result. **Guardian** provides local policy around what trusted
automation is allowed to do and can bind that evidence to a reviewed project
baseline.

[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/github/license/Bryantad/Sona)](LICENSE)
[![VS Code Marketplace](https://img.shields.io/visual-studio-marketplace/v/Waycoreinc.sona-ai-native-programming?label=VS%20Code%20Marketplace&logo=visualstudiocode)](https://marketplace.visualstudio.com/items?itemName=Waycoreinc.sona-ai-native-programming)
[![YouTube](https://img.shields.io/badge/YouTube-Sona-red?logo=youtube&logoColor=white)](https://www.youtube.com/@LearnSonaLang)
[![GitHub Sponsors](https://img.shields.io/badge/GitHub%20Sponsors-Sponsor-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/Bryantad)

**Sona 0.17.0** · [Quick start](#try-sona-quickly) · [Multiverse](#multiverse) · [Proof Mode](#what-is-proof-mode) · [VS Code](#vs-code)

> For the 0.17.0 source, use this branch or the [source ZIP](https://github.com/Bryantad/Sona/archive/3b4b90194c52ad5189ddc4f38705514dce8c2a94.zip).
> The automatic source archives on the [release page](https://github.com/Bryantad/Sona/releases/tag/0.17.0)
> point to 0.16.0. The attached `sona-0.17.0.vsix` is the 0.17.0 extension.

## Why Sona?

Most programs give you a result. Sona can also give you a portable receipt that
describes the exact Native Core program that ran, the capabilities it received,
the host-facing effects Sona observed, and whether execution succeeded. The
receipt omits source text, output bodies, raw paths, credentials, and
environment values by default.

That makes Sona useful when a local automation, build step, calculation, or
AI-assisted workflow needs a reviewable record instead of only a log line.

## Try Sona quickly

Use Python 3.11 or 3.12. From the root of this checkout, run these commands
in a fresh virtual environment to install the CLI and try [hello.sona](examples/hello.sona):

```sh
python -m pip install .
sona --version
sona run examples/hello.sona
```

Expected output from the last two commands:

```text
Sona 0.17.0
Hello from Sona 0.17.0!
```

Next, try [functions](examples/functions.sona), [control flow](examples/control_flow.sona),
or the [calculator](examples/calculator.sona). Run `sona --help` for more commands.

## Why not just Python?

Python remains an excellent general-purpose language, and Sona includes a
Python-hosted compatibility runtime for broad day-to-day use. Sona's distinct
focus is an integrated language workflow for explicit capabilities, Native
Core execution, Proof Mode receipts, and Guardian policy.

Proof Mode never silently claims that a Python-compatible run was Native. In
schema 1, receipt-producing execution is Native-only, records no Python or
fallback participation, and fails closed when Native Core is unavailable.

## Multiverse

What happens if a game can read a save but cannot write a new one?
[The save-game example](examples/multiverse/game.sona) tries to save Level 25,
reads the save back, and prints it.

With the matching Windows x64 Native Core and `sona-simulation-worker.exe`
in the same folder, set `SONA_NATIVE_BINARY` to the absolute path of the
Native `sona.exe` and run:

```sh
sona multiverse run examples/multiverse/game.sona --scenario save-game
```

Each simulation starts with a virtual save at Level 24. Normal storage
returns Level 25. Denied writes and full storage both leave the save at
Level 24, but the report shows a different reason for each failure.

Multiverse is a preview. Simulations do not produce Proof receipts or
change your real save. **Ordinary `sona run` can write a real `save.txt`.**

## What is Proof Mode?

Run a supported `.sona` program with Native Core and a new receipt path:

```bash
sona proof examples/hello.sona --receipt hello.sproof --engine native
sona proof verify hello.sproof
sona proof inspect hello.sproof
```

The receipt's deterministic self-hash supports integrity and consistency
checking. It is not a digital signature, signer identity, trusted timestamp,
hardware proof, or remote attestation. Guardian can add a local policy and
baseline binding; it does not turn the receipt into authenticated evidence.

### Proof Diff

Compare two existing receipts without rerunning either program:

```sh
sona proof diff before.sproof after.sproof
```

Proof Diff compares recorded effects, capabilities, exit status, and output
hashes. Two programs can print the same thing even when only one writes a file.
A match covers the recorded observations, not Guardian trust.

## What can I build today?

* Small command-line programs, calculations, and file-processing automation.
* Guardian-controlled Native workflows with explicit filesystem capabilities.
* Local AI-assisted workflows where the model remains outside the verification
  chain and only instrumented Native actions become Proof Mode evidence.
* Python-compatible applications using the broader standard library, including
  HTTP, while keeping those runs distinct from Native Proof Mode.
* Editor workflows with diagnostics, completion, navigation, and a CLI-backed
  Proof Mode Explorer in the Sona VS Code extension.

Native HTTP remains unavailable, so Sona does not claim verified network
effects for a successful HTTP operation in this release.

## VS Code

Download [sona-0.17.0.vsix](https://github.com/Bryantad/Sona/releases/download/0.17.0/sona-0.17.0.vsix).
In the Command Palette, choose **Extensions: Install from VSIX…** and select the file.

The extension does not install the Python CLI or Native tools. Set
`sona.cli.pythonPath` to the Python interpreter where you installed Sona.
In a trusted workspace, use **Sona: Compare Proof Receipts** for two local
receipts or **Sona: Run Multiverse** with the saved game example and Native
tools configured as above.

## Repository layout

* [sona/](sona/) — Python runtime, parser, and CLI
* [native/](native/) — Native Core and simulation worker
* [stdlib/](stdlib/) — standard library modules
* [examples/](examples/) — runnable Sona programs
* [lsp/](lsp/) and [vscode-extension/](vscode-extension/) — language server and editor support

## License

Sona is released under the MIT license. See [LICENSE](LICENSE).
