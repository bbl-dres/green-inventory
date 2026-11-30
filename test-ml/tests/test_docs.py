"""The documents: every relative link and every #anchor in the Markdown files of this
folder leads somewhere.  Anchors follow GitHub's rule for headings: lower case,
punctuation dropped, spaces to hyphens, a number appended to a heading that repeats."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIPPED = {'cache', '.pytest_cache'}
LINK = re.compile(r'\]\(\s*<?([^)\s>]+)')                 # the target of [text](target)


def _lines(path: Path):
    """The lines of a document outside its code blocks."""
    fenced = False
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.lstrip().startswith(('```', '~~~')):
            fenced = not fenced
        elif not fenced:
            yield line


def _anchors(path: Path) -> set:
    seen, out = {}, set()
    for line in _lines(path):
        heading = re.match(r'#{1,6}\s+(.*)', line)
        if heading:
            text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', heading.group(1))        # a link: its text
            slug = re.sub(r'[^\w\- ]', '', text.strip().lower()).replace(' ', '-')
            out.add(f'{slug}-{seen[slug]}' if slug in seen else slug)
            seen[slug] = seen.get(slug, 0) + 1
    return out


def test_every_relative_link_and_anchor_in_the_documents_resolves():
    broken = []
    for doc in sorted(p for p in ROOT.rglob('*.md') if not SKIPPED & set(p.relative_to(ROOT).parts)):
        for line in _lines(doc):
            for target in LINK.findall(re.sub(r'`[^`]*`', '', line)):               # inline code is no link
                if re.match(r'[a-z][a-z0-9+.-]*:', target):                         # http:, https:, mailto:
                    continue
                file, _, anchor = target.partition('#')
                dest = (doc.parent / file).resolve() if file else doc
                if not dest.exists() or (anchor and dest.suffix == '.md' and anchor not in _anchors(dest)):
                    broken.append(f'{doc.relative_to(ROOT).as_posix()}: {target}')
    assert not broken, '\n'.join(broken)
