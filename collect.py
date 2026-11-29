# note 観測: 公開されている数字だけを、1日1回集めて data/ に書く。
# ログインはしない(閲覧数は取れない)。ページの間は1秒待つ。失敗は3回までやり直し、取れた分だけ書く。
#   data/daily.json        日ごとの記録(フォロワー・フォロー・記事ごとのスキとコメント)。同じ日は上書き
#   data/notes.json        記事の一覧(題・公開日時・タグ・note の自動の分類)
#   data/likes_by_day.json 記事ごと・日ごとのスキの数(スキの日時から数え直す。ログインして付いたスキだけ)
import json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

USER = os.environ.get('NOTE_USER', 'sane_salvia3005')
BASE = 'https://note.com/api'
UA = {'User-Agent': 'note-kansoku/1.0 (daily public stats, 1 req/s)'}
JST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')


def get(path):
    for i in range(3):
        try:
            time.sleep(1)
            with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=UA), timeout=30) as r:
                return json.load(r)['data']
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            print(f'やり直し {i+1}/3 {path}: {e}', file=sys.stderr)
            time.sleep(5 * (i + 1))
    return None


def load(name, empty):
    p = os.path.join(DATA, name)
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    return empty


def save(name, obj):
    with open(os.path.join(DATA, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def to_jst_date(iso):
    return datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(JST).strftime('%Y-%m-%d')


def main():
    os.makedirs(DATA, exist_ok=True)
    now = datetime.now(JST)
    creator = get(f'/v2/creators/{USER}')
    if not creator:
        print('作者の数字が取れなかった。今日は書かない', file=sys.stderr)
        return 1

    # 記事の一覧(6本ずつのページ)
    contents, page = [], 1
    while page <= 30:
        d = get(f'/v2/creators/{USER}/contents?kind=note&page={page}')
        if not d:
            break
        contents += d.get('contents') or []
        if d.get('isLastPage') or not d.get('contents'):
            break
        page += 1

    notes = load('notes.json', {})
    per = {}
    for c in contents:
        k = c['key']
        per[k] = {'l': c.get('likeCount', 0), 'c': c.get('commentCount', 0)}
        meta = notes.get(k, {})
        meta.update({'title': c.get('name', ''), 'published': c.get('publishAt'), 'price': c.get('price', 0),
                     'tags': [h.get('hashtag', {}).get('name', '') for h in (c.get('hashtags') or [])]})
        if 'cat' not in meta:   # note の自動の分類(左の「ゲーム」「DIY」など)。記事ごとに1回だけ取る
            n = get(f'/v3/notes/{k}')
            cats = (n or {}).get('classify_categories') or []
            meta['cat'] = cats[0]['id'] if cats else None
        notes[k] = meta

    # スキの日時から、記事ごと・日ごとの数を数え直す(過去の分もここで取り戻せる)
    likes_by_day = {}
    for k in per:
        days, pg = {}, 1
        while pg <= 20:
            d = get(f'/v3/notes/{k}/likes?per=50&page={pg}')
            if not d:
                break
            L = d.get('likes') or []
            for x in L:
                day = to_jst_date(x['created_at'])
                days[day] = days.get(day, 0) + 1
            if len(L) < 50:
                break
            pg += 1
        likes_by_day[k] = dict(sorted(days.items()))

    daily = load('daily.json', [])
    today = now.strftime('%Y-%m-%d')
    rec = {'date': today, 'time': now.strftime('%H:%M'), 'followers': creator.get('followerCount'),
           'following': creator.get('followingCount'), 'notes': per}
    daily = [r for r in daily if r['date'] != today] + [rec]
    daily.sort(key=lambda r: r['date'])

    save('daily.json', daily)
    save('notes.json', notes)
    save('likes_by_day.json', likes_by_day)
    print(f'{today} {rec["time"]} フォロワー{rec["followers"]} 記事{len(per)} スキ合計{sum(v["l"] for v in per.values())}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
