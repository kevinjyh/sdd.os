"""
Parameter Integration Utilities

Helper functions for integrating executor parameters following the established priority rules.
"""

from typing import Dict, Any
from assembly.runner_context import AssemblyContext


def integrate_executor_parameters(
    executor_def: Dict[str, Any], 
    context: AssemblyContext
) -> Dict[str, Any]:
    """
    Integrate executor parameters following priority rules.
    
    Priority: executor_def > context.executor_kwargs > context
    
    Args:
        executor_def: Executor definition containing parameters
        context: Assembly context containing executor_kwargs and other resources
        
    Returns:
        Dictionary of integrated parameters ready for executor.execute(**kwargs)
    """
    integrated_kwargs = {}
    
    # 1. Start with context.executor_kwargs (lowest priority)
    if context.executor_kwargs:
        integrated_kwargs.update(context.executor_kwargs)
    
    # 2. Add executor_def (higher priority, excluding 'type')
    executor_def_filtered = {k: v for k, v in executor_def.items() if k != 'type'}
    integrated_kwargs.update(executor_def_filtered)
    
    # 3. Add context itself for executors that need it
    integrated_kwargs['context'] = context
    
    # 4. Add ai_model_key if available
    if context.ai_model_key is not None:
        integrated_kwargs['model_key'] = context.ai_model_key
    
    return integrated_kwargs
