#!/usr/bin/env python3
"""Fetch public RSS feeds and write data/news.json (titles and links only)."""
import json, os, re, datetime as dt, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'news.json')
FEEDS = [
    ('The Hindu - National', 'https://www.thehindu.com/news/national/feed/'),
    ('The Hindu - Karnataka', 'https://www.thehindu.com/news/national/karnataka/feed/'),
    ('The Hindu - International', 'https://www.thehindu.com/news/international/feed/'),
    ('The Hindu - Business', 'https://www.thehindu.com/business/feed/'),
    ('The Hindu - Sci-Tech', 'https://www.thehindu.com/sci-tech/feed/'),
    ('PIB - Press Releases', 'https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3'),
]
CATS = [
    ('Karnataka', ['karnataka', 'bengaluru', 'mysuru', 'kpsc', 'kea ']),
    ('Economy', ['rbi', 'gdp', 'inflation', 'budget', 'gst', 'repo', 'sebi', 'economy']),
    ('Science & Space', ['isro', 'chandrayaan', 'satellite', 'drdo', 'space', 'launch']),
    ('Power & Energy', ['power', 'solar', 'renewable', 'electricity', 'grid', 'ntpc', 'nuclear']),
    ('Polity & Governance', ['supreme court', 'parliament', 'bill', 'constitution', 'election', 'high court']),
    ('International', ['united nations', 'g20', 'brics', 'quad', 'ukraine', 'gaza', 'china', 'pakistan', 'russia']),
    ('Environment', ['climate', 'wildlife', 'tiger', 'forest', 'pollution']),
]
UA = {'User-Agent': 'ExamVerseBot/1.0 (+https://github.com/vinay369369/UPSC-by-Vinay-Vastrad)'}

def category(title, src):
    text = (title + ' ' + src).lower()
    for name, keys in CATS:
        if any(k in text for k in keys):
            return name
    return 'General'

def norm(t):
    return re.sub(r'\W+', ' ', t.lower()).strip()

def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read()

def parse(raw, src):
    out = []
    for it in ET.fromstring(raw).iter('item'):
        title = (it.findtext('title') or '').strip()
        link = (it.findtext('link') or '').strip()
        if not title or not link:
            continue
        try:
            d = parsedate_to_datetime(it.findtext('pubDate')).astimezone(dt.timezone.utc).isoformat()
        except Exception:
            d = ''
        out.append({'title': title, 'link': link, 'src': src, 'cat': category(title, src), 'date': d})
    return out

def main():
    old = []
    try:
        old = json.load(open(OUT, encoding='utf-8')).get('items', [])
    except Exception:
        pass
    new, errors = [], []
    for src, url in FEEDS:
        try:
            new += parse(fetch(url), src)
        except Exception as e:
            errors.append(f'{src}: {e}')
    seen, items = set(), []
    for it in sorted(new + old, key=lambda i: i.get('date', ''), reverse=True):
        k = norm(it['title'])
        if k not in seen:
            seen.add(k)
            items.append(it)
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).isoformat()
    items = [i for i in items if not i.get('date') or i['date'] >= cutoff][:300]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M'),
                   'items': items, 'errors': errors}, f, ensure_ascii=False, indent=1)
    print(len(items), 'items;', len(errors), 'feed errors')

if __name__ == '__main__':
    main()
