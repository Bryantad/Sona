"""Legacy natural-language explanation and suggestion helpers for Sona."""

import re


class NaturalLanguageProcessor:
    """Explain and inspect source; code and documentation generation are unsupported."""
    
    def __init__(self):
        """Initialize natural language processor"""
        self.gpt2 = None
        self.code_patterns = {
            'create_function': r'create|make|build.*function',
            'process_data': r'process|handle|work with.*data',
            'validate_input': r'validate|check|verify.*input',
            'loop_through': r'loop|iterate|go through',
            'conditional': r'if|when|check if',
            'store_data': r'save|store|keep.*data'
        }

    def _get_backend(self):
        if self.gpt2 is None:
            from .ai_backend import get_ai_backend

            self.gpt2 = get_ai_backend()
        return self.gpt2
        
    def text_to_code(self, description: str, target_language: str = 'sona') -> dict[str, str]:
        """Reject legacy source generation instead of returning pseudo-code."""
        raise NotImplementedError(
            "Natural-language code generation is unsupported in Sona 0.17.0; no source was generated."
        )
    
    def explain_code(self, code: str, style: str = 'simple') -> str:
        """Generate natural language explanation of code
        
        Args:
            code: Code to explain
            style: Explanation style ('simple', 'detailed', 'cognitive')
            
        Returns:
            Natural language explanation
        """
        if style == 'cognitive':
            return self._generate_cognitive_explanation(code)
        elif style == 'detailed':
            return self._generate_detailed_explanation(code)
        else:
            return self._generate_simple_explanation(code)
    
    def generate_documentation(self, code: str, doc_type: str = 'function') -> str:
        """Reject legacy placeholder documentation rather than claim generation."""
        raise NotImplementedError(
            "Natural-language documentation generation is unsupported in Sona 0.17.0; no documentation was generated."
        )
    
    def suggest_improvements(self, description: str, current_code: str) -> list[str]:
        """Suggest improvements based on natural language description
        
        Args:
            description: Original description
            current_code: Current implementation
            
        Returns:
            List of improvement suggestions
        """
        suggestions = []
        
        # Analyze description for missing elements
        intent = self._analyze_intent(description)
        code_analysis = self._analyze_code_completeness(current_code, intent)
        
        if not code_analysis['has_error_handling']:
            suggestions.append("Add error handling for robustness")
        
        if not code_analysis['has_validation']:
            suggestions.append("Add input validation")
        
        if not code_analysis['has_documentation']:
            suggestions.append("Add documentation comments")
        
        # Use AI for additional suggestions
        try:
            ai_suggestions = self._get_backend().suggest_improvements(current_code)
            if ai_suggestions and not ai_suggestions.startswith("Error:"):
                suggestions.extend(ai_suggestions.split('\n')[:2])
        except:
            pass
        
        return suggestions[:5]
    
    def _clean_description(self, description: str) -> str:
        """Clean and normalize natural language description"""
        # Remove extra whitespace
        cleaned = ' '.join(description.split())
        
        # Convert to lowercase for analysis
        cleaned = cleaned.lower()
        
        # Remove filler words
        filler_words = ['um', 'uh', 'like', 'you know', 'basically']
        for word in filler_words:
            cleaned = cleaned.replace(f' {word} ', ' ')
        
        return cleaned.strip()
    
    def _analyze_intent(self, description: str) -> dict[str, any]:
        """Analyze intent from natural language description"""
        intent = {
            'type': 'general',
            'action': None,
            'data_type': None,
            'complexity': 'simple',
            'cognitive_elements': False
        }
        
        # Check for function creation
        if re.search(self.code_patterns['create_function'], description):
            intent['type'] = 'function_creation'
            intent['action'] = 'create_function'
        
        # Check for data processing
        elif re.search(self.code_patterns['process_data'], description):
            intent['type'] = 'data_processing'
            intent['action'] = 'process_data'
        
        # Check for control flow
        elif any(re.search(pattern, description) for pattern in [
            self.code_patterns['loop_through'],
            self.code_patterns['conditional']
        ]):
            intent['type'] = 'control_flow'
            intent['action'] = 'control_structure'
        
        # Detect data types
        if 'list' in description or 'array' in description:
            intent['data_type'] = 'list'
        elif 'object' in description or 'dictionary' in description:
            intent['data_type'] = 'object'
        elif 'string' in description or 'text' in description:
            intent['data_type'] = 'string'
        elif 'number' in description or 'integer' in description:
            intent['data_type'] = 'number'
        
        # Detect complexity
        complexity_indicators = ['complex', 'advanced', 'sophisticated', 'multiple']
        if any(indicator in description for indicator in complexity_indicators):
            intent['complexity'] = 'complex'
        
        # Detect cognitive elements request
        cognitive_keywords = ['think', 'remember', 'focus', 'cognitive', 'accessible']
        if any(keyword in description for keyword in cognitive_keywords):
            intent['cognitive_elements'] = True
        
        return intent
    
    def _generate_cognitive_explanation(self, code: str) -> str:
        """Generate cognitive-friendly code explanation"""
        explanation = "This code helps you by:\n\n"
        
        # Analyze code structure
        if 'think(' in code:
            explanation += "• Using 'think()' to help you understand the logic\n"
        
        if 'remember(' in code:
            explanation += "• Using 'remember()' to store important information\n"
        
        if 'focus(' in code:
            explanation += "• Using 'focus()' to highlight critical parts\n"
        if '@intent' in code:
            explanation += "• Declaring intent annotations to preserve context\n"

        if 'focus {' in code or 'focus{' in code:
            explanation += "• Using focus blocks to reduce noise during execution\n"

        
        if 'function' in code:
            explanation += "• Breaking work into manageable functions\n"
        
        if 'if' in code:
            explanation += "• Making decisions based on conditions\n"
        
        if 'for' in code or 'while' in code:
            explanation += "• Repeating actions efficiently\n"
        
        # Add AI explanation
        try:
            ai_explanation = self._get_backend().explain_code(code)
            if ai_explanation and not ai_explanation.startswith("Error:"):
                explanation += f"\nDetailed explanation: {ai_explanation}"
        except:
            pass
        
        return explanation
    
    def _generate_simple_explanation(self, code: str) -> str:
        """Generate simple code explanation"""
        try:
            explanation = self._get_backend().explain_code(code)
            if explanation and not explanation.startswith("Error:"):
                return explanation
        except:
            pass
        return self._fallback_simple_explanation(code)

    def _fallback_simple_explanation(self, code: str) -> str:
        """Generate a deterministic explanation without an AI backend."""
        parts = ["This code performs a programming task."]
        functions = re.findall(r'\b(?:func|function|def)\s+(\w+)', code)
        if functions:
            parts.append(f"It defines function(s): {', '.join(functions[:5])}.")
        if "print(" in code:
            parts.append("It prints output for the user.")
        if "return" in code:
            parts.append("At least one function returns a computed value.")
        if "if" in code:
            parts.append("It includes conditional decision logic.")
        if "for" in code or "while" in code:
            parts.append("It includes repeated work through a loop.")
        return " ".join(parts)
    
    def _generate_detailed_explanation(self, code: str) -> str:
        """Generate detailed code explanation"""
        explanation = self._generate_simple_explanation(code)
        
        # Add structural analysis
        lines = code.split('\n')
        explanation += "\n\nCode structure:\n"
        explanation += f"• {len(lines)} lines of code\n"
        explanation += f"• {code.count('function')} function(s)\n"
        explanation += f"• {code.count('if')} conditional(s)\n"
        explanation += f"• {code.count('for') + code.count('while')} loop(s)\n"
        
        return explanation
    
    def _analyze_code_completeness(self, code: str, intent: dict) -> dict[str, bool]:
        """Analyze code completeness"""
        return {
            'has_error_handling': 'try' in code or 'catch' in code or 'if' in code,
            'has_validation': 'validate' in code or 'check' in code,
            'has_documentation': '/*' in code or '//' in code or '"""' in code
        }
