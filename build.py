#!/usr/bin/env python3
"""Build the answer books.

Reads the plain-text source files in source/uws and source/git and writes the
finished web pages into uws-answers/ and git-answers/, the two folders that go
up to the eeps web site.

    python3 build.py          build both books, then check links
    python3 build.py --check  only check links in the pages already built

Needs nothing but Python 3.8 or later. See README.md for the file format.
"""

import html
import os
import re
import shutil
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, 'templates')

BOOKS = [
    # source folder, output folder, file prefix
    ('source/uws', 'uws-answers', 'uws'),
    ('source/git', 'git-answers', 'git'),
]

EMAIL = 'answers@eeps.com'
BLOCK_TAGS = ('pre', 'table', 'ul', 'ol', 'blockquote', 'div', 'dl', 'figure',
              'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p')

problems = []  # warnings collected while building


def warn(msg):
    problems.append(msg)


# ---------------------------------------------------------------- reading

def read_header(lines):
    """Read 'key: value' lines at the top of a file. Returns (dict, rest)."""
    meta = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('#') or (not meta and not line.strip()):
            i += 1
            continue
        m = re.match(r'^([A-Za-z][\w-]*):\s*(.*)$', line)
        if not m or line.startswith('=='):
            break
        meta[m.group(1).lower()] = m.group(2).strip()
        i += 1
    return meta, lines[i:]


def split_blocks(lines, where):
    """Turn the lines of one section into a list of HTML blocks."""
    blocks = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        stripped = line.lstrip()
        # ``` fenced block: kept exactly as typed, in a fixed-width font
        if stripped.startswith('```'):
            body = []
            i += 1
            while i < n and not lines[i].lstrip().startswith('```'):
                body.append(lines[i])
                i += 1
            if i == n:
                warn(f'{where}: a ``` block is never closed')
            i += 1
            blocks.append('<pre>' + html.escape('\n'.join(body), quote=False) + '</pre>')
            continue
        # raw HTML block: runs until its closing tag, blank lines and all
        m = re.match(r'<(%s)\b' % '|'.join(BLOCK_TAGS), stripped, re.I)
        if m:
            tag = m.group(1).lower()
            body = []
            depth = 0
            while i < n:
                body.append(lines[i])
                depth += len(re.findall(r'<%s\b' % tag, lines[i], re.I))
                depth -= len(re.findall(r'</%s\s*>' % tag, lines[i], re.I))
                i += 1
                if depth <= 0:
                    break
            if depth > 0:
                warn(f'{where}: <{tag}> is never closed')
            block = '\n'.join(body).strip()
            if tag == 'table':
                block = '<div class="scroll">' + block + '</div>'
            blocks.append(block)
            continue
        if re.match(r'<hr\b', stripped, re.I):
            blocks.append(stripped.strip())
            i += 1
            continue
        # ordinary paragraph: runs until a blank line
        body = []
        while i < n and lines[i].strip():
            body.append(lines[i].strip())
            i += 1
        blocks.append('<p>' + '\n'.join(body) + '</p>')
    return blocks


def inline(text):
    """Expand shortcuts such as {{email: the eeps answer people}}."""
    def email(m):
        label = re.sub(r'\s+', ' ', m.group(1)).strip() or EMAIL
        return f'<a href="mailto:{EMAIL}">{label}</a>'
    return re.sub(r'\{\{\s*email\s*:?\s*(.*?)\}\}', email, text, flags=re.S)


