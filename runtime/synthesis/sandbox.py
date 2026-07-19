"""
runtime/synthesis/sandbox.py
Shared AST-validated execution sandbox for synthesized tool code.
"""

from __future__ import annotations

import ast
import logging
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)

_ALLOWED_NODE_TYPES = frozenset({
    "Module", "FunctionDef", "AsyncFunctionDef", "Return",
    "Assign", "AugAssign", "AnnAssign", "Expr", "If", "For",
    "While", "Break", "Continue", "Pass", "BoolOp", "BinOp",
    "UnaryOp", "Compare", "Call", "Constant", "Name", "Load",
    "Store", "Del", "Attribute", "Subscript", "Index", "Slice",
    "List", "Tuple", "Set", "Dict", "ListComp", "SetComp",
    "DictComp", "GeneratorExp", "Lambda", "IfExp", "JoinedStr",
    "FormattedValue", "Starred", "Yield", "YieldFrom", "Await",
    "Import", "ImportFrom", "alias", "arguments", "arg",
    "keyword", "comprehension", "ExceptHandler", "Try",
    "Raise", "Assert", "With", "withitem", "Global", "Nonlocal",
    # Operator nodes
    "Add", "Sub", "Mult", "Div", "FloorDiv", "Mod", "Pow",
    "LShift", "RShift", "BitOr", "BitXor", "BitAnd", "Invert",
    "Not", "UAdd", "USub", "Eq", "NotEq", "Lt", "LtE", "Gt",
    "GtE", "Is", "IsNot", "In", "NotIn", "And", "Or",
    "MatMult",
})

_FORBIDDEN_NAMES = frozenset({
    "__import__", "eval", "exec", "compile", "open",
    "globals", "locals", "vars", "dir", "getattr",
    "setattr", "delattr", "hasattr", "__builtins__",
    "exit", "quit", "help", "input",
})


def validate_ast(source: str) -> bool:
    """Parse and validate that source code contains no forbidden constructs."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        logger.warning("Sandbox AST validation failed: syntax error: %s", exc)
        return False

    for node in ast.walk(tree):
        node_type = type(node).__name__
        if node_type not in _ALLOWED_NODE_TYPES:
            logger.warning("Sandbox rejected disallowed node type: %s", node_type)
            return False
        if isinstance(node, ast.Name) and node.id in _FORBIDDEN_NAMES:
            logger.warning("Sandbox rejected forbidden name: %s", node.id)
            return False
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            logger.warning("Sandbox rejected dunder attribute access: %s", node.attr)
            return False
    return True


def safe_exec(
    source: str,
    namespace: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """AST-validate then exec source code in a restricted namespace.

    Returns the namespace dict if successful, None otherwise.
    """
    if not validate_ast(source):
        return None

    if namespace is None:
        namespace = {}

    safe_builtins = {
        "abs": abs, "all": all, "any": any, "ascii": ascii,
        "bin": bin, "bool": bool, "bytearray": bytearray,
        "bytes": bytes, "callable": callable, "chr": chr,
        "complex": complex, "dict": dict, "divmod": divmod,
        "enumerate": enumerate, "filter": filter, "float": float,
        "format": format, "frozenset": frozenset, "hash": hash,
        "hex": hex, "id": id, "int": int, "isinstance": isinstance,
        "issubclass": issubclass, "iter": iter, "len": len,
        "list": list, "map": map, "max": max, "min": min,
        "next": next, "oct": oct, "ord": ord, "pow": pow,
        "print": print, "range": range, "repr": repr,
        "reversed": reversed, "round": round, "set": set,
        "slice": slice, "sorted": sorted, "str": str,
        "sum": sum, "tuple": tuple, "type": type, "zip": zip,
        "True": True, "False": False, "None": None,
        "Exception": Exception, "ValueError": ValueError,
        "TypeError": TypeError, "KeyError": KeyError,
        "IndexError": IndexError, "AttributeError": AttributeError,
        "RuntimeError": RuntimeError, "StopIteration": StopIteration,
        "ZeroDivisionError": ZeroDivisionError,
        "NotImplementedError": NotImplementedError,
        "ImportError": ImportError, "ModuleNotFoundError": ModuleNotFoundError,
        "NameError": NameError, "OverflowError": OverflowError,
        "ArithmeticError": ArithmeticError, "LookupError": LookupError,
        "AssertionError": AssertionError, "Warning": Warning,
        "DeprecationWarning": DeprecationWarning,
        "UserWarning": UserWarning,
        "object": object, "property": property,
        "staticmethod": staticmethod, "classmethod": classmethod,
        "super": super, "isinstance": isinstance,
    }
    namespace["__builtins__"] = safe_builtins

    try:
        exec(compile(ast.parse(source), "<sandbox>", "exec"), namespace)
        return namespace
    except Exception as exc:
        logger.warning("Sandbox exec failed: %s", exc)
        return None


def safe_compile_function(
    source: str,
    function_name: str = "execute",
    fallback_name: str = "run",
) -> Optional[Callable[..., Any]]:
    """Validate, exec, and extract a callable from source code.

    Looks for `function_name` first, then `fallback_name`.
    Returns the callable if found, None otherwise.
    """
    ns = safe_exec(source)
    if ns is None:
        return None
    fn = ns.get(function_name) or ns.get(fallback_name)
    if callable(fn):
        return fn
    return None
