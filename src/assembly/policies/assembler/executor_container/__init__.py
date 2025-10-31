"""
Executor Container Assembler - A container-based approach for managing executors.

This module provides a flexible executor management system using the container pattern.
Instead of hardcoding executor types in the assembler, executors are registered in a
container and dynamically resolved based on their type.
"""

from assembly.policies.assembler.executor_container.executor_container_assembler import ExecutorContainerAssembler

__all__ = ['ExecutorContainerAssembler']