def read_answer(path):
    with open(path, encoding='utf-8') as f:
        lines = f.read().splitlines()
    where = os.path.relpath(path, HERE)
    meta, rest = read_header(lines)
    for key in ('title', 'page'):
        if key not in meta:
            warn(f'{where}: missing "{key}:" line')
    try:
        meta['page'] = int(meta.get('page', '0'))
    except ValueError:
        warn(f'{where}: "page:" should be a number')
        meta['page'] = 0
    sections = []
    kind, buf = None, []
    for line in rest:
        m = re.match(r'^==\s*(note|answer)\s*==\s*$', line.strip(), re.I)
        if m:
            if buf and any(x.strip() for x in buf):
                sections.append((kind or 'note', split_blocks(buf, where)))
            kind, buf = m.group(1).lower(), []
        else:
            buf.append(line)
    if buf and any(x.strip() for x in buf):
        sections.append((kind or 'note', split_blocks(buf, where)))
    if not sections or sections[0][0] != 'note':
        # no opening note: make one from "from:" and "date:" if given
        who, when = meta.get('from'), meta.get('date')
        if who:
            intro = f'{who} sent in this solution' + (f' ({when})' if when else '') + ':'
            sections.insert(0, ('note', ['<p>' + html.escape(intro, quote=False) + '</p>']))
    meta['sections'] = sections
    name = os.path.splitext(os.path.basename(path))[0]
    meta['output'] = meta.get('output') or name + '.html'
    meta['source'] = where
    return meta


def read_contents(path):
    with open(path, encoding='utf-8') as f:
        lines = f.read().splitlines()
    meta, rest = read_header(lines)
    parts = []   # [ [part name, [ [section name, [(page, title, note)]] ]] ]
    for line in rest:
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        m = re.match(r'^part:\s*(.*)$', line, re.I)
        if m:
            parts.append([m.group(1), []])
            continue
        m = re.match(r'^section:\s*(.*)$', line, re.I)
        if m:
            if not parts:
                parts.append(['', []])
            parts[-1][1].append([m.group(1), []])
            continue
        bits = [b.strip() for b in line.split('|')]
        if bits[0].isdigit() and len(bits) >= 2 and parts and parts[-1][1]:
            parts[-1][1][-1][1].append((int(bits[0]), bits[1], bits[2] if len(bits) > 2 else ''))
        else:
            warn(f'{os.path.relpath(path, HERE)}: could not read line "{line}"')
    meta['parts'] = parts
    return meta


def link_pair(value):
    """'Label | href' -> (label, href)"""
    if not value:
        return None
    label, _, href = value.partition('|')
    return label.strip(), href.strip()


# ---------------------------------------------------------------- writing

def template(name):
    with open(os.path.join(TEMPLATES, name), encoding='utf-8') as f:
        return Template(f.read())


def esc(text):
    """Escape plain text for HTML but leave tags the author typed alone."""
    return text if '<' in text else html.escape(text, quote=False)


def strip_tags(text):
    return html.unescape(re.sub(r'<[^>]+>', '', text))


def write_page(path, text):
    # Write plain ASCII, with every other character as an HTML entity, so the
    # pages look right whatever character set the web server announces.
    data = text.encode('ascii', 'xmlcharrefreplace')
    old = None
    if os.path.exists(path):
        with open(path, 'rb') as f:
            old = f.read()
    if old != data:
        with open(path, 'wb') as f:
            f.write(data)


def nav_links(book):
    links = [f'<a href="AnswerIndex.html">All {html.escape(book["book"])} answers</a>']
    other = link_pair(book.get('other'))
    if other:
        links.append(f'<a href="{html.escape(other[1])}">{html.escape(other[0])} answers</a>')
    home = link_pair(book.get('home'))
    if home:
        links.append(f'<a href="{html.escape(home[1])}">{html.escape(home[0])}</a>')
    return '\n      '.join(links)


def render_answer(book, ans, prev_ans, next_ans):
    body = []
    for kind, blocks in ans['sections']:
        label = 'A note from Tim' if kind == 'note' else 'Student answer'
        body.append(f'<section class="{kind}" aria-label="{label}">\n'
                    + '\n\n'.join(inline(b) for b in blocks) + '\n</section>')
    def step(a, rel, arrow):
        if not a:
            return '<span></span>'
        return (f'<a rel="{rel}" href="{html.escape(a["output"])}">'
                f'{arrow}<span class="pn">p.&nbsp;{a["page"]}</span> {esc(a["title"])}</a>')
    return template('answer.html').safe_substitute(
        title=esc(ans['title']),
        plain_title=html.escape(strip_tags(ans['title'])),
        book=html.escape(book['book']),
        page=ans['page'],
        content='\n\n'.join(body),
        prev=step(prev_ans, 'prev', '<span aria-hidden="true">&larr; </span>'),
        next=step(next_ans, 'next', '<span aria-hidden="true">&rarr; </span>'),
        nav=nav_links(book),
        email=EMAIL,
    )


