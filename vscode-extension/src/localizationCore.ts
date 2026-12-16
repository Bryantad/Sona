export type SonaLocale = "en" | "es" | "ja" | "zh-CN";
export type MessageKey =
  | "guide.appliedBufferOnly"
  | "guide.applyProposal"
  | "guide.documentChanged"
  | "guide.explainSelectionRequired"
  | "guide.noDiagnostic"
  | "guide.diagnosticTitle"
  | "guide.lineDescription"
  | "guide.explainProofTitle"
  | "guide.proofReceiptFilter"
  | "guide.chooseProject"
  | "guide.localReceiptOnly"
  | "guide.localWorkspaceOnly"
  | "guide.checkedFactsTrustedRequired"
  | "guide.factsInputRequired"
  | "guide.factsRequestFailed"
  | "guide.factsRuntimeUnsupported"
  | "guide.completeCheckedFacts"
  | "guide.openCompleteJson"
  | "guide.focusCompleteFacts"
  | "guide.reviewFix"
  | "guide.applyFix"
  | "guide.previewFix"
  | "guide.fixPreviewTitle"
  | "guide.documentClosed"
  | "guide.guidedMode"
  | "guide.guidedModeDescription"
  | "guide.balancedMode"
  | "guide.balancedModeDescription"
  | "guide.expertMode"
  | "guide.expertModeDescription"
  | "guide.chooseDetailTitle"
  | "guide.chooseDetailPlaceholder"
  | "guide.unavailable"
  | "guide.proposalInvalid"
  | "guide.proposalJsonInvalid"
  | "guide.proposalShapeInvalid"
  | "guide.proposalReplacementRequired"
  | "guide.replacementTooLarge"
  | "guide.selectionRefresh"
  | "guide.runtimeContractUnsupported"
  | "guide.responseInvalid"
  | "guide.editRangeInvalid"
  | "guide.editOutsideDocument"
  | "guide.editOutsideLine"
  | "guide.fixPreviewInvalid"
  | "guide.fixEditInvalid"
  | "guide.fixSourceChanged"
  | "guide.fixExpectedTextChanged"
  | "guide.fixesOverlap"
  | "guide.previewExpired"
  | "guide.firstUseMessage"
  | "guide.chooseGuidanceDetail"
  | "guide.localSourceRequired"
  | "guide.contextTooLarge"
  | "guide.workspaceRequired"
  | "guide.proposeEditTitle"
  | "guide.proposeEditPrompt"
  | "guide.proposeEditPlaceholder"
  | "guide.instructionRequired"
  | "guide.instructionTooLong"
  | "guide.proposalDiffTitle"
  | "guide.proposalDocumentClosed"
  | "guide.policyDenied"
  | "guide.capabilityDenied"
  | "guide.editNotApplied"
  | "guide.rejectedProposal"
  | "guide.noFallback"
  | "guide.openSonaDocument"
  | "guide.reviewProposal"
  | "guide.selectionRequired"
  | "guide.trustedWorkspaceRequired"
  | "welcome.message"
  | "welcome.getStarted"
  | "welcome.documentation"
  | "aiConsole.title"
  | "aiConsole.loadingProviders"
  | "aiConsole.agentSelector"
  | "aiConsole.activeAgent"
  | "aiConsole.contextToggles"
  | "aiConsole.currentFile"
  | "aiConsole.selectedText"
  | "aiConsole.workspaceSummary"
  | "aiConsole.diagnostics"
  | "aiConsole.chatMessages"
  | "aiConsole.messageAriaLabel"
  | "aiConsole.askSona"
  | "aiConsole.clearChat"
  | "aiConsole.send"
  | "aiConsole.sending"
  | "aiConsole.enterPrompt"
  | "aiConsole.noResponse"
  | "aiConsole.providerStatusUnavailable"
  | "aiConsole.unsupportedTask"
  | "aiConsole.backendTimedOut"
  | "aiConsole.backendOutputLimit"
  | "aiConsole.backendExited"
  | "aiConsole.backendNoSummary"
  | "aiConsole.backendResponseInvalid"
  | "aiConsole.backendLaunchFailed"
  | "aiConsole.providerReady"
  | "aiConsole.providerNotConfigured"
  | "aiConsole.noMessages"
  | "aiConsole.you"
  | "aiConsole.configured"
  | "aiConsole.notConfigured"
  | "aiConsole.agent.sona.description"
  | "aiConsole.agent.qwen.description"
  | "aiConsole.agent.claude.description"
  | "aiConsole.agent.codex.description"
  | "aiConsole.agent.local.description"
  | "lsp.dependencyUnavailable"
  | "lsp.copyInstallCommand"
  | "lsp.openOutput"
  | "lsp.installCommandCopied"
  | "lsp.serverUnavailable"
  | "lsp.guideRequestFailed"
  | "lsp.localInferenceFailed"
  | "lsp.capabilityPreparationFailed"
  | "lsp.capabilityConsumptionFailed"
  | "lsp.resolvedPythonPath"
  | "lsp.dependencyCheckFailed"
  | "lsp.installWith"
  | "lsp.startSkipped"
  | "lsp.starting"
  | "lsp.stateChanged"
  | "lsp.startFailed"
  | "lsp.stopFailed"
  | "extension.openFileFirst"
  | "extension.openSonaFile"
  | "extension.saveFileFirst"
  | "extension.syntaxCheckPassed"
  | "extension.fileFormatted"
  | "extension.syntaxErrorsFound"
  | "extension.formattingFailed"
  | "extension.selectCodeToExplain"
  | "extension.saveBeforeExplain"
  | "extension.saveBeforeSuggestions"
  | "extension.suggestionTaskPlaceholder"
  | "extension.suggestionTaskPrompt"
  | "extension.suggestionsFailed"
  | "extension.explanationFailed"
  | "extension.planSelectionRequired"
  | "extension.reviewSelectionRequired"
  | "extension.codeExplanationTitle"
  | "extension.selectedCode"
  | "extension.explanation"
  | "extension.suggestionsTitle"
  | "extension.yourRequest"
  | "extension.suggestedResult"
  | "extension.planTitle"
  | "extension.reviewTitle"
  | "extension.transpiledTo"
  | "extension.transpilationFailed"
  | "extension.profileTitle"
  | "extension.profileFailed"
  | "extension.benchmarkTitle"
  | "extension.benchmarkFailed"
  | "extension.systemInfoTitle"
  | "extension.systemInfoFailed"
  | "extension.helpTitle"
  | "extension.helpFailed"
  | "extension.commandFailed"
  | "extension.runOutputTitle"
  | "extension.runFailurePrefix"
  | "extension.runFailed"
  | "extension.runTruncatedWarning"
  | "extension.runTransformedSourceWarning"
  | "extension.commandExitCode"
  | "extension.commandTimedOut"
  | "extension.commandOutputLimit"
  | "extension.commandTreeCleanupFailed"
  | "extension.cliLaunchFailed"
  | "extension.workspaceActionRun"
  | "extension.workspaceActionProof"
  | "extension.workspaceActionGuardian"
  | "extension.workspaceUntrusted"
  | "extension.cliCommandRunning"
  | "extension.cliCommandSucceeded"
  | "extension.cliCommandFailed"
  | "extension.cliDetected"
  | "extension.cliCheckFailed"
  | "extension.cliAvailableTooltip"
  | "extension.cliMissingTooltip"
  | "extension.statusBarTooltip"
  | "setup.azureEndpoint"
  | "setup.azureApiKey"
  | "setup.azureDeployment"
  | "setup.providerLocal"
  | "setup.providerLocalDescription"
  | "setup.providerAzure"
  | "setup.providerAzureDescription"
  | "setup.providerPlaceholder"
  | "setup.ollamaModel"
  | "setup.completed"
  | "setup.azureFailed"
  | "setup.manualFailed"
  | "setup.chooseFolderTitle"
  | "setup.useFolder"
  | "setup.registryReachable"
  | "setup.registryCheckFailed"
  | "setup.actionAzure"
  | "setup.actionManual"
  | "setup.actionHelp"
  | "setup.outputAzureTitle"
  | "setup.outputManualTitle"
  | "welcome.title"
  | "welcome.description"
  | "welcome.setupAzure"
  | "welcome.setupManual"
  | "welcome.displayPreference"
  | "display.standard"
  | "display.standardDescription"
  | "display.focused"
  | "display.focusedDescription"
  | "display.readable"
  | "display.readableDescription"
  | "display.preferencePlaceholder"
  | "display.preferenceSet"
  | "runtime.refreshing"
  | "runtime.statusUnavailable"
  | "runtime.statusDiagnostic"
  | "runtime.localAI"
  | "runtime.workflows"
  | "runtime.services"
  | "runtime.guardian"
  | "runtime.proofMode"
  | "runtime.resourceBudgets"
  | "runtime.processLocal"
  | "runtime.projectScoped"
  | "runtime.noResumeExecution"
  | "proofExplorer.programRedacted"
  | "proofExplorer.bytecodeSource"
  | "proofExplorer.source"
  | "proofExplorer.execution"
  | "proofExplorer.executionSuccess"
  | "proofExplorer.executionFailed"
  | "proofExplorer.executionDetail"
  | "proofExplorer.runtimeDiagnostic"
  | "proofExplorer.receipt"
  | "proofExplorer.verified"
  | "proofExplorer.openReceipt"
  | "proofExplorer.runtime"
  | "proofExplorer.python"
  | "proofExplorer.involved"
  | "proofExplorer.notInvolved"
  | "proofExplorer.fallback"
  | "proofExplorer.used"
  | "proofExplorer.notUsed"
  | "proofExplorer.guardian"
  | "proofExplorer.bound"
  | "proofExplorer.unbound"
  | "proofExplorer.sourceRevision"
  | "proofExplorer.provenanceCaveat"
  | "proofExplorer.capabilities"
  | "proofExplorer.observedEffects"
  | "proofExplorer.evidenceIdentities"
  | "proofExplorer.identityNativeBinary"
  | "proofExplorer.identityContainer"
  | "proofExplorer.identityStdout"
  | "proofExplorer.identityStderr"
  | "proofExplorer.identityReceipt"
  | "proofExplorer.granted"
  | "proofExplorer.denied"
  | "proofExplorer.observation"
  | "proofExplorer.observations"
  | "proofExplorer.noEffects"
  | "proofExplorer.running"
  | "proofExplorer.command"
  | "proofExplorer.failed"
  | "proofExplorer.invalid"
  | "proofExplorer.unavailable"
  | "proofExplorer.detailsUnavailable"
  | "proofExplorer.noReceipt"
  | "proofExplorer.runOrInspect"
  | "proofExplorer.inspectReceipt"
  | "proofExplorer.notifyReceiptVerified"
  | "proofExplorer.notifyReceiptValid"
  | "proofExplorer.notifyReceiptInvalid"
  | "proofExplorer.notifyReceiptVerificationFailed"
  | "proofExplorer.notifyInspectionUnavailable"
  | "proofExplorer.notifyGuardianExplainSuccess"
  | "proofExplorer.notifyGuardianExplainUnavailable"
  | "proofExplorer.chooseVerifyReceipt"
  | "proofExplorer.chooseInspectReceipt"
  | "proofDiff.title"
  | "multiverse.scope"
  | "multiverse.summary"
  | "multiverse.completed"
  | "multiverse.write_denied"
  | "multiverse.storage_full"
  | "multiverse.program_error"
  | "multiverse.granted"
  | "multiverse.denied"
  | "multiverse.same"
  | "multiverse.first"
  | "multiverse.end"
  | "multiverse.runner_unavailable"
  | "multiverse.invalid_source"
  | "multiverse.invalid_scenario"
  | "multiverse.unsupported"
  | "multiverse.limit_exceeded"
  | "multiverse.cancelled"
  | "multiverse.internal_error"
  | "multiverse.title"
  | "multiverse.snapshot"
  | "multiverse.select"
  | "multiverse.upgrade"
  | "multiverse.preview"
  | "multiverse.limits"
  | "proofDiff.upgrade"
  | "proofDiff.failed"
  | "proofDiff.before"
  | "proofDiff.after"
  | "proofDiff.changed"
  | "proofDiff.same"
  | "proofDiff.first"
  | "proofDiff.order"
  | "proofDiff.unknown"
  | "proofDiff.context"
  | "proofDiff.limits"
  | "proofDiff.coverage"
  | "proofDiff.streams"
  | "proofDiff.sameOutput"
  | "proofExplorer.chooseOpenReceipt"
  | "proofExplorer.chooseGuardianReceipt"
  | "proofExplorer.receiptFileFilter"
  | "proofExplorer.allFilesFilter"
  | "proofExplorer.saveReceiptTitle"
  | "proofExplorer.createReceiptLabel"
  | "proofExplorer.receiptAlreadyExists"
  | "proofExplorer.nativeExecutionFailed"
  | "proofExplorer.executionFailedOpenOutput"
  | "proofExplorer.executionCompleted"
  | "proofExplorer.executionCompletedUnverified"
  | "proofExplorer.notifyVerificationOutputUnavailable"
  | "proofExplorer.notifyOpenReceiptUnavailable"
  | "proofExplorer.outputInspection"
  | "proofExplorer.outputRun"
  | "proofExplorer.outputVerification"
  | "proofExplorer.outputGuardianExplanation";

