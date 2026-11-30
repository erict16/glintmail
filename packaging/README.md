# Packaging

Files for installing Ragdoll Mail with a package manager. Nothing here is published by itself.

After each release, once the build has put both files on it:

```bash
python3 packaging/bump.py
```

This points the cask, the formula and the winget files at the version in `pyproject.toml`. It takes each file's
SHA-256 from the GitHub API (every release file has a digest there) and only downloads a file when no digest is given.

## Homebrew (Mac)

The tap is the public repo [erict16/homebrew-tap](https://github.com/erict16/homebrew-tap). After each
release, run `bump.py` and copy `homebrew/Casks/ragdoll-mail.rb` into its `Casks/` folder. People install with
(Homebrew asks once to trust a tap that is not its own):

```bash
brew tap erict16/tap
brew trust erict16/tap
brew install --cask ragdoll-mail
```

This also gives them the `ragdoll` command.

The tap also has a formula, `homebrew/Formula/ragdoll.rb`, for the command alone: `brew install ragdoll`
after the same tap and trust lines. It installs `ragdoll.py` on Homebrew's Python, so there is no app and
no Apple signature is needed. After each release, copy it into the tap's `Formula/` folder as well.
A Homebrew install updates with `brew upgrade ragdoll`, not `ragdoll update`.

The main Homebrew list (homebrew/cask) needs an app
that Apple has notarized and a better-known repo, so the tap comes first.

## winget (Windows)

Copy the three files in `winget/` to `manifests/e/erict16/RagdollMail/<version>/` in a fork of
`microsoft/winget-pkgs`, check them with `winget validate`, and open a pull request.
People then install with `winget install erict16.RagdollMail`.
From 0.12.1 winget installs the setup.exe (`InstallerType: inno`, for the current user), which also makes
the `ragdoll` command.

## The Windows setup.exe

`packaging/windows/`: the Inno Setup script (`ragdoll-mail.iss`), its Chinese words (`zh-Hans.isl`), the
pictures in the app's look (`make_installer_art.py`, made in the build) and the pinned Inno Setup version
(`installer.json`, with its SHA-256). The build makes `ragdoll-mail-windows-x64-setup.exe` for each release;
the app updates itself with it. The zip stays beside it for a release or two.

The setup is not signed yet, so Windows SmartScreen asks once ("More info", then "Run anyway"), as the zip
does. Free signing for open source exists (SignPath Foundation, Azure Trusted Signing): a separate decision.

## PyPI (the command line only)

The name `ragdoll-mail` is free on PyPI. One time:

1. On pypi.org, add a trusted publisher: repo `erict16/ragdoll-mail`, workflow `build.yml`,
   environment `pypi`.
2. In the GitHub repo settings, add the variable `PYPI` with the value `on`
   (the `pypi` environment already exists).

From the next tag on, the build workflow also publishes to PyPI, with `packaging/pypi.md` as the project page. People then install with
`pipx install ragdoll-mail`. A pip install updates with pipx or pip, not `ragdoll update`.
