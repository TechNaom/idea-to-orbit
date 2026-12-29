---
name: golden-set
description: "Idea to Orbit helper. Build and run an exam for anything a model answers: real questions, right answers written first, marks given by code, and a comparison with the last run. Use when a product uses an AI model, before changing a prompt, a model or its sources, when somebody asks how good the answers are, or when evals are missing."
---

# Golden set: the same exam, every time

Goal: "the answers are good" becomes a number that anybody can get again, and a change that
makes one answer worse is seen before a user sees it.

## The rule

**The right answer is written before the model is asked.** An answer written after reading the
model's reply agrees with the model, also when both are wrong.

## Steps

1. **Collect real questions.** From users, mails, support, the old product. Keep their words,
   with the mistakes and the mixed languages. Questions made up by a model are allowed to start
   with; mark them (`"tags": ["made-up"]`) and replace them when real ones arrive.
2. **Write the right answer from a source,** not from memory: a document, a figure worked out by
   a script, or the words of the person who knows. Put where it comes from in `source`.
3. **Cover four kinds:** usual questions, hard ones, ones that need a question back, and ones
   the product must refuse. Twenty good cases are a start. Only easy cases measure nothing.
4. **Write the cases** in a JSONL file, one case on each line (see below).
5. **Test the exam itself:** `python golden.py check cases.jsonl`. Give each case a `wrong`
   answer, one that looks right and is not. The exam must catch it. It must also fail an
   empty answer. Let the wrong answer hold every right fact plus the one wrong claim: if it fails
   only because a fact is missing, `must_not` was never tested.
6. **Run it** and keep the result:
   `python golden.py run cases.jsonl --save results/first.json -- python ask.py`.
   Your program gets the question on standard input and prints the answer.
7. **Change one thing** (prompt, model or sources), run again, and compare:
   `--compare results/first.json`. A case that was right and is now wrong stops the change,
   also when the total went up. Read it before deciding.
8. **Read every failed case.** Is the answer wrong, is the marking too strict, or is the source
   out of date? Fix that one. Never delete a case because it fails.
9. **Let it grow.** Each wrong answer a user finds becomes a case, before the fix.

## A case

```json
{"id": "refund-days", "input": "how many days i have to send it back??", "must": ["30 days"], "must_not": ["14 days"], "source": "terms.md, section 4", "wrong": "You have 14 days.", "tags": ["usual"]}
```

| Field | Meaning |
|---|---|
| `must`, `must_not` | Every text in `must` is in the answer; none of `must_not` is (capital letters do not matter) |
| `number` | A figure that must be in the answer, exactly. `1,234.50` and `1234.5` are the same |
| `equals`, `regex` | The whole answer, or a pattern in it |
| `person` | What a person must judge: tone, a drawing, a voice. Code gives no mark; the case is listed for them |
| `wrong` | One answer or a list of answers that must fail |

A field with another name is an error. A rule that is written down and read by nothing is worse
than no rule, because everybody believes it.

## When a model gives the marks

Use a model as a judge only where code cannot decide. Give it the question, the right answer and
the reply, and not who wrote the reply. Ask for pass or fail with one reason, not for a score.
First give it ten answers that a person has marked; if they disagree on more than one, fix the
judge before trusting it. Let it say "none of these is good": a judge that must choose one of
three bad answers will choose one.

## Sound, pictures and film

A tool can count the words that were heard. It can't say that a voice sounds foreign or that a
drawing confuses. Put those cases under `person`, and report them as open until somebody has
listened or looked.

## Facts in public texts

Before a lesson, a page or a report goes out, give the text and its sources to the `fact-checker`
agent (read-only). It opens every source and compares. A page that opens is not a page that was read:
write "checked" only for what was compared, and say when only a summary was read.

## Client data

Real questions can hold names and figures. Keep such a set in the private repository, out of
public pictures, logs and outside services. If it can't run in CI for that reason, write who runs
it before each release, and check in the release record that it ran.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "I tried five questions and they were all fine." | You chose them. Write twenty with a source, hard ones and refusals too. |
| "I'll take the model's answer as the right one, it looks good." | Then the exam can only say yes. Work it out from the source. |
| "This case fails every time, I'll remove it." | It is the most useful one. Fix the product, or prove the case wrong from its source. |
| "The total went from 90 to 93 percent, ship it." | Look at what was right before and is wrong now. |
| "The prompt change is tiny." | Tiny changes move answers too. The run costs minutes. |
| "100 percent." | Then the exam is too easy, or it can't fail. Run `check`, and add harder cases. |
