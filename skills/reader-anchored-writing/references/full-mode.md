# Full mode

Full mode uses the shared steps in `SKILL.md` (find the framework, select, write) and adds checks that leave a record, so no sentence is skipped. Settle the structure before checking sentences: editing one sentence at a time cannot fix a draft organised around the wrong questions. End with a cold read. A fresh subagent reads only the draft and any questions supplied by the reader. It can spot labels that seem clear to you only because you know what they refer to.

Every check in this file is done by reading. A record written without reading what it is about is a record of a check that did not happen.

Work in a temporary folder, not in the user's project. The record is for your own use; do not show it unless the user asks. Below, `<skill>` is this skill's base directory.

The checks apply only to your own responses. They are not for judging something the user wrote.

## 1. Settle the framework

Follow step A in `SKILL.md`, then write the reader's questions down as a short numbered list (Q1, Q2, ...). Later steps refer to these numbers. If you cannot tell what the reader wants to know, ask before going on.

**After a failed quick rewrite:** the likely cause is that you misread what the reader wanted, and polishing will not fix that. Set the quick version aside, ask the reader what they want to know, and start again from the original text.

## 2. Select

Save the original text as `original.md` and list its sentences:

```bash
python3 <skill>/scripts/sentences.py list original.md
```

Each sentence is printed with an id. Write one line per id to `select.txt`, saying whether it stays and why:

```
3f2c1 | keep | Q1
a90e4 | drop | history of how it was found; does not change the answer to Q1
```

Then confirm that none was missed:

```bash
python3 <skill>/scripts/sentences.py check original.md select.txt --pass select
```

Apply step B in `SKILL.md`. Look out for the work trace in its less obvious forms: which options were considered and abandoned, how sources were chosen, what you did first. These usually go.

When there is no original because the text is being written for the first time, skip the script and select among the points you intend to make.

## 3. Draft

Plan before writing: one line per paragraph, giving the question it answers and the answer. Read only those lines, in order. Each should follow from the one before, and the last should settle what the first opened. Fix the plan until they do, then write `draft.md`.

## 4. Check each sentence

List the draft's sentences with the same `list` command. Read each one together with the sentence before it, and write one line per id to `sentences.txt` with four answers:

```
id | question | link | unclear | facts
8bc07 | Q1 | start | - | same: original, paragraph 2
04e9d | Q1 | result | "the mismatch" | same: book p. 23
```

Write every line yourself, after reading its sentence and the one before it. Never generate lines with code, copy one answer down several lines, or fill in defaults for sentences you have not read. If any line was written without reading its sentence, the step was not done: say so to the user, and do not call the result full mode.

Only mark problems at this stage. Do not rewrite yet: many faults belong to two or three sentences together, and sentences fixed one at a time read badly when joined.

- **question:** which of the reader's questions this sentence serves, or `none`.
- **link:** how it relates to the sentence before it. Use one of `start`, `cause`, `result`, `contrast`, `condition`, `example`, `detail`, `background`, `sequence`, `restatement`, `none`; use `n/a` for headings, code, tables and the items of a list that is only meant to be scanned. A list that carries reasoning gets `none`. A list carries reasoning when its items serve a shared purpose, such as the tests that together answer one question, and no sentence states that purpose.
  - `n/a` is allowed only in this column. The **unclear** and **facts** columns are answered for every sentence, list items, headings and table rows included.
  - *Topic-position test:* the sentence should open from something the reader already has. If it opens on a new term, the link is usually `none`.
  - *Connective test:* try "because", "so", "but", "for example", "which means" between the two. If none fits, or you cannot tell which fits, the link is `none`.
  - `restatement` means it repeats what was just said, and is flagged as something to cut.
- **unclear:** anything the reader cannot unpack, or `-`.
  - *Label expansion:* a summarising phrase must give its content: the members of the set, an instance of the abstraction, the parts of the whole, the steps of the process, the attributes of the object, the specific case of the generalisation.
  - *Why, how, so-what:* the cause, means or consequence is missing where the reader needs it.
  - *Background check:* a file, function, term or citation is used before it is explained.
  - *Unread-source check:* a label you cannot unpack means the source has not been read. Read it, or say so.
- **facts:** `same: <what you compared it with>` if it agrees with the original and with what you actually read, naming the page, line or wording you checked it against; `n/a` if it makes no factual claim; otherwise what changed. Compare who or what it applies to, how large, how certain, and under what conditions. Dropping a condition that changes the conclusion counts as a change. The script refuses a bare `same`.

```bash
python3 <skill>/scripts/sentences.py check draft.md sentences.txt --pass sentence
```

