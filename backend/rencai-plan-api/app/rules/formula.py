"""低代码规则安全公式求值引擎。

支持院校租户通过低代码自定义校验规则表达式，例如：
- `practice_hours / total_hours >= 0.50`
- `credits >= 120 and credits <= 135`
- `core_courses_count >= 6 and core_courses_count <= 8`
- `theory_hours + practice_hours == total_hours`

使用 AST 语法树安全解析，严密杜绝任意代码执行风险（禁用函数调用、属性访问、导入等）。
"""

from __future__ import annotations

import ast
from typing import Any


class FormulaSecurityError(Exception):
    """公式安全限制异常。"""


class SafeFormulaEvaluator:
    """仅支持基础算术、比较和逻辑操作的安全表达式求值器。"""

    ALLOWED_BINOPS = {
        ast.Add: lambda a, b: a + b,
        ast.Sub: lambda a, b: a - b,
        ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b if b != 0 else float("inf"),
        ast.FloorDiv: lambda a, b: a // b if b != 0 else 0,
        ast.Mod: lambda a, b: a % b if b != 0 else 0,
        ast.Pow: lambda a, b: a**b if b <= 10 else 0,
    }

    ALLOWED_UNARYOPS = {
        ast.UAdd: lambda a: +a,
        ast.USub: lambda a: -a,
        ast.Not: lambda a: not a,
    }

    ALLOWED_CMPOPS = {
        ast.Eq: lambda a, b: a == b,
        ast.NotEq: lambda a, b: a != b,
        ast.Lt: lambda a, b: a < b,
        ast.LtE: lambda a, b: a <= b,
        ast.Gt: lambda a, b: a > b,
        ast.GtE: lambda a, b: a >= b,
        ast.In: lambda a, b: a in b,
        ast.NotIn: lambda a, b: a not in b,
    }

    def __init__(self, context: dict[str, Any] | None = None) -> None:
        self.context = context or {}

    def evaluate(self, formula: str) -> Any:
        formula = formula.strip()
        if not formula:
            raise ValueError("公式内容不能为空")

        try:
            tree = ast.parse(formula, mode="eval")
        except SyntaxError as exc:
            raise ValueError(f"公式语法错误: {exc}") from exc

        return self._eval_node(tree.body)

    def _eval_node(self, node: ast.AST) -> Any:
        if isinstance(node, ast.Constant):
            return node.value

        if isinstance(node, ast.Name):
            if node.id in self.context:
                return self.context[node.id]
            if node.id == "True":
                return True
            if node.id == "False":
                return False
            if node.id == "None":
                return None
            raise KeyError(f"未定义的上下文变量: '{node.id}'")

        if isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type not in self.ALLOWED_BINOPS:
                raise FormulaSecurityError(f"不支持的二元操作符: {op_type.__name__}")
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            return self.ALLOWED_BINOPS[op_type](left, right)

        if isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type not in self.ALLOWED_UNARYOPS:
                raise FormulaSecurityError(f"不支持的一元操作符: {op_type.__name__}")
            val = self._eval_node(node.operand)
            return self.ALLOWED_UNARYOPS[op_type](val)

        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                for val_node in node.values:
                    if not self._eval_node(val_node):
                        return False
                return True
            if isinstance(node.op, ast.Or):
                for val_node in node.values:
                    if self._eval_node(val_node):
                        return True
                return False

        if isinstance(node, ast.Compare):
            left = self._eval_node(node.left)
            for op, comparator in zip(node.ops, node.comparators, strict=False):
                op_type = type(op)
                if op_type not in self.ALLOWED_CMPOPS:
                    raise FormulaSecurityError(f"不支持的比较操作符: {op_type.__name__}")
                right = self._eval_node(comparator)
                if not self.ALLOWED_CMPOPS[op_type](left, right):
                    return False
                left = right
            return True

        if isinstance(node, (ast.List, ast.Tuple)):
            return [self._eval_node(elt) for elt in node.elts]

        raise FormulaSecurityError(f"不允许的 AST 节点类型: {type(node).__name__}")


def evaluate_formula(formula: str, context: dict[str, Any]) -> tuple[bool, Any, str | None]:
    """安全评估低代码公式。

    返回: (passed, result, error_message)
    - 如果表达式结果为布尔值，passed 直接取该值；若为数值或其它，以其非零/非空判定。
    """
    evaluator = SafeFormulaEvaluator(context)
    try:
        res = evaluator.evaluate(formula)
        passed = bool(res)
        return passed, res, None
    except Exception as exc:  # noqa: BLE001
        return False, None, str(exc)
