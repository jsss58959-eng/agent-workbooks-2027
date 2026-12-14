"""Run python3 audit.py after build.py. Reads local build outputs only."""
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from statistics import median
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

DIST = Path(__file__).resolve().parent / 'dist'
NAMES = """KakoBuy Oopbuy Hipobuy Sugargoo Superbuy CSSBuy OrientDig EastMallBuy
HubbuyCN LoveGoBuy Joyagoo USFans GTBuy Fishgoo CNshopper iTaoBuy Litbuy Vigorbuy
Ossbuy RizzitGO Tigbuy BBDbuy LoongBuy PonyBuy Hoobuy BaseTao boonbuy fansbuy
wheebuy lolobuy pikobuy dgobuy zentbuy""".split()
EXPECTED = {}
for name in NAMES:
    for kind, suffix in [('sheet', ' Spreadsheet 2027'), ('qc', ' QC')]:
        keyword = name + suffix
        EXPECTED[keyword.lower().replace(' ', '-') + '.github.io'] = (keyword, kind)
HEROES = 'press arch ticket circuit vista folio signal orbit window ribbon dispatch'.split()
PANELS = 'desk studio journal board file ledger'.split()
STORE = 'https://litbuycn.com/'
CATEGORIES = ['Shoes', 'Hoodies/Sweaters', 'T-Shirts', 'Jackets', 'Pants/Shorts',
              'Headwear', 'Sets', 'underwear/underpants', 'Jersey', 'Accessories']
TARGETS = {label: STORE + ('category-911-Shoes.html' if i == 911 else f'search-{i}/name/Shoes.html')
           for i, label in enumerate(CATEGORIES, 911)}
BUTTONS = {'buy spreadsheet': STORE, 'View spreadsheet': STORE}
XML = '{http://www.sitemaps.org/schemas/sitemap/0.9}'


def plain(s):
    return ' '.join(s.split())


def resources(style):
    style = re.sub(r'/\*.*?\*/', '', style, flags=re.S)
    for m in re.finditer(r'''(?:url\(\s*|@import\s+)(?:"([^"]+)"|'([^']+)'|([^\s)'";]+))''', style, re.I):
        if not (m[3] or '').lower().startswith('url('):
            yield m[1] or m[2] or m[3]


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.meta = defaultdict(list)
        self.depth, self.ids = Counter(), Counter()
        self.links, self.assets, self.body = [], [], []
        self.capture = self.anchor = None
        self.classes, self.hero, self.lang = [], [], ''
        self.checks = 0
        self.op = ''
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        self.depth[tag] += 1
        classes = a.get('class', '').split()
        if tag == 'html':
            self.lang = a.get('lang')
        if tag == 'body':
            self.classes = classes
        if 'hero' in classes and tag == 'section':
            self.hero = classes
        if a.get('id'):
            self.ids[a['id']] += 1
        if tag == 'input' and a.get('type') == 'checkbox':
            self.checks += 1
        if tag == 'table':
            self.op = a.get('data-op')
        if tag == 'meta':
            k = (a.get('property') or a.get('name', '')).lower()
            self.meta[k].append(a.get('content', ''))
        if tag in ('a', 'area'):
            area = 'menu' if self.depth['details'] else 'drawer' if self.depth['dialog'] else 'body'
            self.anchor = dict(a, text='', area=area)
            self.links.append(self.anchor)
        elif tag == 'link' and 'canonical' in a.get('rel', '').split():
            self.meta['canonical'].append(a.get('href', ''))
        elif 'href' in a:
            self.assets.append(a['href'])
        for k in ('src', 'poster', 'action'):
            if k in a:
                self.assets.append(a[k])
        self.assets.extend(resources(a.get('style', '')))
        if tag in ('title', 'h1', 'style') or (tag == 'script' and a.get('type') == 'application/ld+json'):
            self.capture = tag
            self.meta[tag].append('')
        if tag == 'section' and self.depth['article']:
            self.body.append([])

    def handle_data(self, s):
        if self.capture:
            self.meta[self.capture][-1] += s
        if self.anchor is not None and not self.depth['svg']:
            self.anchor['text'] += s
        if self.body and all(self.depth[k] for k in ('article', 'section', 'p')):
            self.body[-1].append(s)

    def handle_endtag(self, tag):
        if tag == self.capture:
            self.capture = None
        if tag == 'a':
            self.anchor = None
        if tag == 'p' and self.body and self.depth['article']:
            self.body[-1].append(' ')
        self.depth[tag] -= 1