EMPTY_MARK = '<meta name="generator" content="answerbooks: no answer yet">'


def empty_page_name(prefix, page, title):
    """'A & P Graph' on page 60 -> uws.060.APGraph.html"""
    words = re.findall(r'[A-Za-z0-9]+', strip_tags(title).replace("’", '').replace("'", ''))
    slug = ''.join(w[:1].upper() + w[1:] for w in words) or 'Problem'
    return f'{prefix}.{page:03d}.{slug}.html'


def render_empty(book, page, title):
    body = template('no-answer.html').safe_substitute(email=EMAIL)
    text = template('answer.html').safe_substitute(
        title=esc(title),
        plain_title=html.escape(strip_tags(title)),
        book=html.escape(book['book']),
        page=page,
        content=body.strip(),
        prev='<span></span>',
        next='<span></span>',
        nav=nav_links(book),
        email=EMAIL,
    )
    text = re.sub(r'\s*<nav class="step".*?</nav>', '', text, flags=re.S)
    return text.replace('<head>', '<head>\n  ' + EMPTY_MARK, 1)


def render_index(book, answers, empty=None):
    empty = empty or {}
    by_page = {}
    for a in answers:
        by_page.setdefault(a['page'], []).append(a)
    listed = set()
    out = []
    for part, sections in book['parts']:
        if part:
            out.append(f'<h2 class="part">{esc(part)}</h2>')
        out.append('<div class="sections">')
        for name, entries in sections:
            out.append(f'<section class="chapter">\n  <h3>{esc(name)}</h3>')
            if not entries:
                out.append('  <p class="empty">No answers yet.</p>')
            else:
                out.append('  <ul>')
                for page, title, note in entries:
                    found = by_page.get(page, [])
                    note_html = f' <span class="aside">{esc(note)}</span>' if note else ''
                    if found:
                        listed.add(page)
                        first = found[0]
                        extras = ''.join(
                            f' <a class="more" href="{html.escape(a["output"])}" '
                            f'title="Another answer to {html.escape(strip_tags(title))}">+{k}</a>'
                            for k, a in enumerate(found[1:], start=2))
                        new = ' <span class="new">new</span>' if any(
                            a.get('new', '').lower() in ('yes', 'y', 'true') for a in found) else ''
                        out.append(f'    <li class="answered"><span class="pg">{page}</span> '
                                   f'<a href="{html.escape(first["output"])}">{esc(title)}</a>'
                                   f'{extras}{new}{note_html}</li>')
                    elif page in empty:
                        out.append(f'    <li><span class="pg">{page}</span> '
                                   f'<a class="open" href="{html.escape(empty[page])}">{esc(title)}</a>{note_html}</li>')
                    else:
                        out.append(f'    <li><span class="pg">{page}</span> '
                                   f'<span class="title">{esc(title)}</span>{note_html}</li>')
                out.append('  </ul>')
            out.append('</section>')
        out.append('</div>')
    for a in answers:
        if a['page'] not in listed:
            warn(f'{a["source"]}: page {a["page"]} is not in contents.txt, so the index does not link it')
    other = link_pair(book.get('other'))
    home = link_pair(book.get('home'))
    cross = []
    if other:
        cross.append(f'<a href="{html.escape(other[1])}">{html.escape(other[0])}</a>')
    if home:
        cross.append(f'<a href="{html.escape(home[1])}">{html.escape(home[0])}</a>')
    answered = len({a['page'] for a in answers})
    total = sum(len(e) for _, secs in book['parts'] for _, e in secs)
    return template('index.html').safe_substitute(
        heading=esc(book.get('heading', book['book'])),
        plain_heading=html.escape(strip_tags(book.get('heading', book['book']))),
        book=html.escape(book['book']),
        intro=book.get('intro', ''),
        cross=' &middot; '.join(cross),
        count=f'{answered} of the {total} problems listed here have student answers so far.',
        content='\n'.join(out),
        email=EMAIL,
    )


