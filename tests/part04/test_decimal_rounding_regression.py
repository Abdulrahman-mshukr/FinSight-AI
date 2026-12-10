"""Regression coverage for deterministic Decimal rounding in Part 04."""
import ast
import inspect
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_UP, getcontext

import finsight.analytics.engine as engine_module
import finsight.analytics.models as models_module


def _resolve_safe_divide():
    module_function = getattr(engine_module, "_safe_divide", None)
    if callable(module_function):
        return module_function
    engine_class = getattr(engine_module, "FinancialAnalyticsEngine", None)
    if engine_class is None:
        raise AssertionError("Could not find FinancialAnalyticsEngine or module-level _safe_divide")
    descriptor = inspect.getattr_static(engine_class, "_safe_divide", None)
    if isinstance(descriptor, staticmethod):
        return descriptor.__func__
    if isinstance(descriptor, classmethod):
        return getattr(engine_class, "_safe_divide")
    if descriptor is not None:
        instance = object.__new__(engine_class)
        bound_method = getattr(instance, "_safe_divide")
        if callable(bound_method):
            return bound_method
    raise AssertionError("Could not resolve the Part 04 _safe_divide helper")


def _function_nodes(module, function_name):
    tree = ast.parse(inspect.getsource(module))
    return [node for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == function_name]


def _function_has_explicit_rounding(function_node):
    for node in ast.walk(function_node):
        if not isinstance(node, (ast.With, ast.AsyncWith)):
            continue
        for item in node.items:
            call = item.context_expr
            if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                    and call.func.id == "localcontext"):
                continue
            alias = item.optional_vars
            if not isinstance(alias, ast.Name):
                continue
            for child in ast.walk(node):
                if isinstance(child, (ast.Assign, ast.AnnAssign)):
                    targets = child.targets if isinstance(child, ast.Assign) else [child.target]
                    for target in targets:
                        if (isinstance(target, ast.Attribute) and target.attr == "rounding"
                                and isinstance(target.value, ast.Name) and target.value.id == alias.id
                                and isinstance(child.value, ast.Name) and child.value.id == "ROUND_HALF_EVEN"):
                            return True
    return False


def test_decimal_rounding_is_explicit_and_independent_of_ambient_context():
    # Structural checks cover the outer analytics context, ratio helper, and base_value context.
    required = [
        (engine_module, "analyze"),
        (engine_module, "_safe_divide"),
        (models_module, "base_value"),
    ]
    for module, function_name in required:
        nodes = _function_nodes(module, function_name)
        assert nodes, f"Expected function/property {function_name} in {module.__name__}"
        assert any(_function_has_explicit_rounding(node) for node in nodes), (
            f"{module.__name__}.{function_name} must set ctx.rounding = ROUND_HALF_EVEN"
        )

    # Behavioural check reproduces the previously observed 1/3 divergence.
    safe_divide = _resolve_safe_divide()
    context = getcontext()
    original_rounding = context.rounding
    try:
        context.rounding = ROUND_HALF_EVEN
        half_even_result = safe_divide(Decimal("1"), Decimal("3"))
        context.rounding = ROUND_UP
        round_up_result = safe_divide(Decimal("1"), Decimal("3"))
    finally:
        context.rounding = original_rounding

    # Part 04's helper returns (value, diagnostic); compare the Decimal value,
    # while remaining compatible with a scalar-returning implementation.
    def decimal_value(result):
        value = result[0] if isinstance(result, tuple) else result
        assert isinstance(value, Decimal), f"Expected Decimal result, received {type(value).__name__}"
        return value

    half_even_decimal = decimal_value(half_even_result)
    round_up_decimal = decimal_value(round_up_result)
    assert half_even_decimal == round_up_decimal
    assert half_even_decimal == Decimal("0.3333333333333333333333333333333333")
