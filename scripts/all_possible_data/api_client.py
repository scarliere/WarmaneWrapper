"""Read Warmane's public website, forum directory and Armory tables."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import quote, urljoin, urlsplit, parse_qs

import requests
from bs4 import BeautifulSoup

WEB = 'https://www.warmane.com/'
ARM = 'https://armory.warmane.com/'
FORUM = 'https://forum.warmane.com/'
LIMIT = 500
DELAY = 1.1


def clean(node):
    return ' '.join(node.get_text(' ', strip=True).split()) if node else ''


def links(node, base=WEB):
    result = []
    for a in node.select('a[href]'):
        url = urljoin(base, a['href'])
        if urlsplit(url).scheme in ('http', 'https') and not re.search(
                r'(?i)[?&](s|sid|sessionid|token|key|auth)=', url):
            result.append(url)
    return result


def content(node):
    return dict(text=clean(node), links=links(node),
                images=[urljoin(WEB, x['src']) for x in node.select('img[src]')])


def options(s, name):
    return {x['value']: clean(x) for x in s.select(f'select#{name} option[value]') if x['value']}


def current(s, name):
    item = s.select_one(f'#{name} option[selected]') or s.select_one(f'#{name} option')
    return item.get('value', '') if item else ''


class Client:
    def __init__(self):
        config = dict(os.environ)
        for line in Path(__file__).with_name('.env').read_text(encoding='utf-8-sig').splitlines():
            if '=' in line and not line.startswith('#'):
                k, v = line.split('=', 1)
                config[k.strip()] = v.strip()
        self.delay = max(DELAY, float(config.get('WARMANE_DELAY', DELAY)))
        self.session = requests.Session()
        self.session.headers['User-Agent'] = 'api-client/1.0'
        self.count = 0
        self.errors = []

    def get(self, path='', base=WEB):
        if self.count >= LIMIT:
            raise ValueError('Request limit reached')
        if self.count:
            time.sleep(self.delay)
        self.count += 1
        print(self.count, base + path, file=sys.stderr)
        r = self.session.get(base + path, timeout=(8, 25), allow_redirects=False)
        if r.status_code != 200:
            raise ValueError(f'HTTP {r.status_code}, Retry-After {r.headers.get("Retry-After", "unspecified")}')
        return self.parse_page(r.content, path, base)

    @staticmethod
    def parse_page(body, path, base):
        html = body.decode('utf8', 'surrogateescape')
        html = re.sub(r'[\udc80-\udcff]', lambda m: bytes([ord(m[0])-0xdc00]).decode('cp1252','replace'), html)
        if path.startswith('changelog'):
            # Some older entries omit the closing tag or its opening angle bracket.
            html = re.sub(r'(?<!<)/li>', '</li>', html)
            html = re.sub(r'(?m)^([ \t]*<li>(?:(?!</li>)[^\r\n])+)(?=\r?\n\s*<li>)',
                          r'\1</li>', html)
        s = BeautifulSoup(html, 'html.parser')
        if not s.select_one('.forumtitle' if base == FORUM else '#page-content'):
            raise ValueError('Expected public page missing')
        return s

    def articles(self, page):
        nodes = page.select('.wm-ui-article-title')
        if not nodes:
            raise ValueError('Missing articles')
        rows = []
        for title in nodes:
            fields = title.select('p')
            body = title.find_next_sibling()
            if len(fields) != 2 or not body or 'wm-ui-article-content' not in body.get('class', []):
                self.errors.append('Incomplete article ' + clean(title))
                rows.append(dict(title=clean(title)))
                continue
            rows.append(dict(title=clean(fields[0]), date=clean(fields[1]), **content(body)))
        return rows

    def population(self, page):
        table = page.select_one('#wm-ui-plugin-statistics')
        rows = []
        for td in table.select('td.statistics'):
            rows.append(dict(realm=clean(td.find_previous_sibling('td')),
                             online=int(clean(td.span).replace(',', '')),
                             icon=urljoin(WEB, td.parent.img['src'])))
        total = int(clean(table.select_one('td[colspan="3"] span')).replace(',', ''))
        if sum(x['online'] for x in rows) != total:
            self.errors.append('Population total disagrees with realm counts')
        return dict(total=total, realms=rows)

    def information(self):
        page = self.get('information')
        js = next(x.get_text() for x in page.select('script') if 'var statdata' in x.get_text())
        result = []
        for node in page.select('.wm-ui-statistics'):
            rid = node.select_one('.wm-ui-statistics-graph')['id'].split('-')[-1]
            name, _, rate = clean(node.span).partition(' x')
            section = re.split(r'\b'+rid+r':\s*\{\s*xAxis', js, maxsplit=1)[1]
            times = json.loads(re.search(r'categories:\s*(\[.*?\])', section)[1])
            series = dict(re.findall(r"name:\s*'(\w+)'[^}]*\},\s*data:\s*(\[.*?\])", section.split('xAxis:')[0]))
            data = [json.loads(series[k]) for k in ('Alliance','Horde')]
            history = [dict(time=t, alliance_pct=a, horde_pct=h)
                       for t,a,h in zip(times,*data,strict=True)]
            result.append(dict(id=int(rid),realm=name,rate=int(rate) if rate else None,
                expansion=clean(node.find_previous(class_='expansion-name')),
                uptime=re.search(r'Uptime:\s*(.*?)\s*Latency:',clean(node))[1],
                latency_ms=int(re.search(r'Latency:\s*(\d+)',clean(node))[1]),history=history))
        if not result:
            raise ValueError('Missing realm graphs')
        return result

    def changelog(self, selected_only=False):
        page = self.get('changelog')
        result = {}
        for eid, expansion in options(page,'changelogExpansion').items():
            if selected_only and eid != current(page,'changelogExpansion'):
                continue
            path = 'changelog?expansion=' + eid
            root = page if current(page,'changelogExpansion') == eid else self.get(path)
            dates = options(root,'changelogDate')
            if not dates and 'no changelog' not in clean(root):
                raise ValueError('Missing date list')
            result[expansion] = []
            for did, date in dates.items():
                if selected_only and did != current(root,'changelogDate'):
                    continue
                s = root if current(root,'changelogDate') == did else self.get(path+'&id='+did)
                if (current(s,'changelogExpansion'),current(s,'changelogDate')) != (eid,did):
                    raise ValueError('Changelog selector mismatch')
                box = s.select_one('.page-articles-changelog')
                box.table.decompose()
                sections = []
                for x in box.find_all(['p','li','h3','h4']):
                    if not clean(x) or x.find_parent('li'):
                        continue
                    if x.name != 'li':
                        sections.append(dict(heading=clean(x),changes=[]))
                    else:
                        if not sections:
                            sections.append(dict(heading='',changes=[]))
                        sections[-1]['changes'].append(content(x))
                result[expansion].append(dict(id=int(did),date=date,sections=sections,**content(box)))
        return result

    def forum(self):
        page = self.get('',FORUM)
        result = []
        for a in page.select('.forumtitle a,.subforum a'):
            fid = int(parse_qs(urlsplit(a['href']).query)['f'][0])
            level = 'subforum' if a.find_parent(class_='subforum') else (
                'forum' if a.find_parent(class_='forumrow') else 'category')
            item = dict(id=fid,name=clean(a),kind=level,url=FORUM+f'forumdisplay.php?f={fid}')
            if level == 'forum':
                item['description'] = clean(a.find_parent(class_='forumrow').select_one('.forumdescription'))
            result.append(item)
        return result

    def streams(self):
        page = self.get('stream')
        return [content(row) for row in page.select('#livestreams tr') if clean(row) or row.a]

    def policy(self, name):
        return content(self.get('policies/'+name).select_one('.page-policies'))

    def table(self, table):
        keys = [clean(h).lower().replace(' ','_') for h in table.select('thead th')]
        rows = []
        for tr in table.select('tbody tr'):
            cells = tr.find_all('td',recursive=False)
            row = {}
            if len(cells) != len(keys):
                self.errors.append('Unexpected table row')
                row['raw_text'] = clean(tr)
            for k, td in zip(keys,cells):
                value = clean(td)
                urls = links(td,ARM)
                if urls:
                    row[k+'_url'] = urls[0]
                if k == 'details':
                    continue
                if td.has_attr('data-sort'):
                    row[k+'_sort'] = td['data-sort']
                for img in td.select('img[src]'):
                    kind = urlsplit(img['src']).path.split('/')[-2]
                    if k in ('race','class','faction'):
                        value = img.get('alt','')
                    elif kind in ('classes','races') and k != 'composition':
                        row[k+('_class' if kind=='classes' else '_race')] = img.get('alt','')
                if k == 'composition':
                    value = [dict(character=i.get('alt',''),class_icon=urljoin(ARM,i['src']))
                             for i in td.select('img[src]')]
                elif k in ('rank','wins','losses','rating','members','guild_points','tanks',
                           'healers','dps','points','honorable_kills','achievement_points'):
                    if re.fullmatch(r'[+-]?[\d,]+',value):
                        value = int(value.replace(',',''))
                row[k] = value
            rows.append(row)
        return rows

    def board(self, path, **requested):
        s = self.get(path, ARM)
        choices = {x['id']:options(s,x['id']) for x in s.select('select[id]')}
        selected = {k:current(s,k) for k in choices}
        result = dict(url=ARM+path, selected=selected, choices=choices)
        if any(selected.get(k)!=v for k,v in requested.items()):
            self.errors.append('Unexpected filter response for '+path)
            result['unavailable'] = True
            return result
        result['tables'] = {(t.parent.get('id','ranking').removesuffix('-tab')
                             if path.startswith('prestige') else 'ranking'):self.table(t)
                            for t in s.select('table#data-table')}
        if not result['tables']:
            result['message'] = clean(s.select_one('#content-inner'))
            if not result['message']:
                self.errors.append('Missing rankings for '+path)
        if path.startswith('prestige'):
            result['realm_firsts'] = [dict(id=x.get('id'),title=clean(x.select_one('.title')),
                description=clean(x.select_one('.description')),date=clean(x.select_one('.date b')),
                winner=clean(x.select_one('.date span')),
                icons=[urljoin(ARM,i['src']) for i in x.select('img[src]')])
                for x in s.select('.achievement')]
        return result

    def armory(self, extended=False):
        boards = []
        def read(path, **kw):
            board = self.board(path,**kw)
            boards.append(board)
            return board
        first = read('prestige')
        for season in first['choices']['season']:
            if season != first['selected']['season']:
                read('prestige/season/'+season,season=season)
        # A preceding Prestige visit can leave the bare leaderboard without a selected realm.
        first = read('leaderboard/guild/Icecrown', realm='Icecrown', type='guild')
        for realm in first['choices']['realm']:
            if realm == 'Frostwolf' and not extended:
                continue
            for kind in first['choices']['type']:
                if (realm,kind) != (first['selected']['realm'],first['selected']['type']):
                    read(f'leaderboard/{kind}/{realm}',realm=realm,type=kind)
        first = read('')
        for group in first['choices']['battlegroup']:
            if not group.isdigit():
                continue
            for bracket in first['choices']['bracket']:
                levels = first['choices']['leveltype'] if extended else [first['selected']['leveltype']]
                for level in levels:
                    if (group,bracket,level) != tuple(first['selected'][k] for k in ('battlegroup','bracket','leveltype')):
                        read(f'ladder/{bracket}/{group}/{level}',bracket=bracket,battlegroup=group,leveltype=level)
        first = read('pveladder')
        for realm in first['choices']['realm']:
            prefix = 'pveladder/'+quote(realm)
            home = first if realm == first['selected']['realm'] else read(prefix,realm=realm)
            if extended:
                for raid in home['choices'].get('instance',{}):
                    path = prefix+'/'+quote(raid,safe='')
                    zone = home if raid == home['selected']['instance'] else read(path,realm=realm,instance=raid)
                    for boss in zone['choices'].get('encounter',{}):
                        if boss != zone['selected'].get('encounter'):
                            read(path+'/'+quote(boss,safe=''),realm=realm,instance=raid,encounter=boss)
        return boards

    def collect(self, extended=False):
        page = self.get()
        return dict(population=self.population(page),news=self.articles(page),
            statistics=self.information(),devlog=self.articles(self.get('devlog')),
            changelog=self.changelog(),streams=self.streams(),forum=self.forum(),
            policies={k:self.policy(k) for k in ('terms','privacy')},
            armory=self.armory(extended),errors=self.errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extended',action='store_true',help='Explore additional Armory filters')
    args = parser.parse_args()
    client = Client()
    try:
        result = client.collect(args.extended)
        json.dump(result,sys.stdout,ensure_ascii=True,allow_nan=False)
        print()
        print(len(client.errors),'incomplete records or views',file=sys.stderr)
        return int(bool(client.errors))
    except Exception as exc:
        print(f'{type(exc).__name__}: {exc}',file=sys.stderr)
        return 1
    finally:
        client.session.close()


if __name__ == '__main__':
    sys.exit(main())
