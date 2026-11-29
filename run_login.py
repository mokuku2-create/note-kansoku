# 毎朝の予定タスクが、毎回まったく同じ形で呼ぶための入口(許可を一度で済ませるため。日付やファイル名をコマンドに入れない)。
#   python -I D:\ClaudProject5\note-kansoku\run_login.py
# inbox/login.json(予定タスクが書く。git には入れない)を取り込み、まとめを作り直して、コミットと push までする。
import os, subprocess, sys
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
INBOX = os.path.join(HERE, 'inbox', 'login.json')
PY = sys.executable
sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # Windows の画面は cp932 なので、文字化けで止まらないように
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', GIT_TERMINAL_PROMPT='0')


def run(*args, check=True):
    r = subprocess.run(list(args), cwd=HERE, capture_output=True, env=ENV)
    raw = r.stdout + r.stderr
    try:
        out = raw.decode('utf-8').strip()
    except UnicodeDecodeError:          # -I で動く子は PYTHONIOENCODING を見ないので、画面の文字コード(cp932)で出てくる
        out = raw.decode('cp932', errors='replace').strip()
    if out:
        print(out)
    if check and r.returncode != 0:
        print(f'止まった: {" ".join(args)}(終了コード {r.returncode})')
        sys.exit(r.returncode)
    return r.returncode


def main():
    if not os.path.exists(INBOX):
        print(f'受け取るファイルが無い: {INBOX}')
        return 1
    run('git', 'pull', '-q', '--rebase', '--autostash')
    run(PY, '-I', 'merge_login.py', INBOX)
    run(PY, '-I', 'analyze.py')
    run(PY, '-I', 'analyze_unityroom.py')
    run('git', 'add', 'data')
    if run('git', 'diff', '--cached', '--quiet', check=False) == 0:
        print('変わりなし(コミットしない)')
        return 0
    day = datetime.now(timezone(timedelta(hours=9))).strftime('%Y-%m-%d %H:%M')
    run('git', 'commit', '-q', '-m', f'ログインの数字 {day}')
    r = subprocess.run(['git', 'push', '-q'], cwd=HERE, capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV, timeout=120)
    if r.returncode != 0:
        print('push できなかった(認証が要るかもしれない):', (r.stderr or '').strip()[:200])
        return 2
    print('push した')
    os.replace(INBOX, INBOX + '.done')   # 同じ物を二度取り込まないよう、済んだ印に名前を変える
    return 0


if __name__ == '__main__':
    sys.exit(main())
