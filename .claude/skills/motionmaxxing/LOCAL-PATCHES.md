# Local changes to motionmaxxing

Copied from github.com/Tejashmakwana/motionmaxxing (Apache-2.0) without `docs/`
(README images) and `install.sh`.

- `scripts/_cdp.mjs`: adds `--no-sandbox` when running as root, because Chrome
  refuses to start as root in cloud containers without it.
- Chrome is found through `CHROME_PATH`, set in `.claude/settings.json` to the
  container's Playwright Chromium; on a Mac the installed Chrome is used instead.
