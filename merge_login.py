# ログインの要る数字(note の閲覧数、unityroom の日ごとの PV/UU と板の総数)を取り込む。
# GitHub Actions では取らない(パスワードや合い鍵を GitHub に置かないため)。PC の予定タスク(毎朝8時の unityroom の計測)が、
# ログイン済みの Chrome で読んだ値を JSON にして、このスクリプトに渡す。PC が止まっていた日は空きになる。
#   使い方: python merge_login.py 受け取ったJSON
#   受け取る形: {"taken": "YYYY-MM-DD HH:MM",
#                "note": {"calc": "集計の時刻", "total_pv": 1234, "notes": {"nキー": 閲覧, ...}},            (無ければ省く)
#                "unityroom": {"pvuu": {"作品ID": {"YYYY-MM-DD": [PV, UU], ...}, ...},
#                              "boards": {"作品ID": [板1の件数, 板2の件数], ...}}}                           (無ければ省く)
import json, os, sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')


def load(name, empty):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else empty


def save(name, obj):
    with open(os.path.join(DATA, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def main(path):
    src = json.load(open(path, encoding='utf-8'))
    day = src['taken'][:10]
    msg = []
    if src.get('note'):
        n = load('note_login.json', {})
        n[day] = {'taken': src['taken'], 'calc': src['note'].get('calc'), 'total_pv': src['note'].get('total_pv'),
                  'notes': src['note'].get('notes', {})}
        save('note_login.json', dict(sorted(n.items())))
        msg.append(f"note 閲覧 {n[day]['total_pv']}")
    if src.get('unityroom'):
        u = load('unityroom_login.json', {'pvuu': {}, 'boards': {}})
        for gid, days in (src['unityroom'].get('pvuu') or {}).items():
            if isinstance(days, str):        # 短い書き方 "MM-DD,PV,UU;MM-DD,PV,UU;…" も受ける(年は取った日の年。月が先なら前の年)
                y, m0 = int(day[:4]), int(day[5:7])
                days = {f"{y - (1 if int(p.split(',')[0][:2]) > m0 else 0)}-{p.split(',')[0]}": [int(p.split(',')[1]), int(p.split(',')[2])]
                        for p in days.split(';') if p.count(',') == 2}
            g = u['pvuu'].setdefault(gid, {})
            for d, v in days.items():
                g[d] = v                     # 日ごとの値は後から確定するので、新しい読みで上書き
            u['pvuu'][gid] = dict(sorted(g.items()))
        if src['unityroom'].get('boards'):
            u['boards'][day] = src['unityroom']['boards']
            u['boards'] = dict(sorted(u['boards'].items()))
        save('unityroom_login.json', u)
        msg.append(f"unityroom {len(src['unityroom'].get('pvuu') or {})}作")
    print(day, ' / '.join(msg) or '取り込む物なし')


if __name__ == '__main__':
    main(sys.argv[1])
