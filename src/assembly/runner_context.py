from dataclasses import dataclass
from typing import Optional, Any
from copy import deepcopy

from ai_apis.protocols import AIApiCaller, AIModelKey


@dataclass(kw_only=True, slots=True)
class AssemblyContext:
    """
    Context for the runner during the execution

    Args:
        executor_kwargs: Additional kwargs to pass to the executor's implementation
        ai_api_caller: AI API caller instance for GenAI-based executors
        ai_model_key: AI model key for GenAI-based executors
        execution_variables: Runtime variables shared between executors
        services: Dictionary of additional service instances
    """
    executor_kwargs: dict
    ai_api_caller: Optional[AIApiCaller] = None
    ai_model_key: Optional[AIModelKey] = None
    execution_variables: dict = None
    
    def __post_init__(self):
        if self.execution_variables is None:
            object.__setattr__(self, 'execution_variables', {})
    
    def set_variable(self, key: str, value: Any) -> None:
        """Set an execution variable for sharing between executors."""
        self.execution_variables[key] = value
    
    def get_variable(self, key: str, default: Any = None) -> Any:
        """Get an execution variable set by previous executors."""
        return self.execution_variables.get(key, default)

    def clone(self) -> 'AssemblyContext':
        """Create a deep copy of the context with independent state."""
        return AssemblyContext(
            executor_kwargs=deepcopy(self.executor_kwargs),
            ai_api_caller=deepcopy(self.ai_api_caller),
            ai_model_key=deepcopy(self.ai_model_key),
            execution_variables={}
        )