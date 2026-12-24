# How to change this profile

Everything can be done on GitHub's website. Open a file, press the pencil, edit, then press **Commit changes**.

## Words

They are in [`README.md`](../README.md) in the main folder. Change them like any text.

## Skills

Open [`profile.json`](profile.json). When you have learned something, move it from `"coming into focus"` to `"in focus"`:

```json
"in focus": ["C", "Git", "GitHub", "VS Code", "C++"],
"coming into focus": ["Data structures", "UI design", "Photography", "Video editing"],
```

After you commit, GitHub draws the pictures again. It takes about a minute, and the new picture can need five more minutes to show. The two sentences under the picture are in the main `README.md`, so change those too.

## A new project

1. In [`profile.json`](profile.json), add a screen inside `"screens"`. Copy one that is there and change its name and lines.
2. In the main `README.md`, copy one project from `<a href=` down to `<br clear="all">` and change the link, the picture name and the words.

How a line in a screen works:

| You write | It shows |
|---|---|
| `Enter your PIN: [1234]` | grey text, then `1234` typed letter by letter in red |
| `<white>Login Successful!` | a white line |
| `<red>Limit reached` | a red line |
| `<dim>student <white>[Hello]` | dark grey, then white typed text |
| an empty line | a gap |

A screen holds 11 lines of 47 letters. A normal picture or GIF works as well: put it in `assets` and use its name in the `README.md`.

## If something is wrong

Look at the **Actions** tab. A red cross means the pictures were not drawn, and the last lines say what to fix. The old pictures stay until it works.

## The eye

[`eye.py`](eye.py) draws an eye with a camera lens for an iris, 96 times, and turns each drawing into text by finding the letter with the closest shape for every spot. Its words are at the top of `profile.json`.

The fonts are JetBrains Mono and Reggae One, both under the SIL Open Font License.
