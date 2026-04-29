#!/usr/bin/env python3
"""
medieval_gallery_builder.py
Reads medieval_artworks_2000.csv, fetches each image via the Wikimedia
image-info API, downloads it, and writes a self-contained HTML gallery
incrementally — printing progress as each image resolves.

Usage:
    python3 build_gallery.py [--csv PATH] [--out PATH] [--concurrency N]
"""

import argparse
import csv
import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# ── CLI args ────────────────────────────────────────────────────────────────
parser = argparse.ArgumentParser(description="Build medieval artwork HTML gallery")
parser.add_argument("--csv",         default="medieval_artworks_2000.csv", help="Input CSV path")
parser.add_argument("--out",         default="medieval_gallery.html",      help="Output HTML path")
parser.add_argument("--concurrency", type=int, default=8,                  help="Parallel Wikimedia API workers")
parser.add_argument("--limit",       type=int, default=0,                  help="Limit rows (0=all, for testing)")
args = parser.parse_args()

# ── Load CSV ────────────────────────────────────────────────────────────────
print(f"[1/4] Reading {args.csv} …")
artworks = []
with open(args.csv, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        artworks.append(row)
        if args.limit and len(artworks) >= args.limit:
            break
total = len(artworks)
print(f"      Loaded {total} rows.")

# ── Resolve Wikimedia Special:FilePath → real CDN URL ───────────────────────
print(f"[2/4] Resolving image URLs via Wikimedia API ({args.concurrency} workers) …")

WIKI_API = "https://en.wikipedia.org/w/api.php"
HEADERS  = {"User-Agent": "MedievalGalleryBuilder/1.0 (educational; python3)"}

def resolve_url(artwork: dict) -> tuple[int, str | None]:
    """Return (index, cdn_url_or_None)."""
    idx      = artwork["_idx"]
    special  = artwork["wikimedia_url"].strip()
    filename = special.split("Special:FilePath/")[-1]
    if not filename:
        return idx, None

    params = urllib.parse.urlencode({
        "action":  "query",
        "titles":  f"File:{urllib.parse.unquote(filename)}",
        "prop":    "imageinfo",
        "iiprop":  "url",
        "iilimit": "1",
        "format":  "json",
    })
    api_url = f"{WIKI_API}?{params}"

    for attempt in range(3):
        try:
            req  = urllib.request.Request(api_url, headers=HEADERS)
            resp = urllib.request.urlopen(req, timeout=12)
            data = json.loads(resp.read())
            pages = data["query"]["pages"]
            for p in pages.values():
                ii = p.get("imageinfo")
                if ii and ii[0].get("url"):
                    return idx, ii[0]["url"]
            return idx, None
        except Exception:
            time.sleep(0.5 * (attempt + 1))
    return idx, None

# Tag each row with its index
for i, row in enumerate(artworks):
    row["_idx"] = i

resolved_urls: list[str | None] = [None] * total
done = 0

with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
    futures = {pool.submit(resolve_url, row): row["_idx"] for row in artworks}
    for fut in as_completed(futures):
        idx, url = fut.result()
        resolved_urls[idx] = url
        done += 1
        pct = done / total * 100
        bar = "█" * int(pct / 2) + "░" * (50 - int(pct / 2))
        print(f"\r      [{bar}] {done}/{total} ({pct:.0f}%)", end="", flush=True)

print(f"\n      Resolved {sum(1 for u in resolved_urls if u)} / {total} URLs.")

# ── Build HTML ───────────────────────────────────────────────────────────────
print(f"[3/4] Building HTML …")

def esc(s: str) -> str:
    return html.escape(str(s))

cards = []
for i, (row, cdn_url) in enumerate(zip(artworks, resolved_urls)):
    if cdn_url:
        img_tag = (
            f'<img src="{esc(cdn_url)}" '
            f'alt="{esc(row["title"])}" loading="lazy" '
            f'onerror="this.closest(\'.img-wrap\').innerHTML=\'<div class=no-img>Image unavailable</div>\'">'
        )
    else:
        img_tag = '<div class="no-img">Image not found</div>'

    cards.append(f"""
<div class="card"
     data-s="{esc(row['title'].lower())} {esc(row['artist'].lower())} {esc(row['medium'].lower())} {esc(row['collection'].lower())} {esc(row['date'].lower())}">
  <div class="img-wrap">{img_tag}</div>
  <div class="info">
    <h2>{esc(row['title'])}</h2>
    <p class="artist">{esc(row['artist'])}</p>
    <p class="meta">{esc(row['date'])} &middot; {esc(row['medium'])}</p>
    <p class="coll">{esc(row['collection'])}</p>
  </div>
</div>""")

gallery_html = "\n".join(cards)

PAGE = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Medieval &amp; Renaissance Artworks ({total})</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;700;900&family=Crimson+Text:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">
<style>
:root{{
  --bg:#0d0a05;--surf:#1b1206;--card:#201509;--bdr:#3a280d;
  --gold:#c8920a;--gold2:#f0c040;--gdim:#7a5a10;
  --txt:#e8d8b8;--mut:#9a7f58;--dim:#5a4020;
}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--bg);color:var(--txt);font-family:'Crimson Text',Georgia,serif;min-height:100vh}}
header{{text-align:center;padding:3.5rem 1rem 2.5rem;
  background:radial-gradient(ellipse 80% 60% at 50% 0%,#251805,var(--bg));
  border-bottom:1px solid var(--bdr)}}
header h1{{font-family:'Cinzel',serif;font-size:clamp(1.8rem,4vw,3.2rem);
  color:var(--gold);font-weight:900;letter-spacing:.07em;
  text-shadow:0 0 50px rgba(200,146,10,.35)}}
header h1 em{{color:var(--gold2);font-style:normal}}
.sub{{color:var(--mut);font-style:italic;margin-top:.5rem;font-size:1rem}}
.toolbar{{display:flex;justify-content:center;padding:1.2rem 1rem .6rem;gap:.75rem}}
.sw{{position:relative;width:min(460px,100%)}}
.sw svg{{position:absolute;left:11px;top:50%;transform:translateY(-50%);color:var(--gdim);pointer-events:none}}
#q{{width:100%;padding:.55rem 1rem .55rem 2.4rem;background:var(--surf);
  border:1px solid var(--bdr);color:var(--txt);font-family:inherit;
  font-size:1rem;border-radius:3px;outline:none;transition:border-color .2s}}
