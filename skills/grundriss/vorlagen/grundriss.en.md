# Plan: {Project name}

As of: {Date}

## Goal

{One sentence: what should it do, and for whom? A second sentence: how does the person notice it helps?}

## Roles

| Role | Who is this? | May | May not |
| --- | --- | --- | --- |
| {Role} | {Description} | {Permissions} | {Limits} |

## Flows

### {Flow 1, e.g. "Create a new account"}

1. {Step from the person's point of view}
2. {Step}
3. {End: what does the person see at the end?}

Error cases: {What happens when something goes wrong?}

## Rules

What must never happen, however it is built:

- {Rule, e.g. "A guest never sees another guest's data."}

## Data

| Thing | Fields | Who creates it, who sees it? |
| --- | --- | --- |
| {Thing} | {Fields} | {Roles} |

## Out of scope

- {What is left out on purpose, so nobody builds it on the side}

## Acceptance

It is done when all commands in `.polier/abnahme.yaml` are green. Every rule and every flow above has at least one test there.

| Criterion | Checks | Command in abnahme.yaml |
| --- | --- | --- |
| {Name} | {Flow or rule} | {Command} |

## Open questions

- {What still needs to be settled, with the name of who settles it}
