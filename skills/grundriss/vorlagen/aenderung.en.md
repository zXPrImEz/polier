# Change: {Title}

As of: {Date}

## Goal

{One sentence: what should be different afterwards, and for whom?}

## Current

{What happens today? For a bug: the steps that reproduce it.}

Where in the code: `{path/to/file}`, {function or spot}

## Target

{What should happen instead? Concrete enough that a test can check it.}

## Stays unchanged

What this change must not break:

- {Behavior, interface or file that stays the same}

## Out of scope

- {What lies nearby and is deliberately left alone}

## Acceptance

Done when every command in `.polier/abnahme.yaml` is green: a test for the target (red beforehand for a bug) and the existing tests for everything under "Stays unchanged".

| Criterion | Checks | Command in abnahme.yaml |
| --- | --- | --- |
| {Name} | {Target or what stays unchanged} | {Command} |

## Open questions

- {What still needs clarifying, with the name of who clarifies it}
