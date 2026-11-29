import json, re, html
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
CFG = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)
DATA = DOCS / "items.json"
items = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else []
known = {x.get("url") for x in items}
new_count = 0
feed_errors = []

for src in CFG.get("feeds", []):
    try:
        req = Request(src["url"], headers={"User-Agent": "CryptoAutoCollector/1.0"})
        root = ET.fromstring(urlopen(req, timeout=20).read())
        entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for entry in entries[:50]:
            def val(*tags):
                for tag in tags:
                    node = entry.find(tag)
                    if node is not None and node.text:
                        return node.text.strip()
                return ""
            title = val("title", "{http://www.w3.org/2005/Atom}title")
            link = val("link")
            if not link:
                node = entry.find("{http://www.w3.org/2005/Atom}link")
                link = node.attrib.get("href", "") if node is not None else ""
            desc = val("description", "summary", "{http://www.w3.org/2005/Atom}summary")
            if title and link.startswith("https://") and link not in known:
                items.append({"title":title,"url":link,"source":src["name"],"category":src.get("category","other"),
                    "summary":re.sub(r"<[^>]+>"," ",desc)[:700],"found":datetime.now(timezone.utc).isoformat(),
                    "status":"Нужно проверить условия; выплата не подтверждена"})
                known.add(link)
                new_count += 1
    except Exception as exc:
        msg=f'{src.get("name","feed")}: {type(exc).__name__}: {exc}'
        feed_errors.append(msg)
        print("FEED_ERROR ["+msg+"]")

items = items[-500:]
DATA.write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding="utf-8")
def esc(x): return html.escape(str(x or ""),quote=True)

feed_cards=[]
for item in reversed(items):
    feed_cards.append('<article class="card"><small>'+esc(item.get("source"))+' · '+esc(item.get("category"))+'</small>'
      '<h3><a href="'+esc(item.get("url"))+'" target="_blank" rel="noopener noreferrer">'+esc(item.get("title"))+'</a></h3>'
      '<p>'+esc(item.get("summary") or "Описание не предоставлено источником.")+'</p>'
      '<small>'+esc(item.get("status"))+' · '+esc(item.get("found","")[:10])+'</small></article>')

source_cards=[]
for src in CFG.get("sources",[]):
    url=src.get("url")
    name=esc(src.get("name"))
    link='<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+name+'</a>' if url else name
    source_cards.append('<article class="card"><small>'+esc(src.get("category"))+' · Статус: '+esc(src.get("status"))+'</small>'
      '<h3>'+link+'</h3><p>'+esc(src.get("requirements"))+'</p><p><b>Автоматизация:</b> '+esc(src.get("automation"))+
      ' · <b>Капитал:</b> '+esc(src.get("capital_required"))+' · <b>Выплаты:</b> '+esc(src.get("payout"))+'</p></article>')

build=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Crypto Auto Collector</title><style>
*{box-sizing:border-box}body{margin:0;background:#0b1220;color:#eaf0fa;font:16px system-ui}
main{max-width:1000px;margin:auto;padding:24px 16px}.hero,.card{background:#142139;border:1px solid #2a3d5d;border-radius:16px;padding:18px;margin:14px 0}
h1{font-size:30px;margin:0}h2{margin-top:28px}h3{margin:8px 0}a{color:#8acbff}small,.muted{color:#a7b5ca}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}.stat{background:#20324e;border-radius:12px;padding:14px}
.stat b{display:block;font-size:22px}.warning{color:#ffd58b;line-height:1.55}p{line-height:1.5}</style><main>
<section class="hero"><h1>CRYPTO AUTO COLLECTOR</h1><p class="muted">Мониторинг разрешённых криптовалютных вознаграждений</p>
<div class="grid"><div class="stat"><b>'''+str(len(items))+'''</b>Публикаций в базе</div><div class="stat"><b>1 000 €</b>Цель в месяц — не гарантия</div>
<div class="stat"><b>0 €</b>Подтверждённый доход, пока нет проверенных выплат</div></div>
<p class="warning">Строгий режим: только публичные источники и официальные API, где автоматизация разрешена. Нет обхода CAPTCHA,
фальшивых аккаунтов, автоматического выполнения заданий или транзакций. Тестовые токены не считаются денежным доходом.
Не публикуйте seed-фразы и приватные ключи.</p><p class="muted">Последняя сборка: '''+build+''' · Новых записей: '''+str(new_count)+'''</p></section>
<h2>Новые публикации из подключённых лент</h2>'''+(''.join(feed_cards) if feed_cards else '<p class="muted">Пока нет публикаций из RSS/Atom.</p>')+'''
<h2>Направления мониторинга и статус интеграций</h2>'''+''.join(source_cards)+'''
<h2>Ошибки источников</h2>'''+(''.join('<p class="warning">'+esc(e)+'</p>' for e in feed_errors) if feed_errors else '<p class="muted">Ошибок лент в этой сборке нет.</p>')+'''
</main></html>'''
(DOCS/"index.html").write_text(page,encoding="utf-8")
print(f"New entries: {new_count}; total: {len(items)}")
