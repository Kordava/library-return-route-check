"""Validate named stages and find the outcomes reachable from a return route."""

from dataclasses import dataclass


def label(value: object, field: str) -> str:
    """Require a name that contains something besides whitespace."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")
    return value


@dataclass(frozen=True)
class Route:
    """Hold the route entry, stage transitions, and terminal outcomes."""

    entry: str
    stages: dict[str, list[str]]
    outcomes: set[str]

    @classmethod
    def parse(cls, document: object) -> "Route":
        """Read a route definition and reject malformed or duplicate declarations."""
        if not isinstance(document, dict):
            raise ValueError("the route must be an object")
        entry = label(document.get("entry"), "entry")
        raw_stages, raw_outcomes = document.get("stages"), document.get("outcomes")
        if not isinstance(raw_stages, list) or not isinstance(raw_outcomes, list):
            raise ValueError("stages and outcomes must be lists")

        outcomes: set[str] = set()
        for value in raw_outcomes:
            name = label(value, "outcome")
            if name in outcomes:
                raise ValueError(f"duplicate declaration: {name}")
            outcomes.add(name)

        stages: dict[str, list[str]] = {}
        for stage in raw_stages:
            if not isinstance(stage, dict):
                raise ValueError("each stage must be an object")
            name = label(stage.get("name"), "stage name")
            if name in stages or name in outcomes:
                raise ValueError(f"duplicate declaration: {name}")
            targets = stage.get("next")
            if not isinstance(targets, list) or not targets:
                raise ValueError(f"stage {name} must have at least one transition")
            stages[name] = [label(target, f"transition from {name}") for target in targets]

        if entry not in stages:
            raise ValueError(f"missing entry stage: {entry}")
        return cls(entry, stages, outcomes)

    def validate(self) -> list[str]:
        """Traverse reachable stages once and report missing targets or cycles."""
        path = [self.entry]
        pending = [iter(self.stages[self.entry])]
        active = {self.entry}
        finished: set[str] = set()
        reachable_outcomes: set[str] = set()
        while pending:
            target = next(pending[-1], None)
            if target is None:
                completed = path.pop()
                pending.pop()
                active.remove(completed)
                finished.add(completed)
            elif target in self.outcomes:
                reachable_outcomes.add(target)
            elif target not in self.stages:
                raise ValueError(f"missing stage {target} along " + " -> ".join([*path, target]))
            elif target in active:
                cycle = path[path.index(target):] + [target]
                raise ValueError("cycle: " + " -> ".join(cycle))
            elif target not in finished:
                path.append(target)
                pending.append(iter(self.stages[target]))
                active.add(target)

        for name, targets in self.stages.items():
            if name in finished:
                continue
            for target in targets:
                if target not in self.stages and target not in self.outcomes:
                    raise ValueError(f"missing stage {target} in unreachable transition {name} -> {target}")

        return sorted(reachable_outcomes)
