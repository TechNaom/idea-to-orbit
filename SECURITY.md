# Security

Idea to Orbit is Markdown skills and agent files, a few Python helpers, four bash hooks and install
scripts. The hooks read the command or the session they are given, block commands that are hard to
undo, and write only short, redacted lines under `docs/orbit/` in your product. The install scripts
add the skills, the agent files and the `/orbit` command to your Claude config folder and the hooks
to its `settings.json`; uninstalling removes only those.

## Reporting a problem

If you find a way the hook, the install scripts or a skill could leak data, run something
unexpected, or weaken a product's security, do not open a public issue. Use GitHub's
**Report a vulnerability** on the Security tab of this repository. We aim to answer within
seven days.

Please include what you ran, what happened, and the version (`.claude-plugin/plugin.json`).

## Supported versions

The latest release on `main` gets fixes.
