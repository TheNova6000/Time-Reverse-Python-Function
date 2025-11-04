# Usage examples for reverse_time module
from reverse_time import reverse_time, run_reversed, transform_source

# Example 1: Using the @reverse_time decorator
@reverse_time
def simple_function():
    print("First line")
    print("Second line")
    print("Third line")

print("Example 1: Using @reverse_time decorator")
simple_function()
print()

# Example 2: Using run_reversed for block-style code
def block_function():
    print("Block start")
    print("Block middle")
    print("Block end")

print("Example 2: Using run_reversed")
run_reversed(block_function)
print()

# Example 3: Nested control structures
@reverse_time
def nested_function():
    print("Top level statement")
    if True:
        print("Inside if - first")
        print("Inside if - second")
    for i in range(2):
        print(f"Loop iteration {i}")
    print("Bottom level statement")

print("Example 3: Nested control structures")
nested_function()
print()

# Example 4: Inspecting transformed source
def source_function():
    print("Statement 1")
    print("Statement 2")



print("Example 4: Inspecting transformed source")
import inspect
source = inspect.getsource(source_function)
print("Original source:")
print(source)
transformed = transform_source(source)
print("Transformed source:")
print(transformed)

@reverse_time
def nested_function():
    print("Top level statement")
    if True:
        print("Inside if - first")
        print("Inside if - second")
    for i in range(2):
        print(f"Loop iteration {i}")
    print("Bottom level statement")