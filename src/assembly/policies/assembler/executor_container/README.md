# ExecutorContainerAssembler

容器式 Assembler，使用容器模式管理和執行不同類型的 Instruction Executors。

## 什麼是 ExecutorContainerAssembler？

`ExecutorContainerAssembler` 是一個實作 `Assembler` 介面的類別，它管理多種 executor types。

## 使用介紹

### 基本使用

```python
from assembly.policies.assembler.executor_container import ExecutorContainerAssembler

# 創建 assembler（會自動註冊 plugin 和 gen_flow）
assembler = ExecutorContainerAssembler()

# 在 runner 中使用
runner = AssemblyRunner(spec_reader, scheduler, assembler, printer)
```

### 使用自定義 Executor

如果需要使用或註冊自定義 executor：

```python
from assembly.policies.assembler.executor_container import ExecutorContainerAssembler
from assembly.policies.executors import PluginInstructionExecutor, GenFlowInstructionExecutor

# 創建 assembler
assembler = ExecutorContainerAssembler()

# 可以獲取已註冊的 executor
plugin_executor = assembler.get_executor('plugin')
gen_flow_executor = assembler.get_executor('gen_flow')
```

### ISA 配置

#### Plugin Executor
```yaml
executor:
  type: plugin
  plugin_python_path: path/to/my_executor.py
```

#### Gen Flow Executor
```yaml
executor:
  type: gen_flow
  executors:
    - type: plugin
      plugin_python_path: path/to/step1.py
    - type: plugin
      plugin_python_path: path/to/step2.py
```

#### 組合 Gen Flow
```yaml
executor:
  type: gen_flow
  executors:
    - type: plugin
      plugin_python_path: path/to/setup.py
    - type: gen_flow
      executors:
        - type: plugin
          plugin_python_path: path/to/nested1.py
        - type: plugin
          plugin_python_path: path/to/nested2.py
    - type: plugin
      plugin_python_path: path/to/cleanup.py
```

## 擴充

### 如何新增自定義 Executor

假設你想新增一個 HTTP API 調用的 executor：

#### 1. 實作 InstructionExecutor

創建一個新的 executor 文件，例如 `src/assembly/policies/executors/http_executor.py`：

```python
from assembly.core import InstructionExecutor, task_start, task_end
from assembly.runner_context import AssemblyContext
import httpx

class HttpInstructionExecutor(InstructionExecutor):
    async def execute(self, instruction, context, **kwargs):
        executor_def = instruction.executor_def
        url = executor_def.get('url')
        method = executor_def.get('method', 'GET')
        
        yield task_start(f"HTTP {method} {url}")
        
        async with httpx.AsyncClient() as client:
            response = await client.request(method, url)
            result = response.json()
        
        yield task_end(f"HTTP {method} completed", status=response.status_code, result=result)
```

#### 2. 註冊到容器

有兩種方式註冊：

**方式 A: 在創建 assembler 後註冊**
```python
from assembly.policies.assembler.executor_container import ExecutorContainerAssembler
from your_module.http_executor import HttpInstructionExecutor

assembler = ExecutorContainerAssembler()
assembler.register_executor('http', HttpInstructionExecutor())
```

**方式 B: 繼承並在初始化時註冊**
```python
from assembly.policies.assembler.executor_container import ExecutorContainerAssembler
from your_module.http_executor import HttpInstructionExecutor

class MyCustomAssembler(ExecutorContainerAssembler):
    def _register_default_executors(self):
        super()._register_default_executors()
        self.register_executor('http', HttpInstructionExecutor())

assembler = MyCustomAssembler()
```

#### 3. 在 ISA 中使用

```yaml
executor:
  type: http
  url: https://api.example.com/data
  method: POST
```

### Executor Protocol

所有自定義 executor 必須實作以下介面：

```python
class InstructionExecutor(ABC):
    @abstractmethod
    async def execute(
        self, 
        instruction: Instruction,
        context: AssemblyContext,
        **kwargs
    ) -> AsyncGenerator[AssemblerMessage, None]:
        """
        執行 instruction
        
        Args:
            instruction: 要執行的 instruction
            context: 執行上下文
            **kwargs: 額外參數
            
        Yields:
            AssemblerMessage: 執行過程中的消息
        """
        pass
```

**重點：**
- 方法必須是 `async def`
- 必須使用 `AsyncGenerator` 來 yield messages
- 使用 `task_start()` 和 `task_end()` 來標記任務的開始和結束