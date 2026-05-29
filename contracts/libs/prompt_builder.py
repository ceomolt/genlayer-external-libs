# { "Depends": "py-genlayer:test" """
"""
PromptBuilder Studio UX Improvement for GenLayer

Provides an AI-assisted prompt construction system that helps users
build high-quality prompts through structured inputs instead of
writing from scratch.

Usage:
    from contracts.libs.prompt_builder import PromptBuilderContract

    builder = PromptBuilderContract()
    prompt = builder.build_prompt({
        "subject": "cyberpunk warrior",
        "style": "anime",
        "mood": "dramatic",
        "camera": "close-up",
        "lighting": "neon"
    })
"""

import json
from dataclasses import dataclass
from genlayer import *


@allow_storage
@dataclass
class PromptTemplate:
    name: str
    category: str  # "image", "video", "lipsync", "cinema"
    structure: str  # JSON schema of prompt components
    examples: str   # JSON array of example prompts
    popularity: u256


@allow_storage
@dataclass
class PromptHistory:
    user: Address
    prompt: str
    components: str  # JSON of structured inputs
    quality_score: float
    timestamp: str


class PromptBuilderContract(gl.Contract):
    """
    AI-assisted Prompt Builder for the GenLayer Studio.
    
    Features:
    - Structured input wizard (subject, style, mood, camera, lighting)
    - Smart suggestions based on trending topics
    - Quality scoring and improvement tips
    - Template library for common use cases
    - History tracking for personalization
    """
    
    templates: TreeMap[str, str]       # template_id -> PromptTemplate JSON
    history: TreeMap[str, str]         # history_id -> PromptHistory JSON
    template_counter: u256
    history_counter: u256
    
    # Component options (populated by AI)
    styles: TreeMap[str, str]          # style_name -> description
    moods: TreeMap[str, str]           # mood_name -> description
    cameras: TreeMap[str, str]         # camera_name -> description
    lightings: TreeMap[str, str]       # lighting_name -> description
    
    def __init__(self):
        self.templates = TreeMap()
        self.history = TreeMap()
        self.template_counter = u256(0)
        self.history_counter = u256(0)
        self.styles = TreeMap()
        self.moods = TreeMap()
        self.cameras = TreeMap()
        self.lightings = TreeMap()
    
    @gl.public.write
    def build_prompt(self, components: dict) -> dict:
        """
        Build a high-quality prompt from structured components.
        
        Args:
            components: {
                "subject": str,      // main subject
                "style": str,        // art style
                "mood": str,         // emotional tone
                "camera": str,       // camera angle/shot
                "lighting": str,     // lighting setup
                "environment": str,  // optional: setting/background
                "color_palette": str // optional: color scheme
            }
        
        Returns:
            {
                "prompt": str,       // the generated prompt
                "quality_score": float,  // 0-100
                "suggestions": [str] // improvement tips
            }
        """
        def build_fn() -> dict:
            prompt = f"""
You are an expert AI prompt engineer for image and video generation.

Build a detailed, high-quality prompt from these components:

Subject: {components.get('subject', 'abstract')}
Style: {components.get('style', 'photorealistic')}
Mood: {components.get('mood', 'neutral')}
Camera: {components.get('camera', 'standard')}
Lighting: {components.get('lighting', 'natural')}
Environment: {components.get('environment', 'default')}
Color Palette: {components.get('color_palette', 'auto')}

Requirements:
1. Combine all elements naturally into a single coherent prompt
2. Add technical quality tags (8k, detailed, masterpiece, etc.)
3. Ensure the mood and style are consistent
4. Include specific visual details that enhance the composition

Respond in JSON:
{{
    "prompt": str,          // the complete prompt
    "quality_score": float, // 0-100 score
    "suggestions": [str],   // 3 tips to improve the prompt
    "tags": [str]           // extracted tags for search
}}
Respond ONLY with JSON.
"""
            return gl.nondet.exec_prompt(prompt, response_format="json")
        
        result = gl.eq_principle.strict_eq(build_fn)
        
        # Save to history
        history_id = f"hist_{int(self.history_counter)}"
        self.history_counter = u256(int(self.history_counter) + 1)
        
        self.history[history_id] = json.dumps({
            "user": gl.message.sender_address.as_hex,
            "prompt": result.get("prompt", ""),
            "components": json.dumps(components),
            "quality_score": result.get("quality_score", 0),
            "timestamp": "",
        }, sort_keys=True)
        
        return result
    
    @gl.public.write
    def improve_prompt(self, original_prompt: str, feedback: str = "") -> dict:
        """
        Improve an existing prompt with AI suggestions.
        
        Args:
            original_prompt: The prompt to improve
            feedback: Optional user feedback on what to change
        
        Returns:
            Improved prompt with quality score
        """
        def improve_fn() -> dict:
            prompt = f"""
You are an expert AI prompt engineer. Improve this prompt:

Original: "{original_prompt}"
User feedback: {feedback or "Make it more detailed and visually striking"}

Enhance the prompt by:
1. Adding more specific details
2. Improving technical quality tags
3. Fixing any inconsistencies
4. Making it more visually compelling

Respond in JSON:
{{
    "improved_prompt": str,
    "changes_made": [str],   // list of improvements
    "quality_before": float, // estimated original quality
    "quality_after": float   // estimated new quality
}}
Respond ONLY with JSON.
"""
            return gl.nondet.exec_prompt(prompt, response_format="json")
        
        return gl.eq_principle.strict_eq(improve_fn)
    
    @gl.public.write
    def suggest_enhancements(self, prompt: str) -> list:
        """
        Get AI suggestions to enhance a prompt.
        """
        def suggest_fn() -> list:
            task = f"""
Analyze this prompt and suggest 5 enhancements:

"{prompt}"

For each suggestion, explain:
1. What to add/change
2. Why it would improve the result
3. Example of the enhanced fragment

Respond in JSON:
{{
    "suggestions": [
        {{
            "type": str,        // "detail", "style", "technical", "mood", "composition"
            "suggestion": str,
            "reason": str,
            "example_fragment": str
        }}
    ]
}}
Respond ONLY with JSON.
"""
            result = gl.nondet.exec_prompt(task, response_format="json")
            return result.get("suggestions", [])
        
        return gl.eq_principle.strict_eq(suggest_fn)
    
    @gl.public.write
    def create_template(
        self,
        name: str,
        category: str,
        structure: dict,
        examples: list
    ) -> str:
        """
        Create a reusable prompt template.
        
        Args:
            name: Template name
            category: "image", "video", "lipsync", "cinema"
            structure: Schema of prompt components
            examples: List of example prompts
        
        Returns:
            Template ID
        """
        template_id = f"tpl_{int(self.template_counter)}"
        self.template_counter = u256(int(self.template_counter) + 1)
        
        template = PromptTemplate(
            name=name,
            category=category,
            structure=json.dumps(structure),
            examples=json.dumps(examples),
            popularity=u256(0),
        )
        
        self.templates[template_id] = json.dumps({
            "name": template.name,
            "category": template.category,
            "structure": template.structure,
            "examples": template.examples,
            "popularity": int(template.popularity),
        }, sort_keys=True)
        
        return template_id
    
    @gl.public.write
    def get_component_options(self, component_type: str) -> list:
        """
        Get available options for a prompt component.
        
        Args:
            component_type: "style", "mood", "camera", "lighting"
        
        Returns:
            List of available options with descriptions
        """
        def options_fn() -> list:
            prompt = f"""
Generate a list of popular {component_type} options for AI image/video generation.

For each option, provide:
1. Name (short)
2. Description (what it looks like)
3. Best used for (what types of content)

Respond in JSON:
{{
    "options": [
        {{
            "name": str,
            "description": str,
            "best_for": str
        }}
    ]
}}
Provide 10-15 options. Respond ONLY with JSON.
"""
            result = gl.nondet.exec_prompt(prompt, response_format="json")
            return result.get("options", [])
        
        return gl.eq_principle.strict_eq(options_fn)
    
    @gl.public.write
    def analyze_prompt_quality(self, prompt: str) -> dict:
        """
        Analyze the quality of a prompt and provide a detailed report.
        """
        def analyze_fn() -> dict:
            task = f"""
Analyze this AI generation prompt for quality:

"{prompt}"

Evaluate:
1. Specificity (vague vs detailed)
2. Technical completeness (quality tags, resolution, etc.)
3. Style consistency
4. Composition clarity
5. Potential issues (conflicting elements, etc.)

Respond in JSON:
{{
    "overall_score": float,  // 0-100
    "specificity": float,
    "technical_completeness": float,
    "style_consistency": float,
    "composition_clarity": float,
    "issues": [str],
    "strengths": [str],
    "improvement_priority": str  // most important improvement
}}
Respond ONLY with JSON.
"""
            return gl.nondet.exec_prompt(task, response_format="json")
        
        return gl.eq_principle.strict_eq(analyze_fn)
    
    @gl.public.view
    def get_template(self, template_id: str) -> dict:
        """Get a prompt template by ID."""
        template = self.templates.get(template_id)
        if template:
            return json.loads(template)
        return {"error": "Template not found"}
    
    @gl.public.view
    def get_popular_templates(self, category: str = "", limit: int = 10) -> list:
        """Get popular prompt templates."""
        results = []
        for tpl_id in self.templates.keys():
            tpl = json.loads(self.templates[tpl_id])
            if not category or tpl["category"] == category:
                results.append(tpl)
        
        # Sort by popularity
        results.sort(key=lambda x: x.get("popularity", 0), reverse=True)
        return results[:limit]
    
    @gl.public.view
    def get_user_history(self, limit: int = 20) -> list:
        """Get prompt building history for the current user."""
        results = []
        user = gl.message.sender_address.as_hex
        
        for hist_id in sorted(self.history.keys(), reverse=True):
            if len(results) >= limit:
                break
            hist = json.loads(self.history[hist_id])
            if hist["user"] == user:
                results.append(hist)
        
        return results
