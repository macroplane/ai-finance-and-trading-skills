# Contribution guidelines

This repository holds agent skills for financial research and a [list of related projects and sources](docs/resources.md). Both have a quality bar. Read the part that applies before opening a pull request.

## Changing or adding a skill

A skill is a folder under `skills/` with a `SKILL.md`, a `scripts/` folder and a `references/` folder.

A skill earns its place when an agent without it gets the task wrong in a way the skill prevents. Start from the error: the mismatched accounting basis, the stale share count, the result quoted without its sample size. If you cannot name the error, the skill is a checklist the model already knows.

- Use synthetic figures and fictional company names. Never commit real broker statements, account data or session logs.
- Put every calculation in a standard-library Python script with no network access. It reads JSON from a file path or stdin and writes JSON to stdout. State each formula and its published source in the module docstring.
- Return `null` with an entry in `warnings` when a number would mislead, such as a ratio on a negative or near-zero base. Reject invalid input with a one-line error and a non-zero exit.
- Add `references/example.md` with the prompt, the input, the exact script output and the arithmetic by hand.
- Add `tests/test_<name>.py` using `unittest`. Check the worked example, hand-computed cases and every validation error.
- In `SKILL.md`, name the common errors for the task and how to detect each from the inputs. Cite a rule, form or paper only when you have checked it. End with a "Related skills" section that says when to hand off.
- Link the skill from `README.md`, its example from `docs/using-the-skills.md`, and add it to a [playbook](docs/playbooks.md) if it belongs in a chain.
- A skill that reads Macroplane tools must name them exactly as the server exposes them. Check the live schema.
- Put "Not investment advice" once, at the end of an answer. Do not repeat it through the text.

Run the tests before you push.

```sh
python3 -m unittest discover -s tests
```

## Suggesting a resource

An entry in [the resource list](docs/resources.md) does at least one of these.

- Ships calculations an agent can run and tests that prove them.
- Is a primary source an agent should cite, such as a regulator API or an issuer filing standard.
- Measures where agents fail, with a method that controls for look-ahead and memorised history.

Check each of these before you submit.

- The project is maintained. The repository is not archived and has a commit in the last twelve months. A finished dataset or paper is fine.
- It has documentation that a new user can follow.
- It is not a paid signal service, a return promise or a thin wrapper around one API call.
- You have read the project, not only its description.

Format the entry as `- [Name](link) - Description.` The description is one objective sentence that says what the thing does. If it can place orders, costs money or uses unofficial data, say so. If you maintain the project, say so in the pull request.

To remove an entry, open a pull request with the reason: archived, unmaintained, misleading results or broken links.

## Conduct

Be direct and kind. Criticise the work, not the person.
