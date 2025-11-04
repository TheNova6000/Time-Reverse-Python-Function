# reverse_time.py
"""
reverse_time.py
A minimal, robust implementation of hierarchical reverse-execution for top-level
statements inside a function body.

Behavior:
- For any function decorated with @reverse_time or passed to run_reversed,
  the top-level statements in that function will execute in reverse order.
- Nested blocks (If, For, While, With, Try, nested defs) are treated as atomic
  units: their internal statement order is preserved, but the block as a whole
  moves as a unit when reversing the outer function body.

Limitations (read the README snippet below for details):
- Return/early-exit semantics change and can lead to surprising behavior.
- Closures and free-variable cell preservation are fragile.
- exec/eval/dynamic code and some decorated definitions may behave unexpectedly.
- Side effects are not "reversed" — this only reorders statement execution.

Requires: Python 3.9+ (for ast.unparse used by transform_source).
"""
from __future__ import annotations

import ast
import inspect
import textwrap
import functools
import types
from typing import Callable, Any

# ---------------------------
# AST transformer
# ---------------------------
class ReverseTimeTransformer(ast.NodeTransformer):
    """
    Reverse only the top-level body statements of FunctionDef / AsyncFunctionDef.
    Do NOT reverse statements inside If/For/While/Try/With blocks — treat those
    as atomic units (their internal order is preserved).
    """

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        # First, recursively visit nested nodes so nested functions/expressions
        # are handled. For block nodes we override visits below to preserve
        # their internal ordering.
        new_body = []
        for stmt in node.body:
            new_body.append(self.visit(stmt))
        # Reverse only the top-level statements for this function
        node.body = list(reversed(new_body))
        return node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        new_body = []
        for stmt in node.body:
            new_body.append(self.visit(stmt))
        node.body = list(reversed(new_body))
        return node

    # For these block nodes: visit children but DO NOT reverse their bodies.
    def visit_If(self, node: ast.If) -> ast.AST:
        node.test = self.visit(node.test)
        node.body = [self.visit(s) for s in node.body]
        node.orelse = [self.visit(s) for s in node.orelse]
        return node

    def visit_For(self, node: ast.For) -> ast.AST:
        node.target = self.visit(node.target)
        node.iter = self.visit(node.iter)
        node.body = [self.visit(s) for s in node.body]
        node.orelse = [self.visit(s) for s in node.orelse]
        return node

    def visit_While(self, node: ast.While) -> ast.AST:
        node.test = self.visit(node.test)
        node.body = [self.visit(s) for s in node.body]
        node.orelse = [self.visit(s) for s in node.orelse]
        return node

    def visit_Try(self, node: ast.Try) -> ast.AST:
        node.body = [self.visit(s) for s in node.body]
        node.handlers = [self.visit(h) for h in node.handlers]
        node.orelse = [self.visit(s) for s in node.orelse]
        node.finalbody = [self.visit(s) for s in node.finalbody]
        return node

    def visit_With(self, node: ast.With) -> ast.AST:
        node.items = [self.visit(i) for i in node.items]
        node.body = [self.visit(s) for s in node.body]
        return node

    # Leave other nodes to default visiting behaviour
    def generic_visit(self, node: ast.AST) -> ast.AST:
        return super().generic_visit(node)


# ---------------------------
# Helpers to parse & prepare AST
# ---------------------------
def _parse_source_to_tree(source: str) -> ast.Module:
    """Parse source string into AST Module after dedenting."""
    source = textwrap.dedent(source)
    tree = ast.parse(source)
    return tree


def _strip_reverse_time_decorator_from_target(tree: ast.Module, func_name: str) -> None:
    """
    If the targeted FunctionDef has decorators that reference 'reverse_time'
    (or attribute forms like mod.reverse_time), remove those decorators to avoid
    recursion when we exec compiled transformed source.
    """
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == func_name:
            new_decorators = []
            for d in node.decorator_list:
                try:
                    # If decorator is a simple name e.g. @reverse_time
                    if isinstance(d, ast.Name) and d.id == "reverse_time":
                        continue
                    # If decorator is attribute like mod.reverse_time
                    if isinstance(d, ast.Attribute) and getattr(d, "attr", None) == "reverse_time":
                        continue
                except Exception:
                    pass
                new_decorators.append(d)
            node.decorator_list = new_decorators
            break


