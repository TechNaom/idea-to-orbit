---
name: launch
description: "Idea to Orbit stage 6. Deploy a product that passed its release gate: set the spending cap and alerts first, take a backup tag, deploy to scale-to-zero hosting in its own silo, smoke-test the live product and keep the rollback ready. Use after test-flight is approved, or when the owner asks to deploy or release a product."
---

# Launch: a budget-safe deploy

Goal: the product is live, costs no more than agreed, sleeps when idle, and can be rolled
back in one step.

## Inputs

The release commit, `docs/orbit/release.md` with a **go**, and `architecture.md`.
Test flight must be `approved` in `STATE.md`.

## Steps, in this order

Write `docs/orbit/deploy-plan.md` from `templates/deploy-plan.md` first, and show it to the
owner before running anything that creates resources or costs money.

1. **Budget guard first.** Before any resource exists: a monthly spending cap, alerts at 25,
   50, 80 and 100 percent plus a forecast alert, sent to the owner. Where the provider
   allows it, an action that stops the product's compute at 100 percent. Check the account's
   plan, credits and their expiry.
2. **Own silo.** The product gets its own keys, database or database project, quotas and
   alert channel. Nothing is shared with another product that could take it down.
3. **Secrets** go into the provider's secret store or the CI secrets, never into the
   repository. `.env.example` lists every one. In the enterprise profile they live only in
   the managed secret store, and the deploy reads them from there.
4. **Backup tag.** Tag the current production commit (`stable-<YYYY-MM-DD>`) before the
   deploy, so there is a known way back.
5. **Deploy** from CI, not from a laptop, so any machine can repeat it. Follow the
   **Promotion** setting: when it names stages (work branch, then staging, then prod after
   a manual approval), deploy and smoke-test each in turn, and never push straight to the
   release branch to skip one. Deploy where the PRD's N11 says it runs, with every data store,
   log and backup where N14 says the data may live. In a cloud, hosting
   scales to zero: serverless functions, scheduled triggers and managed services with free
   tiers (the enterprise profile keeps what its ADRs justify). Self-hosted, on the user's own
   machine, on a device or air-gapped, "deploy" means a signed release, an installer or an
   update the owner's users can apply, with the rollback being the previous release. Set concurrency limits and timeouts on everything.
   A change to a prompt, a model or an agent setting ships like code: through CI and
   the eval gate (the PRD's eval bars), never edited live. Where the product has enough users, send it to a
   canary (a small share of traffic) first, with the metric that rolls it back by itself when
   quality or cost per call gets worse than the release before.
6. **Smoke test** the live product: the main flow end to end, plus a health check. If it
   fails, roll back to the backup tag at once and tell the owner.
7. **Confirm delivery, not just success.** Check the product actually did its job (the
   message was sent, the post was published, the record was written), not only that the
   run was green.
8. Record the live URL, the version, the backup tag and the cost guard in `deploy-plan.md`.

Ask the owner before any step that spends money, needs a payment method, or changes a
product that is already live.

## Showing it before launch

A client often wants to try the product before it has a server. A temporary public link to a copy on your own
machine is enough, with these limits: made-up data only, in a separate database; a sign-in made for that person, with the password sent apart from
the link; no way from that copy to the real data or its keys; emails written to a file, not sent. Ask the owner before
opening it, say when it ends, and close it after.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "I'll set the budget cap after the first deploy." | The cap and alerts come before the first resource. Always. |
| "Deploy from my machine just this once." | Deploy from CI, so it can be repeated and rolled back. |
| "The deploy succeeded, so we're live." | Live means the smoke test passed on the real product and delivery was confirmed. |
| "No need for a backup tag, it's the first release." | Tag it. The first rollback target is the one you'll want most. |
| "Keep a small instance running so it's fast." | In a cloud, scale to zero unless the owner approves an always-on cost in writing. Elsewhere, follow N11 and N12. |
| "The client only wants a quick look; share the copy with the real data." | A public link shows made-up data. Real clients, prices and bank details wait for the real server. |
| "The demo held only made-up data when we made it." | People type real records into a demo while they try it. Compare its records with the real list each time before the link opens. Found one? Keep the link closed, delete nothing that a person typed, and open a fresh copy. |
| "Reuse the other product's keys, it's quicker." | One silo per product: its own keys, data, quotas and alerts. |
| "Making the repository private is one setting." | A visibility or access change breaks everything that reads it without a token, and changes cost (a private repository's CI spends metered minutes). Search every repository, workflow and script that reads it, give each reader its own least-privilege token, and cut CI to what the budget allows, before the switch. |
| "One more full CI run, it's only minutes." | An allowance shared by several products (CI minutes, a model plan, a database quota) lets one stop another. Count the runs planned against what is left and what the live products need. Test locally, and run the full pipeline once per finished change. |

## Gate

Exit list:
- [ ] Spending cap and alerts existed before the first resource.
- [ ] Backup tag taken and rollback command written down.
- [ ] Deployed from CI; the smoke test passes on the live product.
- [ ] Delivery confirmed, not just a green run.
- [ ] Nothing runs when idle, or an ADR says why it must.

Show the owner the live URL, the smoke test result, the cost guard and the rollback command,
and ask for approval. Record an explicit yes in `STATE.md` and say that **orbit** is next.
