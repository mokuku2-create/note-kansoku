# unityroom 観測: 毎日の記録と台帳の閲覧(過去の点)から、unityroom.html が読む data/unityroom_summary.json を作る。
import json, os
from datetime import date, timedelta

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')


def load(name, empty):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else empty


def at_or_before(series, day):
    v = None
    for d, x in series:
        if d <= day:
            v = x
        else:
            break
    return v


def main():
    daily = load('unityroom_daily.json', [])
    games = load('unityroom_games.json', {})
    seed = load('unityroom_seed.json', {})
    if not daily:
        print('unityroom の記録がまだ無い')
        return
    last = daily[-1]
    today = last['date']
    prev = daily[-2] if len(daily) > 1 else None
    rows, series_out = [], {}
    for gid, g in last['games'].items():
        pts = {d: {'v': v, 'src': 'seed'} for d, v in seed.get(gid, {}).items()}
        for r in daily:
            x = r['games'].get(gid)
            if x and x.get('views') is not None:
                pts[r['date']] = {'v': x['views'], 'src': 'daily'}
        ser = sorted((d, p['v']) for d, p in pts.items())
        series_out[gid] = [{'date': d, 'v': pts[d]['v'], 'src': pts[d]['src']} for d, _ in ser]
        pub = games.get(gid, {}).get('published')
        d7 = None
        if pub:
            p7 = (date.fromisoformat(pub) + timedelta(days=7)).isoformat()
            if p7 <= today:
                d7 = at_or_before(ser, p7)
        wk = at_or_before(ser, (date.fromisoformat(today) - timedelta(days=7)).isoformat())
        pv = prev['games'].get(gid, {}).get('views') if prev else None
        rows.append({'id': gid, 'title': games.get(gid, {}).get('title', gid), 'published': pub,
                     'views': g['views'], 'diff': (g['views'] - pv) if (pv is not None and g['views'] is not None) else None,
                     'week': (g['views'] - wk) if (wk is not None and g['views'] is not None) else None,
                     'first7': d7, 'ratings': g['ratings'], 'comments': g['comments'], 'boards': g['boards']})
    # ログインの要る数字(PC の予定タスクが取れた日だけ。data/unityroom_login.json): 日ごとの PV/UU と板の総数
    login = load('unityroom_login.json', {'pvuu': {}, 'boards': {}})
    bdays = sorted(login.get('boards', {}))
    yday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    uu_series = {}
    for r in rows:
        days = login['pvuu'].get(r['id'], {})
        if days:
            d0 = date.fromisoformat(min(days)); d1 = date.fromisoformat(max(max(days), yday))
            ser, d = [], d0
            while d <= d1:            # 表に無い日は 0(unityroom の表は 0 の日を出さない)
                s = d.isoformat(); pv, uu = days.get(s, [0, 0]); ser.append({'date': s, 'pv': pv, 'uu': uu}); d += timedelta(days=1)
            uu_series[r['id']] = ser
            r['uu_yday'] = days.get(yday, [0, 0])[1]
            r['uu_7d'] = sum(days.get((date.fromisoformat(yday) - timedelta(days=k)).isoformat(), [0, 0])[1] for k in range(7))
        else:
            r['uu_yday'] = r['uu_7d'] = None
        r['boards_total'] = login['boards'][bdays[-1]].get(r['id']) if bdays else None
    rows.sort(key=lambda r: r['published'] or '', reverse=True)
    out = {'updated': f"{today} {last['time']}", 'games': rows, 'series': series_out, 'uu_series': uu_series,
           'login_taken': bdays[-1] if bdays else None,
           'views_total': sum((r['views'] or 0) for r in rows),
           'note': '閲覧はページを開いた回数(人数ではない)。白抜きの点は手でつけた台帳(unityroom-metrics)の値。板は公開のランキングに見える件数で、期限の切れたゲストの記録は消える'}
    with open(os.path.join(DATA, 'unityroom_summary.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('unityroom summary', out['updated'], len(rows), '作')


if __name__ == '__main__':
    main()
