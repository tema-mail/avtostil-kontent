"""Сборка статьи блога teyes-yar.ru по шаблону живой статьи сайта.
Запуск: python3 sayt/sobrat.py sayt/<папка>   (в папке statya.json и cover.png)
Шаблон: живая /blog/ustanovka-avtozapuska-yaroslavl/ (шапка, стили, форма, подвал – как у сайта).
Выход: sayt/<папка>/out/<slug>/index.html и cover.webp – это и кладётся на сервер.
"""
import html, json, re, shutil, subprocess, sys, urllib.request
from pathlib import Path

SITE = "https://teyes-yar.ru"
OBRAZEC = "/blog/ustanovka-avtozapuska-yaroslavl/"


def zamena(t, old, new, count=1):
    n = t.count(old)
    if n < 1:
        sys.exit(f"нет в шаблоне: {old[:80]}")
    return t.replace(old, new) if count == 0 else t.replace(old, new, count)


def main(papka: Path):
    s = json.loads((papka / "statya.json").read_text())
    slug, url = s["slug"], f"{SITE}/blog/{s['slug']}/"
    t = subprocess.run(["curl", "-sS", "--max-time", "30", SITE + OBRAZEC], capture_output=True, text=True, check=True).stdout
    e = html.escape

    # head
    t = re.sub(r"<title>.*?</title>", f"<title>{e(s['title'])}</title>", t, count=1, flags=re.S)
    old_desc = re.search(r'<meta name="description" content="([^"]*)"', t).group(1)
    old_title = re.search(r'<meta property="og:title" content="([^"]*)"', t).group(1)
    t = t.replace(old_desc, e(s["description"])).replace(old_title, e(s["title"]))
    t = t.replace(SITE + OBRAZEC, url).replace(SITE + OBRAZEC.rstrip("/"), url)
    t = t.replace('<meta property="og:type" content="website">', '<meta property="og:type" content="article">')
    t = zamena(t, f'{SITE}/zv/og-zvuk-na-volge.jpg', f'{url}cover.webp')
    t = re.sub(r'"@type":"BlogPosting".*?</script>',
               '"@type":"BlogPosting","headline": ' + json.dumps(s["h1"], ensure_ascii=False)
               + ',"description": ' + json.dumps(s["description"], ensure_ascii=False)
               + f',"image":"{url}cover.webp","datePublished": "{s["date"]}","dateModified": "{s["date"]}"'
               + f',"inLanguage":"ru","mainEntityOfPage":"{url}","url":"{url}"'
               + ',"publisher":{"@type":"Organization","name":"Звук на Волге","logo":{"@type":"ImageObject","url":"https://teyes-yar.ru/zv/logo-color.png"}}}</script>',
               t, count=1, flags=re.S)
    t = re.sub(r'("position":3,"name": )"[^"]*"', lambda m: m.group(1) + json.dumps(s["crumb"], ensure_ascii=False), t, count=1)
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in s["faq"]]}
    t = zamena(t, "</head>", '<script type="application/ld+json">' + json.dumps(faq, ensure_ascii=False) + "</script></head>")

    # первый экран
    t = re.sub(r'(<nav class="crumbs mono"[^>]*>.*?<span[^>]*>).*?(</span>)', lambda m: m.group(1) + e(s["crumb"]) + m.group(2), t, count=1, flags=re.S)
    t = re.sub(r'(<p class="phero__eyebrow mono"[^>]*>).*?(</p>)', lambda m: m.group(1) + e(s["eyebrow"]) + m.group(2), t, count=1, flags=re.S)
    t = re.sub(r'(<h1 class="phero__h1"[^>]*>).*?(</h1>)', lambda m: m.group(1) + e(s["h1"]) + m.group(2), t, count=1, flags=re.S)
    t = re.sub(r'(<p class="phero__lead"[^>]*>).*?(</p>)', lambda m: m.group(1) + e(s["lead"]) + m.group(2), t, count=1, flags=re.S)
    t = re.sub(r'<img src="/blog/ustanovka-avtozapuska-yaroslavl\.jpg" alt="[^"]*"',
               f'<img src="/blog/{slug}/cover.webp" alt="{e(s["cover_alt"])}"', t, count=1)

    # тело: от <div class="ptext"...> до конца секции
    m = re.search(r'(<div class="ptext"[^>]*>)(.*?)(</div>\s*</div>\s*</section>)', t, flags=re.S)
    if not m:
        sys.exit("не нашёл тело статьи в шаблоне")
    faq_html = '<h2 class="ptext__h2">Частые вопросы</h2>\n' + "\n".join(
        f'<h3 class="ptext__h3">{e(q)}</h3>\n<p>{e(a)}</p>' for q, a in s["faq"])
    body = s["body"] + "\n" + faq_html + "\n" + s["kontakty"]
    cid = re.search(r'data-astro-cid-\w+', m.group(1))
    if cid:  # классы стилей шаблона держатся на data-astro-cid – проставляем их своим тегам
        body = re.sub(r"<(p|h2|h3|ul|ol|li|div|a|strong|em|span)(\s|>)", lambda x: f"<{x.group(1)} {cid.group(0)}{x.group(2)}", body)
    cta = re.search(r'<div class="ptext__cta"[^>]*>.*?</div>', m.group(2), flags=re.S).group(0)
    body = re.sub(r"\[\[CTA:(.*?)\]\]", lambda x: re.sub(r'(<span class="btn__label"[^>]*>).*?(</span>)', lambda y: y.group(1) + e(x.group(1)) + y.group(2), cta, count=1, flags=re.S), body)
    t = t[:m.start(2)] + body + t[m.end(2):]

    # «Ещё из блога»
    m = re.search(r'(<ul class="pother"[^>]*>)(.*?)(</ul>)', t, flags=re.S)
    li_obr = re.search(r"<li[^>]*>.*?</li>", m.group(2), flags=re.S).group(0)
    items = ""
    for href, meta, title in s["other"]:
        li = re.sub(r'href="[^"]*"', f'href="{href}"', li_obr, count=1)
        li = re.sub(r'(<span class="omin__meta mono"[^>]*>).*?(</span>)', lambda x: x.group(1) + meta + x.group(2), li, count=1, flags=re.S)
        li = re.sub(r'(<span class="omin__title"[^>]*>).*?(</span>)', lambda x: x.group(1) + e(title) + x.group(2), li, count=1, flags=re.S)
        items += li
    t = t[:m.start(2)] + items + t[m.end(2):]

    # источник заявки формы
    t, n = re.subn(r"(source&quot;: \[0, &quot;)[^&]*(&quot;)", lambda x: x.group(1) + e(s["source"]) + x.group(2), t)
    if n != 1:
        sys.exit(f"источник формы: замен {n}, ждал 1")

    ostatok = [w for w in ("Установка автозапуска", "ustanovka-avtozapuska-yaroslavl", "Kia Sportage") if w in t.replace("\xa0", " ")]
    out = papka / "out" / slug
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(t)
    if (papka / "cover-zv.webp").exists():  # фирменная обложка (oblozhka.py) – главнее голого фото
        shutil.copy(papka / "cover-zv.webp", out / "cover.webp")
    else:
        subprocess.run(["python3", "-c", "from PIL import Image;im=Image.open('%s').convert('RGB');im.thumbnail((1200,900));im.save('%s','WEBP',quality=82)"
                        % (papka / "cover.png", out / "cover.webp")], check=True)
    print("собрано:", out, "| следы шаблона:", ostatok or "нет")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
