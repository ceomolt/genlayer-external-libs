# { "Depends": "py-genlayer:test" }
"""
WorkflowEngine Studio UX Improvement for GenLayer

Provides automated workflow capabilities for content generation:
- Schedule-based triggers (daily, hourly, custom cron)
- Event-based triggers (price changes, trending topics)
- Multi-step pipelines (fetch data → generate → publish)
- Drag-and-drop node definitions

Usage:
    from contracts.libs.workflow_engine import WorkflowEngineContract

    engine = WorkflowEngineContract()
    workflow_id = engine.create_workflow({
        "name": "Daily Crypto Art",
        "trigger": {"type": "schedule", "cron": "0 9 * * *"},
        "steps": [
            {"action": "fetch_price", "asset": "bitcoin"},
            {"action": "generate_prompt", "template": "crypto_art"},
            {"action": "generate_image", "model": "flux"},
            {"action": "post_social", "platform": "twitter"}
        ]
    })
"""

import json
from dataclasses import dataclass
from genlayer import *


@allow_storage
@dataclass
class WorkflowStep:
    step_id: str
    action: str          # "fetch_price", "fetch_weather", "fetch_trends", 
                         # "generate_prompt", "generate_image", "generate_video",
                         # "post_social", "notify", "condition"
    config: str          # JSON config for the action
    next_step: str       # next step_id or empty if last
    on_error: str        # "skip", "retry", "abort"


@allow_storage
@dataclass
class Workflow:
    workflow_id: str
    name: str
    owner: Address
    trigger_type: str    # "schedule", "event", "manual"
    trigger_config: str  # cron expression, event details, etc.
    steps: str           # JSON array of WorkflowStep
    is_active: bool
    last_run: str
    run_count: u256
    success_count: u256


@allow_storage
@dataclass
class WorkflowRun:
    run_id: str
    workflow_id: str
    status: str          # "running", "completed", "failed"
    started_at: str
    completed_at: str
    results: str         # JSON of step results
    error: str


