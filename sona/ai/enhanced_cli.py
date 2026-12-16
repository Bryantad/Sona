"""
Enhanced CLI Commands for Sona v0.10.1

Implements the new AI-powered CLI commands including profile, benchmark,
suggest, and explain with cognitive assistance features.
"""

import time
import os
from pathlib import Path
from typing import Any, Dict, List

from sona.localization import message

_AI_MODULES: dict[str, Any] | bool | None = None


def _load_ai_modules() -> dict[str, Any] | None:
    global _AI_MODULES
    if isinstance(_AI_MODULES, dict):
        return _AI_MODULES
    if _AI_MODULES is False:
        return None
    try:
        from sona.ai.code_completion import CodeCompletion
        from sona.ai.cognitive_assistant import CognitiveAssistant
        from sona.ai.ai_backend import get_ai_backend
        from sona.ai.natural_language import NaturalLanguageProcessor
        _AI_MODULES = {
            'CodeCompletion': CodeCompletion,
            'CognitiveAssistant': CognitiveAssistant,
            'get_ai_backend': get_ai_backend,
            'NaturalLanguageProcessor': NaturalLanguageProcessor,
        }
        return _AI_MODULES
    except Exception:
        _AI_MODULES = False
        return None


def _print_safe_command_failure() -> None:
    print(message(
        "cli.enhanced.commandFailed",
        "[ERROR] The command failed. Check the input and configuration, then retry. "
        "Sensitive details are withheld.",
    ))


def _print_ai_output_unavailable() -> None:
    print(message(
        "cli.enhanced.aiOutputUnavailable",
        "[WARN] Optional AI output is unavailable; sensitive details are withheld.",
    ))


def _require_ai() -> dict[str, Any] | None:
    modules = _load_ai_modules()
    if modules is None:
        _print_safe_command_failure()
        print(message(
            "cli.enhanced.installHint",
            "        Install transformers/torch, or set SONA_AI_BACKEND=ollama and start Ollama.",
        ))
        return None
    return modules


def profile_command(args: list[str]) -> int:
    """Analyze source structure without executing the Sona program."""
    if not args:
        print(message("cli.enhanced.usage.profile", "Usage: sona profile <file.sona> [--ai-insights]"))
        return 1

    file_path = args[0]
    ai_insights = "--ai-insights" in args

    if not Path(file_path).exists():
        print(message("cli.enhanced.fileNotFound", "[ERROR] File not found: {file}", file=file_path))
        return 1

    print(message("cli.profile.staticStart", "[INFO] Analyzing Sona source (static only): {file}", file=file_path))
    print("=" * 50)

    try:
        with open(file_path, encoding='utf-8') as f:
            code_content = f.read()

        start_time = time.perf_counter_ns()
        analysis = analyze_code_structure(code_content)
        analysis_time = (time.perf_counter_ns() - start_time) / 1_000_000_000

        # Display profiling results
        display_profile_results({
            'file': file_path,
            'analysis_time': analysis_time,
            'code_analysis': analysis,
            'ai_insights_enabled': ai_insights,
        })

        # Generate AI insights if requested
        if ai_insights:
            modules = _load_ai_modules()
            if modules is None:
                print(message(
                    "cli.enhanced.aiInsightsUnavailable",
                    "[WARN] AI insights unavailable (missing dependencies).",
                ))
            else:
                gpt2 = modules['get_ai_backend']()
                generate_ai_insights(code_content, analysis, gpt2)

        return 0

    except Exception:
        _print_safe_command_failure()
        return 1


