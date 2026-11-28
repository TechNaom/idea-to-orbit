# Retire plan: <product or agent>

Switching something off is a change to a live product: it needs the owner's yes, a backup tag and
a check that it is really off. Kept in `docs/orbit/retire-<name>.md`.

| | |
|---|---|
| What retires | <the whole product / agent X / feature Y> |
| Why | <replaced by.., no users, too costly, risk> |
| Owner's yes | <date and their words> |
| Date | <when it goes off> |

## Before

- [ ] **Users** are told what changes and when, and where to go instead (or: no users, checked how).
- [ ] **Backup tag** `retired-<name>-<date>` on the last working commit, so it can come back.
- [ ] **Data:** for each store, kept (where, how long, who may read it), exported (to whom) or
  deleted (when, how proven). Personal data follows the product's privacy rules.

## Switch off, in this order

1. **Triggers:** stop every schedule, webhook, queue consumer and cron first, so nothing new starts.
2. **Running work:** let it finish or cancel it; nothing left half done.
3. **Keys and accounts:** revoke the API keys, tokens and service accounts it used; remove its
   secrets from the secret store and CI.
4. **Cost:** delete every paid resource (in a cloud, or scale it to zero), cancel paid licences and
   subscriptions, and power down any hardware the product owned; remove its budget alerts last.
5. **Code and docs:** archive or remove the code; mark its agent cards `retired` with the date;
   close its risks in `risks.md`; update `STATE.md`.

## After: prove it is off

- [ ] No run, request or log line from it for <a full schedule cycle>.
- [ ] The next bill shows no charge for it.
- [ ] Revoked keys fail when tried.
- [ ] A line in the `STATE.md` log and a row in `JOURNAL.md`.
