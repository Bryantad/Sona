import { spawn, SpawnOptions } from "child_process";
import type { ChildProcess } from "child_process";
import { Duplex, Readable } from "stream";

export interface SupervisorCompletion {
  code: number;
  bytes: number;
}

type SupervisorMessage =
  | { schema: 1; type: "complete"; code: number; bytes: number }
  | { schema: 1; type: "terminated" }
  | { schema: 1; type: "launch_error" }
  | { schema: 1; type: "release_error" };

export function spawnSupervisedPython(
  pythonPath: string,
  commandArgs: string[],
  options: SpawnOptions = {},
  spawnProcess: typeof spawn = spawn
): ChildProcess {
  return spawnProcess(
    pythonPath,
    ["-P", "-m", "sona._extension_cli_supervisor", "--", ...commandArgs],
    {
      ...options,
      detached: process.platform !== "win32",
      shell: false,
      windowsHide: true,
      stdio: ["pipe", "pipe", "pipe", "pipe", "pipe"]
    }
  );
}

export class SupervisorControl {
  private buffered = "";
  private completionValue?: SupervisorCompletion;
  private failureValue?: string;
  private released = false;
  private terminationCompleteValue = false;

  constructor(
    private readonly child: ChildProcess,
    private readonly capturedByteCount: () => number,
    private readonly onFailure: (reason: string) => void
  ) {
    const status = child.stdio[4] as Readable | null;
    const control = child.stdio[3] as Duplex | null;
    control?.on("error", () => this.fail("control pipe error"));
    if (!status) {
      this.fail("missing status pipe");
      return;
    }
    status.setEncoding("utf8");
    status.on("data", chunk => this.receive(String(chunk)));
    status.on("error", () => this.fail("status pipe error"));
    status.on("end", () => {
      if (!this.completionValue && !this.failureValue) {
        this.fail("status pipe closed before completion");
      }
    });
  }

  get completion(): SupervisorCompletion | undefined {
    return this.completionValue;
  }

  get failure(): string | undefined {
    return this.failureValue;
  }

  get terminationComplete(): boolean {
    return this.terminationCompleteValue;
  }

  requestTerminate(): boolean {
    const control = this.child.stdio[3] as Duplex | null;
    if (!control || this.terminationCompleteValue || control.destroyed || control.writableEnded) return false;
    try {
      control.end("terminate\n");
      return true;
    } catch {
      return false;
    }
  }

  markTerminated(): void {
    this.terminationCompleteValue = true;
  }

  private fail(reason: string): void {
    if (this.failureValue) return;
    this.failureValue = reason;
    this.onFailure(reason);
  }

  private receive(chunk: string): void {
    this.buffered += chunk;
    if (this.buffered.length > 4096) {
      this.fail("oversized status message");
      return;
    }
    while (true) {
      const newline = this.buffered.indexOf("\n");
      if (newline < 0) return;
      const line = this.buffered.slice(0, newline);
      this.buffered = this.buffered.slice(newline + 1);
      let message: SupervisorMessage;
      try {
        message = JSON.parse(line) as SupervisorMessage;
      } catch {
        this.fail("invalid status JSON");
        return;
      }
      if (!message || message.schema !== 1) {
        this.fail("unsupported status schema");
        return;
      }
      if (message.type === "complete") {
        if (!Number.isSafeInteger(message.code) || !Number.isSafeInteger(message.bytes) || message.bytes < 0) {
          this.fail("invalid completion fields");
          return;
        }
        if (this.completionValue) {
          this.fail("duplicate completion message");
          return;
        }
        this.completionValue = { code: message.code, bytes: message.bytes };
        this.tryRelease();
      } else if (message.type === "terminated") {
        this.terminationCompleteValue = true;
      } else if (message.type === "launch_error" || message.type === "release_error") {
        this.fail(message.type);
        return;
      } else {
        this.fail("unknown status message");
        return;
      }
    }
  }

  tryRelease(): void {
    if (!this.completionValue || this.failureValue || this.released) return;
    const observedBytes = this.capturedByteCount();
    if (observedBytes > this.completionValue.bytes) {
      this.fail("captured output exceeds reported byte count");
      return;
    }
    if (observedBytes !== this.completionValue.bytes) return;
    const control = this.child.stdio[3] as Duplex | null;
    if (!control) {
      this.fail("missing control pipe");
      return;
    }
    this.released = true;
    control.end("release\n");
  }
}

export function terminateSupervisedTree(child: ChildProcess, supervisor?: SupervisorControl): boolean {
  if (process.platform === "win32") {
    if (supervisor?.requestTerminate()) return true;
    return child.kill("SIGKILL");
  }
  if (!child.pid) return false;
  try {
    process.kill(-child.pid, "SIGKILL");
    supervisor?.markTerminated();
    return true;
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ESRCH") return false;
    throw error;
  }
}
