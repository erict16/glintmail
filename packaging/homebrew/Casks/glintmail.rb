# Homebrew cask for Glintmail. It lives in the tap erict16/homebrew-tap:
#   brew install --cask erict16/tap/glintmail
# packaging/bump.py fills in version and sha256 from a release.
cask "glintmail" do
  version "0.15.0"
  sha256 "00e5cb7189807b0098a7c6765b0a7d07d91354ca48418ac4178851b4f62e7897"

  url "https://github.com/erict16/glintmail/releases/download/v#{version}/glintmail-mac.dmg"
  name "Glintmail"
  desc "Mail app with instant local search for IMAP mailboxes and a command-line tool"
  homepage "https://erict16.github.io/glintmail/"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on :macos

  app "Glintmail.app"
  # the app's own program is also the command line: glintmail cli ...
  binary "#{staged_path}/glintmail.sh", target: "glintmail"

  preflight_steps do
    write_file "glintmail.sh", <<~EOS, base: :staged_path
      #!/bin/sh
      for dir in /Applications "$HOME/Applications"; do
        app="$dir/Glintmail.app/Contents/MacOS/glintmail"
        [ -x "$app" ] && exec "$app" cli "$@"
      done
      echo "glintmail: Glintmail.app is not in /Applications" >&2
      exit 1
    EOS
    set_permissions "glintmail.sh", "0755", base: :staged_path
  end

  zap trash: [
    "~/.config/glintmail",
    "~/.local/share/glintmail",
  ]

  caveats <<~EOS
    Glintmail is not signed by Apple yet. The first time macOS says it
    could not check the app, open System Settings > Privacy & Security and
    press Open Anyway.
  EOS
end
