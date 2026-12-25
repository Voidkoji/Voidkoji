# How to change this profile

Everything can be done on GitHub's website. Open a file, press the pencil, edit, then press **Commit changes**.

After you change something in this folder, GitHub draws the pictures again. It takes about a minute, and the new picture can need five more minutes to show.

## Words

They are in [`README.md`](../README.md) in the main folder. Change them like any text.

## Every new semester: move the train

Open [`profile.json`](profile.json) and find `"train"`. It has three stations: the one behind, the one where the train stands now, and the one ahead. Move them up by one:

```json
"train": [
  { "station": "Semester 2", "what": "C++, data structures" },
  { "station": "Semester 3", "what": "whatever comes next" },
  { "station": "First internship", "what": "your company here?" }
],
```

A station name holds 18 letters and the line under it holds 22. When a company says yes, put its name on the last board. The description for people who cannot see the picture changes by itself.

## When you have learned something

In [`profile.json`](profile.json), move the skill from `"coming into focus"` to `"in focus"`:

```json
"in focus": ["C", "Git", "GitHub", "VS Code", "C++"],
"coming into focus": ["Data structures", "UI design", "Photography", "Video editing"],
```

The two sentences under the picture are in the main `README.md`, so change those too.

## A new project

Only add one that you are proud of. Two good ones say more than ten small ones.

1. In [`profile.json`](profile.json), add a screen inside `"screens"`. Copy `"seedhi"`, put a comma after its closing `}`, and change the name and the lines.
2. In the main `README.md`, copy the Seedhi part from `## [Seedhi]` down to `<br clear="all">` and change the links, the picture name and the words.

How a line in a screen works:

| You write | It shows |
|---|---|
| `Enter your name: [Asha]` | grey text, then `Asha` typed letter by letter in red |
| `<white>Welcome!` | a white line |
| `<red>Limit reached` | a red line |
| `<dim>student <white>[Hello]` | dark grey, then white typed text |
| an empty line | a gap |

A screen holds 11 lines of 47 letters. A normal picture or GIF works as well: put it in `assets` and use its name in the `README.md`.

## Try it safely: a pull request

This is how teams work, and it is a good habit to show. When you commit, choose **Create a new branch and start a pull request** instead of committing straight to `main`. Your change waits there while GitHub draws the pictures and looks for missing pictures and broken links.

- **Green tick:** press **Merge pull request**, and it goes live.
- **Red cross:** open it. The last lines say what to fix. Your profile has not changed.

## If something is wrong

Look at the **Actions** tab. A red cross means the pictures were not drawn, and the last lines say what to fix. The old pictures stay until it works.

## How the pictures are made

[`letters.py`](letters.py) turns a drawing into text: for every spot it finds the letter with the closest shape. [`eye.py`](eye.py) draws an eye with a camera lens for an iris. [`train.py`](train.py) draws a ride past the town from [voidkoji.github.io](https://voidkoji.github.io), with a speed curve that also swings the straps.

The fonts are JetBrains Mono and Reggae One, both under the SIL Open Font License.
