"""Regression tests for v0.19.2 fixes:
- #221: Drafts list updates in place on autosave/manual save without fold/grow bounce, preserves .on highlight,
  and never ghost-folds an in-place changed row.
- #224: Compose Cc and Bcc rows collapse back when empty (on blur, Escape, or close button).
- #218: Empty reading pane drops 'No mail selected' and renders the monochrome paper-plane & flight-trail backdrop.
"""
import os, re, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class DraftsNoJump221(unittest.TestCase):
    def test_note_draft_saved_and_in_place_replacement(self):
        js = read("app", "app.js")
        # module-level helper & maps exist outside renderRows
        self.assertLess(js.index("function noteDraftSaved("), js.index("function renderRows()"))
        self.assertIn("noteDraftSaved(st.replace, r.id);", js)
        self.assertIn("if (x.replaces) noteDraftSaved(x.replaces, x.id);", js)
        # renderRows removes matched old nodes synchronously instead of leaving them in `old` -> `gone` -> foldRows
        rr = js[js.index("function renderRows()"):js.index("const rowTpl =")]
        self.assertIn("old.delete(matchKey);", rr)
        self.assertIn("replaced.push(n);", rr)
        self.assertIn("const drop = [...replaced,", rr)
        self.assertIn("!quietAdded.delete(n.dataset.id)", rr)

    def test_draft_alias_chain_and_in_place_diff_in_node(self):
        """Execute noteDraftSaved and the renderRows diff logic in Node to verify chained saves and no ghost fold."""
        try:
            subprocess.run(["node", "--version"], capture_output=True, check=True)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("no node")
        js = read("app", "app.js")
        start = js.index("const draftAlias = new Map();")
        end = js.index("function renderRows()")
        helper_src = js[start:end]
        script = f"""
const S = {{ sel: "drafts:1", focus: "drafts:1", multi: new Set(["drafts:1"]) }};
{helper_src}

// 1. Chained saves before renderRows runs: drafts:1 -> drafts:2 -> drafts:3
noteDraftSaved("drafts:1", "drafts:2");
noteDraftSaved("drafts:2", "drafts:3");
if (S.sel !== "drafts:3") throw new Error("sel not updated: " + S.sel);
if (S.focus !== "drafts:3") throw new Error("focus not updated: " + S.focus);
if (!S.multi.has("drafts:3") || S.multi.has("drafts:1")) throw new Error("multi not updated");
if (draftAlias.get("drafts:3") !== "drafts:1") throw new Error("chain root lost: " + draftAlias.get("drafts:3"));
if (draftAlias.has("drafts:2")) throw new Error("intermediate alias leaked");

// 2. Simulate renderRows matching drafts:3 back to old DOM node drafts:1
const old = new Map([["drafts:1", {{ id: "drafts:1", _h: "old" }}], ["drafts:9", {{ id: "drafts:9", _h: "keep" }}]]);
const replaced = [], added = [], changed = [];
for (const r of [{{ id: "drafts:3", h: "new" }}, {{ id: "drafts:9", h: "changed-same-id" }}]) {{
  const alias = draftAlias.get(r.id);
  const matchKey = old.has(r.id) ? r.id : (alias && old.has(alias) ? alias : null);
  const n = matchKey ? old.get(matchKey) : null;
  if (alias) draftAlias.delete(r.id);
  if (n && matchKey === r.id && n._h === r.h) {{ old.delete(r.id); continue; }}
  if (n) {{ old.delete(matchKey); replaced.push(n); changed.push(r.id); }}
  else added.push(r.id);
}}
if (old.size !== 0) throw new Error("ghost nodes left in gone: " + [...old.keys()]);
if (added.length !== 0) throw new Error("draft treated as added: " + added);
if (replaced.length !== 2) throw new Error("expected 2 in-place replacements, got " + replaced.length);

// 3. Brand-new draft first autosave goes into quietAdded
noteDraftSaved(null, "drafts:10");
if (!quietAdded.has("drafts:10")) throw new Error("new draft missing from quietAdded");
if (!quietAdded.delete("drafts:10") || quietAdded.has("drafts:10")) throw new Error("quietAdded not consumed");
console.log("OK");
"""
        r = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(r.stdout.strip(), "OK")


class ComposeCcBccCollapse224(unittest.TestCase):
    def test_empty_cc_bcc_collapsible(self):
        js = read("app", "app.js")
        af = js[js.index("function addrField("):js.index("function rerenderFields()")]
        self.assertIn("const collapseEmpty =", af)
        self.assertIn("c.showCc = false;", af)
        self.assertIn("c.showBcc = false;", af)
        self.assertIn("if (f.isConnected && !f.contains(document.activeElement)) collapseEmpty();", af)
        self.assertIn('cls: "tiny field-close"', af)


class EmptyPaneBackdrop218(unittest.TestCase):
    def test_syntax_and_monochrome_backdrop(self):
        js = read("app", "app.js")
        css = read("app", "style.css")
        self.assertNotIn("we-words", js)
        self.assertNotIn(".we-words", css)
        self.assertIn(".we-backdrop", css)
        self.assertIn(':root[data-theme="dark"] .we-backdrop', css)
        # app.js parses cleanly as an ES module
        try:
            subprocess.run(["node", "--check", os.path.join(ROOT, "app", "app.js")], capture_output=True, check=True)
        except FileNotFoundError:
            self.skipTest("no node")


if __name__ == "__main__":
    unittest.main()
