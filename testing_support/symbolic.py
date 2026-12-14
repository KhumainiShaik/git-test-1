"""Symbolic and concolic execution of the real Python functions with Z3.

Integers are passed to the function as ``SymInt``, an ``int`` subclass that
carries a Z3 expression. Every time Python needs the truth of a symbolic
comparison, ``Tracer.branch`` records the condition.

* Symbolic execution (``explore``) ignores concrete values: it asks Z3 which
  sides of each branch are feasible and forks until every path is enumerated.
* Concolic testing (``concolic``) follows a concrete input, records the path
  condition, negates one constraint at a time and solves for the next input.

Modelling limits: string and enumeration parameters are selected by a symbolic
index, so they are explored only over their listed values. Library calls such as
hashing, regular expressions and file access run concretely on those values.
"""
from dataclasses import dataclass

import z3

from .subject import Bool, Choice, Int, label

TIMEOUT_MS = 5000
MAX_PATHS = 1500


class SymBool:
    def __init__(self, expr, value):
        self.expr, self.value = expr, bool(value)

    def __bool__(self):
        return Tracer.current.branch(self.expr, self.value)

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self


class SymInt(int):
    def __new__(cls, value, expr):
        instance = super().__new__(cls, value)
        instance.expr = expr
        return instance

    __hash__ = int.__hash__

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __bool__(self):
        return bool(self != 0)

    def __neg__(self):
        return SymInt(-int(self), -self.expr)


def _lift(value):
    if isinstance(value, SymInt):
        return int(value), value.expr
    if isinstance(value, int):
        return value, z3.IntVal(value)
    return None


def _arithmetic(concrete, symbolic, swapped=False):
    def method(self, other):
        right = _lift(other)
        if right is None:
            return NotImplemented
        left = (int(self), self.expr)
        if swapped:
            left, right = right, left
        return SymInt(concrete(left[0], right[0]), symbolic(left[1], right[1]))
    return method


def _comparison(concrete, symbolic):
    def method(self, other):
        right = _lift(other)
        if right is None:
            return NotImplemented
        return SymBool(symbolic(self.expr, right[1]), concrete(int(self), right[0]))
    return method


def _divide(a, b):
    return a // b if b else 0


for _name, _concrete, _symbolic in (
    ("add", int.__add__, lambda a, b: a + b),
    ("sub", int.__sub__, lambda a, b: a - b),
    ("mul", int.__mul__, lambda a, b: a * b),
    ("floordiv", _divide, lambda a, b: a / b),  # divisors here are positive
    ("mod", lambda a, b: a % b if b else 0, lambda a, b: a % b),
):
    setattr(SymInt, f"__{_name}__", _arithmetic(_concrete, _symbolic))
    setattr(SymInt, f"__r{_name}__", _arithmetic(_concrete, _symbolic, swapped=True))

for _name, _symbolic in (
    ("lt", lambda a, b: a < b), ("le", lambda a, b: a <= b),
    ("gt", lambda a, b: a > b), ("ge", lambda a, b: a >= b),
    ("eq", lambda a, b: a == b), ("ne", lambda a, b: a != b),
):
    setattr(SymInt, f"__{_name}__",
            _comparison(getattr(int, f"__{_name}__"), _symbolic))


@dataclass
class Step:
    condition: object   # z3 expression as written by the program
    taken: bool

    @property
    def constraint(self):
        return self.condition if self.taken else z3.Not(self.condition)

    def text(self):
        return " ".join(str(self.constraint).split())


def solve(constraints):
    """Return (status, model) where status is 'sat', 'unsat' or 'unknown'."""
    solver = z3.Solver()
    solver.set("timeout", TIMEOUT_MS)
    solver.add(*constraints)
    result = solver.check()
    return str(result), solver.model() if result == z3.sat else None


class Tracer:
    current = None

    def __init__(self, base, symbolic, prefix=()):
        self.base = list(base)
        self.symbolic = symbolic
        self.prefix = list(prefix)
        self.steps = []
        self.forks = []
        self.infeasible = []

    def path_condition(self):
        return self.base + [step.constraint for step in self.steps]

    def branch(self, expr, concrete):
        reduced = z3.simplify(expr)
        if z3.is_true(reduced):
            return True
        if z3.is_false(reduced):
            return False
        index = len(self.steps)
        if not self.symbolic:
            taken = concrete
        elif index < len(self.prefix):
            taken = self.prefix[index]
        else:
            so_far = self.path_condition()
            yes = solve(so_far + [expr])[0]
            no = solve(so_far + [z3.Not(expr)])[0]
            taken = yes != "unsat"
            if yes != "unsat" and no != "unsat":
                self.forks.append([s.taken for s in self.steps] + [False])
            else:
                dead = Step(expr, not taken)
                self.infeasible.append(
                    [s.text() for s in self.steps] + [dead.text()])
        self.steps.append(Step(expr, taken))
        return taken


