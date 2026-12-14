"""Condition coverage for the ``smts`` package.

coverage.py measures statements and branches but not the individual operands of
a compound decision. When ``SMTS_CONDITIONS`` names an output file, the source
of each module is rewritten before import so every atomic condition reports the
truth value it took.
"""
import ast
import atexit
import builtins
import importlib.util
import json
import os
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "smts"
ORDER = ("models", "portfolio", "accounts", "market", "orders", "storage")
SEEN = {}


def _record(key, value):
    SEEN[key][bool(value)] = True
    return value


class Instrument(ast.NodeTransformer):
    def __init__(self, module):
        self.module = module

    def wrap(self, node):
        if isinstance(node, ast.BoolOp):
            node.values = [self.wrap(value) for value in node.values]
            return node
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            node.operand = self.wrap(node.operand)
            return node
        self.generic_visit(node)
        key = f"{self.module}:{node.lineno}:{node.col_offset}"
        SEEN.setdefault(key, {True: False, False: False})
        call = ast.Call(ast.Name("__condition__", ast.Load()),
                        [ast.Constant(key), node], [])
        return ast.copy_location(call, node)

    def visit_If(self, node):
        node.test = self.wrap(node.test)
        node.body = [self.visit(item) for item in node.body]
        node.orelse = [self.visit(item) for item in node.orelse]
        return node

    visit_While = visit_If

    def visit_IfExp(self, node):
        node.test = self.wrap(node.test)
        node.body = self.visit(node.body)
        node.orelse = self.visit(node.orelse)
        return node

    def visit_BoolOp(self, node):
        return self.wrap(node)

    def visit_comprehension(self, node):
        node.iter = self.visit(node.iter)
        node.ifs = [self.wrap(test) for test in node.ifs]
        return node


def install():
    """Import instrumented copies of the business modules."""
    builtins.__condition__ = _record
    package = importlib.import_module("smts")
    for name in ORDER:
        full = f"smts.{name}"
        assert full not in sys.modules, f"{full} imported before instrumentation"
        source = PACKAGE / f"{name}.py"
        tree = Instrument(name).visit(ast.parse(source.read_text(encoding="utf-8")))
        ast.fix_missing_locations(tree)
        spec = importlib.util.spec_from_file_location(full, source)
        module = importlib.util.module_from_spec(spec)
        sys.modules[full] = module
        exec(compile(tree, str(source), "exec"), module.__dict__)
        setattr(package, name, module)
    target = os.environ["SMTS_CONDITIONS"]
    atexit.register(lambda: Path(target).write_text(json.dumps(
        {key: [seen[True], seen[False]] for key, seen in SEEN.items()}), encoding="utf-8"))
