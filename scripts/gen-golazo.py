"""Build the GOLAZO docs (golazo/) from the 4casters docs.

Run from the repo root:  python3 scripts/gen-golazo.py
Exit code 0 = built and clean, 1 = a step no longer applies or a 4casters name leaked.

golazo/ is a second Mintlify site (its own docs.json) with the same pages under the
GOLAZO name, in the three languages golazo44.com offers: pt-BR (default), es, en.
Never edit golazo/pages, golazo/es, golazo/en, golazo/snippets, golazo/api-reference
or golazo/docs.json by hand: fix the 4casters page (or golazo-src/blocks) and rerun.
Hand-kept: golazo/images (analysis/golazo-docs-rig/shoot.mjs), golazo/logo, golazo/favicon.svg.
"""
import json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'golazo')
BLOCKS = os.path.join(ROOT, 'golazo-src', 'blocks')

# language -> (folder in this repo, folder in golazo/). pt-BR is GOLAZO's default language.
LANGS = {'pt-BR': ('pt-BR/', ''), 'es': ('es/', 'es/'), 'en': ('', 'en/')}

# API hosts. GOLAZO has none of its own yet, so the examples keep the shared ones.
# When api.golazo44.com etc. exist, change the right-hand side here and rerun.
HOSTS = {
    'api.4casters.io': 'api.4casters.io',
    'streaming-api.4casters.io': 'streaming-api.4casters.io',
    'orders-api.4casters.io': 'orders-api.4casters.io',
    'socket-api.4casters.io': 'socket-api.4casters.io',
    'price-feed.4casters.io': 'price-feed.4casters.io',
}
SITE, DOCS, EMAIL = 'golazo44.com', 'docs.golazo44.com', 'hello@golazo44.com'
DROP_PAGES = {'pages/guide/telegram'}   # the bot is 4casters' own (@castersTrade_bot)

problems = []


def brand(text):
    keep = {}
    for i, (src, dst) in enumerate(sorted(HOSTS.items(), key=lambda kv: -len(kv[0]))):
        token = '\x00H%d\x00' % i
        keep[token] = dst
        text = text.replace(src, token)
    text = text.replace('docs.4casters.io', DOCS).replace('hello@4casters.io', EMAIL)
    text = text.replace('4casters.io', SITE)
    text = re.sub(r'4[Cc]asters', 'GOLAZO', text)
    for token, dst in keep.items():
        text = text.replace(token, dst)
    return text


def relink(text, lang):
    """Page links only: ](/pages/..), href="/pt-BR/pages/..". A translated page that links to an
    English page (no translation exists) keeps pointing at the English one, now under /en/."""
    def fix(m):
        return '/' + LANGS[m.group(1) or 'en'][1] + 'pages/'
    text = re.sub(r'(?<=[("\'])/(?:(pt-BR|es)/)?pages/', fix, text)
    # full URLs on the docs site itself (the changelog RSS feed)
    return re.sub(r'(?<=' + re.escape(DOCS) + r')/(?:(pt-BR|es)/)?pages/', fix, text)


def block(lang, name):
    return open(os.path.join(BLOCKS, lang, name + '.mdx'), encoding='utf-8').read()


