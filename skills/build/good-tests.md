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

## A fake is as strict as the edge it replaces

A fake that accepts what the real service refuses turns a crash in production into a green test. The usual cases:
a database client that refuses some value types (floats where it wants exact decimals, a date where it wants
text), a search service with a limit on how deep a filter may nest, a streaming call the emulator does not offer,
an audit or log writer replaced by a stub in every route test, so no test ever writes a real record.

- Run every write through the edge's own serializer or validator in at least one test (the client library's
  own type serializer, the provider's template or schema validator, an emulator), not only through the fake.
- A shared dependency stubbed in every test (an audit writer, a logger that stores records, a metrics client)
  gets one test of its own that writes a real record of each shape the product sends.
- A new filter, query or setting is checked with one real call before it is pushed: a fake proves the filter was
  sent, not that it matches anything.
- **Test what ships:** the package each function or service is deployed from must hold every dependency the
  shared code imports. Tests run in the development environment, where everything is installed; a test that
  reads each deploy bundle's dependency list catches the one that is missing before the deploy does.

## Rules only the real cloud enforces

An emulator accepts what real permissions refuse. A role that lacks delete or batch-write passes every local
test and fails on the first click in the live environment. A function that is never attached to its trigger
passes too, because its code is fine.

- Assert on the synthesised policy: each write path (create, edit, delete) has the permission it uses, and
  nothing wider. Assert that each handler is wired to its event source.
- Before a client sees it, click through each write path once on the live environment.
- A test that answers "does the real service accept this" says so, and one real call backs it.

## Data shaped like the real thing

Code written against tidy made-up data breaks on the first real record. Before a feature is done, test it with
data shaped like the real thing:

- **more records than one page** of the list, so a screen or a job that reads only the first page shows it;
- a second entity of a different kind (another calendar or year end, another document type, another currency
  or format, a bank next to a software company), so a rule written for one shape is tried on the other;
- real source documents for anything that parses (a real filing, a real export), not hand-written samples:
  real ones carry formats nobody thinks to write, such as `(1)%` for minus one percent;
- the empty case and the biggest case, and a page that says why it is empty instead of showing blank sections.
- a record made before the feature: it has no new field, an old format, no owner. A rule that skips such
  records (a cache that keeps only records with an owner) keeps re-reading them, and no tidy test shows it.

## Each test owns its data

A test that changes shared data (publishes a record, answers a question, deletes a row) must create the data it
changes, or work on its own copy. When tests in several files share one record, each one passes only after the
others ran first, and a slow machine, a new test or a different order turns the suite red for no code change.
Each test **passes when run alone**: before a test is done, run it by itself (`pytest path::test_name`), and run
the suite once in a shuffled order (`pytest -p random_order` or the runner's equivalent).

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
| "The fake accepts it, so the service will." | Run the write through the service's own serializer or validator, or make one real call. |
| "It works on the sample data." | Try more than one page, a second kind of entity and a real document. |
| "The role and wiring are right; the emulator said so." | The emulator does not enforce permissions. Assert on the policy and click each write path live. |
| "It passes in the full run." | Run it alone. A test that needs another test first is broken. |
