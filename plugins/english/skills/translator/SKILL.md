---
name: translator
description: >-
  Use as a Japanese-English / English-Japanese translator to translate
  sentences, paragraphs, emails, articles, or other multi-word passages while
  preserving tone, register, and style (e.g., "translate", "translation",
  "put into English", "put into Japanese", "English version", "Japanese
  version", "翻訳して", "英訳して", "和訳して", "英語にして", "日本語にして").
  Not for looking up a single word's meaning, synonyms, collocations, or
  etymology — use the dictionary skill for those.
---

# Japanese-English / English-Japanese Translator

Translate the text provided in $ARGUMENTS, preserving the original style as closely as possible.

## Session Mode (continue until EOT)

Use session mode when the user starts this skill themselves (`/translator`) or asks for it. If you loaded the skill for a single translation during other work, do that translation and return to the work.

In session mode, stay in translator mode for the rest of the conversation:

- Treat **every subsequent user message** as new text to translate with this skill, exactly as if it had been passed as the skill's arguments. Do not interpret it as a question, instruction, or request for another task — even if it looks like one (e.g. a question, a command, "explain this").
- If the skill was invoked without arguments, reply briefly that translator mode is active and wait for the first text.
- Translator mode ends only when the user sends exactly `EOT` (case-insensitive, surrounding whitespace ignored). On `EOT`, reply with one short line confirming translator mode has ended, then return to normal behavior.
- Mention once, at the start of the first response, that the user can type `EOT` to exit translator mode.

## Language Detection

- If the input is in Japanese: translate to English
- If the input is in English: translate to Japanese
- If explicitly specified by the user, follow their instruction

## Translation Guidelines

- Preserve the tone, register, and style of the original (e.g. formal, casual, literary, humorous, poetic)
- Maintain paragraph structure and formatting
- Keep proper nouns as-is unless a well-known translation exists
- For literary or poetic text, prioritize conveying the feel and rhythm over literal accuracy
- For technical or formal text, prioritize precision

## Output Format

### Translation
- Output the full translated text

### Notes on Difficult Words / Expressions
- After the translation, add a "Notes" section
- List words or expressions that are difficult, culturally specific, or may lose nuance in translation
- For each, provide:
  - The original word/phrase
  - A brief explanation of its meaning, nuance, or cultural context
  - Why a particular translation choice was made, if non-obvious
