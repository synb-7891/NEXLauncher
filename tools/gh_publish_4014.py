import json, os, urllib.request

TOK = open(r'D:\NEXLauncher\release\.github-token').read().strip()
OWNER, REPO = 'synb-7891', 'NEXLauncher'
TAG = 'v4.0.14'

BODY = """## NEX Launcher v4.0.14

### 调整
- 模组资源下载页移除无效的 CurseForge 切换入口（该镜像从未真正接入，点击只弹提示）
- 资源搜索统一走 Modrinth 全量资源，界面更干净

### 下载
- `NEXLauncher-4.0.14.zip`：解压出 `NEXLauncher.exe`，双击即用（Windows 10/11 x64）
"""

def api(path, method='GET', data=None, raw=False, ctype=None):
    req = urllib.request.Request('https://api.github.com' + path, method=method)
    req.add_header('Authorization', 'Bearer ' + TOK)
    req.add_header('Accept', 'application/vnd.github+json')
    req.add_header('User-Agent', 'NEX')
    if data is not None:
        req.data = data
        req.add_header('Content-Type', ctype or 'application/json; charset=utf-8')
    with urllib.request.urlopen(req, timeout=900) as r:
        body = r.read()
        return body if raw else json.loads(body.decode() or '{}')

rel = None
try:
    rel = api(f'/repos/{OWNER}/{REPO}/releases/tags/{TAG}')
    print('release exists', rel['id'])
except Exception:
    rel = api(f'/repos/{OWNER}/{REPO}/releases', method='POST', data=json.dumps({
        'tag_name': TAG, 'name': f'NEX Launcher {TAG}', 'body': BODY,
        'draft': False, 'prerelease': False
    }, ensure_ascii=False).encode('utf-8'))
    print('release created', rel['id'])

assets = {a['name']: a['id'] for a in rel.get('assets', [])}
for name in ['NEXLauncher-4.0.14.zip', 'NEXLauncher-4.0.14-update.zip']:
    path = os.path.join(r'D:\NEXLauncher\dist', name)
    size = os.path.getsize(path)
    if name in assets:
        api(f'/repos/{OWNER}/{REPO}/releases/assets/{assets[name]}', method='DELETE')
        print('deleted old asset', name)
    up = rel['upload_url'].split('{')[0] + '?name=' + urllib.request.quote(name)
    req = urllib.request.Request(up, method='POST', data=open(path, 'rb').read())
    req.add_header('Authorization', 'Bearer ' + TOK)
    req.add_header('Content-Type', 'application/octet-stream')
    req.add_header('User-Agent', 'NEX')
    with urllib.request.urlopen(req, timeout=1800) as r:
        a = json.loads(r.read().decode())
    print('uploaded', a['name'], a['size'], 'expected', size)