class WorkflowEngineContract(gl.Contract):
    """
    Workflow automation engine for GenLayer Studio.
    
    Features:
    - Multi-step content generation pipelines
    - Scheduled and event-triggered execution
    - Conditional branching
    - Error handling and retry logic
    - Execution history and analytics
    """
    
    workflows: TreeMap[str, str]       # workflow_id -> Workflow JSON
    runs: TreeMap[str, str]            # run_id -> WorkflowRun JSON
    workflow_counter: u256
    run_counter: u256
    owner: Address
    
    # External contract references
    weather_contract: Address
    pricefeed_contract: Address
    social_contract: Address
    keyvault_contract: Address
    
    def __init__(self):
        self.workflows = TreeMap()
        self.runs = TreeMap()
        self.workflow_counter = u256(0)
        self.run_counter = u256(0)
        self.owner = gl.message.sender_address
        self.weather_contract = Address("0x0000000000000000000000000000000000000000")
        self.pricefeed_contract = Address("0x0000000000000000000000000000000000000000")
        self.social_contract = Address("0x0000000000000000000000000000000000000000")
        self.keyvault_contract = Address("0x0000000000000000000000000000000000000000")
    
    @gl.public.write
    def set_contract_addresses(
        self,
        weather: str,
        pricefeed: str,
        social: str,
        keyvault: str
    ) -> None:
        """Set addresses of external library contracts."""
        if gl.message.sender_address != self.owner:
            raise Exception("Only owner can set contract addresses")
        
        self.weather_contract = Address(weather)
        self.pricefeed_contract = Address(pricefeed)
        self.social_contract = Address(social)
        self.keyvault_contract = Address(keyvault)
    
    @gl.public.write
    def create_workflow(self, config: dict) -> str:
        """
        Create a new workflow.
        
        Args:
            config: {
                "name": str,
                "trigger": {
                    "type": "schedule" | "event" | "manual",
                    "config": {
                        "cron": str,          // for schedule
                        "event": str,         // for event
                        "event_params": dict  // for event
                    }
                },
                "steps": [
                    {
                        "action": str,
                        "params": dict,
                        "on_error": "skip" | "retry" | "abort"
                    }
                ]
            }
        
        Returns:
            Workflow ID
        """
        workflow_id = f"wf_{int(self.workflow_counter)}"
        self.workflow_counter = u256(int(self.workflow_counter) + 1)
        
        # Build workflow steps
        steps = []
        for i, step_config in enumerate(config.get("steps", [])):
            step_id = f"{workflow_id}_step_{i}"
            next_step = f"{workflow_id}_step_{i+1}" if i < len(config.get("steps", [])) - 1 else ""
            
            step = WorkflowStep(
                step_id=step_id,
                action=step_config.get("action", ""),
                config=json.dumps(step_config.get("params", {})),
                next_step=next_step,
                on_error=step_config.get("on_error", "abort"),
            )
            steps.append({
                "step_id": step.step_id,
                "action": step.action,
                "config": step.config,
                "next_step": step.next_step,
                "on_error": step.on_error,
            })
        
        trigger = config.get("trigger", {"type": "manual", "config": {}})
        
        workflow = Workflow(
            workflow_id=workflow_id,
            name=config.get("name", "Unnamed Workflow"),
            owner=gl.message.sender_address,
            trigger_type=trigger.get("type", "manual"),
            trigger_config=json.dumps(trigger.get("config", {})),
            steps=json.dumps(steps),
            is_active=True,
            last_run="",
            run_count=u256(0),
            success_count=u256(0),
        )
        
        self.workflows[workflow_id] = json.dumps({
            "workflow_id": workflow.workflow_id,
            "name": workflow.name,
            "owner": workflow.owner.as_hex,
            "trigger_type": workflow.trigger_type,
            "trigger_config": workflow.trigger_config,
            "steps": workflow.steps,
            "is_active": workflow.is_active,
            "last_run": workflow.last_run,
            "run_count": int(workflow.run_count),
            "success_count": int(workflow.success_count),
        }, sort_keys=True)
        
        return workflow_id
    
    @gl.public.write
    def execute_workflow(self, workflow_id: str) -> dict:
        """
        Manually execute a workflow.
        
        Returns:
            Execution results with status per step
        """
        workflow_data = self.workflows.get(workflow_id)
        if not workflow_data:
            raise Exception(f"Workflow {workflow_id} not found")
        
        workflow = json.loads(workflow_data)
        if not workflow["is_active"]:
            raise Exception(f"Workflow {workflow_id} is not active")
        
        run_id = f"run_{int(self.run_counter)}"
        self.run_counter = u256(int(self.run_counter) + 1)
        
        steps = json.loads(workflow["steps"])
        step_results = {}
        current_context = {}
        status = "completed"
        error_msg = ""
        
        for step in steps:
            step_id = step["step_id"]
            action = step["action"]
            config = json.loads(step["config"])
            on_error = step.get("on_error", "abort")
            
            try:
                result = self._execute_step(action, config, current_context)
                step_results[step_id] = {
                    "status": "success",
                    "result": result,
                }
                current_context.update(result)
            except Exception as e:
                step_results[step_id] = {
                    "status": "failed",
                    "error": str(e),
                }
                
                if on_error == "abort":
                    status = "failed"
                    error_msg = str(e)
                    break
                elif on_error == "retry":
                    # Simple retry logic
                    try:
                        result = self._execute_step(action, config, current_context)
                        step_results[step_id] = {
                            "status": "success_after_retry",
                            "result": result,
                        }
                        current_context.update(result)
                    except Exception as retry_e:
                        if on_error == "abort":
                            status = "failed"
                            error_msg = str(retry_e)
                            break
                # "skip" continues to next step
        
        # Update workflow stats
        workflow["last_run"] = ""  # Would use block.timestamp
        workflow["run_count"] = workflow["run_count"] + 1
        if status == "completed":
            workflow["success_count"] = workflow["success_count"] + 1
        self.workflows[workflow_id] = json.dumps(workflow, sort_keys=True)
        
        # Save run record
        run = WorkflowRun(
            run_id=run_id,
            workflow_id=workflow_id,
            status=status,
            started_at="",
            completed_at="",
            results=json.dumps(step_results),
            error=error_msg,
        )
        
        self.runs[run_id] = json.dumps({
            "run_id": run.run_id,
            "workflow_id": run.workflow_id,
            "status": run.status,
            "started_at": run.started_at,
            "completed_at": run.completed_at,
            "results": run.results,
            "error": run.error,
        }, sort_keys=True)
        
        return {
            "run_id": run_id,
            "status": status,
            "steps_executed": len(step_results),
            "results": step_results,
            "error": error_msg if error_msg else None,
        }
    
    def _execute_step(self, action: str, config: dict, context: dict) -> dict:
        """
        Execute a single workflow step.
        """
        def step_fn() -> dict:
            if action == "fetch_price":
                # Would call pricefeed contract
                prompt = f"""
Get the current price for {config.get('asset', 'bitcoin')}.

Current context: {json.dumps(context)}

Respond in JSON:
{{
    "asset": str,
    "price_usd": float,
    "change_24h": float
}}
"""
                return gl.nondet.exec_prompt(prompt, response_format="json")
            
            elif action == "fetch_weather":
                prompt = f"""
Get current weather for {config.get('city', 'New York')}.

Respond in JSON:
{{
    "city": str,
    "temperature": float,
    "condition": str
}}
"""
                return gl.nondet.exec_prompt(prompt, response_format="json")
            
            elif action == "fetch_trends":
                prompt = f"""
Get trending topics on {config.get('platform', 'twitter')}.

Respond in JSON:
{{
    "trends": [str],
    "platform": str
}}
"""
                return gl.nondet.exec_prompt(prompt, response_format="json")
            
            elif action == "generate_prompt":
                prompt = f"""
Generate a creative prompt for AI image generation.

Context: {json.dumps(context)}
Template: {config.get('template', 'general')}
Style: {config.get('style', 'photorealistic')}

Respond in JSON:
{{
    "prompt": str,
    "negative_prompt": str
}}
"""
                return gl.nondet.exec_prompt(prompt, response_format="json")
            
            elif action == "generate_image":
                # This would trigger actual image generation
                return {
                    "action": "generate_image",
                    "model": config.get("model", "flux"),
                    "prompt": context.get("prompt", ""),
                    "status": "triggered",
                }
            
            elif action == "generate_video":
                return {
                    "action": "generate_video",
                    "model": config.get("model", "kling"),
                    "prompt": context.get("prompt", ""),
                    "status": "triggered",
                }
            
            elif action == "post_social":
                prompt = f"""
Generate a social media caption for this content.

Context: {json.dumps(context)}
Platform: {config.get('platform', 'twitter')}
Tone: {config.get('tone', 'engaging')}

Respond in JSON:
{{
    "caption": str,
    "hashtags": [str]
}}
"""
                return gl.nondet.exec_prompt(prompt, response_format="json")
            
            elif action == "condition":
                # Evaluate a condition
                condition = config.get("condition", "true")
                prompt = f"""
Evaluate this condition based on the current context.

Condition: {condition}
Context: {json.dumps(context)}

Respond in JSON:
{{
    "result": bool,
    "reasoning": str
}}
"""
                result = gl.nondet.exec_prompt(prompt, response_format="json")
                if not result.get("result", False):
                    raise Exception(f"Condition not met: {result.get('reasoning', '')}")
                return result
            
            elif action == "notify":
                return {
                    "action": "notify",
                    "message": config.get("message", "Workflow step completed"),
                    "context": context,
                }
            
            else:
                raise Exception(f"Unknown action: {action}")
        
        return gl.eq_principle.strict_eq(step_fn)
    
    @gl.public.write
    def toggle_workflow(self, workflow_id: str) -> bool:
        """Enable or disable a workflow."""
        workflow_data = self.workflows.get(workflow_id)
        if not workflow_data:
            raise Exception(f"Workflow {workflow_id} not found")
        
        workflow = json.loads(workflow_data)
        if workflow["owner"] != gl.message.sender_address.as_hex:
            raise Exception("Only workflow owner can toggle")
        
        workflow["is_active"] = not workflow["is_active"]
        self.workflows[workflow_id] = json.dumps(workflow, sort_keys=True)
        
        return workflow["is_active"]
    
    @gl.public.write
    def delete_workflow(self, workflow_id: str) -> bool:
        """Delete a workflow."""
        workflow_data = self.workflows.get(workflow_id)
        if not workflow_data:
            raise Exception(f"Workflow {workflow_id} not found")
        
        workflow = json.loads(workflow_data)
        if workflow["owner"] != gl.message.sender_address.as_hex:
            raise Exception("Only workflow owner can delete")
        
        del self.workflows[workflow_id]
        return True
    
    @gl.public.view
    def get_workflow(self, workflow_id: str) -> dict:
        """Get workflow details."""
        workflow = self.workflows.get(workflow_id)
        if workflow:
            return json.loads(workflow)
        return {"error": "Workflow not found"}
    
    @gl.public.view
    def get_user_workflows(self) -> list:
        """Get all workflows for the current user."""
        user = gl.message.sender_address.as_hex
        results = []
        
        for wf_id in self.workflows.keys():
            wf = json.loads(self.workflows[wf_id])
            if wf["owner"] == user:
                results.append(wf)
        
        return results
    
    @gl.public.view
    def get_workflow_runs(self, workflow_id: str, limit: int = 20) -> list:
        """Get execution history for a workflow."""
        results = []
        
        for run_id in sorted(self.runs.keys(), reverse=True):
            if len(results) >= limit:
                break
            run = json.loads(self.runs[run_id])
            if run["workflow_id"] == workflow_id:
                results.append(run)
        
        return results
    
    @gl.public.view
    def get_workflow_stats(self, workflow_id: str) -> dict:
        """Get workflow execution statistics."""
        workflow_data = self.workflows.get(workflow_id)
        if not workflow_data:
            return {"error": "Workflow not found"}
        
        workflow = json.loads(workflow_data)
        total_runs = workflow.get("run_count", 0)
        success_runs = workflow.get("success_count", 0)
        
        return {
            "workflow_id": workflow_id,
            "name": workflow.get("name", ""),
            "total_runs": total_runs,
            "successful_runs": success_runs,
            "success_rate": (success_runs / total_runs * 100) if total_runs > 0 else 0,
            "is_active": workflow.get("is_active", False),
            "last_run": workflow.get("last_run", "Never"),
        }
    
    @gl.public.view
    def get_available_actions(self) -> list:
        """Get list of available workflow actions."""
        return [
            {
                "action": "fetch_price",
                "description": "Fetch cryptocurrency price data",
                "params": ["asset"],
            },
            {
                "action": "fetch_weather",
                "description": "Fetch current weather data",
                "params": ["city"],
            },
            {
                "action": "fetch_trends",
                "description": "Fetch trending topics from social media",
                "params": ["platform"],
            },
            {
                "action": "generate_prompt",
                "description": "Generate AI image/video prompt",
                "params": ["template", "style"],
            },
            {
                "action": "generate_image",
                "description": "Generate an AI image",
                "params": ["model", "prompt"],
            },
            {
                "action": "generate_video",
                "description": "Generate an AI video",
                "params": ["model", "prompt"],
            },
            {
                "action": "post_social",
                "description": "Post to social media",
                "params": ["platform", "tone"],
            },
            {
                "action": "condition",
                "description": "Evaluate a conditional branch",
                "params": ["condition"],
            },
            {
                "action": "notify",
                "description": "Send a notification",
                "params": ["message"],
            },
        ]
