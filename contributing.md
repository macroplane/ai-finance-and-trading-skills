# Contribution guidelines

This repository holds two things: agent skills we maintain and a curated list of resources that help AI agents do financial research. Both have a quality bar. Read the part that applies before opening a pull request.

## Suggesting a list entry

An entry earns its place when it does at least one of these.

- Ships calculations an agent can run and tests that prove them.
- Is a primary source an agent should cite, such as a regulator API or an issuer filing standard.
- Measures where agents fail, with a method that controls for look-ahead and memorized history.

Check each of these before you submit.

- The project is maintained. The repository is not archived and has a commit in the last twelve months. A finished dataset or paper is fine.
- It has documentation that a new user can follow.
- It is not a paid signal service, a return promise or a thin wrapper around one API call.
- It is not specific to blockchains or cryptocurrencies.
- You have read the project, not only its description.

Format the entry as `- [Name](link) - Description.` The description is one objective sentence. It starts with a capital letter, ends with a period, does not repeat the name and avoids marketing words. Say what the thing does. If it can place orders, costs money or uses unofficial data, say so in the description.

Add the entry at the bottom of the fitting section. One entry per pull request. If you maintain the project, say so in the pull request.

Run the linter before you push.

```sh
npx awesome-lint
```

## Removing an entry

Open a pull request with the reason: archived, unmaintained, misleading results or broken links. Evidence helps.

## Changing or adding a skill

A skill is a folder under `skills/` with a `SKILL.md`, and usually `scripts/` and `references/`.

- Use synthetic figures and fictional company names. Never commit real broker statements, account data or session logs.
- Put every calculation in a standard-library Python script with no network access. State the formula and its published source in the module docstring.
- Add `references/example.md` with the prompt, the input, the exact script output and the arithmetic by hand.
- Add `tests/test_<name>.py` using `unittest`. Check the worked example, hand-computed cases and every validation error.
- Link the skill from `README.md` and its example from `docs/using-the-skills.md`.
- A skill that reads Macroplane tools must name them exactly as the server exposes them. Check the live schema.

Run the tests before you push.

```sh
python3 -m unittest discover -s tests
```

## Conduct

Be direct and kind. Criticise the work, not the person.