const messages: Record<SonaLocale, Record<MessageKey, string>> = {
  en: {
    "guide.appliedBufferOnly": "Authorized proposal applied to the editor buffer only; save the file when ready.",
    "guide.applyProposal": "Apply proposal",
    "guide.documentChanged": "The document or selection changed. Request a fresh proposal. No changes were applied.",
    "guide.explainSelectionRequired": "Select the Sona code you want explained.",
    "guide.noDiagnostic": "No Sona diagnostic is available for this document.",
    "guide.diagnosticTitle": "Sona Guide: Explain Diagnostic",
    "guide.lineDescription": "Line {line}",
    "guide.explainProofTitle": "Explain Proof Mode Receipt",
    "guide.proofReceiptFilter": "Proof Mode receipts",
    "guide.chooseProject": "Choose the project whose runtime and preferences should be used",
    "guide.localReceiptOnly": "Select a local receipt file.",
    "guide.localWorkspaceOnly": "Select a local workspace project.",
    "guide.checkedFactsTrustedRequired": "Checked-fact explanations require a trusted workspace before starting Python.",
    "guide.factsInputRequired": "Select the intended project and receipt first.",
    "guide.factsRequestFailed": "Sona Guide could not complete the checked-fact request. Check the selected Python runtime and its time/output limits.",
    "guide.factsRuntimeUnsupported": "The selected Sona runtime did not return supported Guide facts. Update the runtime and retry.",
    "guide.completeCheckedFacts": "Sona Guide preserves the complete checked facts.",
    "guide.openCompleteJson": "Open complete JSON",
    "guide.focusCompleteFacts": "Guide Focus preserves every canonical diagnostic.",
    "guide.reviewFix": "Review the Sona Guide edit before applying it.",
    "guide.applyFix": "Apply fix",
    "guide.previewFix": "Preview Sona Guide fix",
    "guide.fixPreviewTitle": "Sona Guide: Fix Preview",
    "guide.documentClosed": "The document is closed. Reopen it and request a new fix.",
    "guide.guidedMode": "Guided",
    "guide.guidedModeDescription": "Explanations, examples, and next steps",
    "guide.balancedMode": "Balanced",
    "guide.balancedModeDescription": "Concise explanations and next steps",
    "guide.expertMode": "Expert",
    "guide.expertModeDescription": "Compact diagnostics and facts",
    "guide.chooseDetailTitle": "Sona Guide: Choose guidance detail",
    "guide.chooseDetailPlaceholder": "You can change this at any time in Sona Guide settings.",
    "guide.unavailable": "Sona Guide is unavailable.",
    "guide.proposalInvalid": "Sona Guide returned an oversized or invalid edit proposal.",
    "guide.proposalJsonInvalid": "Sona Guide could not parse the model's edit proposal. No changes were applied.",
    "guide.proposalShapeInvalid": "Sona Guide returned an invalid edit proposal. No changes were applied.",
    "guide.proposalReplacementRequired": "Sona Guide expected exactly one replacement string. No changes were applied.",
    "guide.replacementTooLarge": "The proposed replacement exceeds the 64 KiB limit.",
    "guide.selectionRefresh": "Refresh the selection against the current document.",
    "guide.runtimeContractUnsupported": "The selected Sona runtime does not support the Guide JSON contract. Update it and reload VS Code.",
    "guide.responseInvalid": "The Sona Guide response is invalid or too large.",
    "guide.editRangeInvalid": "The Guide edit range is invalid.",
    "guide.editOutsideDocument": "The Guide edit is outside the document.",
    "guide.editOutsideLine": "The Guide edit is outside the line.",
    "guide.fixPreviewInvalid": "The Guide fix preview is invalid.",
    "guide.fixEditInvalid": "The Guide fix does not match this document or contain valid text.",
    "guide.fixSourceChanged": "The document changed. Request a fresh fix preview.",
    "guide.fixExpectedTextChanged": "The expected text changed. Request a fresh fix preview.",
    "guide.fixesOverlap": "Guide fixes overlap. Refresh the preview.",
    "guide.previewExpired": "This Guide preview expired. Request a new one.",
    "guide.firstUseMessage": "Sona Guide can explain diagnostics and selections offline.",
    "guide.chooseGuidanceDetail": "Choose guidance detail",
    "guide.localSourceRequired": "AI edit proposals require a local Sona file.",
    "guide.contextTooLarge": "The selected code exceeds the 8 KiB local Guide context limit.",
    "guide.workspaceRequired": "Choose a local workspace folder first.",
    "guide.proposeEditTitle": "Sona Guide: Propose a local AI edit",
    "guide.proposeEditPrompt": "Describe the change. Only the selected code is sent as source context.",
    "guide.proposeEditPlaceholder": "For example: simplify this function without changing its behavior",
    "guide.instructionRequired": "Enter an edit instruction.",
    "guide.instructionTooLong": "Keep the instruction under 4 KiB.",
    "guide.proposalDiffTitle": "Sona Guide: Local AI Edit Proposal",
    "guide.proposalDocumentClosed": "The source document closed during review. Reopen it and request a fresh proposal. No changes were applied.",
    "guide.policyDenied": "Trusted policy did not authorize this editor-buffer change.",
    "guide.capabilityDenied": "The exact one-shot editor capability was denied.",
    "guide.editNotApplied": "The edit could not be applied. Request a fresh preview.",
    "guide.rejectedProposal": "Sona rejected the proposed edit. No changes were applied.",
    "guide.noFallback": "Direct local inference failed; no provider fallback was attempted.",
    "guide.openSonaDocument": "Open a Sona source document first.",
    "guide.reviewProposal": "Sona validated this local-model proposal. Review the diff before applying it to the editor buffer.",
    "guide.selectionRequired": "Select the Sona code you want the local model to replace.",
    "guide.trustedWorkspaceRequired": "AI edit proposals require a trusted workspace before starting a local provider.",
    "welcome.message": "Welcome to Sona. Trusted developer workflows are ready to use.",
    "welcome.getStarted": "Get Started",
    "welcome.documentation": "Documentation",
    "aiConsole.title": "Sona AI Console",
    "aiConsole.loadingProviders": "Loading providers...",
    "aiConsole.agentSelector": "Agent selector",
    "aiConsole.activeAgent": "Active agent:",
    "aiConsole.contextToggles": "Context options",
    "aiConsole.currentFile": "current file",
    "aiConsole.selectedText": "selected text",
    "aiConsole.workspaceSummary": "workspace summary",
    "aiConsole.diagnostics": "diagnostics",
    "aiConsole.chatMessages": "Chat messages",
    "aiConsole.messageAriaLabel": "Message",
    "aiConsole.askSona": "Ask Sona...",
    "aiConsole.clearChat": "Clear chat",
    "aiConsole.send": "Send",
    "aiConsole.sending": "Sending...",
    "aiConsole.enterPrompt": "Enter a prompt before sending.",
    "aiConsole.noResponse": "No response returned.",
    "aiConsole.providerStatusUnavailable": "Provider status unavailable.",
    "aiConsole.unsupportedTask": "Sona AI Console handles developer tasks, not general chat.",
    "aiConsole.backendTimedOut": "The Sona backend task timed out after {timeout} ms.",
    "aiConsole.backendOutputLimit": "Sona backend output exceeded the {limit}-byte limit; the process was stopped.",
    "aiConsole.backendExited": "The Sona backend task exited with status {code}.",
    "aiConsole.backendNoSummary": "Sona returned no task summary.",
    "aiConsole.backendResponseInvalid": "Sona returned an invalid backend response.",
    "aiConsole.backendLaunchFailed": "Sona could not start the task runtime.",
    "aiConsole.providerReady": "{agent} provider ready.",
    "aiConsole.providerNotConfigured": "{agent} provider not configured.",
    "aiConsole.noMessages": "No messages yet.",
    "aiConsole.you": "You",
    "aiConsole.configured": "configured",
    "aiConsole.notConfigured": "not configured",
    "aiConsole.agent.sona.description": "Local deterministic Sona assistant. No network calls.",
    "aiConsole.agent.qwen.description": "Provider-ready Qwen mode backed by configured local Ollama.",
    "aiConsole.agent.claude.description": "Placeholder for a future Claude provider.",
    "aiConsole.agent.codex.description": "Placeholder for a future Codex provider. Does not control external extensions.",
    "aiConsole.agent.local.description": "Local deterministic assistant. No network calls.",
    "lsp.dependencyUnavailable": "The selected Python environment cannot load the Sona language server. Install or upgrade sona-lang, then reload VS Code.",
    "lsp.copyInstallCommand": "Copy install command",
    "lsp.openOutput": "Open Sona LSP output",
    "lsp.installCommandCopied": "Copied install command for Sona LSP dependency.",
    "lsp.serverUnavailable": "The Sona language server is unavailable. Check the Sona LSP output and selected Python runtime.",
    "lsp.guideRequestFailed": "Sona Guide could not answer this request. Update the selected Sona runtime and reload VS Code.",
    "lsp.localInferenceFailed": "Sona Guide direct local inference failed. No provider fallback was attempted.",
    "lsp.capabilityPreparationFailed": "Editor capability preparation failed. No editor-buffer change was applied.",
    "lsp.capabilityConsumptionFailed": "Editor capability consumption failed. No editor-buffer change was applied.",
    "lsp.resolvedPythonPath": "Sona LSP selected Python: {path}",
    "lsp.dependencyCheckFailed": "Sona LSP dependency check failed: {details}",
    "lsp.installWith": "Activate the Python environment selected for Sona, then run: {command}",
    "lsp.startSkipped": "Sona LSP start skipped: {reason}",
    "lsp.starting": "Starting Sona LSP: {command}",
    "lsp.stateChanged": "Sona LSP state: {oldState} -> {newState}",
    "lsp.startFailed": "Sona LSP failed to start: {reason}",
    "lsp.stopFailed": "Sona LSP stop failed: {reason}",
    "extension.openFileFirst": "Open a file first.",
    "extension.openSonaFile": "Please open a .{extension} file.",
    "extension.saveFileFirst": "Save the file before running this command.",
    "extension.syntaxCheckPassed": "Syntax check passed.",
    "extension.fileFormatted": "File formatted successfully.",
    "extension.syntaxErrorsFound": "Syntax errors found: {error}",
    "extension.formattingFailed": "Formatting failed: {error}",
    "extension.selectCodeToExplain": "Please select code to explain.",
    "extension.saveBeforeExplain": "Save the file before explaining code.",
    "extension.saveBeforeSuggestions": "Save a file before getting suggestions.",
    "extension.suggestionTaskPlaceholder": "Describe the developer task...",
    "extension.suggestionTaskPrompt": "Sona will return governed developer-task suggestions.",
    "extension.suggestionsFailed": "Suggestions failed: {error}",
    "extension.explanationFailed": "Explanation failed: {error}",
    "extension.planSelectionRequired": "Select text to create a plan.",
    "extension.reviewSelectionRequired": "Select text to review.",
    "extension.codeExplanationTitle": "Code Explanation",
    "extension.selectedCode": "Selected Code",
    "extension.explanation": "Explanation",
    "extension.suggestionsTitle": "AI Suggestions",
    "extension.yourRequest": "Your Request",
    "extension.suggestedResult": "Suggested Result",
    "extension.planTitle": "AI Plan",
    "extension.reviewTitle": "AI Review",
    "extension.transpiledTo": "Transpiled to: {path}",
    "extension.transpilationFailed": "Transpilation failed: {error}",
    "extension.profileTitle": "Performance Profile",
    "extension.profileFailed": "Profiling failed",
    "extension.benchmarkTitle": "Benchmark Results",
    "extension.benchmarkFailed": "Benchmarking failed",
    "extension.systemInfoTitle": "Sona System Info",
    "extension.systemInfoFailed": "Info failed",
    "extension.helpTitle": "Sona Help",
    "extension.helpFailed": "Help failed",
    "extension.commandFailed": "{title} failed: {error}",
    "extension.runOutputTitle": "Sona Run Output",
    "extension.runFailurePrefix": "Run failed",
    "extension.runFailed": "Run failed. Open the Sona output for details.",
    "extension.runTruncatedWarning": "[WARN] Sona run output was truncated for the editor transport.",
    "extension.runTransformedSourceWarning": "[WARN] Runtime diagnostics were not published because this run used transformed source mapping.",
    "extension.commandExitCode": "Command exited with code {code}",
    "extension.commandTimedOut": "Command timed out after {timeout} ms",
    "extension.commandOutputLimit": "Command output exceeded the {limit}-byte limit; the process was stopped.",
    "extension.commandTreeCleanupFailed": "Sona could not confirm that the command process tree stopped; a child process may still be running.",
    "extension.cliLaunchFailed": "Sona could not start the selected Python runtime. Check its path and permissions.",
    "extension.workspaceActionRun": "Run Sona",
    "extension.workspaceActionProof": "Run with Proof Mode",
    "extension.workspaceActionGuardian": "Explain with Guardian",
    "extension.workspaceUntrusted": "{action} is disabled until this workspace is trusted.",
    "extension.cliCommandRunning": "Running: {command}",
    "extension.cliCommandSucceeded": "Command succeeded",
    "extension.cliCommandFailed": "Command failed: {error}",
    "extension.cliDetected": "[OK] Sona CLI detected: {version}",
    "extension.cliCheckFailed": "[WARN] Sona CLI check failed: {error}",
    "extension.cliAvailableTooltip": "Sona CLI Available - {version}",
    "extension.cliMissingTooltip": "Sona CLI not found - Click for help",
    "extension.statusBarTooltip": "Sona Language Support - Click for info",
    "setup.azureEndpoint": "Azure OpenAI endpoint",
    "setup.azureApiKey": "Azure OpenAI API key",
    "setup.azureDeployment": "Azure OpenAI deployment name",
    "setup.providerLocal": "Local Ollama",
    "setup.providerLocalDescription": "Use an installed Qwen coder model",
    "setup.providerAzure": "Azure OpenAI",
    "setup.providerAzureDescription": "Use endpoint, key, and deployment",
    "setup.providerPlaceholder": "Choose Sona AI provider",
    "setup.ollamaModel": "Ollama model name",
    "setup.completed": "Sona AI setup opened .env. Edit values, save, then check the connection.",
    "setup.azureFailed": "Azure setup failed: {error}",
    "setup.manualFailed": "Manual setup failed: {error}",
    "setup.registryReachable": "Sona model registry is reachable.",
    "setup.registryCheckFailed": "Sona model registry check failed.",
    "setup.actionAzure": "Setup Azure",
    "setup.actionManual": "Manual Setup",
    "setup.actionHelp": "Help",
    "setup.outputAzureTitle": "Sona AI Setup",
    "setup.outputManualTitle": "Sona Manual AI Setup",
    "welcome.title": "Welcome to Sona",
    "welcome.description": "Explore Sona's local AI, deterministic Guide, Proof Mode, and Guardian workflows.",
    "welcome.setupAzure": "Set Up Azure OpenAI",
    "welcome.setupManual": "Manual Setup",
    "welcome.displayPreference": "Display Preference",
    "setup.chooseFolderTitle": "Choose where Sona should create or open .env",
    "setup.useFolder": "Use Folder for Sona Setup",
    "display.standard": "Standard",
    "display.standardDescription": "Default editor presentation",
    "display.focused": "Focused",
    "display.focusedDescription": "Reduced visual noise and fewer interruptions",
    "display.readable": "Readable",
    "display.readableDescription": "More spacious text-oriented presentation",
    "display.preferencePlaceholder": "Select a Sona display preference",
    "display.preferenceSet": "Display preference set to: {preference}",
    "runtime.refreshing": "Refreshing runtime status…",
    "runtime.statusUnavailable": "Runtime status unavailable",
    "runtime.statusDiagnostic": "Run `sona runtime status --format json` to diagnose",
    "runtime.localAI": "Local AI",
    "runtime.workflows": "Workflows",
    "runtime.services": "Services",
    "runtime.guardian": "Guardian",
    "runtime.proofMode": "Proof Mode",
    "runtime.resourceBudgets": "Resource budgets",
    "runtime.processLocal": "Process-local",
    "runtime.projectScoped": "Project-scoped",
    "runtime.noResumeExecution": "Journal reads do not resume or execute work",
    "proofExplorer.programRedacted": "Program identity redacted",
    "proofExplorer.bytecodeSource": "source-backed bytecode",
    "proofExplorer.source": "source",
    "proofExplorer.execution": "Execution",
    "proofExplorer.executionSuccess": "Success",
    "proofExplorer.executionFailed": "Failed",
    "proofExplorer.executionDetail": "{status} · exit {code} · {duration} ms",
    "proofExplorer.runtimeDiagnostic": "Runtime diagnostic: {id}",
    "proofExplorer.receipt": "Receipt",
    "proofExplorer.verified": "Verified",
    "proofExplorer.openReceipt": "Open Proof Mode Receipt",
    "proofExplorer.runtime": "Runtime",
    "proofExplorer.python": "Python",
    "proofExplorer.involved": "Involved",
    "proofExplorer.notInvolved": "Not involved",
    "proofExplorer.fallback": "Fallback",
    "proofExplorer.used": "Used",
    "proofExplorer.notUsed": "Not used",
    "proofExplorer.guardian": "Guardian",
    "proofExplorer.bound": "Bound",
    "proofExplorer.unbound": "Unbound",
    "proofExplorer.sourceRevision": "Source revision",
    "proofExplorer.provenanceCaveat": "Build-supplied correlation identity; this is not authenticated provenance.",
    "proofExplorer.capabilities": "Capabilities",
    "proofExplorer.observedEffects": "Observed Effects",
    "proofExplorer.evidenceIdentities": "Evidence Identities",
    "proofExplorer.identityNativeBinary": "native binary",
    "proofExplorer.identityContainer": "container",
    "proofExplorer.identityStdout": "stdout",
    "proofExplorer.identityStderr": "stderr",
    "proofExplorer.identityReceipt": "receipt",
    "proofExplorer.granted": "granted",
    "proofExplorer.denied": "denied",
    "proofExplorer.observation": "observation",
    "proofExplorer.observations": "observations",
    "proofExplorer.noEffects": "No effects recorded",
    "proofExplorer.running": "Running {program}",
    "proofExplorer.command": "Proof Mode command",
    "proofExplorer.failed": "Failed",
    "proofExplorer.invalid": "Invalid",
    "proofExplorer.unavailable": "Unavailable",
    "proofExplorer.detailsUnavailable": "Receipt details unavailable",
    "proofExplorer.noReceipt": "No receipt inspected",
    "proofExplorer.runOrInspect": "Run or inspect Proof Mode",
    "proofExplorer.inspectReceipt": "Inspect Proof Mode Receipt",
    "proofExplorer.notifyReceiptVerified": "Proof Mode receipt verified.",
    "proofExplorer.notifyReceiptValid": "Proof Mode receipt is valid and ready to inspect.",
    "proofExplorer.notifyReceiptInvalid": "{id}: receipt is invalid.",
    "proofExplorer.notifyReceiptVerificationFailed": "{id}: receipt verification failed.",
    "proofExplorer.notifyInspectionUnavailable": "Proof Mode inspection output could not be displayed. Open the Sona output for details.",
    "proofExplorer.notifyGuardianExplainSuccess": "Guardian explanation is available in the Sona output.",
    "proofExplorer.notifyGuardianExplainUnavailable": "Guardian could not explain this receipt. Open the Sona output for the governed result.",
    "proofExplorer.chooseVerifyReceipt": "Verify Receipt",
    "proofExplorer.chooseInspectReceipt": "Inspect Receipt",
    "proofDiff.title": "Compare Proof Receipts",
    "multiverse.scope": "Virtual files only. This is not Proof of execution.",
    "multiverse.summary": "{profile}  |  {status}  |  write: {grant}  |  stdout: {size} B",
    "multiverse.completed": "completed",
    "multiverse.write_denied": "write denied",
    "multiverse.storage_full": "write failed (storage full)",
    "multiverse.program_error": "program failed",
    "multiverse.granted": "granted",
    "multiverse.denied": "denied",
    "multiverse.same": "No event differs from normal.",
    "multiverse.first": "First difference at event {index}: {before} → {after}",
    "multiverse.end": "end of trace",
    "multiverse.runner_unavailable": "Select a matching Native installation with its simulation worker using SONA_NATIVE_BINARY.",
    "multiverse.invalid_source": "Check the local .sona file for changes, syntax or read errors.",
    "multiverse.invalid_scenario": "Use --scenario save-game.",
    "multiverse.unsupported": "This simulation does not support the requested operation or import.",
    "multiverse.limit_exceeded": "Simulation limit exceeded. Try a smaller program.",
    "multiverse.cancelled": "Simulation cancelled.",
    "multiverse.internal_error": "Simulation failed. No comparison is available.",
    "multiverse.title": "Run Multiverse",
    "multiverse.snapshot": "Source: {bytes} B · {digest}",
    "multiverse.select": "Open a saved local .sona file in a trusted workspace.",
    "multiverse.upgrade": "Select Sona CLI 0.17.0 or newer and a matching Native installation.",
    "multiverse.preview": "All worlds can read and print. normal: writes allowed. write_denied: writes blocked. storage_full: writes allowed but fail before saving.",
    "multiverse.limits": "Source: {source} B · {tokens} tokens · nesting {depth} · {steps} expression steps\nPer world: {files} files · {data} B total · {string} B/string · {stdout} B stdout · {events} events · {instructions} instructions\nRun: {time} ms · {transport} B response",
    "proofDiff.upgrade": "Select Sona CLI 0.17.0 or later to compare receipts.",
    "proofDiff.failed": "Comparison unavailable. Check the receipt files and Sona CLI.",
    "proofDiff.before": "Before",
    "proofDiff.after": "After",
    "proofDiff.changed": "Recorded behavior changed.",
    "proofDiff.same": "No change in compared observations.",
    "proofDiff.first": "First different effect: {index}",
    "proofDiff.order": "Only the order of effects changed.",
    "proofDiff.unknown": "Unclassified operations changed; labels withheld.",
    "proofDiff.context": "Context changed: {fields}",
    "proofDiff.limits": "Recorded effects only. Targets cannot be compared. Guardian trust not checked.",
    "proofDiff.coverage": "Limited coverage: {flags}",
    "proofDiff.streams": "Output changed: {streams}",
    "proofDiff.sameOutput": "stdout and stderr digests and sizes match.",
    "proofExplorer.chooseOpenReceipt": "Open Receipt",
    "proofExplorer.chooseGuardianReceipt": "Explain Receipt with Guardian",
    "proofExplorer.receiptFileFilter": "Proof Mode receipts",
    "proofExplorer.allFilesFilter": "All files",
    "proofExplorer.saveReceiptTitle": "Save Proof Mode Receipt",
    "proofExplorer.createReceiptLabel": "Create Receipt",
    "proofExplorer.receiptAlreadyExists": "Proof Mode will not overwrite an existing receipt. Choose a new receipt path.",
    "proofExplorer.nativeExecutionFailed": "Native Proof Mode execution failed safely.",
    "proofExplorer.executionFailedOpenOutput": "Proof Mode execution failed. Open the Sona output for the diagnostic.",
    "proofExplorer.executionCompleted": "Proof Mode completed for {program}. The receipt was verified.",
    "proofExplorer.executionCompletedUnverified": "Proof Mode execution completed, but the receipt did not pass shared verification.",
    "proofExplorer.notifyVerificationOutputUnavailable": "Proof Mode verification output could not be displayed. Open the Sona output for details.",
    "proofExplorer.notifyOpenReceiptUnavailable": "The Proof Mode receipt could not be opened.",
    "proofExplorer.outputInspection": "Proof Mode Inspection",
    "proofExplorer.outputRun": "Run with Proof Mode",
    "proofExplorer.outputVerification": "Proof Mode Verification",
    "proofExplorer.outputGuardianExplanation": "Guardian Proof Mode Explanation"
  },
  es: {
    "guide.appliedBufferOnly": "La propuesta autorizada se aplicó solo al búfer del editor; guarda el archivo cuando quieras.",
    "guide.applyProposal": "Aplicar propuesta",
    "guide.documentChanged": "El documento o la selección cambió. Solicita una propuesta nueva. No se aplicaron cambios.",
    "guide.explainSelectionRequired": "Selecciona el código de Sona que quieres que se explique.",
    "guide.noDiagnostic": "No hay ningún diagnóstico de Sona disponible para este documento.",
    "guide.diagnosticTitle": "Sona Guide: Explicar diagnóstico",
    "guide.lineDescription": "Línea {line}",
    "guide.explainProofTitle": "Explicar recibo de Proof Mode",
    "guide.proofReceiptFilter": "Recibos de Proof Mode",
    "guide.chooseProject": "Elige el proyecto cuyo entorno de ejecución y preferencias se usarán",
    "guide.localReceiptOnly": "Selecciona un archivo de recibo local.",
    "guide.localWorkspaceOnly": "Selecciona un proyecto de espacio de trabajo local.",
    "guide.checkedFactsTrustedRequired": "Las explicaciones de hechos comprobados requieren un espacio de trabajo de confianza antes de iniciar Python.",
    "guide.factsInputRequired": "Selecciona primero el proyecto y el recibo adecuados.",
    "guide.factsRequestFailed": "Sona Guide no pudo completar la solicitud de datos verificados. Comprueba el runtime de Python seleccionado y sus límites de tiempo y salida.",
    "guide.factsRuntimeUnsupported": "El runtime de Sona seleccionado no devolvió datos de Guide compatibles. Actualízalo y vuelve a intentarlo.",
    "guide.completeCheckedFacts": "Sona Guide conserva todos los datos comprobados.",
    "guide.openCompleteJson": "Abrir JSON completo",
    "guide.focusCompleteFacts": "Guide Focus conserva todos los diagnósticos canónicos.",
    "guide.reviewFix": "Revisa la edición de Sona Guide antes de aplicarla.",
    "guide.applyFix": "Aplicar corrección",
    "guide.previewFix": "Vista previa de la corrección de Sona Guide",
    "guide.fixPreviewTitle": "Sona Guide: Vista previa de la corrección",
    "guide.documentClosed": "El documento está cerrado. Ábrelo de nuevo y solicita una corrección nueva.",
    "guide.guidedMode": "Guiado",
    "guide.guidedModeDescription": "Explicaciones, ejemplos y próximos pasos",
    "guide.balancedMode": "Equilibrado",
    "guide.balancedModeDescription": "Explicaciones concisas y próximos pasos",
    "guide.expertMode": "Experto",
    "guide.expertModeDescription": "Diagnósticos y datos concisos",
    "guide.chooseDetailTitle": "Sona Guide: Elegir nivel de orientación",
    "guide.chooseDetailPlaceholder": "Puedes cambiarlo en cualquier momento en la configuración de Sona Guide.",
    "guide.unavailable": "Sona Guide no está disponible.",
    "guide.proposalInvalid": "Sona Guide devolvió una propuesta de edición demasiado grande o no válida.",
    "guide.proposalJsonInvalid": "Sona Guide no pudo interpretar la propuesta de edición del modelo. No se aplicaron cambios.",
    "guide.proposalShapeInvalid": "Sona Guide devolvió una propuesta de edición no válida. No se aplicaron cambios.",
    "guide.proposalReplacementRequired": "Sona Guide esperaba exactamente una cadena de reemplazo. No se aplicaron cambios.",
    "guide.replacementTooLarge": "El reemplazo propuesto supera el límite de 64 KiB.",
    "guide.selectionRefresh": "Actualiza la selección con respecto al documento actual.",
    "guide.runtimeContractUnsupported": "El runtime de Sona seleccionado no admite el contrato JSON de Guide. Actualízalo y vuelve a cargar VS Code.",
    "guide.responseInvalid": "La respuesta de Sona Guide no es válida o es demasiado grande.",
    "guide.editRangeInvalid": "El intervalo de edición de Guide no es válido.",
    "guide.editOutsideDocument": "La edición de Guide está fuera del documento.",
    "guide.editOutsideLine": "La edición de Guide está fuera de la línea.",
    "guide.fixPreviewInvalid": "La vista previa de la corrección de Guide no es válida.",
    "guide.fixEditInvalid": "La corrección de Guide no corresponde a este documento o contiene texto no válido.",
    "guide.fixSourceChanged": "El documento cambió. Solicita una nueva vista previa de la corrección.",
    "guide.fixExpectedTextChanged": "El texto esperado cambió. Actualiza la vista previa.",
    "guide.fixesOverlap": "Las correcciones de Guide se solapan. Actualiza la vista previa.",
    "guide.previewExpired": "La vista previa de Guide ha caducado. Solicita una nueva.",
    "guide.firstUseMessage": "Sona Guide puede explicar diagnósticos y selecciones sin conexión.",
    "guide.chooseGuidanceDetail": "Elegir nivel de orientación",
    "guide.localSourceRequired": "Las propuestas de edición con IA requieren un archivo Sona local.",
    "guide.contextTooLarge": "El código seleccionado supera el límite de contexto local de Guide de 8 KiB.",
    "guide.workspaceRequired": "Elige primero una carpeta de espacio de trabajo local.",
    "guide.proposeEditTitle": "Sona Guide: Proponer una edición con IA local",
    "guide.proposeEditPrompt": "Describe el cambio. Solo se envía como contexto el código seleccionado.",
    "guide.proposeEditPlaceholder": "Por ejemplo: simplifica esta función sin cambiar su comportamiento",
    "guide.instructionRequired": "Escribe una instrucción de edición.",
    "guide.instructionTooLong": "La instrucción debe tener menos de 4 KiB.",
    "guide.proposalDiffTitle": "Sona Guide: Propuesta de edición con IA local",
    "guide.proposalDocumentClosed": "El documento de origen se cerró durante la revisión. Ábrelo de nuevo y solicita otra propuesta. No se aplicaron cambios.",
    "guide.policyDenied": "La política de confianza no autorizó este cambio en el búfer del editor.",
    "guide.capabilityDenied": "Se denegó la capacidad exacta de un solo uso para el editor.",
    "guide.editNotApplied": "No se pudo aplicar la edición. Solicita una vista previa nueva.",
    "guide.rejectedProposal": "Sona rechazó la edición propuesta. No se aplicaron cambios.",
    "guide.noFallback": "Falló la inferencia local directa; no se intentó usar otro proveedor.",
    "guide.openSonaDocument": "Abre primero un documento de código fuente de Sona.",
    "guide.reviewProposal": "Sona validó esta propuesta del modelo local. Revisa los cambios antes de aplicarlos al búfer del editor.",
    "guide.selectionRequired": "Selecciona el código de Sona que quieres que reemplace el modelo local.",
    "guide.trustedWorkspaceRequired": "Las propuestas de edición con IA requieren un espacio de trabajo de confianza antes de iniciar un proveedor local.",
    "welcome.message": "Te damos la bienvenida a Sona. Ya puedes usar flujos de trabajo de desarrollo confiables.",
    "welcome.getStarted": "Comenzar",
    "welcome.documentation": "Documentación",
    "aiConsole.title": "Consola de IA de Sona",
    "aiConsole.loadingProviders": "Cargando proveedores...",
    "aiConsole.agentSelector": "Selector de agente",
    "aiConsole.activeAgent": "Agente activo:",
    "aiConsole.contextToggles": "Opciones de contexto",
    "aiConsole.currentFile": "archivo actual",
    "aiConsole.selectedText": "texto seleccionado",
    "aiConsole.workspaceSummary": "resumen del espacio de trabajo",
    "aiConsole.diagnostics": "diagnósticos",
    "aiConsole.chatMessages": "Mensajes del chat",
    "aiConsole.messageAriaLabel": "Mensaje",
    "aiConsole.askSona": "Pregunta a Sona...",
    "aiConsole.clearChat": "Borrar chat",
    "aiConsole.send": "Enviar",
    "aiConsole.sending": "Enviando...",
    "aiConsole.enterPrompt": "Escribe un mensaje antes de enviarlo.",
    "aiConsole.noResponse": "No se recibió ninguna respuesta.",
    "aiConsole.providerStatusUnavailable": "El estado del proveedor no está disponible.",
    "aiConsole.unsupportedTask": "La consola de IA de Sona admite tareas de desarrollo, no chat general.",
    "aiConsole.backendTimedOut": "La tarea del backend de Sona agotó el tiempo de espera tras {timeout} ms.",
    "aiConsole.backendOutputLimit": "La salida del backend de Sona superó el límite de {limit} bytes; se detuvo el proceso.",
    "aiConsole.backendExited": "La tarea del backend de Sona terminó con el código {code}.",
    "aiConsole.backendNoSummary": "Sona no devolvió un resumen de la tarea.",
    "aiConsole.backendResponseInvalid": "Sona devolvió una respuesta de backend no válida.",
    "aiConsole.backendLaunchFailed": "Sona no pudo iniciar el runtime de tareas.",
    "aiConsole.providerReady": "El proveedor {agent} está listo.",
    "aiConsole.providerNotConfigured": "El proveedor {agent} no está configurado.",
    "aiConsole.noMessages": "Aún no hay mensajes.",
    "aiConsole.you": "Tú",
    "aiConsole.configured": "configurado",
    "aiConsole.notConfigured": "no configurado",
    "aiConsole.agent.sona.description": "Asistente local determinista de Sona. No realiza llamadas de red.",
    "aiConsole.agent.qwen.description": "Modo Qwen disponible con Ollama local configurado.",
    "aiConsole.agent.claude.description": "Marcador de posición para un futuro proveedor de Claude.",
    "aiConsole.agent.codex.description": "Marcador de posición para un futuro proveedor de Codex. No controla extensiones externas.",
    "aiConsole.agent.local.description": "Asistente local determinista. No realiza llamadas de red.",
    "lsp.dependencyUnavailable": "El entorno de Python seleccionado no puede cargar el servidor de lenguaje de Sona. Instala o actualiza sona-lang y vuelve a cargar VS Code.",
    "lsp.copyInstallCommand": "Copiar comando de instalación",
    "lsp.openOutput": "Abrir salida de Sona LSP",
    "lsp.installCommandCopied": "Se copió el comando de instalación de la dependencia de Sona LSP.",
    "lsp.serverUnavailable": "El servidor de lenguaje de Sona no está disponible. Revisa la salida de Sona LSP y el entorno de Python seleccionado.",
    "lsp.guideRequestFailed": "Sona Guide no pudo responder a esta solicitud. Actualiza el entorno de Sona seleccionado y vuelve a cargar VS Code.",
    "lsp.localInferenceFailed": "Falló la inferencia local directa de Sona Guide. No se intentó usar otro proveedor.",
    "lsp.capabilityPreparationFailed": "No se pudo preparar la capacidad del editor. No se modificó el búfer del editor.",
    "lsp.capabilityConsumptionFailed": "No se pudo consumir la capacidad del editor. No se modificó el búfer del editor.",
    "lsp.resolvedPythonPath": "Python seleccionado para Sona LSP: {path}",
    "lsp.dependencyCheckFailed": "Falló la comprobación de dependencias de Sona LSP: {details}",
    "lsp.installWith": "Activa el entorno de Python seleccionado para Sona y ejecuta: {command}",
    "lsp.startSkipped": "Se omitió el inicio de Sona LSP: {reason}",
    "lsp.starting": "Iniciando Sona LSP: {command}",
    "lsp.stateChanged": "Estado de Sona LSP: {oldState} → {newState}",
    "lsp.startFailed": "No se pudo iniciar Sona LSP: {reason}",
    "lsp.stopFailed": "No se pudo detener Sona LSP: {reason}",
    "extension.openFileFirst": "Abre primero un archivo.",
    "extension.openSonaFile": "Abre un archivo .{extension}.",
    "extension.saveFileFirst": "Guarda el archivo antes de ejecutar este comando.",
    "extension.syntaxCheckPassed": "La comprobación de sintaxis se completó correctamente.",
    "extension.fileFormatted": "El archivo se formateó correctamente.",
    "extension.syntaxErrorsFound": "Se encontraron errores de sintaxis: {error}",
    "extension.formattingFailed": "Error al dar formato: {error}",
    "extension.selectCodeToExplain": "Selecciona el código que quieres explicar.",
    "extension.saveBeforeExplain": "Guarda el archivo antes de explicar el código.",
    "extension.saveBeforeSuggestions": "Guarda un archivo antes de pedir sugerencias.",
    "extension.suggestionTaskPlaceholder": "Describe la tarea de desarrollo...",
    "extension.suggestionTaskPrompt": "Sona devolverá sugerencias de tareas de desarrollo gobernadas.",
    "extension.suggestionsFailed": "Error al obtener sugerencias: {error}",
    "extension.explanationFailed": "Error en la explicación: {error}",
    "extension.planSelectionRequired": "Selecciona el texto para crear un plan.",
    "extension.reviewSelectionRequired": "Selecciona el texto para revisar.",
    "extension.codeExplanationTitle": "Explicación del código",
    "extension.selectedCode": "Código seleccionado",
    "extension.explanation": "Explicación",
    "extension.suggestionsTitle": "Sugerencias de IA",
    "extension.yourRequest": "Tu solicitud",
    "extension.suggestedResult": "Resultado sugerido",
    "extension.planTitle": "Plan de IA",
    "extension.reviewTitle": "Revisión de IA",
    "extension.transpiledTo": "Transpilado en: {path}",
    "extension.transpilationFailed": "Error de transpilación: {error}",
    "extension.profileTitle": "Perfil de rendimiento",
    "extension.profileFailed": "Error al crear el perfil",
    "extension.benchmarkTitle": "Resultados de referencia",
    "extension.benchmarkFailed": "Error al ejecutar la prueba de rendimiento",
    "extension.systemInfoTitle": "Información del sistema Sona",
    "extension.systemInfoFailed": "Error al obtener la información",
    "extension.helpTitle": "Ayuda de Sona",
    "extension.helpFailed": "Error al mostrar la ayuda",
    "extension.commandFailed": "Error en {title}: {error}",
    "extension.runOutputTitle": "Salida de ejecución de Sona",
    "extension.runFailurePrefix": "Error al ejecutar",
    "extension.runFailed": "La ejecución falló. Abre la salida de Sona para ver los detalles.",
    "extension.runTruncatedWarning": "[AVISO] La salida de Sona se truncó al enviarla al editor.",
    "extension.runTransformedSourceWarning": "[AVISO] No se publicaron diagnósticos porque esta ejecución usó una asignación de código fuente transformado.",
    "extension.commandExitCode": "El comando terminó con el código {code}",
    "extension.commandTimedOut": "El comando agotó el tiempo de espera después de {timeout} ms",
    "extension.commandOutputLimit": "La salida del comando superó el límite de {limit} bytes; se detuvo el proceso.",
    "extension.commandTreeCleanupFailed": "Sona no pudo confirmar que se detuviera el árbol de procesos del comando; es posible que un proceso secundario siga ejecutándose.",
    "extension.cliLaunchFailed": "Sona no pudo iniciar el entorno de Python seleccionado. Comprueba la ruta y los permisos.",
    "extension.workspaceActionRun": "Ejecutar Sona",
    "extension.workspaceActionProof": "Ejecutar con Proof Mode",
    "extension.workspaceActionGuardian": "Explicar con Guardian",
    "extension.workspaceUntrusted": "{action} está desactivado hasta que se confíe en este espacio de trabajo.",
    "extension.cliCommandRunning": "Ejecutando: {command}",
    "extension.cliCommandSucceeded": "El comando se ejecutó correctamente",
    "extension.cliCommandFailed": "Error al ejecutar el comando: {error}",
    "extension.cliDetected": "[OK] Se encontró Sona CLI: {version}",
    "extension.cliCheckFailed": "[AVISO] No se pudo comprobar Sona CLI: {error}",
    "extension.cliAvailableTooltip": "Sona CLI disponible - {version}",
    "extension.cliMissingTooltip": "No se encontró Sona CLI - Haz clic para obtener ayuda",
    "extension.statusBarTooltip": "Soporte para el lenguaje Sona - Haz clic para ver información",
    "setup.azureEndpoint": "Punto de conexión de Azure OpenAI",
    "setup.azureApiKey": "Clave de API de Azure OpenAI",
    "setup.azureDeployment": "Nombre de implementación de Azure OpenAI",
    "setup.providerLocal": "Ollama local",
    "setup.providerLocalDescription": "Usar un modelo de programación Qwen instalado",
    "setup.providerAzure": "Azure OpenAI",
    "setup.providerAzureDescription": "Usar punto de conexión, clave e implementación",
    "setup.providerPlaceholder": "Elige el proveedor de IA de Sona",
    "setup.ollamaModel": "Nombre del modelo de Ollama",
    "setup.completed": "La configuración de Sona AI abrió .env. Edita y guarda los valores y luego comprueba la conexión.",
    "setup.azureFailed": "Error en la configuración de Azure: {error}",
    "setup.manualFailed": "Error en la configuración manual: {error}",
    "setup.registryReachable": "El registro de modelos de Sona está disponible.",
    "setup.registryCheckFailed": "No se pudo consultar el registro de modelos de Sona.",
    "setup.actionAzure": "Configurar Azure",
    "setup.actionManual": "Configuración manual",
    "setup.actionHelp": "Ayuda",
    "setup.outputAzureTitle": "Configuración de Sona AI",
    "setup.outputManualTitle": "Configuración manual de Sona AI",
    "welcome.title": "Te damos la bienvenida a Sona",
    "welcome.description": "Explora la IA local de Sona, Guide determinista y los flujos de Proof Mode y Guardian.",
    "welcome.setupAzure": "Configurar Azure OpenAI",
    "welcome.setupManual": "Configuración manual",
    "welcome.displayPreference": "Preferencia de visualización",
    "setup.chooseFolderTitle": "Elige dónde debe crear o abrir Sona el archivo .env",
    "setup.useFolder": "Usar esta carpeta para configurar Sona",
    "display.standard": "Estándar",
    "display.standardDescription": "Presentación predeterminada del editor",
    "display.focused": "Enfocada",
    "display.focusedDescription": "Menos ruido visual e interrupciones",
    "display.readable": "Legible",
    "display.readableDescription": "Presentación más espaciosa centrada en el texto",
    "display.preferencePlaceholder": "Selecciona una preferencia de visualización de Sona",
    "display.preferenceSet": "Preferencia de visualización establecida: {preference}",
    "runtime.refreshing": "Actualizando el estado del entorno de ejecución…",
    "runtime.statusUnavailable": "El estado del entorno de ejecución no está disponible",
    "runtime.statusDiagnostic": "Ejecuta `sona runtime status --format json` para diagnosticar el problema",
    "runtime.localAI": "IA local",
    "runtime.workflows": "Flujos de trabajo",
    "runtime.services": "Servicios",
    "runtime.guardian": "Guardian",
    "runtime.proofMode": "Proof Mode",
    "runtime.resourceBudgets": "Presupuestos de recursos",
    "runtime.processLocal": "Local al proceso",
    "runtime.projectScoped": "Limitado al proyecto",
    "runtime.noResumeExecution": "Leer el diario no reanuda ni ejecuta tareas",
    "proofExplorer.programRedacted": "Identidad del programa oculta",
    "proofExplorer.bytecodeSource": "bytecode respaldado por código fuente",
    "proofExplorer.source": "código fuente",
    "proofExplorer.execution": "Ejecución",
    "proofExplorer.executionSuccess": "Correcta",
    "proofExplorer.executionFailed": "Fallida",
    "proofExplorer.executionDetail": "{status} · salida {code} · {duration} ms",
    "proofExplorer.runtimeDiagnostic": "Diagnóstico de ejecución: {id}",
    "proofExplorer.receipt": "Recibo",
    "proofExplorer.verified": "Verificado",
    "proofExplorer.openReceipt": "Abrir recibo de Proof Mode",
    "proofExplorer.runtime": "Entorno de ejecución",
    "proofExplorer.python": "Python",
    "proofExplorer.involved": "Intervino",
    "proofExplorer.notInvolved": "No intervino",
    "proofExplorer.fallback": "Alternativa",
    "proofExplorer.used": "Usada",
    "proofExplorer.notUsed": "No usada",
    "proofExplorer.guardian": "Guardian",
    "proofExplorer.bound": "Vinculado",
    "proofExplorer.unbound": "Sin vincular",
    "proofExplorer.sourceRevision": "Revisión del código fuente",
    "proofExplorer.provenanceCaveat": "Identidad de correlación proporcionada por la compilación; no es procedencia autenticada.",
    "proofExplorer.capabilities": "Capacidades",
    "proofExplorer.observedEffects": "Efectos observados",
    "proofExplorer.evidenceIdentities": "Identidades de evidencia",
    "proofExplorer.identityNativeBinary": "binario nativo",
    "proofExplorer.identityContainer": "contenedor",
    "proofExplorer.identityStdout": "salida estándar",
    "proofExplorer.identityStderr": "error estándar",
    "proofExplorer.identityReceipt": "recibo",
    "proofExplorer.granted": "concedida",
    "proofExplorer.denied": "denegada",
    "proofExplorer.observation": "observación",
    "proofExplorer.observations": "observaciones",
    "proofExplorer.noEffects": "No se registraron efectos",
    "proofExplorer.running": "Ejecutando {program}",
    "proofExplorer.command": "Comando de Proof Mode",
    "proofExplorer.failed": "Fallido",
    "proofExplorer.invalid": "No válido",
    "proofExplorer.unavailable": "No disponible",
    "proofExplorer.detailsUnavailable": "Detalles del recibo no disponibles",
    "proofExplorer.noReceipt": "Aún no se ha inspeccionado ningún recibo",
    "proofExplorer.runOrInspect": "Ejecuta Proof Mode o inspecciona un recibo",
    "proofExplorer.inspectReceipt": "Inspeccionar recibo de Proof Mode",
    "proofExplorer.notifyReceiptVerified": "Se verificó el recibo de Proof Mode.",
    "proofExplorer.notifyReceiptValid": "El recibo de Proof Mode es válido y está listo para inspeccionarse.",
    "proofExplorer.notifyReceiptInvalid": "{id}: el recibo no es válido.",
    "proofExplorer.notifyReceiptVerificationFailed": "{id}: no se pudo verificar el recibo.",
    "proofExplorer.notifyInspectionUnavailable": "No se pudo mostrar el resultado de la inspección de Proof Mode. Consulta la salida de Sona para ver los detalles.",
    "proofExplorer.notifyGuardianExplainSuccess": "La explicación de Guardian está disponible en la salida de Sona.",
    "proofExplorer.notifyGuardianExplainUnavailable": "Guardian no pudo explicar este recibo. Consulta la salida de Sona para ver el resultado gobernado.",
    "proofExplorer.chooseVerifyReceipt": "Verificar recibo",
    "proofExplorer.chooseInspectReceipt": "Inspeccionar recibo",
    "proofDiff.title": "Comparar recibos de Proof",
    "multiverse.scope": "Solo archivos virtuales. No es una prueba de ejecución.",
    "multiverse.summary": "{profile}  |  {status}  |  escritura: {grant}  |  stdout: {size} B",
    "multiverse.completed": "completado",
    "multiverse.write_denied": "escritura denegada",
    "multiverse.storage_full": "falló la escritura (sin espacio)",
    "multiverse.program_error": "error del programa",
    "multiverse.granted": "permitida",
    "multiverse.denied": "denegada",
    "multiverse.same": "Ningún evento difiere de normal.",
    "multiverse.first": "Primera diferencia en el evento {index}: {before} → {after}",
    "multiverse.end": "fin de la traza",
    "multiverse.runner_unavailable": "Selecciona una instalación Native compatible con su simulador mediante SONA_NATIVE_BINARY.",
    "multiverse.invalid_source": "Comprueba si el archivo .sona local cambió o tiene errores de sintaxis o lectura.",
    "multiverse.invalid_scenario": "Usa --scenario save-game.",
    "multiverse.unsupported": "La simulación no admite esta operación o importación.",
    "multiverse.limit_exceeded": "Se superó un límite de simulación. Prueba con un programa más pequeño.",
    "multiverse.cancelled": "Simulación cancelada.",
    "multiverse.internal_error": "Falló la simulación. No hay comparación disponible.",
    "multiverse.title": "Ejecutar Multiverse",
    "multiverse.snapshot": "Código: {bytes} B · {digest}",
    "multiverse.select": "Abre un archivo .sona local guardado en un espacio de trabajo de confianza.",
    "multiverse.upgrade": "Selecciona la CLI de Sona 0.17.0 o posterior y la instalación Native correspondiente.",
    "multiverse.preview": "Todos pueden leer e imprimir. normal: escritura permitida. write_denied: escritura bloqueada. storage_full: se permite escribir, pero falla antes de guardar.",
    "multiverse.limits": "Fuente: {source} B · {tokens} tokens · profundidad {depth} · {steps} pasos de expresión\nPor mundo: {files} archivos · {data} B en total · {string} B/cadena · {stdout} B stdout · {events} eventos · {instructions} instrucciones\nEjecución: {time} ms · respuesta de {transport} B",
    "proofDiff.upgrade": "Selecciona la CLI de Sona 0.17.0 o posterior para comparar recibos.",
    "proofDiff.failed": "Comparación no disponible. Revisa los recibos y la CLI de Sona.",
    "proofDiff.before": "Antes",
    "proofDiff.after": "Después",
    "proofDiff.changed": "Cambió el comportamiento registrado.",
    "proofDiff.same": "No hay cambios en las observaciones comparadas.",
    "proofDiff.first": "Primer efecto diferente: {index}",
    "proofDiff.order": "Solo cambió el orden de los efectos.",
    "proofDiff.unknown": "Cambiaron las operaciones sin clasificar; se omiten sus etiquetas.",
    "proofDiff.context": "Cambió el contexto: {fields}",
    "proofDiff.limits": "Solo efectos registrados. No se pueden comparar los destinos. No se comprobó la confianza de Guardian.",
    "proofDiff.coverage": "Cobertura limitada: {flags}",
    "proofDiff.streams": "Cambió la salida: {streams}",
    "proofDiff.sameOutput": "Los resúmenes y tamaños de stdout y stderr coinciden.",
    "proofExplorer.chooseOpenReceipt": "Abrir recibo",
    "proofExplorer.chooseGuardianReceipt": "Explicar recibo con Guardian",
    "proofExplorer.receiptFileFilter": "Recibos de Proof Mode",
    "proofExplorer.allFilesFilter": "Todos los archivos",
    "proofExplorer.saveReceiptTitle": "Guardar recibo de Proof Mode",
    "proofExplorer.createReceiptLabel": "Crear recibo",
    "proofExplorer.receiptAlreadyExists": "Proof Mode no sobrescribirá un recibo existente. Elige una nueva ruta.",
    "proofExplorer.nativeExecutionFailed": "La ejecución de Proof Mode nativo falló de forma segura.",
    "proofExplorer.executionFailedOpenOutput": "Falló la ejecución de Proof Mode. Abre la salida de Sona para ver el diagnóstico.",
    "proofExplorer.executionCompleted": "Proof Mode terminó para {program}. El recibo se verificó.",
    "proofExplorer.executionCompletedUnverified": "Proof Mode terminó, pero el recibo no superó la verificación compartida.",
    "proofExplorer.notifyVerificationOutputUnavailable": "No se pudo mostrar la verificación de Proof Mode. Abre la salida de Sona para ver los detalles.",
    "proofExplorer.notifyOpenReceiptUnavailable": "No se pudo abrir el recibo de Proof Mode.",
    "proofExplorer.outputInspection": "Inspección de Proof Mode",
    "proofExplorer.outputRun": "Ejecutar con Proof Mode",
    "proofExplorer.outputVerification": "Verificación de Proof Mode",
    "proofExplorer.outputGuardianExplanation": "Explicación de Proof Mode con Guardian"
  },
  ja: {
    "guide.appliedBufferOnly": "承認された提案はエディターのバッファーにのみ適用されました。準備ができたらファイルを保存してください。",
    "guide.applyProposal": "提案を適用",
    "guide.documentChanged": "ドキュメントまたは選択範囲が変更されました。新しい提案を依頼してください。変更は適用されていません。",
    "guide.explainSelectionRequired": "説明してほしい Sona コードを選択してください。",
    "guide.noDiagnostic": "このドキュメントに Sona 診断はありません。",
    "guide.diagnosticTitle": "Sona Guide: 診断を説明",
    "guide.lineDescription": "{line} 行目",
    "guide.explainProofTitle": "Proof Mode レシートを説明",
    "guide.proofReceiptFilter": "Proof Mode レシート",
    "guide.chooseProject": "使用するランタイムと設定のプロジェクトを選択してください",
    "guide.localReceiptOnly": "ローカルのレシートファイルを選択してください。",
    "guide.localWorkspaceOnly": "ローカルのワークスペースプロジェクトを選択してください。",
    "guide.checkedFactsTrustedRequired": "確認済み事実の説明を Python で開始するには、信頼されたワークスペースが必要です。",
    "guide.factsInputRequired": "対象のプロジェクトとレシートを先に選択してください。",
    "guide.factsRequestFailed": "Sona Guide は確認済みデータの要求を完了できませんでした。選択した Python ランタイムと時間・出力の制限を確認してください。",
    "guide.factsRuntimeUnsupported": "選択した Sona ランタイムは、対応している Guide のデータを返しませんでした。ランタイムを更新して再試行してください。",
    "guide.completeCheckedFacts": "Sona Guide は確認済みの事実をすべて保持します。",
    "guide.openCompleteJson": "完全な JSON を開く",
    "guide.focusCompleteFacts": "Guide Focus は正規診断をすべて保持します。",
    "guide.reviewFix": "適用する前に Sona Guide の編集内容を確認してください。",
    "guide.applyFix": "修正を適用",
    "guide.previewFix": "Sona Guide の修正をプレビュー",
    "guide.fixPreviewTitle": "Sona Guide: 修正プレビュー",
    "guide.documentClosed": "ドキュメントが閉じています。開き直して新しい修正を依頼してください。",
    "guide.guidedMode": "ガイド付き",
    "guide.guidedModeDescription": "説明、例、次のステップ",
    "guide.balancedMode": "バランス",
    "guide.balancedModeDescription": "簡潔な説明と次のステップ",
    "guide.expertMode": "エキスパート",
    "guide.expertModeDescription": "簡潔な診断と事実",
    "guide.chooseDetailTitle": "Sona Guide: ガイダンスの詳細度を選択",
    "guide.chooseDetailPlaceholder": "Sona Guide の設定からいつでも変更できます。",
    "guide.unavailable": "Sona Guide を利用できません。",
    "guide.proposalInvalid": "Sona Guide が大きすぎる、または無効な編集提案を返しました。",
    "guide.proposalJsonInvalid": "Sona Guide がモデルの編集提案を解析できませんでした。変更は適用されていません。",
    "guide.proposalShapeInvalid": "Sona Guide が無効な編集提案を返しました。変更は適用されていません。",
    "guide.proposalReplacementRequired": "Sona Guide は置換文字列を 1 つだけ必要とします。変更は適用されていません。",
    "guide.replacementTooLarge": "提案された置換内容が 64 KiB の上限を超えています。",
    "guide.selectionRefresh": "現在のドキュメントに合わせて選択範囲を更新してください。",
    "guide.runtimeContractUnsupported": "選択した Sona ランタイムは Guide JSON 契約に対応していません。更新して VS Code を再読み込みしてください。",
    "guide.responseInvalid": "Sona Guide の応答が無効か、大きすぎます。",
    "guide.editRangeInvalid": "Guide の編集範囲が無効です。",
    "guide.editOutsideDocument": "Guide の編集範囲がドキュメント外です。",
    "guide.editOutsideLine": "Guide の編集範囲が行の外です。",
    "guide.fixPreviewInvalid": "Guide の修正プレビューが無効です。",
    "guide.fixEditInvalid": "Guide の修正はこのドキュメントに対応していないか、テキストが無効です。",
    "guide.fixSourceChanged": "ドキュメントが変更されました。修正プレビューを新しく依頼してください。",
    "guide.fixExpectedTextChanged": "一致するはずのテキストが変更されました。プレビューを更新してください。",
    "guide.fixesOverlap": "Guide の修正範囲が重複しています。プレビューを更新してください。",
    "guide.previewExpired": "Guide のプレビューの有効期限が切れました。新しく依頼してください。",
    "guide.firstUseMessage": "Sona Guide は診断や選択範囲をオフラインで説明できます。",
    "guide.chooseGuidanceDetail": "ガイダンスの詳細度を選択",
    "guide.localSourceRequired": "AI 編集の提案にはローカルの Sona ファイルが必要です。",
    "guide.contextTooLarge": "選択したコードが Guide のローカルコンテキスト上限 8 KiB を超えています。",
    "guide.workspaceRequired": "先にローカルのワークスペースフォルダーを選択してください。",
    "guide.proposeEditTitle": "Sona Guide: ローカル AI 編集を提案",
    "guide.proposeEditPrompt": "変更内容を説明してください。ソースコンテキストとして送信されるのは選択したコードのみです。",
    "guide.proposeEditPlaceholder": "例: 動作を変えずにこの関数を簡潔にする",
    "guide.instructionRequired": "編集指示を入力してください。",
    "guide.instructionTooLong": "編集指示は 4 KiB 未満にしてください。",
    "guide.proposalDiffTitle": "Sona Guide: ローカル AI 編集の提案",
    "guide.proposalDocumentClosed": "レビュー中にソースドキュメントが閉じられました。開き直して新しい提案を依頼してください。変更は適用されていません。",
    "guide.policyDenied": "信頼済みポリシーがこのエディターバッファーの変更を許可しませんでした。",
    "guide.capabilityDenied": "対象を限定した一回限りのエディター権限が拒否されました。",
    "guide.editNotApplied": "編集を適用できませんでした。新しいプレビューを依頼してください。",
    "guide.rejectedProposal": "Sona は提案された編集を拒否しました。変更は適用されていません。",
    "guide.noFallback": "ローカル推論に失敗しました。他のプロバイダーへのフォールバックは行われていません。",
    "guide.openSonaDocument": "先に Sona ソースドキュメントを開いてください。",
    "guide.reviewProposal": "Sona がローカルモデルの提案を検証しました。エディターのバッファーに適用する前に差分を確認してください。",
    "guide.selectionRequired": "ローカルモデルに置き換えさせる Sona コードを選択してください。",
    "guide.trustedWorkspaceRequired": "ローカルプロバイダーを開始するには、信頼されたワークスペースが必要です。",
    "welcome.message": "Sona へようこそ。信頼できる開発ワークフローをご利用いただけます。",
    "welcome.getStarted": "始める",
    "welcome.documentation": "ドキュメント",
    "aiConsole.title": "Sona AI コンソール",
    "aiConsole.loadingProviders": "プロバイダーを読み込み中...",
    "aiConsole.agentSelector": "エージェントの選択",
    "aiConsole.activeAgent": "選択中のエージェント:",
    "aiConsole.contextToggles": "コンテキスト設定",
    "aiConsole.currentFile": "現在のファイル",
    "aiConsole.selectedText": "選択したテキスト",
    "aiConsole.workspaceSummary": "ワークスペースの概要",
    "aiConsole.diagnostics": "診断情報",
    "aiConsole.chatMessages": "チャットメッセージ",
    "aiConsole.messageAriaLabel": "メッセージ",
    "aiConsole.askSona": "Sona に質問...",
    "aiConsole.clearChat": "チャットを消去",
    "aiConsole.send": "送信",
    "aiConsole.sending": "送信中...",
    "aiConsole.enterPrompt": "送信する前にメッセージを入力してください。",
    "aiConsole.noResponse": "応答がありませんでした。",
    "aiConsole.providerStatusUnavailable": "プロバイダーの状態を取得できません。",
    "aiConsole.unsupportedTask": "Sona AI Console は開発タスクに対応しています。一般的なチャットには対応していません。",
    "aiConsole.backendTimedOut": "Sona バックエンドのタスクが {timeout} ミリ秒でタイムアウトしました。",
    "aiConsole.backendOutputLimit": "Sona バックエンドの出力が上限の {limit} バイトを超えたため、プロセスを停止しました。",
    "aiConsole.backendExited": "Sona バックエンドのタスクが終了コード {code} で終了しました。",
    "aiConsole.backendNoSummary": "Sona からタスクの要約が返されませんでした。",
    "aiConsole.backendResponseInvalid": "Sona のバックエンド応答が無効です。",
    "aiConsole.backendLaunchFailed": "Sona はタスクランタイムを起動できませんでした。",
    "aiConsole.providerReady": "{agent} プロバイダーを利用できます。",
    "aiConsole.providerNotConfigured": "{agent} プロバイダーが設定されていません。",
    "aiConsole.noMessages": "メッセージはまだありません。",
    "aiConsole.you": "あなた",
    "aiConsole.configured": "設定済み",
    "aiConsole.notConfigured": "未設定",
    "aiConsole.agent.sona.description": "ローカルで動作する決定論的な Sona アシスタントです。ネットワーク通信は行いません。",
    "aiConsole.agent.qwen.description": "設定済みのローカル Ollama を使用する Qwen モードです。",
    "aiConsole.agent.claude.description": "将来の Claude プロバイダー用プレースホルダーです。",
    "aiConsole.agent.codex.description": "将来の Codex プロバイダー用プレースホルダーです。外部拡張機能は制御しません。",
    "aiConsole.agent.local.description": "ローカルで動作する決定論的なアシスタントです。ネットワーク通信は行いません。",
    "lsp.dependencyUnavailable": "選択した Python 環境では Sona 言語サーバーを読み込めません。sona-lang をインストールまたは更新してから、VS Code を再読み込みしてください。",
    "lsp.copyInstallCommand": "インストールコマンドをコピー",
    "lsp.openOutput": "Sona LSP の出力を開く",
    "lsp.installCommandCopied": "Sona LSP 依存関係のインストールコマンドをコピーしました。",
    "lsp.serverUnavailable": "Sona 言語サーバーを利用できません。Sona LSP の出力と選択した Python 環境を確認してください。",
    "lsp.guideRequestFailed": "Sona Guide はこのリクエストに応答できませんでした。選択した Sona 環境を更新して VS Code を再読み込みしてください。",
    "lsp.localInferenceFailed": "Sona Guide の直接ローカル推論に失敗しました。他のプロバイダーへのフォールバックは行われていません。",
    "lsp.capabilityPreparationFailed": "エディター権限を準備できませんでした。エディターのバッファーは変更されていません。",
    "lsp.capabilityConsumptionFailed": "エディター権限を使用できませんでした。エディターのバッファーは変更されていません。",
    "lsp.resolvedPythonPath": "Sona LSP で選択された Python: {path}",
    "lsp.dependencyCheckFailed": "Sona LSP の依存関係チェックに失敗しました: {details}",
    "lsp.installWith": "Sona で選択した Python 環境を有効にしてから、次を実行してください: {command}",
    "lsp.startSkipped": "Sona LSP の起動をスキップしました: {reason}",
    "lsp.starting": "Sona LSP を起動しています: {command}",
    "lsp.stateChanged": "Sona LSP の状態: {oldState} → {newState}",
    "lsp.startFailed": "Sona LSP の起動に失敗しました: {reason}",
    "lsp.stopFailed": "Sona LSP の停止に失敗しました: {reason}",
    "extension.openFileFirst": "先にファイルを開いてください。",
    "extension.openSonaFile": "先に .{extension} ファイルを開いてください。",
    "extension.saveFileFirst": "このコマンドを実行する前にファイルを保存してください。",
    "extension.syntaxCheckPassed": "構文チェックに合格しました。",
    "extension.fileFormatted": "ファイルを整形しました。",
    "extension.syntaxErrorsFound": "構文エラーが見つかりました: {error}",
    "extension.formattingFailed": "ファイルの整形に失敗しました: {error}",
    "extension.selectCodeToExplain": "説明するコードを選択してください。",
    "extension.saveBeforeExplain": "コードを説明する前にファイルを保存してください。",
    "extension.saveBeforeSuggestions": "提案を取得する前にファイルを保存してください。",
    "extension.suggestionTaskPlaceholder": "開発タスクを説明してください…",
    "extension.suggestionTaskPrompt": "Sona は管理された開発タスクの提案を返します。",
    "extension.suggestionsFailed": "提案を取得できませんでした: {error}",
    "extension.explanationFailed": "説明に失敗しました: {error}",
    "extension.planSelectionRequired": "計画を作成するテキストを選択してください。",
    "extension.reviewSelectionRequired": "レビューするテキストを選択してください。",
    "extension.codeExplanationTitle": "コードの説明",
    "extension.selectedCode": "選択したコード",
    "extension.explanation": "説明",
    "extension.suggestionsTitle": "AI の提案",
    "extension.yourRequest": "リクエスト",
    "extension.suggestedResult": "提案結果",
    "extension.planTitle": "AI 計画",
    "extension.reviewTitle": "AI レビュー",
    "extension.transpiledTo": "変換先: {path}",
    "extension.transpilationFailed": "変換に失敗しました: {error}",
    "extension.profileTitle": "パフォーマンスプロファイル",
    "extension.profileFailed": "プロファイリングに失敗しました",
    "extension.benchmarkTitle": "ベンチマーク結果",
    "extension.benchmarkFailed": "ベンチマークに失敗しました",
    "extension.systemInfoTitle": "Sona システム情報",
    "extension.systemInfoFailed": "システム情報の取得に失敗しました",
    "extension.helpTitle": "Sona ヘルプ",
    "extension.helpFailed": "ヘルプの表示に失敗しました",
    "extension.commandFailed": "{title} に失敗しました: {error}",
    "extension.runOutputTitle": "Sona 実行出力",
    "extension.runFailurePrefix": "実行に失敗しました",
    "extension.runFailed": "実行に失敗しました。詳細は Sona の出力を開いてください。",
    "extension.runTruncatedWarning": "[警告] エディターへの転送時に Sona の実行出力が一部省略されました。",
    "extension.runTransformedSourceWarning": "[警告] 変換後のソースを使用したため、実行時診断は公開されませんでした。",
    "extension.commandExitCode": "コマンドはコード {code} で終了しました",
    "extension.commandTimedOut": "コマンドは {timeout} ミリ秒でタイムアウトしました",
    "extension.commandOutputLimit": "コマンド出力が上限の {limit} バイトを超えたため、プロセスを停止しました。",
    "extension.commandTreeCleanupFailed": "Sona はコマンドのプロセスツリーが停止したことを確認できませんでした。子プロセスが実行中の可能性があります。",
    "extension.cliLaunchFailed": "選択した Python ランタイムを Sona で起動できません。パスとアクセス許可を確認してください。",
    "extension.workspaceActionRun": "Sona の実行",
    "extension.workspaceActionProof": "Proof Mode の実行",
    "extension.workspaceActionGuardian": "Guardian による説明",
    "extension.workspaceUntrusted": "{action}には、ワークスペースを信頼する必要があります。",
    "extension.cliCommandRunning": "実行中: {command}",
    "extension.cliCommandSucceeded": "コマンドが成功しました",
    "extension.cliCommandFailed": "コマンドに失敗しました: {error}",
    "extension.cliDetected": "[OK] Sona CLI が見つかりました: {version}",
    "extension.cliCheckFailed": "[警告] Sona CLI の確認に失敗しました: {error}",
    "extension.cliAvailableTooltip": "Sona CLI を利用できます - {version}",
    "extension.cliMissingTooltip": "Sona CLI が見つかりません - クリックしてヘルプを表示",
    "extension.statusBarTooltip": "Sona 言語サポート - クリックして情報を表示",
    "setup.azureEndpoint": "Azure OpenAI エンドポイント",
    "setup.azureApiKey": "Azure OpenAI API キー",
    "setup.azureDeployment": "Azure OpenAI デプロイ名",
    "setup.providerLocal": "ローカル Ollama",
    "setup.providerLocalDescription": "インストール済みの Qwen コーディングモデルを使用",
    "setup.providerAzure": "Azure OpenAI",
    "setup.providerAzureDescription": "エンドポイント、キー、デプロイ名を使用",
    "setup.providerPlaceholder": "選択してください：Sona AI プロバイダー",
    "setup.ollamaModel": "Ollama モデル名",
    "setup.completed": "Sona AI の設定で .env を開きました。値を編集して保存し、接続を確認してください。",
    "setup.azureFailed": "Azure セットアップに失敗しました: {error}",
    "setup.manualFailed": "手動セットアップに失敗しました: {error}",
    "setup.registryReachable": "Sona モデルレジストリに接続できます。",
    "setup.registryCheckFailed": "Sona モデルレジストリの確認に失敗しました。",
    "setup.actionAzure": "Azure を設定",
    "setup.actionManual": "手動セットアップ",
    "setup.actionHelp": "ヘルプ",
    "setup.outputAzureTitle": "Sona AI の設定",
    "setup.outputManualTitle": "Sona AI の手動設定",
    "welcome.title": "Sona へようこそ",
    "welcome.description": "Sona のローカル AI、決定論的な Guide、Proof Mode、Guardian のワークフローを体験してください。",
    "welcome.setupAzure": "Azure OpenAI の設定",
    "welcome.setupManual": "手動セットアップ",
    "welcome.displayPreference": "表示設定",
    "setup.chooseFolderTitle": "Sona が .env を作成または開く場所を選択してください",
    "setup.useFolder": "セットアップにこのフォルダーを使用",
    "display.standard": "標準",
    "display.standardDescription": "既定のエディター表示",
    "display.focused": "集中",
    "display.focusedDescription": "表示上のノイズと中断を軽減",
    "display.readable": "読みやすい",
    "display.readableDescription": "ゆったりとしたテキスト中心の表示",
    "display.preferencePlaceholder": "Sona の表示設定を選択",
    "display.preferenceSet": "表示設定を「{preference}」に変更しました。",
    "runtime.refreshing": "ランタイムの状態を更新中…",
    "runtime.statusUnavailable": "ランタイムの状態を取得できません",
    "runtime.statusDiagnostic": "診断するには `sona runtime status --format json` を実行してください",
    "runtime.localAI": "ローカル AI",
    "runtime.workflows": "ワークフロー",
    "runtime.services": "サービス",
    "runtime.guardian": "Guardian",
    "runtime.proofMode": "Proof Mode",
    "runtime.resourceBudgets": "リソース予算",
    "runtime.processLocal": "プロセス内",
    "runtime.projectScoped": "プロジェクト単位",
    "runtime.noResumeExecution": "ジャーナルの読み取りでは作業の再開や実行は行われません",
    "proofExplorer.programRedacted": "プログラムの識別情報は非表示です",
    "proofExplorer.bytecodeSource": "ソースに基づくバイトコード",
    "proofExplorer.source": "ソース",
    "proofExplorer.execution": "実行",
    "proofExplorer.executionSuccess": "成功",
    "proofExplorer.executionFailed": "失敗",
    "proofExplorer.executionDetail": "{status} · 終了コード {code} · {duration} ms",
    "proofExplorer.runtimeDiagnostic": "ランタイム診断: {id}",
    "proofExplorer.receipt": "レシート",
    "proofExplorer.verified": "検証済み",
    "proofExplorer.openReceipt": "Proof Mode レシートを開く",
    "proofExplorer.runtime": "ランタイム",
    "proofExplorer.python": "Python",
    "proofExplorer.involved": "使用あり",
    "proofExplorer.notInvolved": "使用なし",
    "proofExplorer.fallback": "フォールバック",
    "proofExplorer.used": "使用",
    "proofExplorer.notUsed": "未使用",
    "proofExplorer.guardian": "Guardian",
    "proofExplorer.bound": "バインド済み",
    "proofExplorer.unbound": "未バインド",
    "proofExplorer.sourceRevision": "ソースリビジョン",
    "proofExplorer.provenanceCaveat": "ビルドが提供する照合用 ID であり、認証済みの来歴情報ではありません。",
    "proofExplorer.capabilities": "機能",
    "proofExplorer.observedEffects": "観測された効果",
    "proofExplorer.evidenceIdentities": "証拠の識別情報",
    "proofExplorer.identityNativeBinary": "ネイティブバイナリ",
    "proofExplorer.identityContainer": "コンテナー",
    "proofExplorer.identityStdout": "標準出力",
    "proofExplorer.identityStderr": "標準エラー出力",
    "proofExplorer.identityReceipt": "レシート",
    "proofExplorer.granted": "許可",
    "proofExplorer.denied": "拒否",
    "proofExplorer.observation": "件を観測",
    "proofExplorer.observations": "件を観測",
    "proofExplorer.noEffects": "効果は記録されていません",
    "proofExplorer.running": "{program} を実行中",
    "proofExplorer.command": "Proof Mode コマンド",
    "proofExplorer.failed": "失敗",
    "proofExplorer.invalid": "無効",
    "proofExplorer.unavailable": "利用不可",
    "proofExplorer.detailsUnavailable": "レシートの詳細を利用できません",
    "proofExplorer.noReceipt": "レシートはまだ確認されていません",
    "proofExplorer.runOrInspect": "Proof Mode を実行するか、レシートを確認してください",
    "proofExplorer.inspectReceipt": "Proof Mode レシートを確認",
    "proofExplorer.notifyReceiptVerified": "Proof Mode のレシートを検証しました。",
    "proofExplorer.notifyReceiptValid": "Proof Mode のレシートは有効です。確認できます。",
    "proofExplorer.notifyReceiptInvalid": "{id}: レシートは無効です。",
    "proofExplorer.notifyReceiptVerificationFailed": "{id}: レシートの検証に失敗しました。",
    "proofExplorer.notifyInspectionUnavailable": "Proof Mode の検査結果を表示できません。詳細は Sona の出力を確認してください。",
    "proofExplorer.notifyGuardianExplainSuccess": "Guardian の説明は Sona の出力で確認できます。",
    "proofExplorer.notifyGuardianExplainUnavailable": "Guardian はこのレシートを説明できませんでした。管理された結果は Sona の出力を確認してください。",
    "proofExplorer.chooseVerifyReceipt": "Proof Mode レシートを検証",
    "proofExplorer.chooseInspectReceipt": "Proof Mode レシートを確認",
    "proofDiff.title": "Proof レシートを比較",
    "multiverse.scope": "仮想ファイルのみを使用します。実行の証明ではありません。",
    "multiverse.summary": "{profile}  |  {status}  |  書き込み: {grant}  |  stdout: {size} B",
    "multiverse.completed": "完了",
    "multiverse.write_denied": "書き込み拒否",
    "multiverse.storage_full": "書き込み失敗（容量不足）",
    "multiverse.program_error": "プログラムエラー",
    "multiverse.granted": "許可",
    "multiverse.denied": "拒否",
    "multiverse.same": "normal と異なるイベントはありません。",
    "multiverse.first": "最初の差異はイベント {index}: {before} → {after}",
    "multiverse.end": "記録終了",
    "multiverse.runner_unavailable": "SONA_NATIVE_BINARY で対応するシミュレーター付きの Native を指定してください。",
    "multiverse.invalid_source": "ローカルの .sona ファイルの変更、構文、読み取り権限を確認してください。",
    "multiverse.invalid_scenario": "--scenario save-game を使用してください。",
    "multiverse.unsupported": "この操作またはインポートはシミュレーションでサポートされていません。",
    "multiverse.limit_exceeded": "制限を超えました。より小さいプログラムを試してください。",
    "multiverse.cancelled": "シミュレーションをキャンセルしました。",
    "multiverse.internal_error": "シミュレーションに失敗しました。比較できません。",
    "multiverse.title": "Multiverse を実行",
    "multiverse.snapshot": "ソース: {bytes} B · {digest}",
    "multiverse.select": "信頼済みワークスペースで保存済みのローカル .sona ファイルを開いてください。",
    "multiverse.upgrade": "Sona CLI 0.17.0 以降と対応する Native を選択してください。",
    "multiverse.preview": "すべて読み取り・出力可能。normal: 書き込み可。write_denied: 書き込み拒否。storage_full: 許可されますが保存前に失敗します。",
    "multiverse.limits": "ソース: {source} B · {tokens} トークン · 深さ {depth} · 式 {steps} ステップ\n各世界: {files} ファイル · 合計 {data} B · 文字列 {string} B · stdout {stdout} B · {events} イベント · {instructions} 命令\n実行: {time} ms · 応答 {transport} B",
    "proofDiff.upgrade": "レシートの比較には Sona CLI 0.17.0 以降を選択してください。",
    "proofDiff.failed": "比較できません。レシートと Sona CLI を確認してください。",
    "proofDiff.before": "比較元",
    "proofDiff.after": "比較先",
    "proofDiff.changed": "記録された動作が変わりました。",
    "proofDiff.same": "比較した観測結果に変更はありません。",
    "proofDiff.first": "最初に異なる効果: {index}",
    "proofDiff.order": "効果の順序だけが変わりました。",
    "proofDiff.unknown": "未分類の操作が変わりました。ラベルは非表示です。",
    "proofDiff.context": "コンテキストの変更: {fields}",
    "proofDiff.limits": "記録された効果のみ。対象は比較できません。Guardian の信頼状態は未確認です。",
    "proofDiff.coverage": "確認範囲の制限: {flags}",
    "proofDiff.streams": "出力の変更: {streams}",
    "proofDiff.sameOutput": "stdout と stderr のダイジェストとサイズが一致します。",
    "proofExplorer.chooseOpenReceipt": "Proof Mode レシートを開く",
    "proofExplorer.chooseGuardianReceipt": "Guardian でレシートを説明",
    "proofExplorer.receiptFileFilter": "Proof Mode レシート",
    "proofExplorer.allFilesFilter": "すべてのファイル",
    "proofExplorer.saveReceiptTitle": "Proof Mode レシートを保存",
    "proofExplorer.createReceiptLabel": "レシートを作成",
    "proofExplorer.receiptAlreadyExists": "Proof Mode は既存のレシートを上書きしません。新しい保存先を選んでください。",
    "proofExplorer.nativeExecutionFailed": "ネイティブ Proof Mode の実行は安全に失敗しました。",
    "proofExplorer.executionFailedOpenOutput": "Proof Mode の実行に失敗しました。診断の詳細は Sona の出力を確認してください。",
    "proofExplorer.executionCompleted": "{program} の Proof Mode 実行が完了し、レシートを検証しました。",
    "proofExplorer.executionCompletedUnverified": "Proof Mode の実行は完了しましたが、共有検証に合格しませんでした。",
    "proofExplorer.notifyVerificationOutputUnavailable": "Proof Mode の検証結果を表示できません。詳細は Sona の出力を確認してください。",
    "proofExplorer.notifyOpenReceiptUnavailable": "Proof Mode のレシートを開けませんでした。",
    "proofExplorer.outputInspection": "Proof Mode の検査",
    "proofExplorer.outputRun": "Proof Mode で実行",
    "proofExplorer.outputVerification": "Proof Mode の検証",
    "proofExplorer.outputGuardianExplanation": "Guardian Proof Mode の説明"
  },
  "zh-CN": {
    "guide.appliedBufferOnly": "已授权的提案仅应用到编辑器缓冲区；准备好后请保存文件。",
    "guide.applyProposal": "应用提案",
    "guide.documentChanged": "文档或所选内容已更改。请重新请求提案。未应用任何更改。",
    "guide.explainSelectionRequired": "请选择需要解释的 Sona 代码。",
    "guide.noDiagnostic": "此文档没有可用的 Sona 诊断。",
    "guide.diagnosticTitle": "Sona 指南：解释诊断",
    "guide.lineDescription": "第 {line} 行",
    "guide.explainProofTitle": "解释 Proof 模式回执",
    "guide.proofReceiptFilter": "Proof 模式回执",
    "guide.chooseProject": "选择要使用其运行时和偏好的项目",
    "guide.localReceiptOnly": "请选择本地回执文件。",
    "guide.localWorkspaceOnly": "请选择本地工作区项目。",
    "guide.checkedFactsTrustedRequired": "启动 Python 解释已检查事实之前，需要受信任的工作区。",
    "guide.factsInputRequired": "请先选择要使用的项目和回执。",
    "guide.factsRequestFailed": "Sona 指南无法完成已检查事实请求。请检查所选 Python 运行时及其时间和输出限制。",
    "guide.factsRuntimeUnsupported": "所选 Sona 运行时未返回受支持的 Guide 数据。请更新运行时后重试。",
    "guide.completeCheckedFacts": "Sona 指南会保留所有已检查事实。",
    "guide.openCompleteJson": "打开完整 JSON",
    "guide.focusCompleteFacts": "Guide Focus 会保留所有规范诊断。",
    "guide.reviewFix": "应用之前请先检查 Sona 指南编辑内容。",
    "guide.applyFix": "应用修复",
    "guide.previewFix": "预览 Sona 指南修复",
    "guide.fixPreviewTitle": "Sona 指南：修复预览",
    "guide.documentClosed": "文档已关闭。请重新打开文档并请求新的修复。",
    "guide.guidedMode": "引导式",
    "guide.guidedModeDescription": "解释、示例和后续步骤",
    "guide.balancedMode": "平衡式",
    "guide.balancedModeDescription": "简洁的解释和后续步骤",
    "guide.expertMode": "专家式",
    "guide.expertModeDescription": "精简的诊断和事实",
    "guide.chooseDetailTitle": "Sona 指南：选择指导详细程度",
    "guide.chooseDetailPlaceholder": "可随时在 Sona 指南设置中更改。",
    "guide.unavailable": "Sona 指南当前不可用。",
    "guide.proposalInvalid": "Sona 指南返回了过大或无效的编辑提案。",
    "guide.proposalJsonInvalid": "Sona 指南无法解析模型的编辑提案。未应用任何更改。",
    "guide.proposalShapeInvalid": "Sona 指南返回了无效的编辑提案。未应用任何更改。",
    "guide.proposalReplacementRequired": "Sona 指南要求且仅要求一个替换字符串。未应用任何更改。",
    "guide.replacementTooLarge": "提议的替换内容超过 64 KiB 限制。",
    "guide.selectionRefresh": "请根据当前文档刷新所选内容。",
    "guide.runtimeContractUnsupported": "所选 Sona 运行时不支持 Guide JSON 契约。请更新运行时并重新加载 VS Code。",
    "guide.responseInvalid": "Sona 指南响应无效或过大。",
    "guide.editRangeInvalid": "Guide 编辑范围无效。",
    "guide.editOutsideDocument": "Guide 编辑位置超出文档范围。",
    "guide.editOutsideLine": "Guide 编辑位置超出行范围。",
    "guide.fixPreviewInvalid": "Guide 修复预览无效。",
    "guide.fixEditInvalid": "Guide 修复与此文档不匹配，或包含无效文本。",
    "guide.fixSourceChanged": "文档已更改。请重新请求修复预览。",
    "guide.fixExpectedTextChanged": "预期文本已更改。请刷新预览。",
    "guide.fixesOverlap": "Guide 修复范围重叠。请刷新预览。",
    "guide.previewExpired": "指南预览已过期。请重新请求。",
    "guide.firstUseMessage": "Sona 指南可离线解释诊断和所选内容。",
    "guide.chooseGuidanceDetail": "选择指导详细程度",
    "guide.localSourceRequired": "AI 编辑提案需要本地 Sona 文件。",
    "guide.contextTooLarge": "所选代码超过 Guide 本地上下文的 8 KiB 限制。",
    "guide.workspaceRequired": "请先选择本地工作区文件夹。",
    "guide.proposeEditTitle": "Sona 指南：提出本地 AI 编辑建议",
    "guide.proposeEditPrompt": "请描述要做的更改。仅所选代码会作为源上下文发送。",
    "guide.proposeEditPlaceholder": "例如：简化此函数，但不改变其行为",
    "guide.instructionRequired": "请输入编辑指令。",
    "guide.instructionTooLong": "指令长度需小于 4 KiB。",
    "guide.proposalDiffTitle": "Sona 指南：本地 AI 编辑提案",
    "guide.proposalDocumentClosed": "审核期间源文档已关闭。请重新打开并请求新提案。未应用任何更改。",
    "guide.policyDenied": "可信策略未授权此编辑器缓冲区更改。",
    "guide.capabilityDenied": "精确的一次性编辑器能力被拒绝。",
    "guide.editNotApplied": "无法应用编辑。请重新请求预览。",
    "guide.rejectedProposal": "Sona 已拒绝所提议的编辑。未应用任何更改。",
    "guide.noFallback": "本地推理失败；未尝试回退到其他提供方。",
    "guide.openSonaDocument": "请先打开一个 Sona 源代码文档。",
    "guide.reviewProposal": "Sona 已验证此本地模型提案。应用到编辑器缓冲区之前，请先检查差异。",
    "guide.selectionRequired": "请选择要由本地模型替换的 Sona 代码。",
    "guide.trustedWorkspaceRequired": "启动本地提供方之前，AI 编辑提案需要受信任的工作区。",
    "welcome.message": "欢迎使用 Sona。可信的开发工作流已准备就绪。",
    "welcome.getStarted": "开始使用",
    "welcome.documentation": "文档",
    "aiConsole.title": "Sona AI 控制台",
    "aiConsole.loadingProviders": "正在加载提供方...",
    "aiConsole.agentSelector": "代理选择器",
    "aiConsole.activeAgent": "当前代理：",
    "aiConsole.contextToggles": "上下文选项",
    "aiConsole.currentFile": "当前文件",
    "aiConsole.selectedText": "所选文本",
    "aiConsole.workspaceSummary": "工作区摘要",
    "aiConsole.diagnostics": "诊断信息",
    "aiConsole.chatMessages": "聊天消息",
    "aiConsole.messageAriaLabel": "消息",
    "aiConsole.askSona": "询问 Sona...",
    "aiConsole.clearChat": "清除聊天",
    "aiConsole.send": "发送",
    "aiConsole.sending": "正在发送...",
    "aiConsole.enterPrompt": "请先输入消息再发送。",
    "aiConsole.noResponse": "未收到响应。",
    "aiConsole.providerStatusUnavailable": "提供方状态不可用。",
    "aiConsole.unsupportedTask": "Sona AI 控制台支持开发任务，不支持通用聊天。",
    "aiConsole.backendTimedOut": "Sona 后端任务在 {timeout} 毫秒后超时。",
    "aiConsole.backendOutputLimit": "Sona 后端输出超过 {limit} 字节上限，进程已停止。",
    "aiConsole.backendExited": "Sona 后端任务以状态码 {code} 退出。",
    "aiConsole.backendNoSummary": "Sona 未返回任务摘要。",
    "aiConsole.backendResponseInvalid": "Sona 返回了无效的后端响应。",
    "aiConsole.backendLaunchFailed": "Sona 无法启动任务运行时。",
    "aiConsole.providerReady": "{agent} 提供方已就绪。",
    "aiConsole.providerNotConfigured": "尚未配置 {agent} 提供方。",
    "aiConsole.noMessages": "暂无消息。",
    "aiConsole.you": "你",
    "aiConsole.configured": "已配置",
    "aiConsole.notConfigured": "未配置",
    "aiConsole.agent.sona.description": "本地确定性 Sona 助手，不会进行网络调用。",
    "aiConsole.agent.qwen.description": "使用已配置本地 Ollama 的 Qwen 模式。",
    "aiConsole.agent.claude.description": "未来 Claude 提供方的占位项。",
    "aiConsole.agent.codex.description": "未来 Codex 提供方的占位项，不会控制外部扩展。",
    "aiConsole.agent.local.description": "本地确定性助手，不会进行网络调用。",
    "lsp.dependencyUnavailable": "所选 Python 环境无法加载 Sona 语言服务器。请安装或升级 sona-lang，然后重新加载 VS Code。",
    "lsp.copyInstallCommand": "复制安装命令",
    "lsp.openOutput": "打开 Sona LSP 输出",
    "lsp.installCommandCopied": "已复制 Sona LSP 依赖项的安装命令。",
    "lsp.serverUnavailable": "Sona 语言服务器不可用。请检查 Sona LSP 输出和所选 Python 运行时。",
    "lsp.guideRequestFailed": "Sona Guide 无法响应此请求。请更新所选 Sona 运行时并重新加载 VS Code。",
    "lsp.localInferenceFailed": "Sona Guide 直接本地推理失败；未尝试回退到其他提供方。",
    "lsp.capabilityPreparationFailed": "无法准备编辑器能力。未更改编辑器缓冲区。",
    "lsp.capabilityConsumptionFailed": "无法使用编辑器能力。未更改编辑器缓冲区。",
    "lsp.resolvedPythonPath": "Sona LSP 选择的 Python：{path}",
    "lsp.dependencyCheckFailed": "Sona LSP 依赖项检查失败：{details}",
    "lsp.installWith": "先激活 Sona 选择的 Python 环境，然后运行：{command}",
    "lsp.startSkipped": "已跳过 Sona LSP 启动：{reason}",
    "lsp.starting": "正在启动 Sona LSP：{command}",
    "lsp.stateChanged": "Sona LSP 状态：{oldState} → {newState}",
    "lsp.startFailed": "Sona LSP 启动失败：{reason}",
    "lsp.stopFailed": "Sona LSP 停止失败：{reason}",
    "extension.openFileFirst": "请先打开一个文件。",
    "extension.openSonaFile": "请打开一个 .{extension} 文件。",
    "extension.saveFileFirst": "请先保存文件，再运行此命令。",
    "extension.syntaxCheckPassed": "语法检查通过。",
    "extension.fileFormatted": "文件已成功格式化。",
    "extension.syntaxErrorsFound": "发现语法错误：{error}",
    "extension.formattingFailed": "格式化失败：{error}",
    "extension.selectCodeToExplain": "请选择要解释的代码。",
    "extension.saveBeforeExplain": "请先保存文件，再解释代码。",
    "extension.saveBeforeSuggestions": "请先保存文件，再获取建议。",
    "extension.suggestionTaskPlaceholder": "描述开发任务…",
    "extension.suggestionTaskPrompt": "Sona 将返回受治理的开发任务建议。",
    "extension.suggestionsFailed": "获取建议失败：{error}",
    "extension.explanationFailed": "解释失败：{error}",
    "extension.planSelectionRequired": "请选择要创建计划的文本。",
    "extension.reviewSelectionRequired": "请选择要审查的文本。",
    "extension.codeExplanationTitle": "代码说明",
    "extension.selectedCode": "所选代码",
    "extension.explanation": "说明",
    "extension.suggestionsTitle": "AI 建议",
    "extension.yourRequest": "你的请求",
    "extension.suggestedResult": "建议结果",
    "extension.planTitle": "AI 计划",
    "extension.reviewTitle": "AI 审查",
    "extension.transpiledTo": "转换到：{path}",
    "extension.transpilationFailed": "转换失败：{error}",
    "extension.profileTitle": "性能分析",
    "extension.profileFailed": "性能分析失败",
    "extension.benchmarkTitle": "基准测试结果",
    "extension.benchmarkFailed": "基准测试失败",
    "extension.systemInfoTitle": "Sona 系统信息",
    "extension.systemInfoFailed": "获取系统信息失败",
    "extension.helpTitle": "Sona 帮助",
    "extension.helpFailed": "显示帮助失败",
    "extension.commandFailed": "{title}失败：{error}",
    "extension.runOutputTitle": "Sona 运行输出",
    "extension.runFailurePrefix": "运行失败",
    "extension.runFailed": "运行失败。请打开 Sona 输出查看详细信息。",
    "extension.runTruncatedWarning": "[警告] Sona 输出在传送到编辑器时被截断。",
    "extension.runTransformedSourceWarning": "[警告] 本次运行使用了转换后的源代码映射，因此未发布运行时诊断。",
    "extension.commandExitCode": "命令以代码 {code} 退出",
    "extension.commandTimedOut": "命令在 {timeout} 毫秒后超时",
    "extension.commandOutputLimit": "命令输出超过 {limit} 字节上限，进程已停止。",
    "extension.commandTreeCleanupFailed": "Sona 无法确认命令进程树已停止；可能仍有子进程在运行。",
    "extension.cliLaunchFailed": "Sona 无法启动所选 Python 运行环境。请检查路径和权限。",
    "extension.workspaceActionRun": "运行 Sona",
    "extension.workspaceActionProof": "使用 Proof Mode 运行",
    "extension.workspaceActionGuardian": "使用 Guardian 说明",
    "extension.workspaceUntrusted": "请先信任此工作区，再{action}。",
    "extension.cliCommandRunning": "正在运行：{command}",
    "extension.cliCommandSucceeded": "命令执行成功",
    "extension.cliCommandFailed": "命令执行失败：{error}",
    "extension.cliDetected": "[OK] 已检测到 Sona CLI：{version}",
    "extension.cliCheckFailed": "[警告] Sona CLI 检查失败：{error}",
    "extension.cliAvailableTooltip": "Sona CLI 可用 - {version}",
    "extension.cliMissingTooltip": "未找到 Sona CLI - 单击查看帮助",
    "extension.statusBarTooltip": "Sona 语言支持 - 单击查看信息",
    "setup.azureEndpoint": "Azure OpenAI 终结点",
    "setup.azureApiKey": "Azure OpenAI API 密钥",
    "setup.azureDeployment": "Azure OpenAI 部署名称",
    "setup.providerLocal": "本地 Ollama",
    "setup.providerLocalDescription": "使用已安装的 Qwen 编码模型",
    "setup.providerAzure": "Azure OpenAI",
    "setup.providerAzureDescription": "使用终结点、密钥和部署名称",
    "setup.providerPlaceholder": "选择 Sona AI 提供商",
    "setup.ollamaModel": "Ollama 模型名称",
    "setup.completed": "Sona AI 设置已打开 .env。请编辑并保存值，然后检查连接。",
    "setup.azureFailed": "Azure 设置失败：{error}",
    "setup.manualFailed": "手动设置失败：{error}",
    "setup.registryReachable": "Sona 模型注册表可访问。",
    "setup.registryCheckFailed": "Sona 模型注册表检查失败。",
    "setup.actionAzure": "设置 Azure",
    "setup.actionManual": "手动设置",
    "setup.actionHelp": "帮助",
    "setup.outputAzureTitle": "Sona AI 设置",
    "setup.outputManualTitle": "Sona AI 手动设置",
    "welcome.title": "欢迎使用 Sona",
    "welcome.description": "了解 Sona 的本地 AI、确定性 Guide、Proof Mode 和 Guardian 工作流。",
    "welcome.setupAzure": "设置 Azure OpenAI",
    "welcome.setupManual": "手动设置",
    "welcome.displayPreference": "显示偏好",
    "setup.chooseFolderTitle": "选择 Sona 创建或打开 .env 的位置",
    "setup.useFolder": "将此文件夹用于 Sona 设置",
    "display.standard": "标准",
    "display.standardDescription": "默认编辑器显示方式",
    "display.focused": "专注",
    "display.focusedDescription": "减少视觉干扰和中断",
    "display.readable": "易读",
    "display.readableDescription": "更宽松、以文本为主的显示方式",
    "display.preferencePlaceholder": "选择 Sona 显示偏好",
    "display.preferenceSet": "显示偏好已更改为：{preference}",
    "runtime.refreshing": "正在刷新运行时状态…",
    "runtime.statusUnavailable": "运行状态不可用",
    "runtime.statusDiagnostic": "运行 `sona runtime status --format json` 以进行诊断",
    "runtime.localAI": "本地 AI",
    "runtime.workflows": "工作流",
    "runtime.services": "服务",
    "runtime.guardian": "Guardian",
    "runtime.proofMode": "Proof 模式",
    "runtime.resourceBudgets": "资源预算",
    "runtime.processLocal": "进程本地",
    "runtime.projectScoped": "项目范围",
    "runtime.noResumeExecution": "读取日志不会恢复或执行工作",
    "proofExplorer.programRedacted": "程序标识已隐藏",
    "proofExplorer.bytecodeSource": "源代码支持的字节码",
    "proofExplorer.source": "源代码",
    "proofExplorer.execution": "执行",
    "proofExplorer.executionSuccess": "成功",
    "proofExplorer.executionFailed": "失败",
    "proofExplorer.executionDetail": "{status} · 退出码 {code} · {duration} 毫秒",
    "proofExplorer.runtimeDiagnostic": "运行时诊断：{id}",
    "proofExplorer.receipt": "回执",
    "proofExplorer.verified": "已验证",
    "proofExplorer.openReceipt": "打开 Proof 模式回执",
    "proofExplorer.runtime": "运行时",
    "proofExplorer.python": "Python",
    "proofExplorer.involved": "已参与",
    "proofExplorer.notInvolved": "未参与",
    "proofExplorer.fallback": "回退",
    "proofExplorer.used": "已使用",
    "proofExplorer.notUsed": "未使用",
    "proofExplorer.guardian": "Guardian",
    "proofExplorer.bound": "已绑定",
    "proofExplorer.unbound": "未绑定",
    "proofExplorer.sourceRevision": "源代码修订版本",
    "proofExplorer.provenanceCaveat": "由构建提供的关联标识；这不是经过身份验证的来源证明。",
    "proofExplorer.capabilities": "能力",
    "proofExplorer.observedEffects": "观察到的效果",
    "proofExplorer.evidenceIdentities": "证据标识",
    "proofExplorer.identityNativeBinary": "原生二进制文件",
    "proofExplorer.identityContainer": "容器",
    "proofExplorer.identityStdout": "标准输出",
    "proofExplorer.identityStderr": "标准错误",
    "proofExplorer.identityReceipt": "回执",
    "proofExplorer.granted": "已授予",
    "proofExplorer.denied": "已拒绝",
    "proofExplorer.observation": "次观察",
    "proofExplorer.observations": "次观察",
    "proofExplorer.noEffects": "未记录效果",
    "proofExplorer.running": "正在运行 {program}",
    "proofExplorer.command": "Proof 模式命令",
    "proofExplorer.failed": "失败",
    "proofExplorer.invalid": "无效",
    "proofExplorer.unavailable": "不可用",
    "proofExplorer.detailsUnavailable": "回执详情不可用",
    "proofExplorer.noReceipt": "尚未检查回执",
    "proofExplorer.runOrInspect": "运行或检查 Proof 模式",
    "proofExplorer.inspectReceipt": "检查 Proof 模式回执",
    "proofExplorer.notifyReceiptVerified": "Proof 模式回执已验证。",
    "proofExplorer.notifyReceiptValid": "Proof 模式回执有效，可以查看。",
    "proofExplorer.notifyReceiptInvalid": "{id}：回执无效。",
    "proofExplorer.notifyReceiptVerificationFailed": "{id}：回执验证失败。",
    "proofExplorer.notifyInspectionUnavailable": "无法显示 Proof 模式检查结果。请查看 Sona 输出以了解详情。",
    "proofExplorer.notifyGuardianExplainSuccess": "Guardian 说明可在 Sona 输出中查看。",
    "proofExplorer.notifyGuardianExplainUnavailable": "Guardian 无法说明此回执。请查看 Sona 输出中的受治理结果。",
    "proofExplorer.chooseVerifyReceipt": "验证 Proof 模式回执",
    "proofExplorer.chooseInspectReceipt": "检查 Proof 模式回执",
    "proofDiff.title": "比较 Proof 回执",
    "multiverse.scope": "仅使用虚拟文件。这不是执行证明。",
    "multiverse.summary": "{profile}  |  {status}  |  写入：{grant}  |  stdout: {size} B",
    "multiverse.completed": "已完成",
    "multiverse.write_denied": "写入被拒绝",
    "multiverse.storage_full": "写入失败（空间已满）",
    "multiverse.program_error": "程序出错",
    "multiverse.granted": "已授权",
    "multiverse.denied": "已拒绝",
    "multiverse.same": "事件与 normal 相同。",
    "multiverse.first": "首次差异在事件 {index}：{before} → {after}",
    "multiverse.end": "跟踪结束",
    "multiverse.runner_unavailable": "请用 SONA_NATIVE_BINARY 指定含模拟器的匹配版本 Native。",
    "multiverse.invalid_source": "请检查本地 .sona 文件是否有更改、语法错误或读取问题。",
    "multiverse.invalid_scenario": "请使用 --scenario save-game。",
    "multiverse.unsupported": "此模拟不支持该操作或导入。",
    "multiverse.limit_exceeded": "超出模拟限制。请尝试更小的程序。",
    "multiverse.cancelled": "模拟已取消。",
    "multiverse.internal_error": "模拟失败，无法比较。",
    "multiverse.title": "运行 Multiverse",
    "multiverse.snapshot": "源文件：{bytes} B · {digest}",
    "multiverse.select": "请在受信任的工作区中打开已保存的本地 .sona 文件。",
    "multiverse.upgrade": "请选择 Sona CLI 0.17.0 或更高版本及匹配的 Native。",
    "multiverse.preview": "所有世界均可读取和打印。normal：允许写入。write_denied：拒绝写入。storage_full：允许写入，但在保存前失败。",
    "multiverse.limits": "源文件：{source} B · {tokens} 个词元 · 嵌套 {depth} 层 · 表达式 {steps} 步\n每个世界：{files} 个文件 · 共 {data} B · 每个字符串 {string} B · stdout {stdout} B · {events} 个事件 · {instructions} 条指令\n运行：{time} ms · 响应 {transport} B",
    "proofDiff.upgrade": "请选择 Sona CLI 0.17.0 或更高版本来比较回执。",
    "proofDiff.failed": "无法比较。请检查回执文件和 Sona CLI。",
    "proofDiff.before": "之前",
    "proofDiff.after": "之后",
    "proofDiff.changed": "记录的行为发生了变化。",
    "proofDiff.same": "比较的观测结果无变化。",
    "proofDiff.first": "首个不同的效果：{index}",
    "proofDiff.order": "仅效果的顺序发生了变化。",
    "proofDiff.unknown": "未分类的操作发生了变化；标签已隐藏。",
    "proofDiff.context": "上下文变化：{fields}",
    "proofDiff.limits": "仅比较已记录的效果。无法比较目标。未检查 Guardian 信任状态。",
    "proofDiff.coverage": "覆盖范围有限：{flags}",
    "proofDiff.streams": "输出变化：{streams}",
    "proofDiff.sameOutput": "stdout 和 stderr 的摘要及大小均相同。",
    "proofExplorer.chooseOpenReceipt": "打开 Proof 模式回执",
    "proofExplorer.chooseGuardianReceipt": "使用 Guardian 说明回执",
    "proofExplorer.receiptFileFilter": "Proof 模式回执",
    "proofExplorer.allFilesFilter": "所有文件",
    "proofExplorer.saveReceiptTitle": "保存 Proof 模式回执",
    "proofExplorer.createReceiptLabel": "创建回执",
    "proofExplorer.receiptAlreadyExists": "Proof Mode 不会覆盖现有回执。请选择新的回执路径。",
    "proofExplorer.nativeExecutionFailed": "Native Proof Mode 已安全失败。",
    "proofExplorer.executionFailedOpenOutput": "Proof Mode 执行失败。请打开 Sona 输出查看诊断信息。",
    "proofExplorer.executionCompleted": "{program} 的 Proof Mode 执行已完成，回执已验证。",
    "proofExplorer.executionCompletedUnverified": "Proof Mode 执行已完成，但回执未通过共享验证。",
    "proofExplorer.notifyVerificationOutputUnavailable": "无法显示 Proof Mode 验证结果。请打开 Sona 输出查看详细信息。",
    "proofExplorer.notifyOpenReceiptUnavailable": "无法打开 Proof Mode 回执。",
    "proofExplorer.outputInspection": "Proof Mode 检查",
    "proofExplorer.outputRun": "使用 Proof Mode 运行",
    "proofExplorer.outputVerification": "Proof Mode 验证",
    "proofExplorer.outputGuardianExplanation": "Guardian Proof Mode 说明"
  }
};