def benchmark_command(args: list[str]) -> int:
    """Sona benchmark command - Performance testing with AI recommendations"""
    if not args:
        print(message(
            "cli.enhanced.usage.benchmark",
            "Usage: sona benchmark <file.sona> [--compare-versions] [--ai-recommendations]",
        ))
        return 1

    file_path = args[0]
    compare_versions = "--compare-versions" in args
    ai_recommendations = "--ai-recommendations" in args

    if not Path(file_path).exists():
        print(message("cli.enhanced.fileNotFound", "[ERROR] File not found: {file}", file=file_path))
        return 1

    print(message("cli.benchmark.staticStart", "[INFO] Benchmarking static analysis only: {file}", file=file_path))
    print("=" * 50)

    try:
        with open(file_path, encoding='utf-8') as f:
            code_content = f.read()

        # Run multiple benchmark iterations
        results = run_benchmark_iterations(code_content, iterations=5)

        # Display benchmark results
        display_benchmark_results(results)

        # Compare with previous versions if requested
        if compare_versions:
            print(message(
                "cli.benchmark.comparisonUnavailable",
                "Historical comparison data is unavailable; no version comparison was made.",
            ))

        # Generate AI recommendations if requested
        if ai_recommendations:
            modules = _load_ai_modules()
            if modules is None:
                print(message(
                    "cli.enhanced.aiRecommendationsUnavailable",
                    "[WARN] AI recommendations unavailable (missing dependencies).",
                ))
            else:
                gpt2 = modules['get_ai_backend']()
                generate_performance_recommendations(code_content, results, gpt2)

        return 0

    except Exception:
        _print_safe_command_failure()
        return 1


def suggest_command(args: list[str]) -> int:
    """Sona suggest command - AI-powered code suggestions"""
    if not args:
        print(message(
            "cli.enhanced.usage.suggest",
            "Usage: sona suggest <file.sona> [--cognitive] [--performance] [--accessibility] [--ai]",
        ))
        return 1

    file_path = args[0]
    cognitive = "--cognitive" in args
    performance = "--performance" in args
    accessibility = "--accessibility" in args
    use_ai = _use_ai_backend(args)

    if not Path(file_path).exists():
        print(message("cli.enhanced.fileNotFound", "[ERROR] File not found: {file}", file=file_path))
        return 1

    mode_label = message("cli.enhanced.modeAI", "AI") if use_ai else message("cli.enhanced.modeLocal", "local")
    print(message(
        "cli.enhanced.suggest.start",
        "[INFO] Generating {mode} suggestions for: {file}",
        mode=mode_label,
        file=file_path,
    ))
    print("=" * 50)

    try:
        with open(file_path, encoding='utf-8') as f:
            code_content = f.read()

        if not use_ai:
            suggestions = generate_static_suggestions(
                code_content,
                cognitive=cognitive,
                performance=performance,
                accessibility=accessibility,
            )
            display_suggestions(suggestions)
            return 0

        modules = _require_ai()
        if modules is None:
            return 1

        # Initialize AI components
        gpt2 = modules['get_ai_backend']()
        cognitive_assistant = modules['CognitiveAssistant']()
        code_completion = modules['CodeCompletion']()

        # Generate different types of suggestions
        suggestions = {}

        if cognitive or not any([performance, accessibility]):
            suggestions['cognitive'] = generate_cognitive_suggestions(
                code_content, cognitive_assistant
            )

        if performance or not any([cognitive, accessibility]):
            suggestions['performance'] = generate_performance_suggestions(
                code_content, gpt2
            )

        if accessibility or not any([cognitive, performance]):
            suggestions['accessibility'] = generate_accessibility_suggestions(
                code_content, code_completion
            )

        # Display suggestions
        display_suggestions(suggestions)

        return 0

    except Exception:
        _print_safe_command_failure()
        return 1


