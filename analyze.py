# note 観測: data/ の記録から、グラフのページが読む data/summary.json を作る。
# 平均だけだと1本の当たりに引っ張られるので、まとめる所は必ず「平均・中央値・本数」を並べる。
import json, os, statistics
from datetime import datetime, timezone, timedelta, date

JST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
WD = ['月', '火', '水', '木', '金', '土', '日']
# note の自動の分類(番号は左の分類ページに並ぶ記事から数えた推定、2026-11-26)
CAT = {49: 'ゲーム', 69: 'DIY・ものづくり', 136: '創作全般', 64: '科学・テクノロジー', 85: '詩(推定)',
       48: 'エンタメ', 61: 'コンピュータ・IT', 51: '音楽', 53: 'アート・デザイン', 81: '教育・学び'}


def load(name, empty):
    p = os.path.join(DATA, name)
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    return empty


def stat(vals):
    vals = list(vals)
    if not vals:
        return {'n': 0, 'mean': None, 'median': None}
    return {'n': len(vals), 'mean': round(sum(vals) / len(vals), 1), 'median': statistics.median(vals)}


def main():
    daily = load('daily.json', [])
    notes = load('notes.json', {})
    lbd = load('likes_by_day.json', {})
    seed = load('followers_seed.json', [])
    if not daily:
        print('記録がまだ無い')
        return
    last = daily[-1]
    today = date.fromisoformat(last['date'])

    # フォロワーの推移: 手書きの記録(点)+毎日の記録。同じ日は毎日の記録を使う
    fol = {s['date']: {'v': s['followers'], 'src': 'seed'} for s in seed}
    for r in daily:
        fol[r['date']] = {'v': r['followers'], 'src': 'daily'}
    followers = [{'date': d, 'v': x['v'], 'src': x['src']} for d, x in sorted(fol.items())]

    # 日ごとのスキ(付いた日で数える)
    per_day = {}
    for k, days in lbd.items():
        for d, c in days.items():
            per_day[d] = per_day.get(d, 0) + c
    first = min(per_day) if per_day else last['date']
    likes_daily, cum, d = [], 0, date.fromisoformat(first)
    while d <= today:
        s = d.isoformat(); c = per_day.get(s, 0); cum += c
        likes_daily.append({'date': s, 'v': c, 'cum': cum})
        d += timedelta(days=1)

    # 記事ごと
    arts = []
    for k, m in notes.items():
        if k not in last['notes']:
            continue
        pub = datetime.fromisoformat(m['published'].replace('Z', '+00:00')).astimezone(JST)
        days = lbd.get(k, {})
        d7 = sum(c for dd, c in days.items() if date.fromisoformat(dd) < pub.date() + timedelta(days=7))
        y1 = days.get((today - timedelta(days=1)).isoformat(), 0) + days.get(today.isoformat(), 0)
        w7 = sum(c for dd, c in days.items() if date.fromisoformat(dd) > today - timedelta(days=7))
        arts.append({'key': k, 'title': m['title'], 'published': pub.strftime('%Y-%m-%d %H:%M'),
                     'wd': WD[pub.weekday()], 'hour': pub.hour, 'cat': CAT.get(m.get('cat'), f"番号{m.get('cat')}"),
                     'tags': len(m.get('tags') or []), 'likes': last['notes'][k]['l'], 'comments': last['notes'][k]['c'],
                     'first7': d7, 'recent1': y1, 'recent7': w7,
                     'age': (today - pub.date()).days})
    arts.sort(key=lambda a: a['published'], reverse=True)
    full = [a for a in arts if a['age'] >= 7]   # 公開から7日たった記事だけを比べる(若い記事は数が足りない)

    def group(keyf, order=None):
        g = {}
        for a in full:
            g.setdefault(keyf(a), []).append(a['first7'])
        ks = order or sorted(g)
        return [{'k': k, **stat(g.get(k, []))} for k in ks if k in g]

    hour_band = lambda h: '0-5時' if h < 6 else '6-11時' if h < 12 else '12-17時' if h < 18 else '18-23時'
    weekly = {}
    for a in arts:
        p = date.fromisoformat(a['published'][:10]); mon = (p - timedelta(days=p.weekday())).isoformat()
        weekly[mon] = weekly.get(mon, 0) + 1

    # 閲覧数(ログインが要るので、PC の予定タスクが取れた日だけある。data/note_login.json)
    login = load('note_login.json', {})
    lk = sorted(login)
    pv_now = login[lk[-1]] if lk else None
    pv_daily = [{'date': b, 'v': login[b]['total_pv'] - login[a]['total_pv'],
                 'days': (date.fromisoformat(b) - date.fromisoformat(a)).days} for a, b in zip(lk, lk[1:])]
    for a in arts:
        a['pv'] = pv_now['notes'].get(a['key']) if pv_now else None

    prev = daily[-2] if len(daily) > 1 else None
    summary = {
        'pv_total': pv_now['total_pv'] if pv_now else None, 'pv_calc': pv_now['calc'] if pv_now else None,
        'pv_daily': pv_daily,
        'updated': f"{last['date']} {last['time']}",
        'followers_now': last['followers'], 'following_now': last['following'],
        'followers_diff': (last['followers'] - prev['followers']) if prev else None,
        'likes_total': sum(v['l'] for v in last['notes'].values()),
        'likes_today': per_day.get(last['date'], 0),
        'likes_7d': sum(x['v'] for x in likes_daily[-7:]),
        'notes_count': len(arts),
        'followers': followers, 'likes_daily': likes_daily,
        'articles': arts,
        'by_weekday': group(lambda a: a['wd'], WD), 'by_hour': group(lambda a: hour_band(a['hour']), ['0-5時', '6-11時', '12-17時', '18-23時']),
        'by_cat': group(lambda a: a['cat']), 'by_tags': group(lambda a: '7個以下' if a['tags'] <= 7 else '8個以上', ['7個以下', '8個以上']),
        'weekly_posts': [{'week': k, 'n': v} for k, v in sorted(weekly.items())],
        'note': '比べる数は「公開から7日のスキ」。公開から7日たっていない記事は比べに入れない。スキはログインして付いた分だけを日付で数える',
    }
    with open(os.path.join(DATA, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print('summary', summary['updated'], 'フォロワー', summary['followers_now'], '記事', len(arts), '比べる記事', len(full))


if __name__ == '__main__':
    main()
