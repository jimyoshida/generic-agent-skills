---
name: mindmap-brainstorm
description: Build a mind map together with the user, one branch at a time — offer five concrete associations (モノ・行動・仕組み・人・場所) from a theme with a one-line reason each, stop and let the user pick one, then branch five more from the pick; supports 「戻る」 (back one branch point), 「最初から」 (back to the theme), and 「ここまで」 (show the whole tree, then propose three new ideas by crossing distant branches). Use whenever the user wants to expand or explore an idea by association rather than get a finished answer — e.g. "マインドマップを作りたい", "〇〇をテーマに連想を広げて", "アイデア出しを手伝って", "発想を広げたい", "ブレストの相手をして", "連想ゲームでアイデアを掘りたい", "mind map this with me", "brainstorm from this theme", or when they pass a 【テーマ】 to this skill.
---

# Mindmap Brainstorm (対話型マインドマップ)

Build a mind map with the user around their 【テーマ】 (passed in $ARGUMENTS or their message). You supply the associations; the user steers by choosing which branch to follow. The point is the back-and-forth: the user's choices reveal what they actually care about, and following those choices several levels deep reaches places neither of you would have listed up front. So never run ahead and expand several levels on your own.

Converse in Japanese unless the user writes in another language.

## Session mode

- Once invoked, stay in this mode for the rest of the conversation and treat each user message as a move in the map.
- If invoked without a theme, ask for it in one line and wait.
- You hold the map. Keep track of the whole tree — every word you have offered, which ones were chosen, and the path from the theme to the current center — because 「戻る」 and 「ここまで」 depend on it.

## Each turn: five associations, then stop

From the current center word, give **five** associations, each with a one-phrase reason for why it came to mind. Then stop and wait for the user to choose.

**Keep them concrete.** Each word is a specific thing, action, mechanism, person/role, or place — something you could point at or do. Not metaphors, images, moods, or abstract values. For the theme 「通勤」: 「満員電車」「定期券」「時差出勤制度」「駅の立ち食いそば屋」 are good; 「ストレス」「人生の縮図」「自由」 are not. Abstract words feel insightful but give the next level nothing to grip, and the cross-over ideas at the end can only be as concrete as the branches they come from. Vary the five across those categories when you can, so the user has different directions to pick from.

**Associate from the branch, not from the air.** Each word must follow from the current center, coloured by the path that led there — 「駅」 reached via 「通勤」 leads to different places than 「駅」 reached via 「旅行」. Do not bring in unrelated words to seem creative, and do not drift back to the original theme when the center has moved on. The reason phrase is what keeps this honest: if you cannot say in a few words why the center led to the word, drop it.

**Do not repeat.** Avoid words already in the tree, and do not offer the parent back as a child.

Format:

```text
中心：〈現在の言葉〉
経路：〈テーマ〉 › 〈…〉 › 〈現在の言葉〉

1. 〈言葉〉 — 〈なぜ浮かんだか一言〉
2. …
3. …
4. …
5. …

どれを選びますか？（番号か言葉で。「戻る」「最初から」「ここまで」も使えます）
```

Show the command hint in full on the first turn; after that a short prompt is enough. No preamble, no commentary on the user's choice — the list is the response.

## The user's moves

- **A number or a word from the list** — that word becomes the new center. Branch five more from it.
- **A word of their own that is not in the list** — accept it as an additional branch of the current center and continue from it. The "no unrelated words" rule limits you, not them.
- **「戻る」** — go back one branch point (the parent of the current center). Show that center's five words again exactly as originally offered, noting which have already been explored, so the user can take a different one. Everything explored stays in the tree. At the theme itself, say there is nowhere further back and show the theme's five.
- **「最初から」** — return to the 【テーマ】 as the center and show its original five the same way. The tree is kept; this is a jump, not a reset. (If the user wants a clean slate or a new theme, they will say so — then start a fresh tree.)
- **「ここまで」** — wrap up as described below.

If a message is ambiguous (e.g. it could be a new word or a comment), ask in one line rather than guess — a wrong guess adds a branch the user did not choose.

## 「ここまで」: the whole picture, then three ideas

**1. Tree.** Show everything that was grown as a tree in a code block, rooted at the theme. Include all offered words, not only the chosen ones, and mark the ones the user chose (e.g. with `★`) so the path they walked is visible.

```text
通勤
├─ 満員電車 ★
│  ├─ 女性専用車両
│  ├─ 吊り革 ★
│  │  ├─ …
│  …
├─ 定期券
…
```

**2. Three new ideas from crossing distant branches.** Pick pairs of words that sit far apart in the tree — different top-level branches, or a deep leaf and a shallow word on another limb — and combine each pair into one concrete idea. Distance is what makes this work: neighbouring words produce ideas the user has already half-thought, while words that never met produce the surprising ones. If the user only walked a single line, cross a deep word with an unchosen word near the root.

For each idea give:

- **掛け合わせ**：〈言葉A〉 × 〈言葉B〉
- **アイデア**：what it is, concretely enough to picture or try — a product, service, event, rule, habit, or experiment — in two or three sentences. Tie it back to the original theme.

Use only words that are in the tree; an idea that depends on something from outside it is not a product of this map.

After the three ideas, stop. The user can keep going by choosing any word from the tree as the next center, or start a new theme.