#q::placeholder{{color:var(--dim);font-style:italic}}
#q:focus{{border-color:var(--gold)}}
.cnt{{text-align:center;font-style:italic;color:var(--dim);font-size:.88rem;padding:0 1rem .8rem}}
.gallery{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));
  gap:1.25rem;padding:1rem 1.5rem 3rem;max-width:1700px;margin:0 auto}}
.card{{background:var(--card);border:1px solid var(--bdr);border-radius:4px;
  overflow:hidden;display:flex;flex-direction:column;
  transition:transform .22s,box-shadow .22s,border-color .22s}}
.card:hover{{transform:translateY(-3px);border-color:var(--gold);
  box-shadow:0 8px 32px rgba(0,0,0,.55),0 0 0 1px rgba(200,146,10,.12)}}
.card.hidden{{display:none!important}}
.img-wrap{{width:100%;aspect-ratio:4/3;background:#120d04;overflow:hidden;
  display:flex;align-items:center;justify-content:center}}
.img-wrap img{{width:100%;height:100%;object-fit:cover;
  filter:sepia(.12) brightness(.93);transition:transform .35s,filter .35s}}
.card:hover .img-wrap img{{transform:scale(1.05);filter:sepia(0) brightness(1.02)}}
.no-img{{color:var(--dim);font-style:italic;font-size:.82rem;padding:1rem;text-align:center}}
.info{{padding:.8rem .95rem .95rem;flex:1;display:flex;flex-direction:column;gap:.28rem;
  border-top:1px solid var(--bdr)}}
.info h2{{font-family:'Cinzel',serif;font-size:.72rem;font-weight:700;
  color:var(--gold);letter-spacing:.02em;line-height:1.35}}
.artist{{font-style:italic;color:var(--txt);font-size:.9rem}}
.meta{{font-size:.78rem;color:var(--mut)}}
.coll{{font-size:.72rem;color:var(--dim);margin-top:auto;padding-top:.4rem;
  border-top:1px solid rgba(58,40,13,.5)}}
footer{{text-align:center;padding:1.5rem;color:var(--dim);
  font-size:.78rem;font-style:italic;border-top:1px solid var(--bdr)}}
</style>
</head>
<body>
<header>
  <h1>Medieval &amp; <em>Renaissance</em></h1>
  <p class="sub">{total:,} artworks from the 5th&ndash;16th centuries &middot; Wikimedia Commons</p>
</header>
<div class="toolbar">
  <div class="sw">
    <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
      <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
    </svg>
    <input id="q" type="text" placeholder="Search title, artist, medium, collection…" oninput="filter()">
  </div>
</div>
<p class="cnt" id="cnt">{total:,} artworks</p>
<div class="gallery" id="gallery">
{gallery_html}
</div>
<footer>Images via Wikimedia Commons &middot; Public domain &middot; Generated {time.strftime('%Y-%m-%d')}</footer>
<script>
function filter(){{
  const q=document.getElementById('q').value.toLowerCase().trim();
  let v=0;
  document.querySelectorAll('.card').forEach(c=>{{
    const ok=!q||c.dataset.s.includes(q);
    c.classList.toggle('hidden',!ok);
    if(ok)v++;
  }});
  document.getElementById('cnt').textContent=v.toLocaleString()+' artwork'+(v!==1?'s':'');
}}
</script>
</body>
</html>"""

# ── Write output ─────────────────────────────────────────────────────────────
print(f"[4/4] Writing {args.out} …")
out_path = Path(args.out)
out_path.write_text(PAGE, encoding="utf-8")
size_kb = out_path.stat().st_size / 1024
print(f"      Done — {size_kb:.0f} KB written to {out_path.resolve()}")
print(f"\nOpen {out_path.name} in any browser to view the gallery.")
