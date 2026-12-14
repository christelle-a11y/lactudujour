#!/usr/bin/env python3
"""Générateur du site « L'actu du jour ».

Lit tous les fichiers data/AAAA-MM-JJ.json et produit :
  - index.html                         : l'édition la plus récente
  - editions/AAAA-MM-JJ.html           : chaque édition (archives)
  - articles/AAAA-MM-JJ/<slug>.html    : une page par article
  - archives.html                      : la liste des éditions
Usage : python3 build.py
"""
import glob
import html
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://lactudujour.ch"
EDITEUR = {"nom": "Artamedia", "adresse": "1942 Levron", "pays": "Suisse", "email": "info@lactudujour.ch"}
# Identifiant AdSense (ex. "ca-pub-1234567890123456"). Laisser vide tant que le compte n'est pas validé :
# aucun code publicitaire n'est alors inséré dans les pages.
ADSENSE_CLIENT = ""
e = lambda s: html.escape(str(s), quote=True)  # échappe tout texte injecté dans le HTML


# ---------- Illustrations dessinées (SVG), utilisées quand il n'y a pas de photo libre ----------
def picto(name, alt):
    """Retourne une illustration SVG 16:9 selon le thème demandé."""
    bodies = {
        # Usine en feu : silhouette d'usine, cheminées, lueur et fumée
        "usine": '<rect width="1600" height="900" fill="#1d1d1d"/><circle cx="1050" cy="520" r="330" fill="#e4002b" opacity=".35"/><circle cx="1050" cy="560" r="200" fill="#ff7a00" opacity=".55"/>'
                 '<g fill="#5a5a5a"><circle cx="420" cy="230" r="90"/><circle cx="520" cy="170" r="110"/><circle cx="660" cy="150" r="80"/><circle cx="1180" cy="220" r="120"/><circle cx="1320" cy="160" r="90"/></g>'
                 '<g fill="#0a0a0a"><rect x="380" y="300" width="70" height="320"/><rect x="560" y="260" width="70" height="360"/><path d="M200 900V600l250-140v140l250-140v140l250-140v140l250-140v140l250-140v440z"/></g>'
                 '<path d="M980 900l50-220 40 120 50-180 50 200 40-90 40 170z" fill="#ffb000"/>',
        # Séisme : sol fissuré, maisons inclinées
        "seisme": '<rect width="1600" height="900" fill="#efe6d8"/><rect y="560" width="1600" height="340" fill="#b9a68a"/>'
                  '<path d="M0 560h1600" stroke="#0e0e0e" stroke-width="8"/>'
                  '<path d="M760 560l-40 90 70 60-60 90 50 100" fill="none" stroke="#0e0e0e" stroke-width="14" stroke-linejoin="round"/>'
                  '<g transform="rotate(-8 450 560)"><rect x="330" y="360" width="240" height="200" fill="#fff" stroke="#0e0e0e" stroke-width="8"/><path d="M310 370l140-120 140 120z" fill="#e4002b" stroke="#0e0e0e" stroke-width="8"/></g>'
                  '<g transform="rotate(7 1150 560)"><rect x="1030" y="380" width="240" height="180" fill="#fff" stroke="#0e0e0e" stroke-width="8"/><path d="M1010 390l140-120 140 120z" fill="#e4002b" stroke="#0e0e0e" stroke-width="8"/></g>'
                  '<g fill="none" stroke="#0e0e0e" stroke-width="8" opacity=".5"><path d="M180 200q40-30 80 0t80 0"/><path d="M1300 160q40-30 80 0t80 0"/></g>',
        # Réseau en panne : téléphone, bulle de discussion barrée
        "reseau": '<rect width="1600" height="900" fill="#e4002b"/><rect x="600" y="110" width="400" height="700" rx="50" fill="#0e0e0e"/><rect x="630" y="170" width="340" height="560" rx="12" fill="#fff"/>'
                  '<path d="M690 300h220a30 30 0 0 1 30 30v130a30 30 0 0 1-30 30H760l-60 50v-50h-10a30 30 0 0 1-30-30V330a30 30 0 0 1 30-30z" fill="#f1f1f1" stroke="#0e0e0e" stroke-width="8"/>'
                  '<path d="M730 350l140 100M870 350L730 450" stroke="#e4002b" stroke-width="22" stroke-linecap="round"/>'
                  '<g fill="none" stroke="#fff" stroke-width="22" stroke-linecap="round" opacity=".9"><path d="M1130 380a180 180 0 0 1 0 200"/><path d="M1220 320a280 280 0 0 1 0 320"/><path d="M470 380a180 180 0 0 0 0 200"/><path d="M380 320a280 280 0 0 0 0 320"/></g>',
        # Pétrolier en mer : coque, vagues, flamme
        "petrole": '<rect width="1600" height="900" fill="#0f2740"/><rect y="560" width="1600" height="340" fill="#123a5c"/>'
                   '<path d="M300 520h900l-80 140H380z" fill="#0a0a0a"/><rect x="980" y="400" width="140" height="120" fill="#0a0a0a"/><rect x="1020" y="360" width="40" height="40" fill="#0a0a0a"/>'
                   '<rect x="420" y="490" width="520" height="30" fill="#e4002b"/>'
                   '<path d="M640 490c-30-60 20-90 10-150 50 40 70 90 40 150z" fill="#ffb000"/>'
                   '<g fill="none" stroke="#2f6a96" stroke-width="10" stroke-linecap="round"><path d="M80 720q60-30 120 0t120 0"/><path d="M1260 760q60-30 120 0t120 0"/><path d="M640 820q60-30 120 0t120 0"/></g>',
        # Journal générique : colonnes de texte
        "journal": '<rect width="1600" height="900" fill="#f1f1f1"/><rect x="380" y="140" width="840" height="620" fill="#fff" stroke="#0e0e0e" stroke-width="10"/>'
                   '<rect x="440" y="200" width="720" height="70" fill="#0e0e0e"/><rect x="440" y="310" width="340" height="220" fill="#e4002b"/>'
                   '<g fill="#0e0e0e"><rect x="820" y="310" width="340" height="18"/><rect x="820" y="350" width="300" height="18"/><rect x="820" y="390" width="340" height="18"/><rect x="820" y="430" width="260" height="18"/><rect x="440" y="570" width="720" height="18"/><rect x="440" y="610" width="680" height="18"/><rect x="440" y="650" width="700" height="18"/></g>',
    }
    body = bodies.get(name, bodies["journal"])
    return f'<svg viewBox="0 0 1600 900" role="img" aria-label="{e(alt)}" preserveAspectRatio="xMidYMid slice">{body}</svg>'


