"""Выкладка статьи на teyes-yar.ru: папка статьи + карточка первой в списке /blog/.
Запуск: python3 sayt/vylozhit.py sayt/<папка>
Перед правкой blog/index.html кладёт копию в sayt/bekap/ (мак) и ~/bekap/ (сервер, вне сайта).
"""
import json, re, subprocess, sys, html, datetime
from pathlib import Path
H = "zvuk-na-volge"; ROOT = "/var/www/zvuk-blog/blog"
papka = Path(sys.argv[1]); s = json.loads((papka / "statya.json").read_text()); slug = s["slug"]
out = papka / "out" / slug
def sh(cmd, inp=None):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", H, cmd], input=inp, capture_output=True, text=True, check=True).stdout
# 1. статья
subprocess.run(["scp", "-q", "-r", str(out), f"{H}:{ROOT}/"], check=True)
sh(f"chmod 755 {ROOT}/{slug} && chmod 644 {ROOT}/{slug}/*")
# 2. список блога
idx = sh(f"cat {ROOT}/index.html")
if f'href="/blog/{slug}"' in idx:
    print("карточка уже есть – список не трогаю"); sys.exit(0)
ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
(Path("sayt/bekap") / f"blog-index-{ts}.html").write_text(idx)
sh(f"mkdir -p ~/bekap && cp {ROOT}/index.html ~/bekap/blog-index-{ts}.html")
li = re.search(r'<li class="blist__card"[^>]*>.*?</li>', idx, re.S).group(0)
e = html.escape
li = re.sub(r'href="[^"]*"', f'href="/blog/{slug}"', li, count=1)
li = re.sub(r'<img src="[^"]*" alt="[^"]*"', f'<img src="/blog/{slug}/cover.webp" alt="{e(s["cover_alt"])}"', li, count=1)
for cls, val in (("bcard__meta mono", s["eyebrow"]), ("bcard__title", s["h1"]), ("bcard__lead", s.get("card_lead", s["description"]))):
    li = re.sub(rf'(<span class="{cls}"[^>]*>).*?(</span>)', lambda m: m.group(1) + e(val) + m.group(2), li, count=1, flags=re.S)
idx2, n = re.subn(r'(<ul class="blist"[^>]*>\s*)', lambda m: m.group(1) + li + " ", idx, count=1)
assert n == 1, "не нашёл список blist"
m = re.search(r'("@type":"ItemList","itemListElement":\[)(.*?)(\]\})', idx2, re.S)
if m:
    items = json.loads("[" + m.group(2) + "]")
    items.insert(0, {"@type": "ListItem", "name": s["h1"], "url": f"https://teyes-yar.ru/blog/{slug}"})
    for i, it in enumerate(items, 1): it["position"] = i
    items = [{"@type": it["@type"], "position": it["position"], "name": it["name"], "url": it["url"]} for it in items]
    idx2 = idx2[:m.start(2)] + json.dumps(items, ensure_ascii=False, separators=(",", ":"))[1:-1] + idx2[m.end(2):]
sh(f"cat > {ROOT}/index.html.new && mv {ROOT}/index.html.new {ROOT}/index.html && chmod 644 {ROOT}/index.html", idx2)
print("выложено:", f"https://teyes-yar.ru/blog/{slug}/", "| копия списка:", f"sayt/bekap/blog-index-{ts}.html")
