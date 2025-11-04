# Reverse Time

An Experimental Exercise of Manipulating AST with the help of Vibe coding Tools and AI in Experiment
A Python implementation of hierarchical reverse-execution that executes top-level statements in reverse order while preserving the internal order of control flow blocks.

## Overview

The `reverse_time` module provides a meta-programming system that allows functions to execute their statements from bottom to top, while maintaining the natural order inside control structures like if, for, while, with, and try blocks. This creates a unique "reverse execution" model where nested blocks are treated as atomic units that move as a whole when the outer level is reversed.

## Features

- `@reverse_time` decorator that transforms functions to execute top-level statements in reverse order
- `run_reversed(func, *args, **kwargs)` helper to execute a function immediately in reverse
- `transform_source(source_str)` function that returns transformed source code for inspection
- Preserves internal ordering of control flow structures (if, for, while, try, with)
- Works on Python 3.9+ (uses ast.unparse for source transformation)

## Installation

Simply download the `reverse_time.py` file and import it into your project.

## Usage

### 1. Using the Decorator

```python
from reverse_time import reverse_time

@reverse_time
def my_function():
    print("This is line 3")
    print("This is line 2")
    print("This is line 1")

# When called, this will output:
# This is line 1
# This is line 2
# This is line 3
```

### 2. Using run_reversed for Block-style Code

```python
from reverse_time import run_reversed

def my_block():
    print("This is line 3")
    print("This is line 2")
    print("This is line 1")

# Execute the block in reverse order
run_reversed(my_block)
```

### 3. Inspecting Transformed Code

```python
from reverse_time import transform_source

src = """
def foo():
    print('x')
    print('y')
"""

print(transform_source(src))
# Output will show the transformed source with reversed statements
```

## Examples

### Simple Reverse Execution

```python
@reverse_time
def example_function():
    print("This is line 3")
    print("This is line 2")
    print("This is line 1")

# Output:
# This is line 1
# This is line 2
# This is line 3
```

### Nested Control Structures

```python
@reverse_time
def nested_example():
    print("top statement")
    if True:
        print("inside if - first")
        print("inside if - second")
    for i in range(2):
        print(f"loop: {i}")
    print("bottom statement")

# Output:
# bottom statement
# loop: 0
# loop: 1
# inside if - first
# inside if - second
# top statement
```

### Using run_reversed

```python
def example_block():
    print("block start")
    for i in range(3):
        print(f"block loop {i}")
    print("block end")

run_reversed(example_block)

# Output:
# block end
# block loop 0
# block loop 1
# block loop 2
# block start
```

## Limitations

1. **Return Semantics**: Early returns will execute in different positions, potentially changing behavior
2. **Closures**: Complex nested closures may not be preserved perfectly
3. **Side Effects**: Only reorders statement execution; doesn't reverse side effects
4. **Dynamic Code**: exec/eval and dynamically generated code may behave unexpectedly
5. **Python Version**: Requires Python 3.9+ for ast.unparse functionality

## Technical Details

The core implementation uses Python's Abstract Syntax Tree (AST) module:

1. **AST Transformation**: The `ReverseTimeTransformer` class reverses top-level statements while preserving block internal order
2. **Function Recreation**: Transformed functions are recompiled from the modified AST
3. **Context Preservation**: Functions execute in the original global namespace to maintain name resolution
4. **Metadata Preservation**: Function metadata (name, docstring, annotations) is preserved using functools

## Testing

Run the test suite with:

```bash
pytest -q
```

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is open-source and available under the MIT License.
