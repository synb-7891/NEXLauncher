import json, os, sys, urllib.request

TOK = open(r'D:\NEXLauncher\release\.github-token').read().strip()
OWNER, REPO = 'synb-7891', 'NEXLauncher'
TAG = 'v4.0.13'

BODY = """## NEX Launcher v4.0.13

### 新增：前置 mod 自动补齐（PCL2 / HMCL 同款机制）
- 在资源页安装任意模组时，**必需前置自动识别、自动下载**，不用再手动勾选
- 前置的前置也会递归补齐（广度优先 + 去重防死循环），版本被 pin 死的前置严格按 pin 版本安装
- 已存在于 mods 目录的前置自动跳过，不会重复下载；补完弹提示告诉你补了哪些

### 新增：更新提醒弹窗
- 后台检测到新版本并自动下载完成后，界面右下角弹出醒目提醒（10 秒横幅），不再静默到无感知

### 新增：设置页「版本与更新」检测
- 设置页新增版本卡：当前版本 / 最新版本实时对比，「已是最新 / 可更新到 vX.XX」一目了然
- 新增「检查更新」按钮，随时手动确认当前版本是否为最新

### 其他
- 侧栏与设置页版本号改为程序集驱动动态显示，不再出现「显示旧版本号」的问题

### 下载
- `NEXLauncher-4.0.13.zip`：解压出 `NEXLauncher.exe`，双击即用（Windows 10/11 x64）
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

# 1. 建 release（已存在则复用）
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

# 2. 上传资产
for name in ['NEXLauncher-4.0.13.zip', 'NEXLauncher-4.0.13-update.zip']:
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