export function normalizeLocale(value: unknown): SonaLocale | undefined {
  if (typeof value !== "string" || !value.trim()) return undefined;
  const normalized = value.trim().replace(/_/g, "-").toLowerCase();
  const language = normalized.split("-", 1)[0];
  if (language === "en" || language === "es" || language === "ja") return language;
  if (language === "zh" && (normalized === "zh" || normalized.includes("-cn") || normalized.includes("-hans"))) {
    return "zh-CN";
  }
  return undefined;
}

export function resolveExtensionLocale(
  workspace: unknown,
  user: unknown,
  displayLanguage: unknown
): SonaLocale {
  return normalizeLocale(workspace ?? user ?? displayLanguage) ?? "en";
}

export function localizeForLocale(
  locale: SonaLocale,
  key: MessageKey,
  values: Record<string, string | number> = {}
): string {
  const template = messages[locale][key];
  const canonicalTemplate = messages.en[key];
  const fields = (value: string) => [...value.matchAll(/\{([A-Za-z][A-Za-z0-9_]*)\}/g)]
    .map(match => match[1]).sort();
  const selectedTemplate = JSON.stringify(fields(template)) === JSON.stringify(fields(canonicalTemplate))
    ? template : canonicalTemplate;
  return selectedTemplate.replace(/\{([A-Za-z][A-Za-z0-9_]*)\}/g, (placeholder, name: string) =>
    Object.hasOwn(values, name) ? String(values[name]) : placeholder
  );
}

