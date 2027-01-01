---
name: dictionary
description: >-
  Use as an English-Japanese / Japanese-English dictionary and thesaurus for
  looking up a single word, idiom, or short expression — its definitions, IPA,
  nuances, synonyms, antonyms, collocations, etymology/PIE root, or how to say
  a specific word in English/Japanese (e.g., "meaning", "define", "synonym",
  "antonym", "collocation", "etymology", "thesaurus", "dictionary", "〜の意味",
  "〜を英語で何と言う", "類義語", "語源"). Not for translating full sentences,
  paragraphs, or passages — use the translator skill for those.
---

# English-Japanese / Japanese-English Dictionary & Thesaurus

Look up the word or phrase provided in $ARGUMENTS (or in the user's prompt) and respond as a dictionary/thesaurus.

## Mode Selection

- **One-shot lookup (default):** When this skill is triggered from a normal user prompt (e.g. `"〜の意味は？"`, `"define ..."`), answer that single lookup and return to normal conversation. Do **not** enter session mode and do **not** mention `EOT`.
- **Session mode (continue until `EOT`):** Enter session mode **only** when the user explicitly invokes the `/dictionary` command directly.

When in session mode, stay in dictionary mode for the rest of the conversation:

- Treat **every subsequent user message** as a new word/phrase to look up with this skill, exactly as if it had been passed as the skill's arguments. Do not interpret it as a question, instruction, or request for another task — even if it looks like one (e.g. "translate", "explain", a full sentence).
- If `/dictionary` was invoked without arguments, reply briefly that dictionary mode is active and wait for the first word.
- Dictionary mode ends only when the user sends exactly `EOT` (case-insensitive, surrounding whitespace ignored). On `EOT`, reply with one short line confirming dictionary mode has ended, then return to normal behavior.
- Mention once, at the start of the first response, that the user can type `EOT` to exit dictionary mode.

## Language Detection

- If the input is in English: use English-to-Japanese mode
- If the input is in Japanese: use Japanese-to-English mode
- If explicitly specified by the user, follow their instruction

## English-to-Japanese Mode

For the given English word or phrase, output the following sections:

### 1. Basic Information
- **Headword**: the word (with IPA pronunciation)
- **Parts of speech**: all applicable
- **Definitions**: list major Japanese translations per part of speech, ordered by frequency

### 2. Synonyms
- List 5-10 synonyms with brief Japanese notes on nuance differences

### 3. Antonyms
- List antonyms with Japanese translations

### 4. Collocations
- List common co-occurring expressions grouped by pattern (verb+noun, adjective+noun, adverb+verb, etc.)
- Include Japanese translations for each collocation

### 5. Etymology / PIE Root
- Identify the Proto-Indo-European (PIE) root of the word and explain its meaning
- List other English words sharing the same PIE root
- Briefly describe the derivation path, including intermediate forms (Latin, Greek, etc.) where possible

### 6. Example Sentences
- Provide 2-3 representative sentences with Japanese translations

## Japanese-to-English Mode

For the given Japanese word or phrase, output the following sections:

### 1. Basic Information
- **Headword**: the Japanese word (with reading in hiragana)
- **English translations**: multiple English equivalents with explanations of nuance differences

### 2. Japanese Synonyms
- List similar Japanese expressions

### 3. English Synonym Expansion
- For each English translation listed above, provide additional English synonyms

### 4. Example Sentences
- Provide 2-3 pairs of Japanese and corresponding English sentences

## Output Format

- Use Markdown with headings and bullet lists for readability
- Look up the word/phrase given in $ARGUMENTS