def build():
    for src, dst, prefix in BOOKS:
        src_dir = os.path.join(HERE, src)
        out_dir = os.path.join(HERE, dst)
        book = read_contents(os.path.join(src_dir, 'contents.txt'))
        answers = [read_answer(os.path.join(src_dir, f))
                   for f in sorted(os.listdir(src_dir))
                   if f.endswith('.txt') and f != 'contents.txt']
        answers.sort(key=lambda a: (a['page'], a['output']))
        outputs = [a['output'] for a in answers]
        for name in set(outputs):
            if outputs.count(name) > 1:
                warn(f'{src}: two answers would both be written to {name}')
        written = set(outputs)
        for i, a in enumerate(answers):
            prev_ans = answers[i - 1] if i > 0 else None
            next_ans = answers[i + 1] if i + 1 < len(answers) else None
            write_page(os.path.join(out_dir, a['output']), render_answer(book, a, prev_ans, next_ans))
        # a page for every problem nobody has answered yet, if contents.txt asks for them
        empty = {}
        if book.get('empty-pages', '').lower() in ('yes', 'y', 'true'):
            answered = {a['page'] for a in answers}
            for _, sections in book['parts']:
                for _, entries in sections:
                    for page, title, _note in entries:
                        if page in answered or page in empty:
                            continue
                        name = empty_page_name(prefix, page, title)
                        if name in written:
                            warn(f'{src}: the page for unanswered p.{page} would overwrite {name}')
                            continue
                        empty[page] = name
                        written.add(name)
                        write_page(os.path.join(out_dir, name), render_empty(book, page, title))
        # remove pages for problems that now have an answer (or left contents.txt)
        for name in os.listdir(out_dir):
            if name.endswith('.html') and name not in written and name != 'AnswerIndex.html':
                path = os.path.join(out_dir, name)
                with open(path, encoding='ascii', errors='replace') as f:
                    if EMPTY_MARK in f.read(400):
                        os.remove(path)
        write_page(os.path.join(out_dir, 'AnswerIndex.html'), render_index(book, answers, empty))
        os.makedirs(os.path.join(out_dir, 'css'), exist_ok=True)
        shutil.copyfile(os.path.join(TEMPLATES, 'answerbook.css'),
                        os.path.join(out_dir, 'css', 'answerbook.css'))
        extra = f', {len(empty)} pages for unanswered problems' if empty else ''
        print(f'{dst}: {len(answers)} answer pages{extra} and AnswerIndex.html')


# ---------------------------------------------------------------- checking

def check():
    """Check that every local link and picture in the built pages exists.

    Links that climb out of the book's folder (../../..) point at the rest
    of the eeps site, which is not in this repository, so they are skipped.
    """
    for _, dst, prefix in BOOKS:
        out_dir = os.path.join(HERE, dst)
        for name in sorted(os.listdir(out_dir)):
            if not name.endswith('.html'):
                continue
            with open(os.path.join(out_dir, name), encoding='ascii', errors='replace') as f:
                text = f.read()
            anchors = set(re.findall(r'\b(?:id|name)="([^"]*)"', text))
            for ref in re.findall(r'\b(?:href|src)="([^"]*)"', text):
                ref = html.unescape(ref)
                if re.match(r'^[a-z]+:', ref, re.I):
                    continue
                if ref.startswith('#'):
                    if ref[1:] and ref[1:] not in anchors:
                        warn(f'{dst}/{name}: no anchor for link {ref}')
                    continue
                target = ref.split('#')[0].split('?')[0]
                if not target or target.startswith('../'):
                    continue
                if not os.path.exists(os.path.join(out_dir, target)):
                    warn(f'{dst}/{name}: missing file {target}')
                else:
                    # the web server cares about upper and lower case even if a Mac doesn't
                    folder = out_dir
                    for piece in target.split('/'):
                        if piece not in os.listdir(folder):
                            warn(f'{dst}/{name}: {target} differs in upper/lower case from the file on disk')
                            break
                        folder = os.path.join(folder, piece)


def main():
    if '--check' not in sys.argv:
        build()
    check()
    if problems:
        print(f'\n{len(problems)} thing(s) to look at:')
        for p in problems:
            print('  - ' + p)
        sys.exit(1)
    print('All links and pictures check out.')


if __name__ == '__main__':
    main()
