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
| A guard that only runs when a setting is off, tested with the setting on | The code path never runs | Turn the setting off in that test (for example patch `sleep` instead of skipping it) |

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
| "The test takes a setting off to run fast." | Check that the guarded path still runs somewhere with the setting on. |
| "The draft came with tests, so it is tested." | The tests came from the same writer. Read them, then mutate the code. |
