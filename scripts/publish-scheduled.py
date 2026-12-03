#!/usr/bin/env python3
"""Publish scheduled Stay Santa Rosa blog posts whose date has arrived.

Each queued post lives in _scheduled/ as two files:
  <slug>.html  the finished article page
  <slug>.json  {"publish": "YYYY-MM-DD", "title", "tag", "excerpt", "date_label",
                "img", "srcset", "alt"}

For every post with publish <= today (America/Los_Angeles) this script:
  1. moves the page to the site root,
  2. adds a row to the top of the blog index (blog.html),
  3. adds a card to the front of the homepage journal grid (index.html),
     keeping the grid at three cards,
  4. re-runs scripts/build-seo.py (JSON-LD, sitemap, llms.txt).

Run by .github/workflows/publish-scheduled.yml every morning. Safe to run by hand:
  python3 scripts/publish-scheduled.py            # publish what is due
  python3 scripts/publish-scheduled.py --dry-run  # list what is due
"""
import datetime, glob, json, os, re, subprocess, sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
QUEUE = '_scheduled'
TODAY = datetime.datetime.now(ZoneInfo('America/Los_Angeles')).date()
if '--date' in sys.argv:  # testing: pretend today is YYYY-MM-DD
    TODAY = datetime.date.fromisoformat(sys.argv[sys.argv.index('--date') + 1])
DRY = '--dry-run' in sys.argv


def next_key(s, prefix):
    nums = [int(n) for n in re.findall(r'data-cms="%s-(\d+)"' % prefix, s)]
    return '%s-%d' % (prefix, (max(nums) if nums else 0) + 1)


def add_blog_row(m, slug):
    s = open('blog.html', encoding='utf-8').read()
    if 'href="/%s"' % slug in s:
        return
    row = (
        '        <a class="post-row" href="/%s">\n'
        '          <div class="post-row__media">\n'
        '            <img src="%s" srcset="%s" sizes="(max-width: 800px) 100vw, 1200px" alt="%s" loading="lazy" decoding="async" />\n'
        '          </div>\n'
        '          <div class="post-row__meta">\n'
        '            <div data-cms="%s" class="post-row__tag">%s</div>\n'
        '            <h2 class="post-row__title">%s</h2>\n'
        '            <div class="post-row__date">%s</div>\n'
        '          </div>\n'
        '        </a>\n\n'
    ) % (slug, m['img'], m['srcset'], m['alt'], next_key(s, 'label'), m['tag'], m['title'], m['date_label'])
    anchor = '<div class="blog-index-grid">\n\n'
    if anchor not in s:
        anchor = '<div class="blog-index-grid">\n'
    s = s.replace(anchor, anchor + row, 1)
    open('blog.html', 'w', encoding='utf-8').write(s)


def add_home_card(m, slug):
    s = open('index.html', encoding='utf-8').read()
    if 'class="blog-card" href="/%s"' % slug in s:
        return
    card = (
        '        <a class="blog-card" href="/%s">\n'
        '          <div class="blog-card-img" role="img" aria-label="%s" data-bg="%s"></div>\n'
        '          <div class="blog-card-body">\n'
        '            <div data-cms="%s" class="blog-card-tag">%s</div>\n'
        '            <h3 class="blog-card-title">%s</h3>\n'
        '            <p data-cms="%s" class="blog-card-excerpt">%s</p>\n'
        '            <span class="blog-card-link">Read the story &rarr;</span>\n'
        '          </div>\n'
        '        </a>\n'
    ) % (slug, m['alt'], m.get('card_img', m['img']), next_key(s, 'label'), m['tag'], m['title'],
         next_key(s, 'text'), m['excerpt'])
    anchor = '<div class="blog-grid">\n'
    start = s.index(anchor) + len(anchor)
    s = s[:start] + card + s[start:]
    # keep the homepage grid at three cards: drop the fourth
    cards = list(re.finditer(r'        <a class="blog-card" href="[^"]*">.*?</a>\n', s[start:], re.S))
    if len(cards) > 3:
        c = cards[3]
        between = s[start + cards[2].end(): start + c.start()]
        if '</div>' not in between:  # fourth card is still inside the grid
            s = s[:start + c.start()] + s[start + c.end():]
    open('index.html', 'w', encoding='utf-8').write(s)


due = []
for jf in sorted(glob.glob(os.path.join(QUEUE, '*.json'))):
    m = json.load(open(jf, encoding='utf-8'))
    if datetime.date.fromisoformat(m['publish']) <= TODAY:
        due.append((m['publish'], jf, m))
due.sort()

if not due:
    print('Nothing due on', TODAY)
    sys.exit(0)

for publish, jf, m in due:
    slug = os.path.basename(jf)[:-5]
    print('Publishing', slug, '(scheduled', publish + ')')
    if DRY:
        continue
    os.replace(os.path.join(QUEUE, slug + '.html'), slug + '.html')
    add_blog_row(m, slug)
    add_home_card(m, slug)
    os.remove(jf)

if not DRY:
    subprocess.run([sys.executable, 'scripts/build-seo.py'], check=True, stdout=subprocess.DEVNULL)
    print('Rebuilt SEO, sitemap and llms.txt')