def require(test, message):
    if not test:
        raise ValueError(message)


def worksheet(text, op):
    rows = list(csv.reader(io.StringIO(text)))
    require(len(rows) == 4 and all(len(r) == 5 for r in rows), 'CSV must include 3 rows of 5 columns')
    for row in rows[1:]:
        a, b, c, actual = map(Decimal, row[1:])
        expected = {'order': lambda: a*b+c, 'sum': lambda: a+b+c, 'unit': lambda: (a+b)/c,
                    'left': lambda: a-b-c, 'gap': lambda: a+b-c, 'volume': lambda: a*b*c/1000,
                    'delta': lambda: (a-b)*c, 'percent': lambda: (a+b)*(1+c/100)}[op]()
        require(actual.is_finite() and actual == round(expected, 3), 'wrong CSV result in ' + row[0])


class Audit:
    def __init__(self):
        self.totals = Counter()
        self.known, self.lengths, self.errors = {}, [], []

    def unique(self, kind, value, where):
        key = kind, value
        if key in self.known:
            raise ValueError(f'{where} duplicates {kind} of {self.known[key]}')
        self.known[key] = where

    def catalog(self):
        data = json.loads((DIST / 'manifest.json').read_text('utf-8'))
        require([d['host'] for d in data] == list(EXPECTED), 'expected 66 hosts in platform order')
        folders = list((DIST / 'sites').iterdir())
        require({d.name for d in folders} == set(EXPECTED) and all(
            d.is_dir() and not d.is_symlink() for d in folders), 'unexpected or missing site folder')
        index = Document((DIST / 'index.html').read_text('utf-8'))
        require(index.meta['robots'] == ['noindex'], 'preview catalogue must be noindex')
        require(Counter(a['href'] for a in index.links) == Counter(
            f'sites/{host}/index.html' for host in EXPECTED), 'catalogue links differ from manifest')
        require(Counter(index.assets) == Counter(
            f'sites/{host}/assets/cover.webp' for host in EXPECTED), 'catalogue thumbnails differ from manifest')
        return data

    def site(self, info):
        host = info['host']
        keyword, kind = EXPECTED[host]
        root = DIST / 'sites' / host
        base = 'https://' + host + '/'
        check = require
        check((info['keyword'], info['type']) == (keyword, kind), 'wrong keyword or type in manifest')
        hero, panel = info['layout'].split(' / ')
        check(hero in HEROES and panel in PANELS, 'unknown cover or tool layout')
        self.unique('layout combination', (hero, panel), host)
        files = set()
        for f in root.rglob('*'):
            check(not f.is_symlink(), 'symlink in standalone site')
            if f.is_file():
                check(f.stat().st_size or f.name == '.nojekyll', 'empty file ' + f.name)
                files.add(f.relative_to(root).as_posix())
        expected = {'index.html', '404.html', 'sitemap.xml', 'robots.txt'}
        expected |= {'assets/' + f for f in ('style.css', 'client.js', 'icon.svg', 'cover.webp',
                    'body.woff', 'display.woff', 'strong.woff', 'fonts.txt', 'wardrobe.webp')}
        if kind == 'sheet':
            expected.add('example.csv')
        check(expected <= files, f'missing files {sorted(expected-files)}')
        pages = {p: Document((root/p).read_text('utf-8')) for p in files if p.endswith('.html')}
        articles = {p for p in pages if re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*/index\.html', p)}
        check(len(articles) == 3 and len(pages) == 5, 'need 3 hard-routed articles, home and 404')
        urls = {p: base + p.removesuffix('index.html') for p in articles | {'index.html'}}
        xml = ET.parse(root/'sitemap.xml').getroot()
        check(xml.tag == XML+'urlset' and len(xml) == 4 and
              Counter(i.text for i in xml.findall(XML+'url/'+XML+'loc')) == Counter(urls.values()),
              'wrong sitemap locations')
        robots = (root/'robots.txt').read_text('utf-8').strip().splitlines()
        check(robots == ['User-agent: *', 'Allow: /', 'Sitemap: '+base+'sitemap.xml'], 'wrong robots.txt')
        home = pages['index.html']
        check(hero in home.hero and len(set(home.hero) & set(HEROES)) == 1, 'wrong hero class')
        check(home.meta['h1'] == [keyword] and home.meta['title'] == [keyword+' | '+info['topic']],
              'home H1 or title differs from manifest')
        check({'tool', 'sources', 'articles', 'categories', 'export'} <= set(home.ids), 'missing home sections')
        exports = [a for a in home.links if a.get('id') == 'export' and 'download' in a]
        check(len(exports) == 1, 'expected one download')
        if kind == 'qc':
            check(home.checks == 5 and {'request', 'note', 'copy', 'progress'} <= set(home.ids),
                  'expected five checks, a photo request and notes')
            check(exports[0]['href'].startswith('data:text/plain,' ) or
                  exports[0]['href'].startswith('data:text/plain;charset=utf-8,'), 'wrong QC export')
        else:
            check(exports[0]['href'] == './example.csv' and 'table' in home.ids, 'missing CSV or worksheet')
            worksheet((root/'example.csv').read_text('utf-8-sig'), home.op)
        for name in ['cover.webp', 'wardrobe.webp']:
            raw = (root/'assets'/name).read_bytes()
            check(raw[:4] == b'RIFF' and raw[8:12] == b'WEBP' and len(raw) == int.from_bytes(raw[4:8],'little')+8,
                  'invalid '+name)
            if name == 'cover.webp':
                self.unique('cover', hashlib.sha256(raw).digest(), host)
        for font in ('body', 'display', 'strong'):
            check((root/'assets'/(font+'.woff')).read_bytes()[:4] == b'wOFF', 'invalid WOFF '+font)
        ET.parse(root/'assets/icon.svg')

        def resolve(path, href, anchor=None):
            self.totals['references'] += 1
            if anchor is not None and kind == 'qc' and path == 'index.html' and anchor is exports[0]:
                return None
            u = urlsplit(urljoin(base+path, href))
            check(href.strip() and u.scheme == 'https' and u.hostname and '\\' not in href,
                  f'{path} invalid URL {href[:100]!r}')
            if u.netloc != host:
                self.totals['external links'] += 1
                check(anchor and anchor.get('target') == '_blank' and anchor.get('rel') == 'noopener nofollow',
                      f'{path} invalid external asset or link attributes {href}')
                return None
            dest = unquote(u.path).removeprefix('/')
            if not dest or dest.endswith('/'):
                dest += 'index.html'
            check(not u.query and dest in files, f'{path} broken or dynamic URL {href}')
            if dest in pages and u.fragment:
                check(unquote(u.fragment) in pages[dest].ids, f'{path} broken anchor {href}')
            return dest

        style = (root/'assets/style.css').read_text('utf-8')
        check('--tone:'+info['color']+';' in style, 'wrong color in manifest')
        refs = {resolve('assets/style.css', r) for r in resources(style)}
        check('assets/cover.webp' in refs, 'no cover image in stylesheet')
        for path, page in pages.items():
            m = page.meta
            check(page.lang == 'en' and all(n == 1 for n in page.ids.values()), f'{path} lang or duplicate id')
            assets = {resolve(path, a) for a in page.assets}
            for block in m['style']:
                for ref in resources(block):
                    resolve(path, ref)
            links, actions, sources = set(), Counter(), []
            for link in page.links:
                href = link.get('href', '')
                dest = resolve(path, href, link)
                if dest:
                    links.add(dest)
                label = plain(link['text'])
                if label in TARGETS or label in BUTTONS:
                    check(href == TARGETS.get(label, BUTTONS.get(label)), f'{path} wrong URL for {label}')
                    actions[link['area'], label] += 1
                elif 'ref' in link.get('class', '').split():
                    check(href.startswith('https://') and not dest and label, f'{path} invalid source link')
                    sources.append(href)
                elif href == STORE or href in TARGETS.values():
                    raise ValueError(f'{path} wrong store label {label!r}')
            if path == '404.html':
                check('index.html' in links and m['robots'] == ['noindex'], '404 needs backlink and noindex')
                continue
            check(1 <= len(sources) <= 3, f'{path} missing or excessive references')
            check({'assets/client.js', 'assets/style.css', 'assets/icon.svg'} <= assets, f'{path} missing asset')
            check(panel in page.classes and kind in page.classes and len(set(PANELS) & set(page.classes)) == 1,
                  f'{path} wrong body layout or site type')
            check({'menu','drawer','catmenu'} <= set(page.ids), f'{path} missing dropdown or mobile menu')
            for area in ['menu', 'drawer'] + (['body'] if path == 'index.html' else []):
                for label in CATEGORIES + (list(BUTTONS) if area == 'body' else []):
                    check(actions[area, label] == 1, f'{path} missing or duplicate {label} in {area}')
            check(set(urls)-{path} <= links, f'{path} missing internal article or home link')
            where = host+'/'+path
            if path in articles:
                parts = [plain(''.join(p)) for p in page.body]
                body = ' '.join(parts)
                check(len(parts) == 3 and all(parts) and len(body) >= 1500,
                      f'{path} {len(parts)} sections, {len(body)} body characters')
                self.unique('article body', body.casefold(), where)
                self.lengths.append(len(body))
            for key in ('title', 'h1', 'viewport', 'description', 'canonical'):
                check(len(m[key]) == 1 and plain(m[key][0]), f'{path} invalid {key}')
                if key in ('title', 'canonical', 'description'):
                    self.unique(key, plain(m[key][0]).casefold(), where)
            check(m['canonical'] == m['og:url'] == [urls[path]] and m['og:title'] == m['title']
                  and m['og:description'] == m['description'] and m['og:image'] == [base+'assets/cover.webp'],
                  f'{path} canonical or social metadata mismatch')
            check(len(m['robots']) == 1 and not re.search(r'\b(noindex|none)\b', m['robots'][0], re.I),
                  f'{path} wrong indexing directive')
            check(len(m['script']) == 1, f'{path} expected one JSON-LD graph')
            graph = json.loads(m['script'][0])
            nodes = {n['@type']: n for n in graph['@graph']}
            site = nodes['WebSite']
            obj = nodes['Article' if path in articles else 'WebPage']
            check(graph['@context'] == 'https://schema.org' and site['url'] == base and site['name'] == keyword
                  and site['@id'] == obj['isPartOf']['@id'] == base+'#website' and obj['url'] == urls[path]
                  and obj['image'] == m['og:image'][0] and obj['name'] == m['title'][0]
                  and obj['description'] == m['description'][0], f'{path} inconsistent JSON-LD')
            if path in articles:
                trail = nodes['BreadcrumbList']['itemListElement']
                check(m['h1'] == [obj['headline']] and [(i['position'], i['item']) for i in trail]
                      == [(1,base),(2,urls[path])], f'{path} incorrect headline or breadcrumb')
            else:
                listing = nodes['ItemList']['itemListElement']
                check(Counter(i['url'] for i in listing) == Counter(urls[a] for a in articles),
                      'wrong ItemList in homepage JSON-LD')
            self.totals['indexable pages'] += 1
        self.totals[kind+' sites'] += 1
        self.totals['sitemaps'] += 1


def main():
    audit = Audit()
    problems = (OSError, ValueError, IndexError, KeyError, TypeError, AttributeError, ET.ParseError,
                ArithmeticError, csv.Error)
    try:
        data = audit.catalog()
    except problems as err:
        sys.exit(f'Catalogue audit failed: {err}')
    for info in data:
        try:
            audit.site(info)
        except problems as err:
            audit.errors.append(f'{info["host"]} — {err}')
    if audit.errors:
        sys.exit('\n'.join(audit.errors))
    print('PASS', ', '.join(f'{v} {k}' for k,v in audit.totals.items()))
    print('66 distinct cover hashes and 66 distinct hero/workspace layout pairs.')
    print(f'{len(audit.lengths)} articles. Body length with spaces, min/median/max '
          f'{min(audit.lengths)}/{median(audit.lengths):g}/{max(audit.lengths)}.')
    print('Local files only. No network, ownership, deployment or indexing checks.')


if __name__ == '__main__':
    main()