def explain_command(args: list[str]) -> int:
    """Sona explain command - AI code explanation"""
    if not args:
        print(message(
            "cli.enhanced.usage.explain",
            "Usage: sona explain <file.sona> [--style simple|detailed|cognitive] [--ai]",
        ))
        return 1

    file_path = args[0]
    style = "simple"
    use_ai = _use_ai_backend(args)

    # Parse style argument
    for i, arg in enumerate(args):
        if arg == "--style" and i + 1 < len(args):
            style = args[i + 1]
            break

    if not Path(file_path).exists():
        print(message("cli.enhanced.fileNotFound", "[ERROR] File not found: {file}", file=file_path))
        return 1

    mode_label = message("cli.enhanced.modeAI", "AI") if use_ai else message("cli.enhanced.modeLocal", "local")
    print(message(
        "cli.enhanced.explain.start",
        "[INFO] Explaining code ({mode}): {file}",
        mode=mode_label,
        file=file_path,
    ))
    print(message("cli.enhanced.style", "Style: {style}", style=style))
    print("=" * 50)

    try:
        with open(file_path, encoding='utf-8') as f:
            code_content = f.read()

        if not use_ai:
            print(generate_static_explanation(code_content, style))
            return 0

        modules = _require_ai()
        if modules is None:
            return 1

        # Initialize NLP processor
        nlp = modules['NaturalLanguageProcessor']()

        # Generate explanation
        explanation = nlp.explain_code(code_content, style)

        print(explanation)

        # Add cognitive insights for cognitive style
        if style == "cognitive":
            cognitive_assistant = modules['CognitiveAssistant']()
            analysis = cognitive_assistant.analyze_working_memory("explaining code", code_content)

            print("\n" + message(
                "cli.enhanced.cognitive.analysisHeading",
                "[COGNITIVE] Cognitive Analysis:",
            ))
            print(message(
                "cli.enhanced.cognitive.complexity",
                "   Complexity: {value}",
                value=analysis['cognitive_load'],
            ))
            print(message(
                "cli.enhanced.cognitive.suggestions",
                "   Suggestions: {items}",
                items=", ".join(analysis['suggestions'][:2]),
            ))

        return 0

    except Exception:
        _print_safe_command_failure()
        return 1


# Helper functions

