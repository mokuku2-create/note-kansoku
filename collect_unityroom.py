# unityroom 観測: 作者ページに並ぶ作品の、公開ページの数字を1日1回集める(ログインしない、1秒おき)。
#   data/unityroom_daily.json  日ごとの記録(作品ごとの閲覧・評価・コメント・板)。同じ日は上書き
#   data/unityroom_games.json  作品の一覧(題・投稿日)
# 閲覧はページを開いた回数で、人数(UU)ではない。UU は作者の管理画面(ログイン)にしか無いので取らない。
# 板は公開のランキング(scores.json)に見える件数。期限の切れたゲストの記録は消えるので、登録の総数とは違う。
import html, json, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

AUTHOR = os.environ.get('UNITYROOM_USER', 'hn5wa0xj7yv9f4mirg3o')
BASE = 'https://unityroom.com'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; kansoku/1.0; daily public stats, 1 req/s)'}
JST = timezone(timedelta(hours=9))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')


def get(path, as_json=False):
    for i in range(3):
        try:
            time.sleep(1)
            with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=UA), timeout=30) as r:
                b = r.read().decode('utf-8', errors='replace')
                return json.loads(b) if as_json else b
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            print(f'やり直し {i+1}/3 {path}: {e}', file=sys.stderr)
            time.sleep(5 * (i + 1))
    return None


def load(name, empty):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else empty


def save(name, obj):
    with open(os.path.join(DATA, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def num(text, label):
    m = re.search(label + r'\s+([\d,]+)', text)
    return int(m.group(1).replace(',', '')) if m else None


def main():
    os.makedirs(DATA, exist_ok=True)
    now = datetime.now(JST)
    page = get(f'/users/{AUTHOR}')
    if not page:
        print('作者ページが取れなかった。今日は書かない', file=sys.stderr)
        return 1
    ids = sorted(set(re.findall(r'href="/games/([a-z0-9-]+)"', page)))
    games = load('unityroom_games.json', {})
    rec_games = {}
    for gid in ids:
        h = get(f'/games/{gid}')
        if not h:
            continue
        text = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h)))
        t = re.search(r'<meta property="og:title" content="([^"]+)"', h)
        title = html.unescape(t.group(1)) if t else gid
        title = re.sub(r'\s*[|｜]\s*フリーゲーム投稿サイト unityroom\s*$', '', title)
        pub = re.search(r'投稿日\s+(\d{4})/(\d{2})/(\d{2})', text)
        games[gid] = {'title': title, 'published': '-'.join(pub.groups()) if pub else games.get(gid, {}).get('published')}
        g = {'views': num(text, '閲覧'), 'ratings': num(text, '評価'), 'comments': num(text, 'コメント'), 'boards': []}
        cfg = re.search(r'scoreboard_config_array="([^"]*)"', h)
        if cfg:
            for b in json.loads(html.unescape(cfg.group(1))):
                sc = get(f"/scoreboards/{b['scoreboard_id']}/scores.json", as_json=True)
                if sc is None:
                    continue
                g['boards'].append({'no': b['board_no'], 'title': b.get('title', ''), 'n': len(sc),
                                    'users': sum(1 for s in sc if not s.get('guest')),
                                    'top': sc[0]['score'] if sc else None})
        rec_games[gid] = g

    daily = load('unityroom_daily.json', [])
    today = now.strftime('%Y-%m-%d')
    daily = [r for r in daily if r['date'] != today] + [{'date': today, 'time': now.strftime('%H:%M'), 'games': rec_games}]
    daily.sort(key=lambda r: r['date'])
    save('unityroom_daily.json', daily)
    save('unityroom_games.json', games)
    print(f'{today} unityroom {len(rec_games)}作 閲覧合計 {sum((g["views"] or 0) for g in rec_games.values())}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