The script reports sentences that were missed and groups the flagged ones by paragraph.

## 5. Rewrite and check each paragraph

Rewrite each flagged paragraph as a whole: merge, split, reorder or drop sentences. Do not add a connective only to pass the test. If the relation is not really there, the sentence is in the wrong place or something is missing.

Then list the paragraphs of the new draft and write one line per id to `paragraphs.txt`:

```bash
python3 <skill>/scripts/sentences.py list draft.md --paragraphs
```

```
id | main point | question | follows
5d1b3 | emails are lost after one failed send | Q1 | start
77ab0 | switching the queue mode fixes it | Q2 | result of paragraph 1
```

- **main point:** the one thing the paragraph says, or `several` if it says more than one.
- **question:** which of the reader's questions it answers, or `none`.
- **follows:** how it follows from the paragraph before it, `start` for the first, or `none`.

```bash
python3 <skill>/scripts/sentences.py check draft.md paragraphs.txt --pass paragraph
```

## 6. Read the whole text

Read it as someone who has only this text and their own documents.

- **Satellite test:** ignore every location, source name and detail. What remains should still state the reader's questions and the answers. If it is a list of sources or of things you did, the spine is wrong.
- **Through-line:** read the headings and the first sentence of each paragraph. Each should follow from the last, and the ending should answer what the opening raised.
- **Relevance by the reader's criteria:** each item is there because it bears on the reader's question, not because it matters by a generic standard. When a source is offered as support, check that the concept it uses is the one the reader's point is about; a source can share a keyword with an argument and still measure the very thing the argument criticises.
- **Headings without links:** headings and bullets must not be carrying a structure that the sentences beneath them do not state.

If steps 5 or 6 changed the text, run the sentence check again on the new draft with the same `sentences.txt`. Unchanged sentences keep their ids, so the script asks only for the ones that are new or follow something new; add lines for those, again by reading each one. Stop after two rounds. If something still cannot be resolved and it affects what the reader would conclude, say so in the text.

## 7. Cold read

A new subagent with no context reads the draft and says what it understood. Its report, not your own judgement, decides whether the text can be understood.

**Never give the subagent context, in any case.** It receives the brief the script writes and nothing else: not the conversation, not the reader's framework, outline or documents, not the sources, file paths or notes, not your explanation of what the text means or what to look out for. Do not add, remove or reword anything in the brief. The subagent may say what framework it sees in the text; it is never told what the framework is.

1. **The reader's questions.** If the reader asked questions in their own words, copy them verbatim to `questions.txt`, one per line. Copy only questions the reader actually wrote: no framework, no outline, no summary, no rewording, no additions of your own. If the reader asked none, leave the file out.
2. **The brief.** Generate it:

   ```bash
   python3 <skill>/scripts/sentences.py brief draft.md --questions questions.txt > brief.txt
   ```

   (Without questions, leave out `--questions questions.txt`.) The brief asks the subagent, using the text alone, for: the framework it sees; each paragraph in its own words; for every named thing (an experiment, a design, a concept, a dataset, an abbreviation and so on) what it is, how it was done or works, and what it is for here, quoting the words that say so or writing "not in the text"; the answer it takes from the text to each of the reader's questions; and whether it understood, with every place it did not or had to guess.
3. **The subagent.** Start a new subagent and send the contents of `brief.txt` as its whole prompt, unchanged.
   - It must start empty. Never use a fork or any agent type that inherits this conversation, and never send the brief to a subagent used before: each cold read is a new subagent.
   - If no subagent can be started, stop. Tell the user that the cold read was not done, and do not describe the result as full mode.
4. **Compare.** Read the report against what the draft meant to say, and write one line to `coldread.txt` for each point where:
   - the framework or a restatement differs from what the draft meant;
   - a named thing has "not in the text" for any of its three questions;
   - one of the reader's questions is "not answered", or answered differently from what the draft meant;
   - the subagent did not understand or had to guess.

   For each line, say what you will change. Every point is changed; none is left because "the reader should know this". That includes the reader's own terms: if the subagent cannot tell what one of them refers to, the text must say. Numbers and ordinals the reader attached in passing ("block 1", "the second point", "第 3 块") are the clearest case. The reader numbered things to make an argument hang together at that moment, not to remember them by number later, so wherever such a label appears, say what it stands for.
5. **Revise and read again.** Rewrite the paragraphs concerned as in step 5, run the sentence check on what changed, generate a new brief from the new draft and give it to a new subagent. Stop after two cold reads. If points remain that affect what the reader would conclude, say so in the text, plainly and once.
