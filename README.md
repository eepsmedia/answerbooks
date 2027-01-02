# answerbooks

Student answers to problems in *United We Solve* and *Get It Together*.

Readers send in their solutions, and Tim posts them with his comments. The
answers are the students' own and are not guaranteed to be right: the point is
to think about them, not to trust an authority.

## How the repository is laid out

| Folder | What it holds |
| --- | --- |
| `source/uws/`, `source/git/` | **The words.** One small text file per answer, plus `contents.txt`, the book's list of sections and problems. Edit these. |
| `templates/` | **The look.** The page layouts and the one stylesheet both books share. |
| `build.py` | Turns the source files into web pages. |
| `uws-answers/`, `git-answers/` | **The finished site.** These are what go up to eeps.com (`products/uws_stuff/answerbook` and `products/git_stuff/answerbook`). Don't edit the `.html` files here by hand; the next build replaces them. Pictures, PDFs and Fathom files live here too and are left alone. |

## Building

You need Python 3.8 or later and nothing else. From the top of the repository:

```
python3 build.py
```

It rewrites every answer page and both `AnswerIndex.html` files, copies the
stylesheet into each book's `css/` folder, and then checks that every link and
picture on the pages points at a file that exists (upper and lower case
included, since the web server cares). Anything that needs a look is listed at
the end. `python3 build.py --check` runs only the check.

Page names never change (`uws.090.Lemonade.html` and so on), so old links keep
working. Links that climb out of the book's folder, like `../../../pdfs/RatsAndMice_Zornes.pdf`,
point at the rest of the eeps site and are not checked.

## Adding an answer

1. Make a new file in `source/uws/` or `source/git/`. Name it the way the pages
   are named, with `.txt` in place of `.html`: book, page number with three
   digits, a short name. For example `source/uws/uws.092.CDROM.txt` becomes
   `uws-answers/uws.092.CDROM.html`. A second answer to the same problem just
   needs a different short name, like `uws.090.Lemonade2.txt`.
2. Fill it in like this:

~~~~
title: CD-ROM
page: 92
from: A seventh-grade class in Albany, Oregon
date: March 2027
new: yes

== answer ==

Here is the student's answer. Blank lines separate paragraphs.

You can use HTML inside a paragraph: <b>bold</b>, <i>italics</i>,
<a href="https://example.com">links</a>, <img src="Images/CDROM.jpg" alt="their drawing">.

```
Anything between lines of three backticks
keeps its spacing exactly,   like this
table:   1   2   3
```

== note ==

Your comments go in a note. Readers, did they get it right?
~~~~

3. Run `python3 build.py`.

What the lines at the top mean:

- `title:` and `page:` are required. The page number is how the index finds
  the answer: it links the problem in `contents.txt` with the same page.
- `from:` and `date:` are optional. If the file doesn't start with a note, the
  build writes one from them: "A seventh-grade class in Albany, Oregon sent in
  this solution (March 2027):". Start with your own `== note ==` to say
  something else.
- `new: yes` puts a small "new" badge beside the problem in the index. Delete
  the line when it's no longer new.

In the body, `== note ==` starts one of your comments (white on dark blue) and
`== answer ==` starts student work (typewriter text on a light card). Use as
many as you like, in any order. A few more things that work:

- Raw HTML blocks: a block that starts with `<pre>`, `<table>`, `<ul>`, `<ol>`,
  `<blockquote>`, `<div>`, or a heading runs until its closing tag, blank lines
  and all. Tables get a sideways scroll on narrow phones.
- `<br>` forces a line break inside a paragraph (handy for "Sincerely,<br>").
- `{{email: the eeps answer people}}` becomes a link to answers@eeps.com.
- Put pictures in the book's `Images/` folder and refer to them as
  `Images/name.jpg`.

Every problem in `contents.txt` that has no answer gets its own page inviting
readers to send one (the book's `contents.txt` turns this on with
`empty-pages: yes`; the wording is in `templates/no-answer.html`). When you add
the first answer to a problem, give the file the same name as that page (for
`uws-answers/uws.044.Brackets.html`, use `source/uws/uws.044.Brackets.txt`) so
the link stays the same. The build replaces the invitation with the answer.

If a problem isn't in `contents.txt` yet, add a line for it in the right
section (`page | title`). The build warns you about any answer whose page isn't
listed.

## Changing the look

Edit `templates/answer.html`, `templates/index.html` or
`templates/answerbook.css`, then build. Every page picks up the change.

## Publishing

After building, upload the contents of `uws-answers/` and `git-answers/` to
their folders on the web site. The `source/`, `templates/` and `build.py`
files don't need to go up.
