# Good tests: tests that can fail

Test-first makes sure a test exists before the code. It does not make sure the test is any good. A test that
passes whatever the code does is worse than none: it turns a guess into a green tick. This page is for builders
writing tests, and for checkers reading them.

## A good test names the break

Before writing a test, finish the sentence "this test fails if ..." with a real mistake someone could make:
"... the token reaches the error message", "... a 403 without the rate-limit header is retried", "... the
lock is taken twice". Put that sentence in the test's name or its first line. A test that cannot finish the
sentence is checking that code runs, not that it is right.

## Assertions that cannot fail

Read every assertion and ask what value would make it false. If no realistic value would, it is decoration:

| Looks like a check | Why it cannot fail | Instead |
|---|---|---|
| `assert isinstance(result, tuple)` when the function always returns a tuple | Any return passes | Assert the values: `(404, {"message": "Not Found"})` |
| `assertTrue(api.requests)` | Any request passes | Assert the count and the content of the request |
| `assert token not in str(err)` when the error never contained the token | Nothing put it there to remove | Make the input carry the token (the server echoes it), then assert it is replaced |
| A fake that ignores its input | The code under test can send anything | The fake records what it got; the test asserts on it |
| A retry test that switches the waiting off, so the code that computes the wait never runs | A wait of -5 seconds or "not a number" goes unnoticed | Keep the retry code running and fake only the clock (replace the sleep function with one that records the wait), then assert the waits |

## Mock only at the edge of the product

Fake what crosses the product's edge: the network, the clock, paid APIs, other machines. Do not fake the
product's own functions to test the product: a test of mocks tests the mocks. When the edge is a model or a paid
service, one real call settles what the fake must look like (see the build skill on model settings).

## The mutation check

Before a task is done, break the code on purpose and watch a test go red:

1. Pick the lines that matter most: the guard, the redaction, the limit, the error path.
2. Change one at a time: delete it, flip a comparison, return early, widen a limit (60 -> 99999).
3. Run the tests. At least one must fail, for that change. Put the code back and run them green.
4. Write each mutant and the test that caught it in the task's evidence. A mutant nothing catches is a missing
   test: write it first, then restore the code.

Two or three mutants per task are enough; pick the ones a reviewer would worry about. It takes minutes, and it
is the only proof that the green run means something.

## Random inputs must hold for every value

A test that feeds random data (`os.urandom`, a random seed, the clock) must hold for every value it can draw, not
for most of them. A check that is right 255 times in 256 fails CI by chance and teaches everyone to rerun red builds.
Example: decrypting with the wrong password usually raises, but about 1 in 256 random ciphertexts ends in valid
padding and decrypts to other bytes. The rule to test is "a wrong password never returns the plaintext", which holds
every time; "a wrong password raises" does not.

## Pin the whole table

When the code holds a table (allowed status moves, a phase map, prices, a routing table), test the whole table
against an exact copy in the test, not a list of rows that must be present. A subset check passes when a row is
deleted or an extra row sneaks in; an exact copy fails on both, and the diff shows which.

## Round trips refuse what the writer would not write

A parser paired with a writer (`parse_id` and `make_id`) accepts only what the writer produces: parse, write again,
and compare. `int(" 1")`, `int("+1")` and `int("1_0")` all parse in Python, so a parser that only splits and converts
accepts inputs nobody wrote.

## One contract, every backend

When an interface has several implementations (SQLite and Postgres, a cloud bucket and a local folder, a real API and
a fake), one contract suite runs against all of them, parametrised, so they cannot drift apart. Check that they agree
on the edges too: two keys that one backend treats as the same object (`a//b` and `a/b`) must be refused, or mean the
same thing, in both. A backend that cannot run locally still runs in CI, and the CI log must show it ran (see the
verify skill).

## Tests from someone else

Tests written by a builder agent, an outside tool or a free model are drafts like any other code. They come with
the same blind spot as the code they were written beside: they pass on what the writer remembered. Read them
with the table above, and run the mutation check yourself.

## Red flags

| Thought | What to do instead |
|---|---|
| "All the tests pass, so the tests are fine." | Passing proves nothing about the tests. Run a mutant. |
| "This assertion is just a sanity check." | Then it should be able to fail. Make it assert a value. |
| "The fake makes the test simpler." | A fake inside the product hides the product. Fake only at the edge. |
| "The draft came with tests, so it is tested." | The tests came from the same writer. Read them, then mutate the code. |