def media(a, big=False):
    """Bloc image : photo Unsplash (avec crédit) ou illustration dessinée."""
    img = a["image"]
    if img.get("type") == "photo":
        w = 1600 if big else 900
        src = f'{img["src"]}?w={w}&q=75&auto=format&fit=crop'
        return f'<div class="media"><img src="{e(src)}" alt="{e(img["alt"])}" loading="lazy"></div>'
    return f'<div class="media">{picto(img.get("picto", "journal"), img.get("alt", ""))}</div>'


def credit(a):
    """Ligne de crédit photo (obligation de bonne pratique Unsplash) ou mention d'illustration."""
    img = a["image"]
    if img.get("type") == "photo":
        return (f'<p class="credit">Photo : <a href="{e(img["page_url"])}">{e(img["author"])}</a> / '
                f'<a href="https://unsplash.com">Unsplash</a> — image d\'illustration</p>')
    return '<p class="credit">Illustration : L\'actu du jour</p>'


def ad_slot():
    """Emplacement publicitaire : vide tant que ADSENSE_CLIENT n'est pas renseigné."""
    if not ADSENSE_CLIENT:
        return ""
    return (f'<div class="ad"><span>Publicité</span><ins class="adsbygoogle" style="display:block" data-ad-client="{e(ADSENSE_CLIENT)}" '
            'data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>')


# ---------- Gabarit commun ----------
def adsense_head():
    """Script AdSense (et sa plateforme de consentement) seulement si le compte est configuré."""
    if not ADSENSE_CLIENT:
        return ""
    return f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={e(ADSENSE_CLIENT)}" crossorigin="anonymous"></script>\n'


def page(title, desc, body, prefix, canonical, date_label=""):
    """Page HTML complète avec en-tête, navigation et pied de page."""
    return f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<link rel="canonical" href="{e(canonical)}">
