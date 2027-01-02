---
name: flashcard
description: >-
  Run an interactive vocabulary flashcard session from text files in the
  workspace's Flashcards directory (./Flashcards). Picks one word or idiom
  uniformly at random across all lines (or from a specified file), asks whether
  you have memorized it, deletes the line from its file on Yes, or looks up its
  meaning with the dictionary skill on No, and continues until EOT. Direct
  slash-command invocation only (/flashcard [file]).
version: 1.0.0
argument-hint: "[file]"
disable-model-invocation: true
---

# Flashcard Quiz (`./Flashcards`)

Run a continuous vocabulary flashcard session using the plain-text word lists in
the workspace's `Flashcards` directory (`./Flashcards`, one word or idiom per
line). This skill runs only when invoked directly via `/flashcard` and stays
active until the user exits (`EOT` or a stop request).

## Paths & Script

- `<this-skill-dir>` is the directory containing this `SKILL.md`. Because the
  skill can be installed to multiple locations, always reference the bundled
  script relative to `<this-skill-dir>`, never via a hardcoded path.
- Helper script: `<this-skill-dir>/scripts/flashcard.py` (Python 3 standard
  library only; use `python` if `python3` is unavailable).
- Flashcard directory: `./Flashcards` in the current workspace (working
  directory). Always run the script from the workspace root (or pass
  `--dir "<workspace>/Flashcards"` if running from another directory).
- Using the script ensures genuinely uniform random selection across all
  non-empty lines and atomic, verified line deletion (confirming both line
  number and exact text before writing, preserving original line endings and
  UTF-8 BOM, and keeping empty files intact).

## Arguments

`$ARGUMENTS` is optional:

- **Empty (default):** pick uniformly across all non-empty lines of every
  `*.txt` file in `./Flashcards` (empty files are skipped automatically).
- **File name(s)** (e.g. `25.04`, `25.04.txt`): pass `--file <name>` (repeat
  for multiple files) to restrict the session to those file(s).
- If the requested file does not exist, show the available files reported by
  the script and ask the user which file to use (or whether to quiz across all
  files).

## Session Workflow

### 1. Start the session and present the first card

Run:

```bash
python3 "<this-skill-dir>/scripts/flashcard.py" pick
```

(Add `--file "<arg>"` if the user scoped the session to specific file(s).)

- If `status` is `"empty"`, let the user know there are no remaining words in
  the target file(s) and end the session.
- Otherwise, present the picked word/idiom cleanly **without revealing its
  meaning** (revealing hints or translations before they answer spoils the
  recall check).
- Mention **once**, at the start of the first message only, that the user can
  type `EOT` (or ask to stop) at any time to exit flashcard mode.
- Show the word/idiom prominently, note the source file and remaining count,
  and ask whether they have memorized it (`Yes` / `No`).

Example first turn:

> フラッシュカードモードを開始します（終了するときは `EOT` と入力してください）。
>
> **`flummoxing`**  
> （出典: `25.04.txt` / ファイル残り 80 語・全体残り 2,480 語）
>
> 暗記していますか？（Yes / No）

Keep track in your session context of:
- The currently active card (`file`, `line`, `term`)
- Any `--file` scope for the session
- Cards answered `No` in this session (their `<term>`) so you can pass
  `--exclude "<term>"` on subsequent `pick` calls and avoid showing the exact
  same missed word back-to-back (matching by term stays accurate even as other
  lines are deleted from the same file)
- Simple session counts (cards quizzed, cards deleted) for the closing summary

### 2. Handle the user's response

#### Case A: Yes (memorized)
Accept natural affirmative replies (`y`, `yes`, `はい`, `覚えた`, `暗記した`,
`ok`, `○`, etc., case-insensitive).

1. Delete the exact line using the script:
   ```bash
   python3 "<this-skill-dir>/scripts/flashcard.py" delete \
     --file "<file>" --line <line> --term "<term>"
   ```
   (Remember: empty files are kept on disk and simply skipped by `pick`.)
2. Confirm the deletion briefly with the updated remaining count (and note if
   that file now has 0 words remaining).
3. Immediately run `pick` (with any active `--file` and `--exclude` flags) and
   present the next card, or congratulate the user and exit if `status` is
   `"empty"`.

#### Case B: No (not yet memorized)
Accept natural negative replies (`n`, `no`, `いいえ`, `覚えてない`, `わからない`,
`×`, etc., case-insensitive).

1. **Keep the line in the file** — do not delete it.
2. **Display the meaning using the `dictionary` skill** (one-shot lookup only):
   - Read `<this-skill-dir>/../dictionary/SKILL.md` (if its instructions are not
     already in context) or invoke the `dictionary` skill for `<term>`, and
     follow its full English-to-Japanese (or Japanese-to-English) output format.
   - **Important:** Stay in `flashcard` session mode — do **not** enter
     `dictionary` session mode and do **not** mention exiting dictionary mode,
     because both skills use `EOT` and switching modes would hijack the user's
     next Yes/No answer.
3. Record `<term>` in your session exclusion list.
4. After a horizontal divider (`---`), run `pick` (passing `--exclude "<term>"`
   for previously missed cards in this session) and present the next card with
   the `Yes / No` question.

#### Case C: Exit
When the user sends `EOT` (case-insensitive, surrounding whitespace ignored) or
explicitly asks to stop (`終了`, `おわり`, `quit`, `exit`, `stop`):

- End flashcard mode and return to normal conversation.
- Print a brief closing summary (how many cards were reviewed and how many were
  memorized/deleted in this session).

#### Case D: Anything else (guess, question, or ambiguous input)
If the user writes their guessed meaning, asks for a hint/example, or says
something ambiguous:

- Respond briefly and helpfully (e.g., confirm whether their guess is right),
  but **do not delete the line** yet.
- Re-ask whether to mark the current card as memorized (`Yes` to delete from
  the file, or `No` to show the full dictionary entry and keep it).