def section_span(lines, anchor):
    """(start, end) line indexes of the '## ... {#anchor}' section, or None."""
    start = next((i for i, l in enumerate(lines) if l.startswith('## ') and '{#%s}' % anchor in l), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
    return start, end


def need(ok, page, what):
    if not ok:
        problems.append('%s: %s' % (page, what))
    return ok


def guide_edits(key, lang, text):
    """GOLAZO differences on Guide pages. Keyed on anchors and links, never on wording, so one rule serves all languages."""
    lines = text.split('\n')

    def drop_section(anchor):
        span = section_span(lines, anchor)
        if need(span, key, 'section #%s is gone' % anchor):
            del lines[span[0]:span[1]]

    def insert_before(anchor, name):
        span = section_span(lines, anchor)
        if need(span, key, 'section #%s is gone' % anchor):
            lines[span[0]:span[0]] = relink(block(lang, name), lang).split('\n')

    if key == 'pages/guide/overview':
        i = next((n for n, l in enumerate(lines) if '2020' in l), None)
        if need(i is not None, key, 'the history paragraph (2020) is gone'):
            lines[i] = block(lang, 'intro').strip()
    elif key == 'pages/guide/sign-up':
        drop_section('telegram')
        i = next((n for n, l in enumerate(lines) if l.startswith('- **')), None)
        if need(i is not None, key, 'the account type list is gone'):
            lines[i] = block(lang, 'signup-individual').strip()
    elif key == 'pages/guide/deposits-and-withdrawals':
        insert_before('held', 'pix')
    elif key == 'pages/guide/order-book':
        insert_before('lines', 'back-lay')
    elif key == 'pages/guide/make-an-offer':
        drop_section('alerts')
    elif key == 'pages/guide/my-bets':
        insert_before('settlement', 'cash-out')
    elif key == 'pages/guide/settings':
        span = section_span(lines, 'telegram-api')
        if need(span, key, 'section #telegram-api is gone'):
            lines[span[0]:span[1]] = relink(block(lang, 'api-keys'), lang).rstrip('\n').split('\n') + ['']
        lines[:] = [l for l in lines if not (l.startswith('|') and 'Telegram' in l)]
    elif key == 'pages/guide/faq':
        i = next((n for n, l in enumerate(lines) if 'guide/telegram' in l), None)
        if need(i is not None and '<Accordion' in lines[i - 1] and '</Accordion>' in lines[i + 1], key, 'the Telegram question moved'):
            del lines[i - 1:i + 2]
    elif key == 'pages/guide/help':
        n = len(lines)
        lines[:] = [l for l in lines if 't.me/' not in l]
        need(len(lines) < n, key, 'the Telegram contact line is gone')
    text = '\n'.join(lines)
    if lang != 'en':   # golazo44.com names this view Casa in Portuguese and Spanish
        text = text.replace('**Sportsbook**', '**Casa**')
    return text


def build_page(src_path, key, lang):
    text = open(src_path, encoding='utf-8').read()
    text = relink(brand(text), lang)
    if '/guide/' in key:
        text = guide_edits(key, lang, text)
    return text


def nav_pages(node, lang, used):
    src, out = LANGS[lang]
    if isinstance(node, str):
        key = node[len(src):] if node.startswith(src) else node
        if key in DROP_PAGES:
            return None
        used.append(key)
        return out + key
    if isinstance(node, list):
        return [p for p in (nav_pages(n, lang, used) for n in node) if p is not None]
    if isinstance(node, dict):
        return {k: (nav_pages(v, lang, used) if k in ('tabs', 'groups', 'pages') else v)
                for k, v in node.items() if k != 'banner'}
    return node


def main():
    src_docs = json.load(open(os.path.join(ROOT, 'docs.json'), encoding='utf-8'))
    by_lang = {l['language']: l for l in src_docs['navigation']['languages']}

    for d in ('pages', 'es', 'en', 'snippets', 'api-reference'):
        shutil.rmtree(os.path.join(OUT, d), ignore_errors=True)

    languages = []
    for lang, (src, out) in LANGS.items():
        used = []
        entry = nav_pages(by_lang[lang], lang, used)
        entry.pop('default', None)
        if lang == 'pt-BR':
            entry = {'language': lang, 'default': True, **{k: v for k, v in entry.items() if k != 'language'}}
        languages.append(entry)
        for key in used:
            src_path = os.path.join(ROOT, src + key + '.mdx')
            if not need(os.path.exists(src_path), key, 'no %s source' % lang):
                continue
            dst = os.path.join(OUT, out + key + '.mdx')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'w', encoding='utf-8').write(build_page(src_path, key, lang))
        # snippets keep their layout (snippets/types is English), so <Snippet file=...> needs no change
        sdir = os.path.join(ROOT, 'snippets', src, 'types')
        for name in sorted(os.listdir(sdir)):
            dst = os.path.join(OUT, 'snippets', src, 'types', name)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'w', encoding='utf-8').write(relink(brand(open(os.path.join(sdir, name), encoding='utf-8').read()), lang))

    os.makedirs(os.path.join(OUT, 'api-reference'), exist_ok=True)
    spec = open(os.path.join(ROOT, 'api-reference', 'openapi.json'), encoding='utf-8').read()
    # one spec serves every language and its links are to English pages, as on docs.4casters.io
    open(os.path.join(OUT, 'api-reference', 'openapi.json'), 'w', encoding='utf-8').write(relink(brand(spec), 'en'))

    docs = {
        '$schema': src_docs['$schema'], 'theme': src_docs['theme'], 'name': 'GOLAZO Docs',
        'colors': {'primary': '#1B7F5C', 'light': '#4FD1A1', 'dark': '#0B4A3A'},
        'favicon': '/favicon.svg',
        'logo': {'light': '/logo/light.svg', 'dark': '/logo/dark.svg'},
        'navigation': {'languages': languages},
        'footer': {'socials': {'x': 'https://x.com/golazoexchange'}},
        'navbar': {'primary': {'type': 'button', 'label': SITE, 'href': 'https://' + SITE}},
    }
    json.dump(docs, open(os.path.join(OUT, 'docs.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    open(os.path.join(OUT, 'docs.json'), 'a').write('\n')

    # Gate: no 4casters name outside the shared API hosts, no Telegram bot, every link and image resolves.
    allowed = re.compile('|'.join(re.escape(h) for h in HOSTS))
    link = re.compile(r"""\]\((/[^)\s#]+)(#[^)\s]*)?\)|(?:href|src)=["'](/[^"'#]+)""")
    count = 0
    for base, _, files in os.walk(OUT):
        if os.sep + 'images' in base or os.sep + 'logo' in base:
            continue
        for name in files:
            if not name.endswith(('.mdx', '.json')):
                continue
            path = os.path.join(base, name)
            rel = os.path.relpath(path, OUT)
            text = open(path, encoding='utf-8').read()
            count += name.endswith('.mdx')
            for n, line in enumerate(text.split('\n'), 1):
                if re.search(r'4casters|castersTrade', allowed.sub('', line), re.I):
                    problems.append('%s:%d names 4casters: %s' % (rel, n, line.strip()[:110]))
            if name.endswith('.mdx'):
                for m in link.finditer(text):
                    target = (m.group(1) or m.group(3)).lstrip('/')
                    if not (os.path.exists(os.path.join(OUT, target)) or os.path.exists(os.path.join(OUT, target + '.mdx'))):
                        problems.append('%s links to /%s, which is not in golazo/' % (rel, target))
    print('golazo/: %d pages in %d languages' % (count, len(LANGS)))
    if problems:
        print('PROBLEMS (%d)' % len(problems))
        print('\n'.join(problems))
        return 1
    print('clean: no 4casters name outside the shared API hosts, every link and image resolves')
    return 0


if __name__ == '__main__':
    sys.exit(main())
