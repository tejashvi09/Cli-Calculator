"""Shows the working: evaluates an expression one operation at a time.

    calc> explain 2 + 3 * (4 - 1)^2
      2 + 3 * (4 - 1)^2
    = 2 + 3 * 3^2        subtract: 4 - 1 = 3
    = 2 + 3 * 9          power: 3^2 = 9
    = 2 + 27             multiply: 3 * 9 = 27
    = 29                 add: 2 + 27 = 29

The innermost, leftmost operation whose inputs are already numbers goes next,
which is exactly the order of operations.
"""

from dataclasses import replace

from .evaluator import Binary, Call, Factorial, Group, Name, Num, Unary, children, format_number

MAX_STEPS = 40
LABELS = {"+": "add", "-": "subtract", "*": "multiply", "/": "divide",
          "//": "floor-divide", "%": "remainder", "^": "power"}


# ---- rendering --------------------------------------------------------
def _needs_parens(parent, side):
    """Negative numbers get brackets where a bare minus would read wrongly."""
    if isinstance(parent, (Unary, Factorial)):
        return True
    if isinstance(parent, Binary):
        return parent.op == "^" or side == 1
    return False


def render(node, parent=None, side=0):
    if isinstance(node, Num):
        text = format_number(node.value)
        if text.startswith("-") and _needs_parens(parent, side):
            return f"({text})"
        return text
    if isinstance(node, Name):
        return node.name
    if isinstance(node, Group):
        return f"({render(node.inner)})"
    if isinstance(node, Unary):
        return node.op + render(node.operand, node)
    if isinstance(node, Factorial):
        return render(node.operand, node) + "!"
    if isinstance(node, Call):
        return f"{node.name}({', '.join(render(a) for a in node.args)})"
    left, right = render(node.left, node, 0), render(node.right, node, 1)
    if node.op == "^":
        return f"{left}^{right}"
    return f"{left} {node.op} {right}"


# ---- rewriting --------------------------------------------------------
def _with_child(node, index, child):
    if isinstance(node, (Unary, Factorial)):
        return replace(node, operand=child)
    if isinstance(node, Binary):
        return replace(node, left=child) if index == 0 else replace(node, right=child)
    if isinstance(node, Call):
        args = list(node.args)
        args[index] = child
        return replace(node, args=args)
    return replace(node, inner=child)


def _fold(node):
    """Quietly tidy the tree: (5) -> 5 and -(5) -> -5. These are not steps of working."""
    kids = children(node)
    for i, kid in enumerate(kids):
        folded = _fold(kid)
        if folded is not kid:
            node = _with_child(node, i, folded)
    if isinstance(node, Group) and isinstance(node.inner, Num):
        return node.inner
    if isinstance(node, Unary) and isinstance(node.operand, Num):
        value = node.operand.value
        return Num(-value if node.op == "-" else value, node.pos)
    return node


def _substitute(node, values):
    if isinstance(node, Name) and node.name in values:
        return Num(values[node.name], node.pos)
    for i, kid in enumerate(children(node)):
        new = _substitute(kid, values)
        if new is not kid:
            node = _with_child(node, i, new)
    return node


def _step(calc, node):
    """Do the next single operation. Returns (new tree, note)."""
    for i, kid in enumerate(children(node)):
        if not isinstance(kid, Num):
            new_kid, note = _step(calc, kid)
            return _with_child(node, i, new_kid), note

    if isinstance(node, Call) and node.name in calc.user_functions:
        fn = calc.user_functions[node.name]
        values = {p: arg.value for p, arg in zip(fn.params, node.args)}
        calc.call(node.name, list(values.values()), node.pos)  # surface errors early
        return Group(_substitute(fn.body, values), node.pos), f"use {fn}"

    value = calc.eval_node(node)
    if isinstance(node, Name):
        return Num(value, node.pos), f"value: {node.name} = {format_number(value)}"
    if isinstance(node, Binary):
        label = LABELS[node.op]
    elif isinstance(node, Factorial):
        label = "factorial"
    elif isinstance(node, Call):
        label = "function"
    else:
        label = "sign"
    return Num(value, node.pos), f"{label}: {render(node)} = {format_number(value)}"


def explain(calc, node):
    """Return (lines of working, final value)."""
    steps = [(render(node), "")]
    names = {}
    for n in _walk_names(node):
        if n not in names:
            names[n] = calc.eval_node(Name(n, 0))
    node = _fold(node)
    if names:
        node = _fold(_substitute(node, names))
        note = ", ".join(f"{k} = {format_number(v)}" for k, v in names.items())
        steps.append((render(node), f"values: {note}"))

    skipped = False
    while not isinstance(node, Num):
        if len(steps) > MAX_STEPS:
            node, skipped = Num(calc.eval_node(node), 0), True
            break
        node, note = _step(calc, node)
        if isinstance(node, Group):
            node = node.inner  # brackets around the whole line add nothing
        node = _fold(node)
        steps.append((render(node), note))

    if len(steps) == 1:
        steps.append((render(node), "nothing to work out"))
    elif skipped:
        steps.append((render(node), "(remaining steps skipped)"))

    width = max(len(text) for text, _ in steps)
    lines = []
    for i, (text, note) in enumerate(steps):
        prefix = "  " if i == 0 else "= "
        lines.append(f"{prefix}{text:<{width}}   {note}".rstrip())
    return lines, node.value


def _walk_names(node):
    if isinstance(node, Name):
        yield node.name
    for kid in children(node):
        yield from _walk_names(kid)