def _use_ai_backend(args: list[str]) -> bool:
    """Return True only when slow/model-backed AI is explicitly requested."""
    if "--ai" in args:
        return True
    return os.getenv("SONA_ENHANCED_CLI_AI", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def analyze_code_structure(code: str) -> dict[str, Any]:
    """Analyze basic code structure"""
    lines = code.split('\n')
    non_empty_lines = [line for line in lines if line.strip()]

    return {
        'total_lines': len(lines),
        'code_lines': len(non_empty_lines),
        'functions': len(_extract_function_names(code)),
        'classes': code.count('class '),
        'loops': code.count('for ') + code.count('while '),
        'conditionals': code.count('if ') + code.count('elif '),
        'comments': code.count('//') + code.count('#'),
        'cognitive_keywords': (
            code.count('think(')
            + code.count('remember(')
            + code.count('focus(')
        ),
    }


def generate_static_explanation(code: str, style: str = "simple") -> str:
    """Generate a deterministic explanation without initializing AI backends."""
    analysis = analyze_code_structure(code)
    parts = [message(
        "cli.enhanced.explanation.intro",
        "This code performs a Sona programming task.",
    )]

    function_names = _extract_function_names(code)
    if function_names:
        parts.append(message(
            "cli.enhanced.explanation.definedFunctions",
            "It defines function(s): {names}.",
            names=", ".join(function_names[:5]),
        ))
    if "import " in code:
        parts.append(message(
            "cli.enhanced.explanation.imports",
            "It imports one or more modules before running the main work.",
        ))
    if "print(" in code:
        parts.append(message("cli.enhanced.explanation.prints", "It prints output for the user."))
    if "return" in code:
        parts.append(message(
            "cli.enhanced.explanation.returns",
            "At least one function returns a computed value.",
        ))
    if analysis['conditionals']:
        parts.append(message(
            "cli.enhanced.explanation.conditionalLogic",
            "It includes conditional decision logic.",
        ))
    if analysis['loops']:
        parts.append(message(
            "cli.enhanced.explanation.loopLogic",
            "It includes repeated work through a loop.",
        ))

    explanation = " ".join(parts)
    if style in {"detailed", "cognitive"}:
        explanation += "\n\n" + message("cli.enhanced.explanation.structure", "Code structure:")
        explanation += "\n" + message(
            "cli.enhanced.explanation.lines", "- {count} non-empty line(s)", count=analysis['code_lines']
        )
        explanation += "\n" + message(
            "cli.enhanced.explanation.functionCount", "- {count} function definition(s)", count=analysis['functions']
        )
        explanation += "\n" + message(
            "cli.enhanced.explanation.loopCount", "- {count} loop(s)", count=analysis['loops']
        )
        explanation += "\n" + message(
            "cli.enhanced.explanation.conditionalCount",
            "- {count} conditional branch(es)",
            count=analysis['conditionals'],
        )
        explanation += "\n" + message(
            "cli.enhanced.explanation.commentMarkers",
            "- {count} comment line marker(s)",
            count=analysis['comments'],
        )

    if style == "cognitive":
        suggestions = generate_static_cognitive_suggestions(code)
        explanation += "\n\n" + message("cli.enhanced.explanation.cognitiveNotes", "Cognitive notes:")
        for suggestion in suggestions[:3]:
            explanation += f"\n- {suggestion}"

    return explanation


def generate_static_suggestions(
    code: str,
    *,
    cognitive: bool = False,
    performance: bool = False,
    accessibility: bool = False,
) -> dict[str, list[str]]:
    """Generate deterministic suggestions without initializing AI backends."""
    requested = any([cognitive, performance, accessibility])
    suggestions: dict[str, list[str]] = {}

    if cognitive or not requested:
        suggestions['cognitive'] = generate_static_cognitive_suggestions(code)
    if performance or not requested:
        suggestions['performance'] = generate_static_performance_suggestions(code)
    if accessibility or not requested:
        suggestions['accessibility'] = generate_static_accessibility_suggestions(code)

    return suggestions


def generate_static_cognitive_suggestions(code: str) -> list[str]:
    analysis = analyze_code_structure(code)
    suggestions: list[str] = []

    if analysis['code_lines'] > 25:
        suggestions.append(message(
            "cli.enhanced.cognitive.breakSections",
            "Break the file into smaller sections or helper functions for easier review.",
        ))
    if analysis['functions'] > 4:
        suggestions.append(message(
            "cli.enhanced.cognitive.groupFunctions",
            "Group related functions so each section has a clear purpose.",
        ))
    if analysis['comments'] == 0 and analysis['code_lines'] > 8:
        suggestions.append(message(
            "cli.enhanced.cognitive.addComments",
            "Add short comments around non-obvious steps to reduce cognitive load.",
        ))
    if analysis['cognitive_keywords'] == 0:
        suggestions.append(message(
            "cli.enhanced.cognitive.addNote",
            "Consider adding a small think/focus note near the most important logic.",
        ))
    if analysis['conditionals'] + analysis['loops'] > 4:
        suggestions.append(message(
            "cli.enhanced.cognitive.nameIntermediates",
            "Name intermediate values clearly before complex branches or loops.",
        ))

    return suggestions[:4] or [message(
        "cli.enhanced.cognitive.none",
        "No high-priority cognitive suggestions found.",
    )]


def generate_static_performance_suggestions(code: str) -> list[str]:
    analysis = analyze_code_structure(code)
    suggestions: list[str] = []

    if analysis['loops']:
        suggestions.append(message(
            "cli.enhanced.performance.reviewLoops",
            "Review loop bodies for repeated work that could be computed once.",
        ))
    if code.count("import ") > 4:
        suggestions.append(message(
            "cli.enhanced.performance.focusImports",
            "Keep imports focused so startup work stays predictable.",
        ))
    if analysis['code_lines'] > 40:
        suggestions.append(message(
            "cli.enhanced.performance.profileFirst",
            "Measure the slowest path before optimizing; this file has enough code to benefit from profiling.",
        ))

    return suggestions[:3] or [message(
        "cli.enhanced.performance.none",
        "No obvious performance issues found from static structure.",
    )]


def generate_static_accessibility_suggestions(code: str) -> list[str]:
    suggestions: list[str] = []
    long_lines = [line for line in code.splitlines() if len(line) > 100]

    if long_lines:
        suggestions.append(message(
            "cli.enhanced.static.wrapLongLines",
            "Wrap long lines so code is easier to scan in narrow editor panes.",
        ))
    if code.count("_") == 0 and len(code.split()) > 30:
        suggestions.append(message(
            "cli.enhanced.static.descriptiveNames",
            "Use descriptive names with separators for multi-word concepts.",
        ))
    if "#" not in code and "//" not in code and len(code.splitlines()) > 8:
        suggestions.append(message(
            "cli.enhanced.static.addComments",
            "Add brief comments for setup, transformation, and output sections.",
        ))

    return suggestions[:3] or [message(
        "cli.enhanced.static.noAccessibilityIssues",
        "No obvious accessibility issues found from static structure.",
    )]


def _extract_function_names(code: str) -> list[str]:
    import re

    return re.findall(r'\b(?:func|def)\s+(\w+)', code)


def display_profile_results(results: dict[str, Any]) -> None:
    """Display static source-analysis results, never runtime measurements."""
    print(message("cli.profile.staticTitle", "[RESULTS] Static Source Profile"))
    print(message("cli.profile.file", "   File: {file}", file=results['file']))
    print(message("cli.profile.analysisTime", "   Analysis Time: {seconds:.6f}s", seconds=results['analysis_time']))
    print(message("cli.profile.notExecuted", "   Sona program was not executed."))

    analysis = results['code_analysis']
    print("\n" + message("cli.enhanced.profile.analysisHeading", "[ANALYSIS] Code Analysis:"))
    print(message("cli.enhanced.profile.lines", "   Lines of Code: {count}", count=analysis['code_lines']))
    print(message("cli.enhanced.profile.functions", "   Functions: {count}", count=analysis['functions']))
    print(message("cli.enhanced.profile.classes", "   Classes: {count}", count=analysis['classes']))
    print(message("cli.enhanced.profile.loops", "   Loops: {count}", count=analysis['loops']))
    print(message("cli.enhanced.profile.conditionals", "   Conditionals: {count}", count=analysis['conditionals']))
    print(message(
        "cli.enhanced.profile.cognitiveKeywords",
        "   Cognitive Keywords: {count}",
        count=analysis['cognitive_keywords'],
    ))


def generate_ai_insights(code: str, analysis: dict[str, Any], gpt2) -> None:
    """Generate AI-powered insights"""
    try:
        print("\n" + message("cli.enhanced.insights.heading", "[AI] Insights:"))

        # Generate performance suggestions
        suggestions = gpt2.suggest_improvements(code)
        if suggestions:
            print(message(
                "cli.enhanced.insights.performance",
                "   Performance: {suggestion}...",
                suggestion=suggestions[:100],
            ))

        # Cognitive load analysis
        if analysis['cognitive_keywords'] > 0:
            print(message(
                "cli.enhanced.insights.goodPatterns",
                "   [OK] Good use of cognitive programming patterns",
            ))
        else:
            print(message(
                "cli.enhanced.insights.addKeywords",
                "   [SUGGEST] Consider adding cognitive keywords for accessibility",
            ))

    except Exception:
        print("   ", end="")
        _print_ai_output_unavailable()


def run_benchmark_iterations(code: str, iterations: int = 5) -> dict[str, Any]:
    """Measure repeated calls to the deterministic static source analyzer."""
    if type(iterations) is not int or iterations <= 0:
        raise ValueError("iterations must be a positive integer")
    times = []

    for _ in range(iterations):
        start_time = time.perf_counter_ns()
        analyze_code_structure(code)
        elapsed_ns = time.perf_counter_ns() - start_time
        times.append(max(elapsed_ns, 1) / 1_000_000_000)

    return {
        'times': times,
        'average': sum(times) / len(times),
        'min': min(times),
        'max': max(times),
        'iterations': iterations,
    }


def display_benchmark_results(results: dict[str, Any]) -> None:
    """Display static analyzer timings, not Sona program performance."""
    print(message(
        "cli.benchmark.staticTitle",
        "[RESULTS] Static Analyzer Benchmark ({iterations} iterations):",
        iterations=results['iterations'],
    ))
    print(message("cli.profile.notExecuted", "   Sona program was not executed."))
    print(message("cli.enhanced.benchmark.average", "   Average Time: {seconds:.4f}s", seconds=results['average']))
    print(message("cli.enhanced.benchmark.minimum", "   Min Time: {seconds:.4f}s", seconds=results['min']))
    print(message("cli.enhanced.benchmark.maximum", "   Max Time: {seconds:.4f}s", seconds=results['max']))
    print(message(
        "cli.enhanced.benchmark.consistency",
        "   Consistency: {percent:.1f}%",
        percent=((1 - (results['max'] - results['min']) / results['average']) * 100),
    ))


def generate_performance_recommendations(code: str, _results: dict[str, Any], gpt2) -> None:
    """Generate AI performance recommendations"""
    try:
        recommendations = gpt2.suggest_improvements(code)

        print("\n" + message(
            "cli.enhanced.recommendations.heading",
            "[AI] Performance Recommendations:",
        ))
        if recommendations:
            print(f"   {recommendations}")
        else:
            print(message(
                "cli.enhanced.recommendations.wellOptimized",
                "   Code appears to be well-optimized",
            ))

    except Exception:
        print("   ", end="")
        _print_ai_output_unavailable()


def generate_cognitive_suggestions(code: str, cognitive_assistant) -> list[str]:
    """Generate cognitive programming suggestions"""
    analysis = cognitive_assistant.analyze_working_memory("code review", code)
    return analysis['suggestions']


def generate_performance_suggestions(code: str, gpt2) -> list[str]:
    """Generate performance suggestions"""
    try:
        suggestions = gpt2.suggest_improvements(code)
        return [suggestions] if suggestions else []
    except Exception:
        return [message(
            "cli.enhanced.performance.unavailable",
            "Performance analysis unavailable",
        )]


def generate_accessibility_suggestions(code: str, code_completion) -> list[str]:
    """Generate accessibility suggestions"""
    return code_completion.get_cognitive_suggestions(code)


def display_suggestions(suggestions: dict[str, list[str]]) -> None:
    """Display all suggestions"""
    has_any = False
    for category, suggestion_list in suggestions.items():
        if suggestion_list:
            has_any = True
            category_key, category_default = {
                "cognitive": ("cli.enhanced.category.cognitive", "Cognitive"),
                "performance": ("cli.enhanced.category.performance", "Performance"),
                "accessibility": ("cli.enhanced.category.accessibility", "Accessibility"),
            }.get(category, ("cli.enhanced.category.other", category.title()))
            category_label = message(category_key, category_default)
            print(message(
                "cli.enhanced.suggestions.heading",
                "\n[SUGGEST] {category} Suggestions:",
                category=category_label,
            ))
            for i, suggestion in enumerate(suggestion_list[:3], 1):
                print(f"   {i}. {suggestion}")
    if not has_any:
        print(message("cli.enhanced.suggestions.empty", "[INFO] No suggestions generated."))


# Command mapping for easy access
ENHANCED_COMMANDS = {
    'profile': profile_command,
    'benchmark': benchmark_command,
    'suggest': suggest_command,
    'explain': explain_command,
}