<link rel="stylesheet" href="{prefix}assets/style.css">
{adsense_head()}</head>
<body>
<header>
 <div class="wrap">
  <div class="top">
   <a class="brand" href="{prefix}index.html">L'actu <b>du jour</b></a>
   <div class="date">{e(date_label)}</div>
  </div>
  <nav class="scroll">
   <a href="{prefix}index.html#une">À la une</a><a href="{prefix}index.html#suisse">Suisse</a><a href="{prefix}index.html#monde">Monde</a><a href="{prefix}index.html#eco">Tech &amp; éco</a><a href="{prefix}index.html#sport">Sport</a><a href="{prefix}index.html#tendances">Tendances</a><a href="{prefix}archives.html">Archives</a>
  </nav>
 </div>
</header>
{body}
<footer>
 <div class="wrap">
  <p><strong>L'actu du jour</strong> — revue de l'actualité suisse et internationale, choisie chaque matin parmi les sujets les plus recherchés sur Google en Suisse.</p>
  <p>Articles rédigés avec l'aide d'une intelligence artificielle à partir de plusieurs sources, citées en bas de chaque article. Les bilans et chiffres peuvent évoluer après publication.</p>
  <p>Photos : Unsplash, sous licence Unsplash. Illustrations : L'actu du jour.</p>
  <p class="links"><a href="{prefix}a-propos.html">À propos</a> · <a href="{prefix}contact.html">Contact</a> · <a href="{prefix}impressum.html">Impressum</a> · <a href="{prefix}protection-des-donnees.html">Protection des données</a> · <a href="{prefix}archives.html">Archives</a></p>
 </div>
</footer>
</body>
</html>
'''


def art_url(date, slug):
    return f"articles/{date}/{slug}.html"


def edition_body(d, prefix):
    """Corps d'une édition : une, rubriques, tendances."""
    arts = {a["slug"]: a for a in d["articles"]}
    une = arts[d["une"]]
    out = [f'''<section id="une" class="une"><div class="wrap">
<a class="card" href="{prefix}{art_url(d["date"], une["slug"])}">
 <div>{media(une, big=True)}</div>
 <div><div class="kicker">À la une · {e(une["rubrique"])}</div><h1>{e(une["title"])}</h1><p>{e(une["chapo"])}</p><span class="more">Lire l'article</span></div>
</a></div></section>''', ad_slot()]
    for i, sec in enumerate(d["sections"]):
        items = [a for a in d["articles"] if a["section"] == sec["id"] and a["slug"] != d["une"]]
        if not items:
            continue
        cards = "".join(
            f'<a href="{prefix}{art_url(d["date"], a["slug"])}">{media(a)}<div class="t">{e(a["rubrique"])}</div><h3>{e(a["title"])}</h3><p>{e(a["chapo"])}</p></a>'
            for a in items)
        alt = " alt" if i % 2 == 0 else ""
        if i == 2:
            out.append(ad_slot())
        out.append(f'<section id="{e(sec["id"])}" class="band{alt}"><div class="wrap"><h2>{e(sec["title"])}<i>.</i></h2><div class="grid">{cards}</div></div></section>')
    if d.get("trends"):
        bars = "".join(
            f'<li><b>{e(t["term"])}</b><div class="bar" style="width:{int(t["width"])}%"></div><em>{e(t["volume"])}</em></li>'
            for t in d["trends"])
        out.append(f'<section id="tendances" class="band"><div class="wrap"><h2>Ce que la Suisse cherche<i>.</i></h2><ul class="bars">{bars}</ul>'
                   f'<p class="note">{e(d.get("trends_note", ""))} Source : <a href="https://trends.google.com/trending?geo=CH">Google Trends Suisse</a>.</p></div></section>')
    return "\n".join(out)


def article_body(d, a, prefix):
    """Corps d'une page article : titre, chapô, image, texte, sources, autres articles."""
    paras = []
    for n, p in enumerate(a["body"]):
        if n == 3:
            paras.append(ad_slot())
        if p.startswith("## "):
            paras.append(f"<h2>{e(p[3:])}</h2>")
        else:
            paras.append(f"<p>{e(p)}</p>")
    essentiel = ""
    if a.get("essentiel"):
        essentiel = '<aside class="box"><h2>L\'essentiel en 3 points</h2><ul>' + "".join(f"<li>{e(x)}</li>" for x in a["essentiel"]) + "</ul></aside>"
    suisse = ""
    if a.get("suisse"):
        suisse = f'<aside class="box ch"><h2>Et pour la Suisse ?</h2><p>{e(a["suisse"])}</p></aside>'
    srcs = "".join(f'<li><a href="{e(s["url"])}">{e(s["name"])}</a></li>' for s in a.get("sources", []))
    others = [o for o in d["articles"] if o["slug"] != a["slug"]][:3]
    more = "".join(
        f'<a href="{prefix}{art_url(d["date"], o["slug"])}">{media(o)}<div class="t">{e(o["rubrique"])}</div><h3>{e(o["title"])}</h3></a>'
        for o in others)
    return f'''<article class="article">
 <div class="kicker">{e(a["rubrique"])}</div>
 <h1>{e(a["title"])}</h1>
 <p class="chapo">{e(a["chapo"])}</p>
 <p class="meta">{e(d["date_label"])} · mis à jour à {e(d["updated"])}</p>
 <figure>{media(a, big=True)}{credit(a)}</figure>
 {essentiel}
 <div class="body">{"".join(paras)}</div>
 {suisse}
 <div class="sources"><strong>Sources</strong><ul>{srcs}</ul></div>
 <a class="back" href="{prefix}index.html">← Retour à l'actu du jour</a>
