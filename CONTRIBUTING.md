# Contributing to glintmail

Thank you for helping. Bug reports, mail servers that behave oddly, translations and pull requests are all welcome.

## Report a problem

Open an [issue](https://github.com/erict16/glintmail/issues/new/choose). Give the version (`glintmail --version`), your system and your mail server. Remove addresses and mail text you do not want to share.

## Change the code

1. Fork and clone the repository.
2. Run the tests. They are offline and need no mail account:
   ```
   python -m unittest discover -s tests
   ```
3. Try the app without an account: `python glintmail.py app --demo`.
4. Keep `glintmail.py` on the Python standard library. The desktop app may use `pywebview`.
5. Add or change a test for what you fixed, then open a pull request that says what changed and why.

## Translate the app

The app strings are in `app/i18n.js`. Add a `LANGS["xx"]` block like the others and its name to `LANG_NAMES`, then open a pull request. A missing key falls back to English, so a partial translation is fine.

## Rules that do not change

- Nothing is sent without a person saying yes. `send`, `trash` and `delete-draft` keep `--yes`.
- The password never goes into a file or the output.
- Mail stays on the user's computer and their own mail server.

## Desktop UI

The Mac and Windows builds both package the checked-in files in `app/`.
Edit Svelte components in `frontend/src/` and run `npm ci && npm run build`
inside `frontend/` with Node 22.12+ to type-check and regenerate `app/components.js`.
Include that file with your change. The Python CLI and desktop users need no Node installation.

Keep the existing CSS and animation host in charge of layout and transitions.
Each mounted component owns only its target's children. Dispose it after the
host is removed, including in hidden windows where animation frames can pause.
Never pass mail HTML to a component as raw markup. It belongs in the sandboxed reader.
