import json, re, html
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
SOURCES = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
DATA = ROOT / "docs" / "items.json"
DATA.parent.mkdir(exist_ok=True)

items = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else []
known = {x["url"] for x in items}
new_count = 0

for src in SOURCES["feeds"]:
    try:
        req = Request(src["url"], headers={"User-Agent": "FreeMoneyRadar/0.2"})
        root = ET.fromstring(urlopen(req, timeout=20).read())
        entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for entry in entries[:40]:
            def get(*names):
                for name in names:
                    node = entry.find(name)
                    if node is not None and node.text:
                        return node.text.strip()
                return ""
            title = get("title", "{http://www.w3.org/2005/Atom}title")
            link = get("link")
            if not link:
                node = entry.find("{http://www.w3.org/2005/Atom}link")
                link = node.attrib.get("href", "") if node is not None else ""
            desc = get("description", "summary", "{http://www.w3.org/2005/Atom}summary")
            if title and link.startswith("http") and link not in known:
                items.append({
                    "title": title, "url": link, "source": src["name"],
                    "category": src.get("category", "unclassified"),
                    "summary": re.sub(r"<[^>]+>", " ", desc)[:600],
                    "found": datetime.now(timezone.utc).isoformat(),
                    "status": "Требует проверки"
                })
                known.add(link)
                new_count += 1
    except Exception as exc:
        print(f"Feed error [{src['name']}]: {exc}")

items = items[-500:]
DATA.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

cards = []
for item in reversed(items):
    cards.append(
        '<article class="card"><small>' + html.escape(item["source"]) + ' · ' +
        html.escape(item["category"]) + ' · ' + html.escape(item["status"]) +
        '</small><h2><a href="' + html.escape(item["url"], quote=True) +
        '" target="_blank" rel="noopener">' + html.escape(item["title"]) +
        '</a></h2><p>' + html.escape(item.get("summary") or "Нет описания") +
        '</p><small>Добавлено: ' + html.escape(item.get("found", "")[:10]) +
        '</small></article>'
    )

page = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Free Money Radar</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0b1220;color:#eaf0fa;font:16px system-ui}
main{max-width:950px;margin:auto;padding:24px 16px}.hero,.card{background:#142139;border:1px solid #2a3d5d;border-radius:16px;padding:20px;margin:14px 0}
h1{font-size:30px;margin:0}.muted,small{color:#a7b5ca}a{color:#8acbff}.warning{color:#ffd58b;line-height:1.5}
.stats{display:flex;gap:12px;flex-wrap:wrap}.stat{background:#20324e;border-radius:12px;padding:14px;min-width:145px}.stat b{display:block;font-size:23px}
.card h2{font-size:19px;margin:8px 0}.card p{color:#d1d9e6;line-height:1.5}
</style><main><section class="hero"><h1>FREE MONEY RADAR</h1>
<p class="muted">Автоматический мониторинг открытых публикаций · Румыния</p>
<div class="stats"><div class="stat"><b>ITEMCOUNT</b><span>Публикаций в базе</span></div>
<div class="stat"><b>0 €</b><span>Подтверждённый доход</span></div>
<div class="stat"><b>Ежедневно</b><span>Плановое обновление</span></div></div>
<p class="warning">Внимание: найденная публикация не означает гарантированный заработок.
Проверяйте правила, регион, требования и репутацию платформы. Не отправляйте депозиты,
не сообщайте seed-фразы и приватные ключи. Опросы, регистрации и KYC не выполняются автоматически.</p>
<p class="muted">Последняя сборка: BUILDTIME · Новых записей за этот запуск: NEWCOUNT</p>
</section><h2>Последние публикации</h2>CARDS</main></html>"""
page = page.replace("ITEMCOUNT", str(len(items))).replace(
    "BUILDTIME", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
).replace("NEWCOUNT", str(new_count)).replace("CARDS", "\n".join(cards) or "<p>Пока нет записей.</p>")
(ROOT / "docs" / "index.html").write_text(page, encoding="utf-8")
print(f"New entries: {new_count}; total: {len(items)}")