def _transform_tree_for_function_source(source: str, func_name: str | None = None) -> ast.Module:
    """
    Parse + apply ReverseTimeTransformer to the AST. If func_name is provided,
    strip recursive decorator references from that function in the parsed tree.
    Returns a new AST Module ready for compile().
    """
    tree = _parse_source_to_tree(source)
    if func_name:
        _strip_reverse_time_decorator_from_target(tree, func_name)
    transformer = ReverseTimeTransformer()
    new_tree = transformer.visit(tree)
    ast.fix_missing_locations(new_tree)
    return new_tree


# ---------------------------
# API
# ---------------------------
def transform_source(source_str: str) -> str:
    """
    Return the transformed Python source code (string) for inspection.
    Useful for debugging / preview in an editor.
    Requires Python 3.9+ (ast.unparse).
    """
    new_tree = _transform_tree_for_function_source(source_str, func_name=None)
    try:
        return ast.unparse(new_tree)
    except AttributeError as exc:
        raise RuntimeError("ast.unparse() not available — use Python 3.9+") from exc


def _compile_transformed_tree(new_tree: ast.Module, globals_map: dict) -> dict:
    """
    Compile and exec the transformed AST into the provided globals_map context
    and return the locals mapping produced by exec().
    """
    # compile to code object and exec: supply the caller's globals as globals so
    # names resolve as in the original function.
    compiled = compile(new_tree, filename="<reverse_time_transformed>", mode="exec")
    # Use a fresh dict for locals so we can extract the new function easily
    local_ns = {}
    exec(compiled, globals_map, local_ns)
    return local_ns


def reverse_time(func: Callable) -> Callable:
    """
    Decorator. Returns a new function object compiled from a transformed AST
    where the top-level statements in the function body are reversed.

    Notes:
    - We try to preserve metadata (name, doc, signature) using functools.update_wrapper.
    - The new function is executed in the original function's global namespace.
    - Closures/freevars may not be preserved perfectly.
    """
    if not inspect.isfunction(func):
        raise TypeError("@reverse_time can only be applied to functions")

    # Retrieve source; inspect.getsource may include decorator lines. We will
    # strip recursive decorator references later.
    src = inspect.getsource(func)
    # Build transformed AST, strip the decorator that refers to reverse_time
    new_tree = _transform_tree_for_function_source(src, func_name=func.__name__)
    local_ns = _compile_transformed_tree(new_tree, func.__globals__)

    new_func = local_ns.get(func.__name__)
    if not isinstance(new_func, types.FunctionType):
        # In some cases (class methods, nested scopes) this may fail.
        raise RuntimeError("Failed to build transformed function for: %s" % func.__name__)

    # Copy metadata (name, docstring, module), preserve signature where possible
    functools.update_wrapper(new_func, func)

    # Copy defaults and kwdefaults & annotations to try to preserve callability
    new_func.__defaults__ = func.__defaults__
    new_func.__kwdefaults__ = func.__kwdefaults__
    new_func.__annotations__ = getattr(func, "__annotations__", {})

    return new_func


def run_reversed(func: Callable, *args, **kwargs) -> Any:
    """
    Transform the given function and call it immediately.
    Recommended pattern for 'with-style blocks' — define a small function and
    pass it here.

    Example:
        def block():
            print("A")
            print("B")
        run_reversed(block)  # prints B then A
    """
    if not inspect.isfunction(func):
        raise TypeError("run_reversed expects a function object")

    src = inspect.getsource(func)
    new_tree = _transform_tree_for_function_source(src, func_name=func.__name__)
    local_ns = _compile_transformed_tree(new_tree, func.__globals__)
    new_func = local_ns.get(func.__name__)
    if not isinstance(new_func, types.FunctionType):
        raise RuntimeError("Failed to construct transformed function for run_reversed")
    return new_func(*args, **kwargs)


# ---------------------------
# Demo / examples (only run when executed as script)
# ---------------------------
if __name__ == "__main__":
    @reverse_time
    def example1():
        print("start")
        if True:
            print("inside if - first")
            print("inside if - second")
        for i in range(2):
            print("loop:", i)
        print("end")

    print("Running example1 (decorator):")
    example1()

    def example_block():
        print("block start")
        for i in range(3):
            print("block loop", i)
        print("block end")

    print("\nRunning example_block with run_reversed():")
    run_reversed(example_block)


