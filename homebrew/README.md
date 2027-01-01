# Offscreen Worlds homebrew catalog

Use this URL in 5etools Manage Homebrew → Get Homebrew gear → Homebrew Repository URL:

`https://raw.githubusercontent.com/sefjoe/one-shots-5etools/refs/heads/main/homebrew/`

Click **Get Homebrew** to browse the current adventures. Existing installation URLs are not changed; don't re-add an already loaded source. **Update All** refreshes your existing loaded documents. New installations from this catalog receive the catalog distribution URLs.

The source of truth is the eight live adventure files listed in `sources.json`. The `adventure/` files, `_generated/` indexes and `manifest.json` are machine-generated distribution copies. Do not edit them directly. Source identifiers and adventure identifiers remain exactly the same. The deliberately private Josric Designer's Notes are omitted from the catalog while the original gameplay remains intact; preserve the private companion separately. Historical GitHub paths and all image URLs remain intact.

To add a new adventure, add its canonical path/URL to `sources.json`, with the source identifier and a stable browse title, then run `python3 homebrew/sync.py` from the repo checkout. The script checks source identity, adventure IDs and matching data before regenerating any files. It does not edit original adventure files.
