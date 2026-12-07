# Homebrew formula for the glintmail command alone (no app, so no Apple signature is needed).
# It lives in the tap erict16/homebrew-tap:  brew install erict16/tap/glintmail
# packaging/bump.py fills in url and sha256 from a release.
class Glintmail < Formula
  desc "Search, read and draft IMAP mail from the terminal, for you and AI agents"
  homepage "https://erict16.github.io/glintmail/"
  url "https://github.com/erict16/glintmail/archive/refs/tags/v0.16.0.tar.gz"
  sha256 "2881fe5afdb2328887597fabab5ea16b614ad59af754fc17803e18ec239bffda"
  license "MIT"

  livecheck do
    url :stable
    strategy :github_latest
  end

  depends_on "python@3.13"

  def install
    # one file and the standard library: nothing to build
    libexec.install "glintmail.py"
    (bin/"glintmail").write <<~SH
      #!/bin/sh
      exec "#{formula_opt_bin("python@3.13")}/python3.13" -I "#{libexec}/glintmail.py" "$@"
    SH
  end

  def caveats
    <<~EOS
      Sign in once: copy the example config from
        https://github.com/erict16/glintmail/blob/main/config.example.json
      to ~/.config/glintmail/config.json, or sign in with the Glintmail app
      (brew install --cask glintmail), which shares its config and index.
      If the app is installed with the cask, it already gives you `glintmail`.
      Guide: https://github.com/erict16/glintmail/blob/main/docs/command-line.md
    EOS
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/glintmail --version")
  end
end
