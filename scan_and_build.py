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
try:
    items = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else []
except Exception:
    items = []
known = {x.get("url") for x in items if x.get("url")}
new_count, feed_errors, feed_success = 0, [], 0

ATOM = "{http://www.w3.org/2005/Atom}"

def child_text(node, names):
    for name in names:
        found = node.find(name)
        if found is not None:
            if found.text and found.text.strip():
                return found.text.strip()
            href = found.attrib.get("href")
            if href:
                return href.strip()
    return ""

for src in CFG.get("feeds", []):
    try:
        req = Request(src["url"], headers={"User-Agent": "CryptoAutoCollector/2.0 (+public-feed-monitor)"})
        with urlopen(req, timeout=25) as response:
            raw = response.read(2_000_000)
        root = ET.fromstring(raw)
        entries = root.findall(".//item") or root.findall(f".//{ATOM}entry")
        feed_success += 1
        for entry in entries[:100]:
            title = child_text(entry, ["title", f"{ATOM}title"])
            link = child_text(entry, ["link", f"{ATOM}link"])
            desc = child_text(entry, ["description", "summary", f"{ATOM}summary", f"{ATOM}content"])
            if title and link.startswith("https://") and link not in known:
                clean = re.sub(r"<[^>]+>", " ", desc)
                clean = re.sub(r"\s+", " ", html.unescape(clean)).strip()[:900]
                items.append({
                    "title": title, "url": link, "source": src["name"],
                    "category": src.get("category", "other"), "region": src.get("region", "unknown"),
                    "summary": clean, "found": datetime.now(timezone.utc).isoformat(),
                    "status": "Нужно проверить официальный источник, страну, правила и вывод. Выплата не подтверждена.",
                    "income_confirmed": False
                })
                known.add(link)
                new_count += 1
    except Exception as exc:
        msg = f'{src.get("name", "feed")}: {type(exc).__name__}: {exc}'
        feed_errors.append(msg)
        print("FEED_ERROR [" + msg + "]")

items = items[-500:]
DATA.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

def esc(x): return html.escape(str(x or ""), quote=True)

def card(title, body, meta=""):
    return '<article class="card">' + (f'<small>{meta}</small>' if meta else '') + f'<h3>{title}</h3>{body}</article>'

feed_cards = []
for item in reversed(items):
    feed_cards.append(card(
        '<a href="'+esc(item.get("url"))+'" target="_blank" rel="noopener noreferrer">'+esc(item.get("title"))+'</a>',
        '<p>'+esc(item.get("summary") or "Описание не предоставлено источником.")+'</p><p class="warn">'+esc(item.get("status"))+'</p>',
        esc(item.get("source"))+" · "+esc(item.get("category"))+" · "+esc(item.get("found", "")[:10])
    ))

source_cards = []
for src in CFG.get("sources", []):
    name = esc(src.get("name")); url = src.get("url", "")
    title = '<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+name+'</a>' if url else name
    body = '<p>'+esc(src.get("requirements"))+"</p>"
    body += '<p><b>Режим:</b> '+esc(src.get("automation"))+" · <b>Капитал:</b> "+esc(src.get("capital_required"))+" · <b>Выплата:</b> "+esc(src.get("payout"))+"</p>"
    body += '<p><b>География:</b> '+esc(src.get("region"))+" · <b>Участие человека:</b> "+esc(src.get("human_action"))+"</p>"
    source_cards.append(card(title, body, esc(src.get("category"))+" · "+esc(src.get("status"))))

build = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
page = '''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Crypto Auto Collector</title><style>
*{box-sizing:border-box}body{margin:0;background:#0b1220;color:#eaf0fa;font:16px system-ui}main{max-width:1050px;margin:auto;padding:24px 16px}.hero,.card{background:#142139;border:1px solid #2a3d5d;border-radius:16px;padding:18px;margin:14px 0}h1{font-size:30px;margin:0}h2{margin-top:30px}h3{margin:8px 0}a{color:#8acbff}small,.muted{color:#a7b5ca}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}.stat{background:#20324e;border-radius:12px;padding:14px}.stat b{display:block;font-size:23px}.warn{color:#ffd58b;line-height:1.55}p{line-height:1.5}.pill{display:inline-block;border:1px solid #526987;border-radius:20px;padding:4px 9px;color:#c7d8ef;font-size:13px}</style><main>
<section class="hero"><h1>CRYPTO AUTO COLLECTOR</h1><p class="muted">Глобальный мониторинг криптовалютных возможностей · строгий режим автоматизации</p>
<div class="grid"><div class="stat"><b>'''+str(len(items))+'''</b>Публикаций в базе</div><div class="stat"><b>'''+str(new_count)+'''</b>Новых за этот запуск</div><div class="stat"><b>0 €</b>Подтверждённый чистый доход</div><div class="stat"><b>1 000 €</b>Цель в месяц — не прогноз</div></div>
<p class="warn"><b>Важно:</b> публикация или найденная программа не означает заработок. Доход учитывается только после фактического получения выводимой криптовалюты и вычета комиссий. Проверяйте доступность для Румынии и правила каждой программы.</p>
<p>Разрешено сейчас: чтение публичных RSS/Atom-лент и справочных страниц. Не выполняются регистрации, CAPTCHA, KYC, клики, задания, майнинг, staking-операции, подключение кошельков или транзакции.</p><p class="muted">Сборка: '''+build+''' · Успешно прочитано лент: '''+str(feed_success)+''' / '''+str(len(CFG.get("feeds", [])))+'''</p></section>
<h2>Новые публикации</h2>'''+(''.join(feed_cards) if feed_cards else '<p class="muted">Новых публикаций пока нет. Это не означает, что источников заработка нет.</p>')+'''
<h2>Каталог направлений и реальный статус</h2>'''+''.join(source_cards)+'''
<h2>Ошибки чтения лент</h2>'''+(''.join('<p class="warn">'+esc(e)+'</p>' for e in feed_errors) if feed_errors else '<p class="muted">В этой сборке ошибок чтения нет.</p>')+'''
<footer class="muted"><p>Система информационная. Она не хранит приватные ключи и не обещает доходность. Не вводите seed-фразы на сторонних сайтах.</p></footer></main></html>'''
(DOCS / "index.html").write_text(page, encoding="utf-8")
print(f"New entries: {new_count}; total: {len(items)}; feeds_ok: {feed_success}; feed_errors: {len(feed_errors)}")
