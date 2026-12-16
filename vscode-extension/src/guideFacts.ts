/** Bounded CLI transport only; Python owns verification and all explanation text. */
import { spawn } from "child_process";
import { spawnSupervisedPython, SupervisorControl, terminateSupervisedTree } from "./processSupervisor";
import { localizeForLocale } from "./localizationCore";
import type { MessageKey } from "./localizationCore";
import { GuideOptions, guideText } from "./guideModel";

type GuideFactsLocalizer = (key: MessageKey) => string;
const canonicalEnglish: GuideFactsLocalizer = key => localizeForLocale("en", key);
const MAX_CHECKED_FACTS_OUTPUT_BYTES = 2 * 1024 * 1024;

export function checkedFactArguments(kind: "proof" | "guardian", projectRoot: string, options: GuideOptions, receipt?: string, localizeMessage: GuideFactsLocalizer = canonicalEnglish): string[] {
  if (!projectRoot || (kind === "proof" && !receipt)) throw new Error(localizeMessage("guide.factsInputRequired"));
  const args = ["-P", "-m", "sona", "guide", kind];
  if (kind === "proof") args.push(receipt!);
  args.push("--project-root", projectRoot, "--json");
  if (options.mode) args.push("--mode", options.mode);
  if (options.style) args.push("--style", options.style);
  return args;
}

export function requestCheckedFacts(python: string, kind: "proof" | "guardian", projectRoot: string, options: GuideOptions, receipt?: string, localizeMessage: GuideFactsLocalizer = canonicalEnglish, spawnProcess: typeof spawn = spawn): Promise<unknown> {
  const args = checkedFactArguments(kind, projectRoot, options, receipt, localizeMessage);
  const env: NodeJS.ProcessEnv = { ...process.env, PYTHONIOENCODING: "utf-8" };
  delete env.PYTHONPATH;
  return new Promise((resolve, reject) => {
    const child = spawnSupervisedPython(python, args, { cwd: projectRoot, env }, spawnProcess);
    let stdout = "";
    let stderr = "";
    let capturedBytes = 0;
    let finished = false;
    let aborting = false;
    let abortError: Error | undefined;
    let cleanupTimer: NodeJS.Timeout | undefined;
    let timer: NodeJS.Timeout | undefined;
    const finish = (error?: Error, response?: unknown): void => {
      if (finished) return;
      finished = true;
      if (timer) clearTimeout(timer);
      if (cleanupTimer) clearTimeout(cleanupTimer);
      if (error) reject(error);
      else resolve(response);
    };
    const abort = (error: Error): void => {
      if (finished || aborting) return;
      aborting = true;
      abortError = error;
      try {
        terminateSupervisedTree(child, supervisor);
      } catch {
        abortError = new Error(localizeMessage("extension.commandTreeCleanupFailed"));
      }
      cleanupTimer = setTimeout(() => finish(
        new Error(localizeMessage("extension.commandTreeCleanupFailed"))
      ), 2000);
    };
    const supervisor = new SupervisorControl(child, () => capturedBytes, () => {
      abort(new Error(localizeMessage("guide.factsRequestFailed")));
    });
    timer = setTimeout(() => abort(
      new Error(localizeMessage("guide.factsRequestFailed"))
    ), 30000);
    const captureChunk = (stream: "stdout" | "stderr", chunk: Buffer | string): void => {
      if (finished || aborting) return;
      const bytes = Buffer.isBuffer(chunk) ? chunk.byteLength : Buffer.byteLength(chunk, "utf8");
      if (capturedBytes + bytes > MAX_CHECKED_FACTS_OUTPUT_BYTES) {
        abort(new Error(localizeMessage("guide.factsRequestFailed")));
        return;
      }
      capturedBytes += bytes;
      const text = Buffer.isBuffer(chunk) ? chunk.toString("utf8") : chunk;
      if (stream === "stdout") stdout += text;
      else stderr += text;
      supervisor.tryRelease();
    };
    child.stdout?.on("data", chunk => captureChunk("stdout", chunk));
    child.stderr?.on("data", chunk => captureChunk("stderr", chunk));
    child.on("error", () => finish(new Error(localizeMessage("guide.factsRequestFailed"))));
    child.on("close", code => {
      if (aborting) {
        finish(abortError ?? new Error(localizeMessage("guide.factsRequestFailed")));
        return;
      }
      if (supervisor.failure || !supervisor.completion) {
        finish(new Error(localizeMessage("guide.factsRequestFailed")));
        return;
      }
      code = supervisor.completion.code;
      if (finished) return;
      if (code !== 0 && code !== 1) {
        finish(new Error(localizeMessage("guide.factsRequestFailed")));
        return;
      }
      try {
        const response = JSON.parse(stdout);
        guideText(response, localizeMessage);
        if (response.status !== "unavailable" && (response.basis !== "provider-facts" || response.fact_kind !== kind)) {
          throw new Error();
        }
        finish(undefined, response);
      } catch {
        finish(new Error(localizeMessage("guide.factsRuntimeUnsupported")));
      }
    });
    child.stdin?.end();
  });
}