class Space:
    """The Z3 variables, domains and assumptions of one subject."""

    def __init__(self, subject):
        self.subject = subject
        self.variables = {}
        self.base = []
        for name, domain in subject.params.items():
            if domain is Bool:
                self.variables[name] = z3.Bool(name)
                continue
            variable = self.variables[name] = z3.Int(name)
            if isinstance(domain, Int):
                self.base += [variable >= domain.low, variable <= domain.high]
            else:
                self.base += [variable >= 0, variable < len(domain.options)]
        numeric = {n: v for n, v in self.variables.items()
                   if isinstance(subject.params[n], Int)}
        if numeric:
            self.base += list(subject.assume(_Partial(numeric)))

    def values(self, model):
        result = {}
        for name, variable in self.variables.items():
            found = model.eval(variable, model_completion=True)
            result[name] = (z3.is_true(found)
                            if self.subject.params[name] is Bool else found.as_long())
        return result

    def arguments(self, values):
        return tuple(
            domain.options[values[name]] if isinstance(domain, Choice)
            else values[name]
            for name, domain in self.subject.params.items())

    def from_arguments(self, args):
        return {
            name: domain.options.index(value) if isinstance(domain, Choice) else value
            for (name, domain), value in zip(self.subject.params.items(), args)}

    def traced(self, tracer, values=None):
        """Call the subject once with symbolic inputs under ``tracer``."""
        Tracer.current = tracer
        try:
            args = []
            for name, domain in self.subject.params.items():
                value = None if values is None else values[name]
                variable = self.variables[name]
                if domain is Bool:
                    args.append(SymBool(variable, bool(value)))
                    continue
                number = SymInt(1 if value is None else value, variable)
                if isinstance(domain, Int):
                    args.append(number)
                else:
                    args.append(_pick(number, domain.options))
            self.subject.run(*args)
        finally:
            Tracer.current = None


class _Partial(dict):
    """Lets ``assume`` mention only integer parameters."""


def _pick(selector, options):
    for index, option in enumerate(options[:-1]):
        if selector == index:
            return option
    return options[-1]


@dataclass
class Path:
    args: tuple
    steps: list
    actual: object
    expected: object

    @property
    def passed(self):
        return self.actual == self.expected

    def condition(self):
        return " ∧ ".join(step.text() for step in self.steps) or "true"


@dataclass
class Result:
    paths: list
    infeasible: list
    truncated: bool = False

    def outcomes(self):
        return {label(path.actual) for path in self.paths}


def _replay(space, values, steps):
    args = space.arguments(values)
    subject = space.subject
    return Path(args, steps, subject.run(*args), subject.spec(*args))


def explore(subject, limit=MAX_PATHS):
    """Symbolic execution: enumerate every feasible path, then replay each one."""
    space = Space(subject)
    work, paths, infeasible = [[]], [], []
    while work and len(paths) < limit:
        tracer = Tracer(space.base, symbolic=True, prefix=work.pop())
        space.traced(tracer)
        work += reversed(tracer.forks)
        infeasible += tracer.infeasible
        status, model = solve(tracer.path_condition())
        assert status == "sat", f"{subject.story}: path condition is {status}"
        paths.append(_replay(space, space.values(model), tracer.steps))
    return Result(paths, infeasible, bool(work))


@dataclass
class Iteration:
    path: Path
    negated: str   # the constraint flipped to create this input


def concolic(subject, seed, limit=MAX_PATHS):
    """Concolic testing: generational search starting from a concrete input."""
    space = Space(subject)
    queue = [(space.from_arguments(seed), 0, "seed input")]
    attempted, iterations, infeasible = set(), [], []
    while queue and len(iterations) < limit:
        values, bound, negated = queue.pop(0)
        tracer = Tracer(space.base, symbolic=False)
        space.traced(tracer, values)
        iterations.append(Iteration(_replay(space, values, tracer.steps), negated))
        for index in range(bound, len(tracer.steps)):
            step = tracer.steps[index]
            flipped = Step(step.condition, not step.taken)
            prefix = tracer.steps[:index] + [flipped]
            key = tuple(s.text() for s in prefix)
            if key in attempted:
                continue
            attempted.add(key)
            status, model = solve(space.base + [s.constraint for s in prefix])
            if status == "sat":
                queue.append((space.values(model), index + 1, flipped.text()))
            else:
                infeasible.append(list(key))
    return iterations, infeasible, bool(queue)