</article>
<section class="band alt"><div class="wrap"><h2>À lire aussi<i>.</i></h2><div class="grid">{more}</div></div></section>'''


def static_pages():
    """Contenu des pages fixes. Les coordonnées viennent de EDITEUR."""
    ed = EDITEUR
    mail = f'<a href="mailto:{e(ed["email"])}">{e(ed["email"])}</a>'
    return {
        "impressum": ("Impressum", "Éditeur et contact du site L'actu du jour.", f"""
<p><strong>Éditeur et responsable du contenu</strong><br>{e(ed["nom"])}<br>{e(ed["adresse"])}<br>{e(ed["pays"])}</p>
<p><strong>Contact</strong><br>{mail}</p>
<p><strong>Rédaction</strong><br>Les articles sont rédigés avec l'aide d'une intelligence artificielle, à partir de sources publiques citées en bas de chaque article, sous la responsabilité de l'éditeur.</p>
<p><strong>Corrections et droit de réponse</strong><br>Si un article contient une erreur ou vous concerne, écrivez-nous à {mail}. Nous corrigeons dans les meilleurs délais.</p>
<p><strong>Photos</strong><br>Les photos proviennent d'Unsplash et sont utilisées selon la licence Unsplash ; elles illustrent le sujet et ne montrent pas l'événement décrit. Les illustrations sont créées par L'actu du jour.</p>
<p><strong>Liens externes</strong><br>Nous ne sommes pas responsables du contenu des sites vers lesquels nous renvoyons.</p>"""),
        "protection-des-donnees": ("Protection des données", "Comment L'actu du jour traite vos données.", f"""
<p>Le responsable du traitement est {e(ed["nom"])}, {e(ed["adresse"])}, {e(ed["pays"])} ({mail}). Nous respectons la loi fédérale sur la protection des données (nLPD) et, pour les visiteurs de l'Union européenne, le RGPD.</p>
<h2>Données collectées</h2>
<p>Le site ne propose ni compte, ni formulaire, ni commentaire. Lors de votre visite, notre hébergeur enregistre des données techniques (adresse IP, date et heure, page consultée, navigateur) dans ses journaux, afin d'assurer le fonctionnement et la sécurité du site.</p>
<h2>Contenus de tiers</h2>
<p>La police de caractères est hébergée sur notre site. Les photos sont chargées depuis les serveurs d'Unsplash (images.unsplash.com), qui reçoivent à cette occasion votre adresse IP.</p>
<h2>Publicité et cookies</h2>
<p>Le site est financé par la publicité. Lorsque des annonces sont affichées, elles sont fournies par Google AdSense (Google Ireland Limited), qui peut utiliser des cookies pour diffuser et mesurer les annonces et, avec votre accord, les personnaliser. Un bandeau vous permet d'accepter ou de refuser ces cookies et de modifier votre choix à tout moment. Ces données peuvent être traitées hors de Suisse, notamment aux États-Unis. Plus d'informations : <a href="https://policies.google.com/technologies/ads">policies.google.com/technologies/ads</a>.</p>
<h2>Vos droits</h2>
<p>Vous pouvez demander l'accès à vos données, leur rectification ou leur effacement, et vous opposer à leur traitement, en écrivant à {mail}.</p>"""),
        "a-propos": ("À propos", "Ce qu'est L'actu du jour et comment le site est fait.", f"""
<p><strong>L'actu du jour</strong> est un site d'information gratuit qui résume chaque matin l'actualité suisse et internationale.</p>
<h2>Comment nous choisissons les sujets</h2>
<p>Chaque matin, nous partons des recherches qui progressent le plus sur Google en Suisse, puis nous retenons les sujets d'actualité les plus importants du jour.</p>
<h2>Comment les articles sont rédigés</h2>
<p>Les articles sont rédigés avec l'aide d'une intelligence artificielle, à partir de plusieurs sources publiques vérifiées et toujours citées en bas de page. Chaque article est accompagné de « L'essentiel en 3 points » et, quand c'est pertinent, d'un éclairage « Et pour la Suisse ? ».</p>
<h2>Qui sommes-nous</h2>
<p>L'actu du jour est édité par {e(ed["nom"])}, à {e(ed["adresse"].split(" ", 1)[-1])} en Valais. Une erreur, une remarque ? {mail}.</p>"""),
        "contact": ("Contact", "Contacter la rédaction de L'actu du jour.", f"""
<p>Une erreur dans un article, une question, une demande de correction ou une proposition de partenariat ?</p>
<p>Écrivez-nous à {mail}</p>
<p>{e(ed["nom"])}<br>{e(ed["adresse"])}<br>{e(ed["pays"])}</p>"""),
    }


def write(rel, content):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "data", "*.json")))
    if not files:
        raise SystemExit("Aucune édition dans data/")
    editions = []
    for fp in files:
        with open(fp, encoding="utf-8") as f:
            d = json.load(f)
        editions.append(d)
        # pages articles
        for a in d["articles"]:
            title = f'{a["title"]} — L\'actu du jour'
            write(art_url(d["date"], a["slug"]),
                  page(title, a["chapo"], article_body(d, a, "../../"), "../../",
                       f'{SITE}/{art_url(d["date"], a["slug"])}', d["date_label"]))
        # page d'édition (archives)
        write(f'editions/{d["date"]}.html',
              page(f'L\'actu du jour — {d["date_label"]}', d["description"], edition_body(d, "../"), "../",
                   f'{SITE}/editions/{d["date"]}.html', d["date_label"]))
    # accueil = dernière édition
    last = editions[-1]
    write("index.html", page("L'actu du jour", last["description"], edition_body(last, ""), "",
                             f"{SITE}/", f'{last["date_label"]} · mis à jour à {last["updated"]}'))
    # liste des archives, la plus récente en premier
    items = "".join(
        f'<li><a href="editions/{d["date"]}.html">{e(d["date_label"])}</a><span>{e({a["slug"]: a for a in d["articles"]}[d["une"]]["title"])}</span></li>'
        for d in reversed(editions))
    write("archives.html", page("Archives — L'actu du jour", "Toutes les éditions de L'actu du jour.",
                                f'<section class="article"><h1>Archives</h1><ul class="arch">{items}</ul></section>', "",
                                f"{SITE}/archives.html"))
    # pages fixes (à propos, contact, impressum, protection des données)
    for slug, (title, desc, html_body) in static_pages().items():
        write(f"{slug}.html", page(f"{title} — L'actu du jour", desc, f'<section class="article static"><h1>{e(title)}</h1>{html_body}</section>', "", f"{SITE}/{slug}.html"))
    # sitemap.xml et robots.txt pour Google
    urls = [f"{SITE}/", f"{SITE}/archives.html"] + [f"{SITE}/{x}.html" for x in static_pages()]
    for d in editions:
        urls.append(f'{SITE}/editions/{d["date"]}.html')
        urls += [f'{SITE}/{art_url(d["date"], a["slug"])}' for a in d["articles"]]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{e(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"{len(editions)} édition(s), {sum(len(d['articles']) for d in editions)} article(s) générés.")


if __name__ == "__main__":
    main()
