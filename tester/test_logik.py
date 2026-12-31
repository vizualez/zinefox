"""Kör roboten mot simulerad TMDB- och nyhetsdata. Ingen nätverkstrafik."""
import base64
import json
import urllib.parse
import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone

HAR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HAR))
import zinefox as z  # noqa: E402
z.STORFILMER_PA = True  # topplistans logik testas fortfarande, även om den är avstängd i appen

tmp = tempfile.mkdtemp()
z.FOLJ_FIL = os.path.join(tmp, "folj.txt")
z.TILLSTAND_FIL = os.path.join(tmp, "data", "tillstand.krypt")
z.FLODE_FIL = os.path.join(tmp, "docs", "data", "flode.krypt")
z.PROFIL_MAPP = os.path.join(tmp, "profiler")  # finns inte än: en enda profil via folj.txt
os.environ["TMDB_KEY"] = "test"
os.environ["GITHUB_REPOSITORY"] = "kristian/zinefox"

idag = datetime.now(timezone.utc)
framtid = (idag + timedelta(days=200)).strftime("%Y-%m-%d")
nyligen = (idag - timedelta(days=20)).strftime("%Y-%m-%d")
gammalt = (idag - timedelta(days=4000)).strftime("%Y-%m-%d")
svensk = (idag + timedelta(days=210)).strftime("%Y-%m-%d")

KREDITER = {
    101: {"cast": [], "crew": [
        {"media_type": "movie", "id": 1, "title": "Gammal film", "release_date": gammalt, "job": "Director"},
        {"media_type": "movie", "id": 2, "title": "Kommande film", "release_date": framtid, "job": "Director"},
        {"media_type": "movie", "id": 2, "title": "Kommande film", "release_date": framtid, "job": "Screenplay"},
        {"media_type": "tv", "id": 3, "name": "Pratshow", "first_air_date": gammalt, "job": "Producer"},
        {"media_type": "movie", "id": 5, "title": "Studentfilm", "release_date": framtid, "job": "Director of Photography",
         "department": "Camera", "popularity": 0.4},
        {"media_type": "movie", "id": 6, "title": "Stor film", "release_date": framtid, "job": "Producer",
         "department": "Production", "poster_path": "/stor.jpg", "popularity": 40},
    ]},
    202: {"cast": [
        {"media_type": "movie", "id": 10, "title": "Hennes film", "release_date": nyligen, "character": "Anna", "backdrop_path": "/hennes.jpg",
         "vote_average": 7.4567, "vote_count": 312},
        {"media_type": "tv", "id": 11, "name": "Kvällsshowen", "character": "", "genre_ids": [10767]},
        {"media_type": "movie", "id": 12, "title": "Dokumentär", "release_date": nyligen, "character": "Herself"},
    ], "crew": []},
}
PERSONER = {101: ("Testa Regissör", "Directing"), 202: ("Testa Skådis", "Acting")}
FIND = {"nm0000101": 101, "nm0000202": 202}
STATUS = {1: "Released", 2: "In Production", 3: "Ended", 10: "Released", 20: "Planned", 21: "Released"}
anrop = []


def falsk_tmdb(sokvag, **param):
    anrop.append(sokvag)
    delar = sokvag.strip("/").split("/")
    if delar[0] == "discover":
        sida = int(param.get("page", 1))
        # de nya raderna i Utforska: streaming, svenskt och klassiker får egna titlar
        for nyckel, bas in (("watch_region", 800), ("with_origin_country", 700), ("vote_count.gte", 600)):
            if param.get(nyckel) and (nyckel != "vote_count.gte" or param[nyckel] == 3000):
                return {"results": [{"id": bas + i + (sida - 1) * 10 + (50 if delar[1] == "tv" else 0), "title": f"Titel {bas + i}",
                                     "name": f"Serie {bas + i}", "poster_path": f"/n{bas + i}.jpg", "popularity": 100 - i}
                                    for i in range(6)]}
        return {"results": [{"id": 900 + i + (sida - 1) * 3, "title": f"Storfilm {i + (sida - 1) * 3}", "poster_path": f"/s{i}.jpg" if i != 2 else ""}
                            for i in range(3)]}
    if delar[0] == "trending":
        return {"results": [{"id": 950, "media_type": "tv", "name": "Trendserie", "poster_path": "/t.jpg"},
                            {"id": 900, "media_type": "movie", "title": "Storfilm 0", "poster_path": "/s0.jpg"},
                            {"id": 951, "media_type": "tv", "name": "Pratshow", "poster_path": "/p.jpg", "genre_ids": [10767]},
                            {"id": 7, "media_type": "person", "name": "Någon"}]}
    if delar[0] == "find":
        pid = FIND.get(delar[1])
        return {"person_results": [{"id": pid}] if pid else []}
    if delar[0] == "person":
        pid = int(delar[1])
        namn, avd = PERSONER[pid]
        return {"name": namn, "known_for_department": avd, "profile_path": f"/p{pid}.jpg",
                "combined_credits": KREDITER[pid]}
    if delar[0] in ("movie", "tv") and len(delar) == 3 and delar[2] == "external_ids":
        return {"imdb_id": f"tt{int(delar[1]):07d}", "wikidata_id": f"Q{delar[1]}"}
    if delar[0] in ("movie", "tv"):
        tid = int(delar[1])
        return {"status": STATUS.get(tid, "Planned"), "imdb_id": f"tt{tid:07d}",
                "overview": "" if param.get("language") == "sv-SE" else f"Engelsk text om {tid}",
                "backdrop_path": f"/b{tid}.jpg",
                "external_ids": {"wikidata_id": f"Q{tid}"} if "external_ids" in param.get("append_to_response", "") else {},
                "videos": {"results": [{"site": "YouTube", "key": f"teaser{tid}", "type": "Teaser", "official": True, "iso_639_1": "en"},
                                       {"site": "YouTube", "key": f"trailer{tid}", "type": "Trailer", "official": True, "iso_639_1": "en"},
                                       {"site": "YouTube", "key": "bts", "type": "Behind the Scenes", "iso_639_1": "en"}]}
                if "videos" in param.get("append_to_response", "") else {},
                "release_date": framtid,
                "release_dates": {"results": [{"iso_3166_1": "US", "release_dates": [{"type": 3, "release_date": framtid + "T00:00:00.000Z"}]},
                                              {"iso_3166_1": "SE", "release_dates": [{"type": 3, "release_date": svensk + "T00:00:00.000Z"}]}]}
                if "release_dates" in param.get("append_to_response", "") else {},
                "created_by": [{"id": 77, "name": "Serieskaparen"}] if delar[0] == "tv" else [],
                "credits": {"cast": [{"id": 3, "name": "Biroll B", "order": 2, "character": "Grannen"},
                                     {"id": 1, "name": "Huvudroll A", "order": 0, "character": "Hjälten"},
                                     {"id": 202, "name": "Testa Skådis", "order": 1, "character": "Herself"}],
                            "crew": [{"id": 101, "job": "Director", "name": "Testa Regissör"},
                                     {"id": 9, "job": "Screenplay", "name": "Manus M"},
                                     {"id": 9, "job": "Writer", "name": "Manus M"}]}}
    raise AssertionError(sokvag)


NYHETS_RSS = """<?xml version="1.0"?><rss><channel>
<item><title>Testa Skådis cast in new thriller - Variety</title><link>https://ex.com/a</link><guid>a</guid>
<pubDate>{d}</pubDate><source url="https://www.variety.com">Variety</source></item>
<item><title>Skådis talks about Hennes film - Deadline</title><link>https://ex.com/b</link><guid>b</guid>
<pubDate>{d}</pubDate><source>Deadline</source></item>
<item><title>Testa Skådis shares a photo - Facebook</title><link>https://ex.com/f</link><guid>f</guid>
<pubDate>{d}</pubDate><source url="https://www.facebook.com">Facebook</source></item>
<item><title>Testa Skådis spotted at the mall - Gossip Daily</title><link>https://ex.com/g</link><guid>g</guid>
<pubDate>{d}</pubDate><source url="https://gossipdaily.example">Gossip Daily</source></item>
<item><title>Something unrelated - Blog</title><link>https://ex.com/c</link><guid>c</guid>
<pubDate>{d}</pubDate><source>Blog</source></item>
</channel></rss>""".format(d=idag.strftime("%a, %d %b %Y %H:%M:%S GMT"))
notiser = []

z.tmdb = falsk_tmdb
z.hamta_text = lambda url: NYHETS_RSS if "Sk%C3%A5dis" in url else "<rss><channel></channel></rss>"
z.skicka_notis = lambda r, t, l="": notiser.append((r, t, l))
webb = []
ARTIKEL = '<html><head><meta property="og:site_name" content="X"><meta content="https://img.ex.com/foto.jpg?w=1200&amp;h=630" property="og:image"></head></html>'
WIKI = {"Q2": {"enwiki": {"title": "Kommande film (2027 film)"}, "svwiki": {"title": "Kommande film"}, "dewiki": {"title": "Film"}},
        "Q10": {"enwiki": {"title": "Hennes film"}}}
# Musik: Wikidata kopplar Hennes film till sitt soundtrack, MusicBrainz har utgåvan med en Qobuz-länk
WDQS_SVAR = {"Q10": {"album": "Q500", "titel": "Hennes film (2026 film soundtrack)", "spotify": "4aawyAB9vmqN3uQ7FjRGTy", "mb": "rg-hennes"}}
MB_URL = {"https://www.imdb.com/title/tt0000777/": {"relations": [
    {"target-type": "release_group", "release_group": {"id": "rg-imdb", "title": "Testfilmen (Music from the Film)", "secondary-types": ["Soundtrack"]}}]}}
MB_SOK = {"Dune": {"release-groups": [
    {"id": "rg-1984", "title": "Dune (Original Motion Picture Soundtrack)", "first-release-date": "1984-12-14"},
    {"id": "rg-dune2", "title": "Dune: Part Two (Original Motion Picture Soundtrack)", "first-release-date": "2024-02-23"},
    {"id": "rg-2021", "title": "Dune (Original Motion Picture Soundtrack)", "first-release-date": "2021-09-03"}]}}
MB_UTGAVOR = {
    "rg-hennes": [{"title": "Hennes film (Original Motion Picture Soundtrack)", "artist-credit": [{"name": "Kompositör K"}],
                   "relations": [{"url": {"resource": "https://www.qobuz.com/us-en/album/hennes-film-original-motion-picture-soundtrack-kompositor-k/abc123xyz"}}]}],
    "rg-2021": [{"title": "Dune (Original Motion Picture Soundtrack)", "artist-credit": [{"name": "Hans Zimmer"}],
                 "relations": [{"url": {"resource": "https://www.discogs.com/release/1"}},
                               {"url": {"resource": "https://open.spotify.com/album/0p6gGg9MYRBZ0fPUyBEOrF"}}]}],
    "rg-imdb": [{"title": "Testfilmen (Music from the Film)", "artist-credit": [{"name": "Various Artists"}], "relations": []}],
}
QOBUZ_SIDOR = {"Dune (Original Motion Picture Soundtrack)":
               '<a href="/se-en/album/dune-original-motion-picture-soundtrack-toto/aaa111">Toto</a>'
               '<a href="/se-en/album/dune-original-motion-picture-soundtrack-hans-zimmer/bbb222">Zimmer</a>'}
def falsk_webb(url, data=None, headers=None):
    webb.append(url)
    if url.startswith("https://query.wikidata.org/"):
        fraga = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["query"][0]
        assert headers and "Zinefox" in headers.get("User-Agent", "")
        rader = [{"film": {"value": "http://www.wikidata.org/entity/" + q}, "album": {"value": "http://www.wikidata.org/entity/" + r["album"]},
                  "titel": {"value": r["titel"]}, "spotify": {"value": r["spotify"]}, "mb": {"value": r["mb"]}}
                 for q, r in WDQS_SVAR.items() if f"wd:{q} " in fraga]
        return json.dumps({"results": {"bindings": rader}})
    if url.startswith("https://musicbrainz.org/ws/2/"):
        assert headers and headers.get("User-Agent", "").startswith("Zinefox/"), headers
        u = urllib.parse.urlsplit(url)
        q = urllib.parse.parse_qs(u.query)
        assert q["fmt"] == ["json"]
        if u.path.endswith("/url"):
            if q["resource"][0] in MB_URL:
                return json.dumps(MB_URL[q["resource"][0]])
            raise RuntimeError("HTTP 404 från " + url)
        if u.path.endswith("/release-group"):
            assert "secondarytype:soundtrack" in q["query"][0]
            return json.dumps(next((v for k, v in MB_SOK.items() if f'"{k}"' in q["query"][0]), {"release-groups": []}))
        if u.path.endswith("/release"):
            return json.dumps({"releases": MB_UTGAVOR.get(q["release-group"][0], [])})
    if url.startswith("https://www.qobuz.com/se-en/search?"):
        return QOBUZ_SIDOR.get(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["q"][0], "<html></html>")
    if url.startswith("https://www.wikidata.org/"):
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        return json.dumps({"entities": {i: {"sitelinks": WIKI.get(i, {})} for i in q["ids"][0].split("|")}})
    if url == "https://ex.com/a":
        return ARTIKEL
    raise RuntimeError("HTTP 403 från " + url)
z.hamta_webb = falsk_webb
z.hamta_mb = lambda url: falsk_webb(url, headers={"User-Agent": z.MB_AGENT})
z.time.sleep = lambda s: None
z.NYHETER_TIMMAR = 0
z.UTFORSKA_BIO_DAGAR = 365

# 1. Första körningen: baslinje, kommande projekt i flödet, inga notiser
with open(z.FOLJ_FIL, "w", encoding="utf-8") as f:
    f.write("# kommentar\nhttps://www.imdb.com/name/nm0000101/?ref_=x\nnm0000202\nnm0000999\n")
f1 = z.bevaka()
typer = [(p["typ"], p["titel"]) for p in f1["poster"]]
print("Körning 1:", typer)
assert ("kommande", "Kommande film") in typer
assert not any(t == "Gammal film" for _, t in typer)
assert not any(t in ("Kvällsshowen", "Dokumentär") for _, t in typer)
assert not any(t == "Studentfilm" for _, t in typer), "brus: fotojobb utan affisch utanför yrket"
assert ("kommande", "Stor film") in typer, "produktion med affisch räknas"
assert ("senaste", "Hennes film") in typer, "det senaste personen gjort visas direkt"
hennes = next(p for p in f1["poster"] if p["titel"] == "Hennes film")
assert hennes["betyg"] == 7.5 and hennes["roster"] == 312, hennes
assert next(p for p in f1["poster"] if p["titel"] == "Kommande film")["roster"] == 0
stor = f1["storfilmer"]
assert [f["titel"] for f in stor] == ["Storfilm 0", "Storfilm 1", "Storfilm 3", "Storfilm 4", "Storfilm 6", "Storfilm 7"], [f["titel"] for f in stor]
assert stor[0]["trailer"].startswith("trailer"), stor[0].get("trailer")
assert stor[0]["rank"] == 1 and stor[0]["datum"] == svensk and stor[0]["svensk_premiar"], stor[0]
assert [x["namn"] for x in stor[0]["team"]["regi"]] == ["Testa Regissör"]
assert sum(1 for typ, _ in typer if typ == "nyhet") == 2, "två relevanta nyheter, en irrelevant och en från en skvallersajt bortfiltrerade"
assert not any("mall" in t for _, t in typer), "bara betrodda källor"
assert z.betrodd_kalla("SVT Nyheter", "svt.se") and z.betrodd_kalla("Svenska Filminstitutet", "www.filminstitutet.se")
assert z.betrodd_kalla("Deadline", "") and not z.betrodd_kalla("Deadline News Today", "deadlinenews.example") and not z.betrodd_kalla("Yahoo", "yahoo.com")
assert notiser == [], "inga notiser vid första körningen"
# Utforska: raderna utan dubletter, oberoende av följlistan
rader = {r["id"]: r for r in f1["utforska"]["rader"]}
assert list(rader) == ["bio", "betyg", "omtalat", "strom", "svenskt", "klassiker"], list(rader)
assert 10 <= len(rader["strom"]["titlar"]) <= 20 and {t["media"] for t in rader["strom"]["titlar"]} == {"film", "serie"}, rader["strom"]["titlar"]
assert all(10 <= len(rader[x]["titlar"]) <= 20 for x in ("svenskt", "klassiker"))
assert all(sorted(t["ordning"] for t in r["titlar"]) == list(range(len(r["titlar"]))) for r in rader.values()), "ordningen säger vilka tio som är först"
alla_u = [t["id"] for r in rader.values() for t in r["titlar"]]
assert len(alla_u) == len(set(alla_u)), alla_u
assert rader["bio"]["titlar"] and all(t["svensk_premiar"] and t["datum"] == svensk for t in rader["bio"]["titlar"]), rader["bio"]
assert [t["id"] for t in rader["omtalat"]["titlar"]] == ["u:tv:950"], "dubletter, pratshower och personer hoppas över"
t0 = rader["bio"]["titlar"][0]
assert t0["trailer"].startswith("trailer") and t0["lank"].startswith("https://www.imdb.com/title/") and t0["team"]["regi"] and t0["typ"] == "utforska"
assert z.titel_nyckel(t0) == "movie:900" and t0.get("wiki_kollad"), "Wikipedia kollas även för Utforska"
kommande = next(p for p in f1["poster"] if p["titel"] == "Kommande film")
assert kommande["roller"] == ["regi", "manus"], kommande["roller"]
assert kommande["status"] == "under inspelning"
assert kommande["oversikt"] == "Engelsk text om 2", "faller tillbaka på engelsk text"
assert kommande["lank"] == "https://www.imdb.com/title/tt0000002/"
namn_i = lambda lista: [x["namn"] for x in lista]
assert namn_i(kommande["team"]["regi"]) == ["Testa Regissör"] and namn_i(kommande["team"]["manus"]) == ["Manus M"]
assert namn_i(kommande["team"]["medverkande"]) == ["Huvudroll A", "Testa Skådis", "Biroll B"], kommande["team"]
assert kommande["team"]["medverkande"][0] == {"id": 1, "namn": "Huvudroll A", "bild": "", "roll": "Hjälten"}, kommande["team"]["medverkande"][0]
assert kommande["team"]["regi"][0]["id"] == 101
assert kommande["bakgrund"] == "/b2.jpg"
assert kommande["trailer"] == "trailer2", kommande.get("trailer")
ej_hittad = next(p for p in f1["personer"] if p["imdb"] == "nm0000999")
assert ej_hittad["hittad"] is False
folj_text = open(z.FOLJ_FIL, encoding="utf-8").read()
assert "# Testa Regissör" in folj_text and "nm0000202  # Testa Skådis" in folj_text, folj_text

# 2. Andra körningen: ett nytt projekt, en efterregistrerad gammal titel och ett ändrat premiärdatum
nytt_datum = (idag + timedelta(days=300)).strftime("%Y-%m-%d")
for c in KREDITER[101]["crew"]:
    if c["id"] == 2:
        c["release_date"] = nytt_datum
KREDITER[202]["cast"].append({"media_type": "movie", "id": 20, "title": "Nytt projekt", "release_date": "",
                              "character": "Huvudroll"})
KREDITER[202]["cast"].append({"media_type": "movie", "id": 21, "title": "Gammal biroll", "release_date": gammalt,
                              "character": "Servitris"})
f2 = z.bevaka()
print("Körning 2 notiser:", notiser)
assert len(notiser) == 1 and notiser[0][0] == "Testa Skådis: Nytt projekt", notiser
assert "som Huvudroll" in notiser[0][1] and "planerad" in notiser[0][1]
assert not any(p["titel"] == "Gammal biroll" for p in f2["poster"])
assert sum(1 for p in f2["poster"] if p["typ"] == "nyhet") == 2, "samma nyheter läggs inte till igen"
assert next(p for p in f2["poster"] if p["titel"] == "Kommande film")["datum"] == nytt_datum, "datum uppdateras"
assert all("vikt" in p for p in f2["poster"] if p["typ"] == "nyhet")
# bilder till nyheterna: artikelns delningsbild, TMDB-bild när en titel nämns, källans domän
nyh = {p["titel"]: p for p in f2["poster"] if p["typ"] == "nyhet"}
a = nyh["Testa Skådis cast in new thriller"]
assert a["bild"] == "https://img.ex.com/foto.jpg?w=1200&h=630" and a["artikel"] == "https://ex.com/a" and a["doman"] == "variety.com", a
assert a["bild_tmdb"] == "" and a["bild_provad"]
b = nyh["Skådis talks about Hennes film"]
assert b["bild_tmdb"] == "/hennes.jpg" and b["bild_titel"] == "Hennes film" and "bild" not in b, b
assert b["bild_provad"], "misslyckad artikel provas inte igen"
antal_webb = len(webb)
# Visste du?: titlar med en Wikipedia-artikel får länken, andra kollas igen om en vecka
km = next(p for p in f2["poster"] if p["titel"] == "Kommande film")
assert km["wikidata"] == "Q2" and km["wiki"] == {"en": "Kommande film (2027 film)", "sv": "Kommande film"}, km.get("wiki")
hf = next(p for p in f2["poster"] if p["titel"] == "Hennes film")
assert hf["wiki"] == {"en": "Hennes film"}, hf
# Lyssna på musiken: Qobuz-länken från MusicBrainz och Spotify-id från Wikidata, båda direkt till albumet
assert hf["musik"] == {"album": "Hennes film (Original Motion Picture Soundtrack)", "qobuz": "https://open.qobuz.com/album/abc123xyz",
                       "qobuz_direkt": True, "spotify": "https://open.spotify.com/album/4aawyAB9vmqN3uQ7FjRGTy", "spotify_direkt": True}, hf.get("musik")
assert hf["musik_kollad"]
assert not any(p.get("musik") for p in f2["poster"] if p["titel"] != "Hennes film"), "bara titlar med ett hittat album får musik"
assert not next(p for p in f2["poster"] if p["titel"] == "Kommande film").get("musik_kollad"), "kommande titlar långt fram kollas inte"
utan = [p for p in f2["poster"] if p["typ"] != "nyhet" and not p.get("wiki")]
assert utan and all(p.get("wiki_kollad") for p in utan), [p["titel"] for p in utan if not p.get("wiki_kollad")]
assert next(p for p in f2["poster"] if p["titel"].startswith("Testa Skådis cast"))["vikt"] == 3

# 3. Tredje körningen utan förändring: inget nytt, och nyheter hämtas inte oftare än var 8:e timme
notiser.clear()
z.NYHETER_TIMMAR = 8
hamtade = []
gammal_hamta = z.hamta_text
z.hamta_text = lambda url: hamtade.append(url) or gammal_hamta(url)
anrop.clear()
z.bevaka()
assert notiser == []
assert hamtade == [], "inga nyhetsanrop inom 8 timmar"
assert len(webb) == antal_webb, "artikelbilder letas bara en gång per nyhet, och Wikipedia kollas inte igen samma vecka"
assert not any(a.startswith("/discover") for a in anrop), "storfilmer hämtas bara en gång per dygn"
z.hamta_text = gammal_hamta
z.NYHETER_TIMMAR = 0

# 3b. Nyhetsfilter: efternamn räcker, men inte med ett annat förnamn framför
assert z.namn_i_rubrik("Joel Kinnaman kämpar mot barnsexhandel", "Joel Kinnaman")
assert not z.namn_i_rubrik("Så fick Melinda Kinnaman stöd av systern", "Joel Kinnaman")
assert z.namn_i_rubrik("Kinnaman's next role revealed", "Joel Kinnaman")
assert z.namn_i_rubrik("Hollywood star Kinnaman joins thriller", "Joel Kinnaman")
assert z.namn_i_rubrik("Nolan says The Odyssey was his hardest shoot", "Christopher Nolan")
assert not z.namn_i_rubrik("Jonathan Nolan on Westworld", "Christopher Nolan")

# 3c. Titlar i rubriker, Google-länkar och delningsbilder
kand = z.titelkandidater({"cast": [
    {"media_type": "movie", "id": 1, "title": "Ghost Rider", "backdrop_path": "/gr.jpg", "popularity": 9},
    {"media_type": "movie", "id": 2, "title": "Heat", "backdrop_path": "/heat.jpg"},
    {"media_type": "movie", "id": 3, "title": "Heat 2", "poster_path": "/heat2.jpg"},
    {"media_type": "tv", "id": 4, "name": "Arnold", "backdrop_path": "/arnold.jpg"},
    {"media_type": "movie", "id": 5, "title": "Barbie", "backdrop_path": "/b.jpg"},
    {"media_type": "movie", "id": 6, "title": "Utan bild"},
    {"media_type": "tv", "id": 7, "name": "The Tonight Show", "backdrop_path": "/t.jpg", "genre_ids": [10767], "character": "Himself"}],
    "crew": []}, "Arnold Schwarzenegger")
assert [k["titel"] for k in kand] == ["Ghost Rider", "Heat", "Heat 2", "Barbie"], [k["titel"] for k in kand]
hitta = lambda r: (z.titel_i_rubrik(r, kand, "Arnold Schwarzenegger") or {}).get("titel")
assert hitta("Schwarzenegger to return in ghost rider sequel") == "Ghost Rider"
assert hitta("Michael Mann confirms Heat 2 casting") == "Heat 2", "längsta titeln vinner"
assert hitta("Heat review: still great") == "Heat"
assert hitta("Arnold Schwarzenegger beats the heat in LA") is None, "titlar på ett ord måste ha stor bokstav"
assert hitta("Arnold Schwarzenegger speaks out") is None, "personens eget namn är ingen titel"
assert hitta("Barbie star joins Arnold") == "Barbie"
gammal_id = base64.urlsafe_b64encode(b'\x08\x13"\x1bhttps://example.com/artikel/1\xd2\x01\x00').decode().rstrip("=")
assert z.google_artikel(f"https://news.google.com/rss/articles/{gammal_id}?oc=5") == "https://example.com/artikel/1"
def falsk_google(url, data=None, headers=None):
    if "/rss/articles/" in url:
        return '<c-wiz><div jscontroller="x" data-n-a-sg="SIG123" data-n-a-ts="1733390000"></div></c-wiz>'
    assert "batchexecute" in url and b"SIG123" in data and b"1733390000" in data, data
    return ')]}\'\n\n[["wrb.fr","Fbv4je","[\\"garturlres\\",\\"https://variety.com/2026/film/news/x/\\",1]",null,null,null,"generic"],["di",42],["af.httprm",42,"1",3]]'
z.hamta_webb = falsk_google
ny_id = "CBMi" + base64.urlsafe_b64encode(b"AU_yqLxyz").decode().rstrip("=")
assert z.google_artikel(f"https://news.google.com/rss/articles/{ny_id}?oc=5") == "https://variety.com/2026/film/news/x/"
z.hamta_webb = falsk_webb
assert z.delningsbild('<meta name="twitter:image" content="/bilder/a.jpg">', "https://ex.se/nyhet") == "https://ex.se/bilder/a.jpg"
assert z.delningsbild('<meta property="og:image" content="https://ex.se/static/logo-og.png">', "https://ex.se/") == ""
assert z.delningsbild('<meta property="og:image" content="http://ex.se/a.jpg">', "https://ex.se/") == "https://ex.se/a.jpg"
assert z.doman_ur("https://www.Variety.com/x") == "variety.com"

# 4. Ärenden
assert z.tolka_arende("Följ nm0000303", "https://www.imdb.com/name/nm0000303/") == ("folj", ["nm0000303"])
assert z.tolka_arende("Sluta följa nm0000101", "") == ("sluta", ["nm0000101"])
assert z.tolka_arende("Bugg i sidan", "nm0000101") == (None, [])
assert z.tolka_arende("Följ", "ingen länk") == ("folj", [])

z.skriv_folj(ta_bort=["nm0000101"])
f4 = z.bevaka()
assert all(p["person"] != "nm0000101" for p in f4["poster"]), "borttagen persons poster försvinner"
assert "nm0000101" not in z.las_json(z.TILLSTAND_FIL, None)["personer"]

# 5. Ärende från GitHub, från början till slut
PERSONER[303] = ("Ny Person", "Acting")
KREDITER[303] = {"cast": [{"media_type": "tv", "id": 30, "name": "Ny serie", "first_air_date": framtid,
                           "character": "Kim"}], "crew": []}
FIND["nm0000303"] = 303
github_anrop = []
z.github = lambda metod, sokvag, data: github_anrop.append((metod, sokvag, data))
handelse = os.path.join(tmp, "event.json")
json.dump({"issue": {"number": 7, "title": "Följ nm0000303", "body": "https://www.imdb.com/name/nm0000303/"}},
          open(handelse, "w"))
os.environ["GITHUB_EVENT_PATH"] = handelse
z.hantera_arende()
assert "nm0000303" in z.las_folj()
assert any("Ny Person" in d.get("body", "") for _, _, d in github_anrop), github_anrop
assert github_anrop[-1] == ("PATCH", "/issues/7", {"state": "closed", "state_reason": "completed"})
f5 = z.las_json(z.FLODE_FIL, None)
assert any(p["titel"] == "Ny serie" and p["media"] == "serie" for p in f5["poster"])
serie = next(p for p in f5["poster"] if p["titel"] == "Ny serie")
assert [x["namn"] for x in serie["team"]["skapare"]] == ["Serieskaparen"]

# 5b. TMDB-id och TMDB-länkar fungerar som alternativ till IMDb
assert z.hitta_id("tmdb:4242  # Någon") == "tmdb:4242"
assert z.hitta_id("https://www.themoviedb.org/person/137427-denis-villeneuve") == "tmdb:137427"
assert z.hitta_id("https://m.imdb.com/name/nm0898288/?ref_=x") == "nm0898288"
assert z.tolka_arende("Följ tmdb:404", "") == ("folj", ["tmdb:404"])
PERSONER[404] = ("Utan Imdb", "Acting")
KREDITER[404] = {"cast": [], "crew": []}
z.skriv_folj(lagg_till=["tmdb:404"])
f5b = z.bevaka()
utan = next(p for p in f5b["personer"] if p["imdb"] == "tmdb:404")
assert utan["namn"] == "Utan Imdb" and utan["tmdb"] == 404 and utan["hittad"]
assert "tmdb:404  # Utan Imdb" in open(z.FOLJ_FIL, encoding="utf-8").read()
assert next(p for p in f5b["personer"] if p["imdb"] == "nm0000303")["tmdb"] == 303

# 5b2. Personer följda via TMDB-id behåller sina kommande titlar mellan körningar (id med kolon i)
KREDITER[404] = {"cast": [{"media_type": "movie", "id": 40, "title": "Tmdb-film", "release_date": framtid, "character": "X"}],
                 "crew": [{"media_type": "movie", "id": 41, "title": "Tackfilm", "release_date": framtid, "job": "Thanks",
                           "department": "Crew", "poster_path": "/t.jpg", "popularity": 50}]}
tillst = z.las_json(z.TILLSTAND_FIL, None); del tillst["personer"]["tmdb:404"]; z.spara_json(z.TILLSTAND_FIL, tillst)
z.bevaka()
f5b2 = z.bevaka()
tmdb_titlar = [x["titel"] for x in f5b2["poster"] if x["person"] == "tmdb:404" and x["typ"] != "nyhet"]
assert tmdb_titlar == ["Tmdb-film"], tmdb_titlar
assert z.titel_nyckel({"id": "t:tmdb:404:movie:40"}) == "movie:40"

# 5c. Befintliga poster som nu räknas som brus städas bort, och äldre personer får sina senaste titlar
tillst = z.las_json(z.TILLSTAND_FIL, None)
tillst["personer"]["nm0000202"]["version"] = 2
z.spara_json(z.TILLSTAND_FIL, tillst)
fl = z.las_json(z.FLODE_FIL, None)
fl["poster"] = [x for x in fl["poster"] if x.get("typ") != "senaste"]
fl["poster"].append({"id": "t:nm0000202:movie:999", "typ": "kommande", "tid": "2026-01-01T00:00:00Z", "person": "nm0000202",
                     "titel": "Spöktitel", "roller": [], "datum": "", "status": "planerad", "affisch": "", "lank": ""})
z.spara_json(z.FLODE_FIL, fl)
f5c = z.bevaka()
assert not any(x["titel"] == "Spöktitel" for x in f5c["poster"]), "titel som inte längre finns på TMDB tas bort"
assert any(x["typ"] == "senaste" and x["titel"] == "Hennes film" for x in f5c["poster"]), "migrering lägger till senaste"
assert z.las_json(z.TILLSTAND_FIL, None)["personer"]["nm0000202"]["version"] == 3

# 5d. Poster med gammalt team (bara namn) hämtas om så att alla går att följa
fl = z.las_json(z.FLODE_FIL, None)
gamla = [x for x in fl["poster"] if x.get("typ") != "nyhet"]
for x in gamla:
    x["team"] = {"regi": ["Bara Namn"], "manus": [], "skapare": [], "medverkande": []}
z.spara_json(z.FLODE_FIL, fl)
z.uppdatera_kommande(fl["poster"], idag.strftime("%Y-%m-%d"), idag)
assert all(not z.gammalt_team(x) for x in fl["poster"] if x.get("typ") != "nyhet")

# 6. Kommande titlar får nya detaljer en gång i veckan
STATUS[2] = "Post Production"
z.bevaka()
assert next(p for p in z.las_json(z.FLODE_FIL, None)["poster"] if p.get("titel") == "Ny serie")
tillstand_poster = z.las_json(z.FLODE_FIL, None)["poster"]
for p in tillstand_poster:
    if p.get("typ") != "nyhet":
        p["detaljer"] = "2000-01-01T00:00:00Z"
z.spara_json(z.FLODE_FIL, {"uppdaterad": "", "personer": [], "poster": tillstand_poster})
anrop.clear()
z.uppdatera_kommande(tillstand_poster, idag.strftime("%Y-%m-%d"), idag)
assert any(a.startswith("/tv/30") for a in anrop), anrop
z.uppdatera_kommande(tillstand_poster, idag.strftime("%Y-%m-%d"), idag)

# 6b. Händelser: status och trailer jämförs med förra gången, premiärdatum vid varje körning
riktig_detaljer = z.titel_detaljer
svar = {"status": "planerad", "trailer": "", "imdb": "", "oversikt": "", "bakgrund": "/b.jpg",
        "team": {"regi": [{"id": 1, "namn": "Regi"}], "manus": [], "skapare": [], "medverkande": []}, "wikidata": ""}
z.titel_detaljer = lambda media, tmdb_id: dict(svar)
hp = {"id": "t:nm9:movie:77", "typ": "kommande", "tid": z.iso(idag), "person": "nm9", "titel": "Händelsefilm",
      "datum": framtid, "status": "planerad", "trailer": "", "detaljer": "2000-01-01T00:00:00Z", "team": svar["team"]}
z.uppdatera_kommande([hp], idag.strftime("%Y-%m-%d"), idag)
assert hp.get("trailer_bas") == 1 and not hp.get("handelser"), "första gången sätts bara jämförelsepunkten"
svar.update(status="under inspelning", trailer="abc")
hp["detaljer"] = "2000-01-01T00:00:00Z"
z.uppdatera_kommande([hp], idag.strftime("%Y-%m-%d"), idag)
assert [h["text"] for h in hp["handelser"]] == ["Ny trailer", "Inspelningen har börjat"], hp["handelser"]
hp["detaljer"] = "2000-01-01T00:00:00Z"
z.uppdatera_kommande([hp], idag.strftime("%Y-%m-%d"), idag)
assert len(hp["handelser"]) == 2, "inget nytt, ingen händelse"
svar.update(status="efterarbete")
z.uppdatera_kommande([hp], idag.strftime("%Y-%m-%d"), idag)
assert len(hp["handelser"]) == 2, "hämtas inte om förrän efter några dagar"
hp["detaljer"] = z.iso(idag - timedelta(days=z.DETALJ_DAGAR + 1))
z.uppdatera_kommande([hp], idag.strftime("%Y-%m-%d"), idag)
assert hp["handelser"][0]["text"] == "Inspelningen är klar"
for i in range(6):
    z.lagg_handelse(hp, "datum", f"test {i}", z.iso(idag))
assert len(hp["handelser"]) == z.MAX_HANDELSER
z.titel_detaljer = riktig_detaljer
fl = z.las_json(z.FLODE_FIL, None)
nya_poster_har_bas = [x for x in fl["poster"] if x.get("typ") != "nyhet"]
assert nya_poster_har_bas and all(x.get("handelse_bas") for x in nya_poster_har_bas), "status och datum jämförs direkt"
# en gammal post utan jämförelsepunkt får en ny trailer utan händelse första gången, men statusändring räknas
gp = {"id": "t:nm9:movie:78", "typ": "kommande", "tid": z.iso(idag), "person": "nm9", "titel": "Gammal post", "datum": framtid,
      "status": "planerad", "trailer": "gammal", "detaljer": "2000-01-01T00:00:00Z", "team": svar["team"], "handelse_bas": 1}
z.titel_detaljer = lambda media, tmdb_id: dict(svar, status="under inspelning", trailer="ny")
z.uppdatera_kommande([gp], idag.strftime("%Y-%m-%d"), idag)
assert [h["text"] for h in gp["handelser"]] == ["Inspelningen har börjat"], gp.get("handelser")
z.titel_detaljer = riktig_detaljer
# ett nytt premiärdatum på en titel man följer blir en händelse
senare = (idag + timedelta(days=260)).strftime("%Y-%m-%d")
flytt = next(x for x in fl["poster"] if x.get("typ") != "nyhet" and x.get("datum", "") >= idag.strftime("%Y-%m-%d"))
for lista in KREDITER.values():
    for c in lista.get("cast", []) + lista.get("crew", []):
        if c.get("id") == int(flytt["id"].split(":")[-1]) and c.get("media_type") == flytt["id"].split(":")[-2]:
            c["release_date" if "release_date" in c or c.get("media_type") == "movie" else "first_air_date"] = senare
z.bevaka()
efter = next(x for x in z.las_json(z.FLODE_FIL, None)["poster"] if x["id"] == flytt["id"])
assert efter["datum"] == senare and efter["handelser"][0]["text"] == "Nytt premiärdatum", efter.get("handelser")

# 7. Profiler: varje profil har sin lista, roboten bevakar alla personer en gång
os.makedirs(z.PROFIL_MAPP)
with open(os.path.join(z.PROFIL_MAPP, "kristian.txt"), "w", encoding="utf-8") as f:
    f.write("# namn: Kristian\nnm0000202\ntmdb:404\n")
with open(os.path.join(z.PROFIL_MAPP, "elsa.txt"), "w", encoding="utf-8") as f:
    f.write("# namn: Elsa\ntmdb:404\nnm0000303\n")
with open(os.path.join(z.PROFIL_MAPP, "Ogiltig namn.txt"), "w", encoding="utf-8") as f:
    f.write("nm0000101\n")
assert z.las_folj() == ["tmdb:404", "nm0000303", "nm0000202"], z.las_folj()
f7 = z.bevaka()
prof = {p["id"]: p for p in f7["profiler"]}
assert set(prof) == {"elsa", "kristian"}, prof
assert prof["elsa"]["namn"] == "Elsa" and prof["elsa"]["folj"] == ["tmdb:404", "nm0000303"]
assert {p["imdb"] for p in f7["personer"]} == {"nm0000202", "tmdb:404", "nm0000303"}
assert "# namn: Elsa" in z.las_fil(os.path.join(z.PROFIL_MAPP, z.profil_filnamn("elsa")))
assert "Ny Person" in z.las_fil(os.path.join(z.PROFIL_MAPP, z.profil_filnamn("elsa"))), "namn skrivs in i varje profil"
# ärende för en viss profil
json.dump({"issue": {"number": 9, "title": "Följ nm0000101", "body": "profil: elsa"}}, open(handelse, "w"))
z.hantera_arende()
assert "nm0000101" in z.las_lista(os.path.join(z.PROFIL_MAPP, z.profil_filnamn("elsa")))[0]
assert "nm0000101" not in z.las_lista(os.path.join(z.PROFIL_MAPP, z.profil_filnamn("kristian")))[0]

# ---------- inga nyheter från Facebook ----------
fl = z.las_json(z.FLODE_FIL, None)
assert not any("facebook" in (x.get("kalla") or "").lower() for x in fl["poster"]), "Facebook filtreras bort"
assert any(x.get("kalla") == "Variety" for x in fl["poster"]), "andra källor finns kvar"
assert z.blockerad_kalla("", "https://m.facebook.com/x") and not z.blockerad_kalla("Variety", "https://variety.com")

# ---------- storfilmer avstängt ----------
z.STORFILMER_PA = False
anrop.clear()
z.bevaka()
assert z.las_json(z.FLODE_FIL, None)["storfilmer"] == [], "inga storfilmer när de är avstängda"
assert not any(a.startswith("/discover") for a in anrop), "topplistan hämtas inte"
z.STORFILMER_PA = True

# ---------- kryptering ----------
filer = sorted(os.listdir(z.PROFIL_MAPP))
assert z.profil_filnamn("kristian") in filer and z.profil_filnamn("elsa") in filer, filer
assert not [f for f in filer if "kristian" in f or "elsa" in f], "inga profilnamn i filnamnen"
assert "# id: elsa" in z.las_fil(os.path.join(z.PROFIL_MAPP, z.profil_filnamn("elsa")))
assert "Ogiltig namn.txt" in filer, "ogiltiga filer rörs inte"
for fil in [os.path.join(z.PROFIL_MAPP, z.profil_filnamn("elsa")), z.FLODE_FIL, z.TILLSTAND_FIL]:
    rad = open(fil, encoding="utf-8").read()
    for hemligt in ["Elsa", "nm0000303", "tmdb:404", "Ny Person", "Hennes film"]:
        assert hemligt not in rad, (fil, hemligt)
assert not os.path.exists(z.FLODE_FIL[:-6] + ".json")
assert json.load(open(os.path.join(os.path.dirname(z.FLODE_FIL), "nyckel.json")))["id"] == __import__("hashlib").sha256(b"zinefox-id:test").hexdigest()[:16]
# en gammal kristian.krypt från appen ersätts av det anonyma namnet, och en nyare anonym fil vinner
gammal_profil = os.path.join(z.PROFIL_MAPP, "kristian.krypt")
z.skriv_fil(gammal_profil, "# namn: Kristian\nnm0000999\n")
z.las_profiler()
assert not os.path.exists(gammal_profil)
assert "nm0000999" not in z.las_fil(os.path.join(z.PROFIL_MAPP, z.profil_filnamn("kristian"))), "den anonyma filen fanns redan och vinner"
os.remove(os.path.join(z.PROFIL_MAPP, z.profil_filnamn("kristian")))
z.skriv_fil(gammal_profil, "# namn: Kristian\nnm0000999\n")
prof = {p["id"]: p for p in z.las_profiler()}
assert prof["kristian"]["folj"] == ["nm0000999"] and prof["kristian"]["namn"] == "Kristian"
# flödet är packat och skrivs inte om när bara tidsstämpeln ändrats
assert json.load(open(z.FLODE_FIL)).get("gzip") is True
innan = open(z.FLODE_FIL).read()
z.spara_json(z.FLODE_FIL, z.las_json(z.FLODE_FIL, None))
assert open(z.FLODE_FIL).read() == innan, "oförändrat flöde skrivs inte om"
# gamla klartextfiler läses och ersätts
gammal = os.path.join(tmp, "migrera", "flode.krypt")
os.makedirs(os.path.dirname(gammal))
json.dump({"poster": [{"id": "x"}]}, open(gammal[:-6] + ".json", "w"))
assert z.las_json(gammal, None) == {"poster": [{"id": "x"}]}
z.spara_json(gammal, {"poster": []})
assert os.path.exists(gammal) and not os.path.exists(gammal[:-6] + ".json")
# fel nyckel stoppar roboten i stället för att skriva över, gamla nyckeln fungerar som reserv
os.environ["TMDB_KEY"] = "ny-nyckel"
try:
    z.las_json(gammal, None)
    raise AssertionError("fel nyckel ska stoppa")
except SystemExit:
    pass
os.environ["TMDB_KEY_GAMMAL"] = "test"
assert z.las_json(gammal, None) == {"poster": []}
os.environ["TMDB_KEY"] = "test"; del os.environ["TMDB_KEY_GAMMAL"]

# Musik: albumnamnet måste börja med filmens titel och följas av ord som Original Motion Picture Soundtrack
assert z.ar_soundtrack_titel("Dune: Part Two (Original Motion Picture Soundtrack)", "Dune: Part Two")
assert not z.ar_soundtrack_titel("Dune: Part Two (Original Motion Picture Soundtrack)", "Dune"), "en uppföljare är inte samma film"
assert z.ar_soundtrack_titel("The Cell (Original Motion Picture Score)", "The Cell")
assert z.ar_soundtrack_titel("Bishop", "Bishop") and not z.ar_soundtrack_titel("Bishop's Wife", "Bishop")
assert z.ar_soundtrack_titel("Ängel (Musik från filmen)", "Ängel")
assert z.sokfras("Frozen (2013 film soundtrack)") == "Frozen soundtrack"
assert z.sokfras("Dune (Original Motion Picture Soundtrack)") == "Dune (Original Motion Picture Soundtrack)"
for adress, aid in [("https://www.qobuz.com/us-en/album/in-rainbows-radiohead/0634904032432", "0634904032432"),
                    ("https://open.qobuz.com/album/en3ecl1lc4axb", "en3ecl1lc4axb"),
                    ("https://play.qobuz.com/album/xggxq5w5dmljb?x=1", "xggxq5w5dmljb")]:
    assert z.QOBUZ_ID.search(adress).group(1) == aid, adress
# sökning när varken Wikidata eller IMDb-kopplingen ger något: rätt år väljs, Qobuz hittas via sin egen sökning med rätt artist
dune = z.hitta_musik({"titel": "Dune", "original": "", "datum": "2021-10-22", "lank": "https://www.imdb.com/title/tt1160419/"})
assert dune == {"album": "Dune (Original Motion Picture Soundtrack)", "qobuz": "https://open.qobuz.com/album/bbb222", "qobuz_direkt": True,
                "spotify": "https://open.spotify.com/album/0p6gGg9MYRBZ0fPUyBEOrF", "spotify_direkt": True}, dune
assert z.hitta_musik({"titel": "Dune", "datum": "2030-01-01", "lank": ""}) is None, "inget soundtrack med rätt år"
# kopplat via IMDb men utan länkar: båda blir sökningar på albumets namn
tf = z.hitta_musik({"titel": "Testfilmen", "datum": "2026-01-01", "lank": "https://www.imdb.com/title/tt0000777/"})
assert tf["album"] == "Testfilmen (Music from the Film)" and not tf["qobuz_direkt"] and not tf["spotify_direkt"], tf
assert tf["qobuz"] == "https://www.qobuz.com/se-en/search?q=Testfilmen+%28Music+from+the+Film%29&i=boutique", tf["qobuz"]
assert tf["spotify"] == "https://open.spotify.com/search/Testfilmen%20%28Music%20from%20the%20Film%29", tf["spotify"]
# när titlar kollas igen
nu_dt = datetime.now(timezone.utc)
dagar = lambda n: z.iso(nu_dt - timedelta(days=n))
kollade = []
riktig = z.hitta_musik
z.hitta_musik = lambda post, wd=None: kollade.append(post["titel"]) or None
V = z.MUSIK_VERSION
gammal_musik = {"titel": "gammal regel", "datum": nyligen, "musik_kollad": dagar(2), "musik": {"album": "Fel album", "qobuz_direkt": True, "spotify_direkt": True}}
z.musik_till_titlar([
    {"titel": "ny", "datum": nyligen},
    {"titel": "klar", "datum": nyligen, "musik_kollad": dagar(400), "musik_v": V, "musik": {"qobuz_direkt": True, "spotify_direkt": True}},
    {"titel": "sökning", "datum": nyligen, "musik_kollad": dagar(50), "musik_v": V, "musik": {"qobuz_direkt": False, "spotify_direkt": True}},
    {"titel": "sökning nyss", "datum": nyligen, "musik_kollad": dagar(10), "musik_v": V, "musik": {"qobuz_direkt": False, "spotify_direkt": True}},
    {"titel": "inget nyss", "datum": nyligen, "musik_kollad": dagar(5), "musik_v": V},
    {"titel": "inget förr", "datum": nyligen, "musik_kollad": dagar(20), "musik_v": V},
    {"titel": "långt fram", "datum": framtid},
    {"titel": "nyhet", "datum": nyligen, "typ": "nyhet"},
    {"titel": "utan datum", "datum": ""},
    gammal_musik,
], nu_dt)
assert sorted(kollade) == ["gammal regel", "inget förr", "ny", "sökning"], kollade
# ett album från de gamla reglerna som inte håller längre tas bort, och titeln får den nya versionen
assert "musik" not in gammal_musik and gammal_musik["musik_v"] == V, gammal_musik
z.hitta_musik = riktig

# ---------- Musik, version 2: bara soundtrack som hör till filmen ----------
MB_URL["https://www.imdb.com/title/tt0000888/"] = {"relations": [
    {"target-type": "release_group", "release_group": {"id": "rg-artist", "title": "En artists vanliga album", "secondary-types": []}},
    {"target-type": "release_group", "release_group": {"id": "rg-singel", "title": "Låten ur filmen"}},
    {"target-type": "release_group", "release_group": {"id": "rg-ratt", "title": "Filmen X (Original Motion Picture Soundtrack)", "secondary-types": ["Soundtrack"]}}]}
MB_URL["https://www.imdb.com/title/tt0000999/"] = {"relations": [
    {"target-type": "release_group", "release_group": {"id": "rg-artist", "title": "En artists vanliga album", "secondary-types": []}}]}
MB_UTGAVOR["rg-ratt"] = [
    {"title": "Filmen X (Deluxe)", "artist-credit": [{"name": "Någon"}], "relations": []},
    {"title": "Filmen X (Original Motion Picture Soundtrack)", "artist-credit": [{"name": "Kompositör K"}],
     "relations": [{"url": {"resource": "https://open.spotify.com/album/1111111111111111111111"}},
                   {"url": {"resource": "https://www.qobuz.com/se-en/album/filmen-x/qqq999"}}]}]
x = z.hitta_musik({"titel": "Filmen X", "datum": "2026-01-01", "lank": "https://www.imdb.com/title/tt0000888/"})
assert x["album"] == "Filmen X (Original Motion Picture Soundtrack)" and x["qobuz"].endswith("/qqq999") and x["spotify"].endswith("/1111111111111111111111"), x
assert z.hitta_musik({"titel": "Filmen Y", "datum": "2026-01-01", "lank": "https://www.imdb.com/title/tt0000999/"}) is None, "bara ett vanligt album kopplat: ingen musik"
# flera album hos Wikidata: kompositörens filmmusik före låtalbumet och det inspirerade
barbie = [{"titel": "Barbie The Album", "spotify": "2222222222222222222222", "mbid": "", "artister": ["Various Artists"]},
          {"titel": "Barbie (Music Inspired by the Film)", "spotify": "3333333333333333333333", "mbid": "", "artister": []},
          {"titel": "Barbie (Score from the Original Motion Picture Soundtrack)", "spotify": "4444444444444444444444", "mbid": "", "artister": ["Mark Ronson", "Andrew Wyatt"]}]
b = z.hitta_musik({"titel": "Barbie", "datum": "2023-07-21", "lank": "", "team": {"musik": [{"namn": "Mark Ronson"}]}}, barbie)
assert b["spotify"].endswith("/4444444444444444444444"), b
b = z.hitta_musik({"titel": "Barbie", "datum": "2023-07-21", "lank": ""}, barbie[:2])
assert b["spotify"].endswith("/2222222222222222222222"), "låtalbumet före det inspirerade"
# gammalt format från Wikidata, ett enda album, fungerar fortfarande
assert z.hitta_musik({"titel": "Barbie", "datum": "2023-07-21", "lank": ""}, barbie[2])["spotify_direkt"]
# utan direktlänk: sökningen innehåller filmens namn och kompositören
s = z.hitta_musik({"titel": "Tyst film", "original": "Silent Film", "datum": "2026-01-01", "lank": "", "team": {"musik": [{"namn": "Kompositör K"}]}},
                  [{"titel": "Silent Film (Original Motion Picture Soundtrack)", "spotify": "", "mbid": "", "artister": []}])
assert not s["spotify_direkt"] and s["spotify"] == "https://open.spotify.com/search/Silent%20Film%20Komposit%C3%B6r%20K", s
assert not s["qobuz_direkt"] and "q=Silent+Film+Komposit%C3%B6r+K" in s["qobuz"], s
# kompositören följer med i teamet
assert z.samla_team({"credits": {"crew": [{"job": "Original Music Composer", "name": "Hans Zimmer", "id": 947}]}})["musik"][0]["namn"] == "Hans Zimmer"

# ---------- Årets filmmusik ----------
# Bara album av filmens kompositör och med ett riktigt omslag. Albumen letas upp några i taget.
FM = {
    1001: ("Sanden", "The Sand", "2026-03-01", 8.2, 5000, ["Hans Zimmer"]),
    1002: ("Tyst", "Tyst", "2026-05-01", 7.6, 900, ["Hildur Guðnadóttir"]),
    1003: ("Poplåtar", "Pop Songs", "2026-02-01", 7.4, 1500, ["Kompis K"]),
    1004: ("Utan musik", "No Music", "2026-01-10", 7.3, 2000, []),
    1005: ("Utan omslag", "No Cover", "2026-04-01", 7.5, 3000, ["Anna A"]),
    1006: ("Prisfilmen", "The Prize", "2025-10-01", 7.0, 400, ["Pris P", "Andra A", "Tredje T"]),
    1007: ("Nypremiär", "Rerelease", "2014-11-05", 8.6, 30000, ["Hans Zimmer"]),
}
fm_anrop = []
def fm_tmdb(sokvag, **param):
    delar = sokvag.strip("/").split("/")
    if delar[0] == "discover":
        assert param["vote_count.gte"] == 200 and param["vote_average.gte"] == 7.0
        fm_anrop.append("discover")
        return {"results": [{"id": i, "vote_average": f[3], "vote_count": f[4]} for i, f in FM.items() if i not in (1006, 1007)] if param["page"] == 1 else []}
    i = int(delar[1]); t, o, d, b, v, k = FM[i]
    if len(delar) == 3 and delar[2] == "credits":
        fm_anrop.append(f"krediter {i}")
        return {"crew": [{"job": "Original Music Composer", "name": n, "id": 9000 + j} for j, n in enumerate(k)]}
    fm_anrop.append(f"tmdb {i}" if "credits" in param.get("append_to_response", "") else f"betyg {i}")
    return {"id": i, "title": t, "original_title": o, "release_date": d, "vote_average": b, "vote_count": v, "poster_path": f"/fm{i}.jpg",
            "imdb_id": f"tt{i}", "external_ids": {"wikidata_id": f"Q{i}", "imdb_id": f"tt{i}"},
            "credits": {"crew": [{"job": "Original Music Composer", "name": n, "id": 9000 + j, "profile_path": f"/k{j}.jpg"} for j, n in enumerate(k)]
                        + [{"job": "Director", "name": "Regi R", "id": 8000}]}}
FM_SOK = {"The Sand": [
    {"id": "rg-sand-songs", "title": "The Sand (Original Motion Picture Soundtrack)", "first-release-date": "2026-02-20", "primary-type": "Album",
     "artist-credit": [{"name": "Various Artists"}]},
    {"id": "rg-sand-old", "title": "The Sand (Original Score)", "first-release-date": "1990-01-01", "primary-type": "Album", "artist-credit": [{"name": "Hans Zimmer"}]},
    {"id": "rg-sand-single", "title": "The Sand (Original Score)", "first-release-date": "2026-02-01", "primary-type": "Single", "artist-credit": [{"name": "Hans Zimmer"}]},
    {"id": "rg-sand-score", "title": "The Sand (Original Score)", "first-release-date": "2026-02-27", "primary-type": "Album", "artist-credit": [{"name": "Hans Zimmer"}]}],
    "Pop Songs": [{"id": "rg-pop", "title": "Pop Songs (Soundtrack)", "first-release-date": "2026-01-01", "primary-type": "Album", "artist-credit": [{"name": "Various Artists"}]}],
    "No Cover": [{"id": "rg-utan", "title": "No Cover (Original Score)", "first-release-date": "2026-03-01", "primary-type": "Album", "artist-credit": [{"name": "Anna A"}]}],
    "The Prize": [{"id": "rg-prize", "title": "The Prize (Original Motion Picture Score)", "first-release-date": "2025-09-26", "primary-type": "Album",
                   "artist-credit": [{"name": "Pris P", "joinphrase": " & "}, {"name": "Andra A"}]}]}
FM_UTGAVOR = {
    "rg-sand-score": [{"title": "The Sand (Original Score)", "artist-credit": [{"name": "Hans Zimmer"}], "relations": [
        {"url": {"resource": "https://www.qobuz.com/se-en/album/the-sand-original-score-hans-zimmer/qz1001"}},
        {"url": {"resource": "https://open.spotify.com/album/1A2B3C4D5E6F7G8H9I0J1K"}}]}],
    "rg-tyst": [{"title": "「静寂」 OST", "artist-credit": [{"name": "Hildur Guðnadóttir"}], "relations": []}],
    "rg-pop": [{"title": "Pop Songs (Soundtrack)", "artist-credit": [{"name": "Various Artists"}], "relations": []}],
    "rg-prize": [{"title": "The Prize (Original Motion Picture Score)", "artist-credit": [{"name": "Pris P & Andra A"}], "relations": []}],
}
FM_OMSLAG = {r: {"images": [{"front": False, "thumbnails": {"500": "http://x/back.jpg"}},
                            {"front": True, "image": f"http://coverartarchive.org/release/{r}/1.jpg",
                             "thumbnails": {"500": f"http://coverartarchive.org/release/{r}/1-500.jpg", "1200": f"http://coverartarchive.org/release/{r}/1-1200.jpg"}}]}
             for r in ("rg-sand-score", "rg-tyst", "rg-prize")}
LANG = ("The Sand is the soundtrack album to the 2026 film of the same name, composed by Hans Zimmer. "
        "It was released on 27 February 2026 by WaterTower Music. The score was recorded in Budapest with a large orchestra and a choir of ninety singers. "
        "Critics praised its scale and its quiet moments alike.")
fm_mb_fel = []
def fm_webb(url, data=None, headers=None):
    u = urllib.parse.urlsplit(url)
    q = urllib.parse.parse_qs(u.query)
    if url.startswith("https://query.wikidata.org/"):
        fraga = q["query"][0]
        if "P4947" in fraga:
            assert "FILTER NOT EXISTS" in fraga
            for a in z.SCORE_PRIS:
                assert f"<https://en.wikipedia.org/wiki/{a}>" in fraga
            fm_anrop.append("pris")
            rad = lambda t, a, v: {"tmdb": {"value": t}, "artikel": {"value": "https://en.wikipedia.org/wiki/" + a}, "vann": {"value": v}}
            return json.dumps({"results": {"bindings": [
                rad("1006", "Academy_Award_for_Best_Original_Score", "false"), rad("1006", "BAFTA_Award_for_Best_Original_Music", "true"),
                rad("1001", "Golden_Globe_Award_for_Best_Original_Score", "false"), rad("1001", "BAFTA_Award_for_Best_Original_Music", "false"),
                rad("Q5", "Academy_Award_for_Best_Original_Score", "true"), rad("1007", "Academy_Award_for_Best_Original_Score", "false")]}})
        assert "P406" in fraga
        album = {"Q1002": ("rg-tyst", "Tyst (Original Soundtrack)"), "Q1003": ("rg-pop", "Pop Songs")}
        return json.dumps({"results": {"bindings": [{"film": {"value": "http://www.wikidata.org/entity/" + f}, "album": {"value": "http://www.wikidata.org/entity/Q7"},
                                                      "titel": {"value": namn}, "mb": {"value": rg}} for f, (rg, namn) in album.items() if f"wd:{f} " in fraga]}})
    if url.startswith("https://musicbrainz.org/ws/2/"):
        fm_anrop.append("mb " + u.path.rsplit("/", 2)[-1] if "release-group/" in u.path else "mb " + u.path.rsplit("/", 1)[-1])
        if fm_mb_fel:
            raise RuntimeError("HTTP 503 från MusicBrainz")
        if u.path.endswith("/url"):
            raise RuntimeError("HTTP 404 från " + url)
        if u.path.endswith("/release-group"):
            assert "secondarytype:soundtrack" in q["query"][0]
            return json.dumps({"release-groups": next((v for k, v in FM_SOK.items() if f'"{k}"' in q["query"][0]), [])})
        if "/release-group/" in u.path:
            rg = u.path.rsplit("/", 1)[-1]
            assert q["inc"] == ["url-rels"]
            # Tyst är kopplad till filmens artikel, inte albumets
            return json.dumps({"relations": [{"type": "wikidata", "url": {"resource": "https://www.wikidata.org/wiki/Q9001"}}] if rg == "rg-sand-score"
                              else [{"type": "wikipedia", "url": {"resource": "https://en.wikipedia.org/wiki/Tyst_(film)"}}] if rg == "rg-tyst" else []})
        if u.path.endswith("/release"):
            return json.dumps({"releases": FM_UTGAVOR.get(q["release-group"][0], [])})
    if url.startswith("https://www.wikidata.org/w/api.php"):
        assert q["ids"] == ["Q9001"]
        return json.dumps({"entities": {"Q9001": {"sitelinks": {"enwiki": {"title": "The Sand (score)"}}}}})
    if url.startswith("https://en.wikipedia.org/api/rest_v1/page/summary/Tyst"):
        return json.dumps({"type": "standard", "description": "2026 Icelandic film", "extract": "Tyst is a 2026 Icelandic drama film. Its score was praised."})
    if url.startswith("https://en.wikipedia.org/api/rest_v1/page/summary/"):
        assert url.endswith("The_Sand_%28score%29"), url
        return json.dumps({"type": "standard", "extract": LANG, "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/The_Sand_(score)"}}})
    if url.startswith("https://www.qobuz.com/se-en/search?"):
        return "<html></html>"
    raise RuntimeError("HTTP 403 från " + url)
FM_BILDER = {"rg-sand-score": b"\xff\xd8\xff\xe0" + b"sand" * 50, "rg-prize": b"<html>inte en bild</html>"}
def fm_http(url, data=None, headers=None, metod=None, forsok=3):
    if url.startswith(z.CAA + "/release/"):
        fm_anrop.append("bild")
        rg = url.split("/release/")[1].split("/")[0]
        if rg not in FM_BILDER:
            raise RuntimeError("HTTP 404 från " + url)
        return FM_BILDER[rg]
    assert url.startswith(z.CAA + "/release-group/"), url
    fm_anrop.append("caa")
    rg = url.rsplit("/", 1)[-1]
    if rg not in FM_OMSLAG:
        raise RuntimeError("HTTP 404 från " + url)
    return json.dumps(FM_OMSLAG[rg]).encode()
spar = (z.tmdb, z.hamta_webb, z.hamta_mb, z.http, z.MAX_FILMMUSIK_PER_KORNING)
z.tmdb, z.hamta_webb, z.http = fm_tmdb, fm_webb, fm_http
z.hamta_mb = lambda url: fm_webb(url, headers={"User-Agent": z.MB_AGENT})
z.MAX_FILMMUSIK_PER_KORNING = 2
till = {}
nu = idag.replace(microsecond=0)
# körning 1: raden är inte full, så dubbelt så många kollas. Sanden har ett album, Utan omslag saknar omslag,
# Prisfilmen är bara med för sitt pris men har fått sitt betyg, och Tyst hittas via Wikidata.
r1 = z.hamta_filmmusik(till, nu, z.iso(nu))
assert "1007" not in {str(f["tmdb"]) for f in till["filmmusik"]["kandidater"]}, "en nypremiär av en gammal film räknas inte"
assert "betyg 1006" in fm_anrop and len([a for a in fm_anrop if a.startswith("tmdb")]) == 4, fm_anrop
assert [a["film"] for a in r1] == ["Sanden", "Prisfilmen", "Tyst"], [a["film"] for a in r1]
s1 = r1[0]
assert s1["album"] == "The Sand (Original Score)" and s1["mbid"] == "rg-sand-score", s1
assert s1["personer"] == [{"id": 9000, "namn": "Hans Zimmer", "bild": "/k0.jpg"}], s1["personer"]
assert [p["namn"] for p in r1[1]["personer"]] == ["Pris P", "Andra A", "Tredje T"]
assert s1["kompositor"] == "Hans Zimmer" and s1["original"] == "The Sand" and s1["ar"] == 2026 and s1["affisch"] == "/fm1001.jpg"
assert s1["omslag"] == "https://coverartarchive.org/release/rg-sand-score/1-500.jpg" and s1["omslag_stor"].endswith("1-1200.jpg") and s1["omslag_stor"].startswith("https://")
assert s1["qobuz"] == "https://open.qobuz.com/album/qz1001" and s1["spotify"] == "https://open.spotify.com/album/1A2B3C4D5E6F7G8H9I0J1K"
assert s1["qobuz_direkt"] and s1["spotify_direkt"]
assert s1["pris"] == "BAFTA-nominerad", s1["pris"]  # BAFTA går före Golden Globe
assert s1["text_sprak"] == "en" and s1["text_lank"] == "https://en.wikipedia.org/wiki/The_Sand_(score)"
assert s1["text"].startswith("The Sand is the soundtrack album") and len(s1["text"]) <= 220 and s1["text"].endswith("WaterTower Music."), s1["text"]
t1 = r1[2]
# albumets namn, inte den japanska utgåvans, och ingen text från filmens artikel
assert t1["mbid"] == "rg-tyst" and t1["album"] == "Tyst (Original Soundtrack)" and t1["kompositor"] == "Hildur Guðnadóttir", t1
assert "text" not in t1 and not t1["qobuz_direkt"] and "search" in t1["spotify"]
assert t1["pris"] == ""
assert r1[1]["pris"] == "Vann BAFTA" and r1[1]["kompositor"] == "Pris P, Andra A med flera", r1[1]
assert till["filmmusik"]["filmer"]["1005"]["album"] is None and "1003" not in till["filmmusik"]["filmer"]
# körning 2: resten kollas. Poplåtar har bara en samling och Utan musik ingen kompositör.
fm_anrop.clear()
r2 = z.hamta_filmmusik(till, nu, z.iso(nu))
assert "discover" not in fm_anrop, "urvalet görs en gång per dygn"
assert [a["film"] for a in r2] == ["Sanden", "Prisfilmen", "Tyst"], [a["film"] for a in r2]
assert all(till["filmmusik"]["filmer"][k]["album"] is None for k in ("1003", "1004"))
# körning 3: inget att kolla
fm_anrop.clear()
r3 = z.hamta_filmmusik(till, nu, z.iso(nu))
assert r3 == r2 and not fm_anrop, fm_anrop
# ett album som hittades innan kompositörerna gick att följa får sina TMDB-id i efterhand, en gång
del till["filmmusik"]["filmer"]["1001"]["album"]["personer"]
fm_anrop.clear()
r3b = z.hamta_filmmusik(till, nu, z.iso(nu))
assert fm_anrop == ["krediter 1001"] and r3b[0]["personer"][0]["id"] == 9000, fm_anrop
fm_anrop.clear()
z.hamta_filmmusik(till, nu, z.iso(nu))
assert not fm_anrop
# nästa dag väljs filmerna igen, men det som redan kollats kollas inte om. Prisfilmen behåller sitt betyg.
fm_anrop.clear()
dag2 = nu + timedelta(days=1)
r4 = z.hamta_filmmusik(till, dag2, z.iso(dag2))
assert "discover" in fm_anrop and "pris" in fm_anrop and not [a for a in fm_anrop if a.startswith("mb") or a == "caa"], fm_anrop
assert [a["film"] for a in r4] == ["Sanden", "Prisfilmen", "Tyst"]
# efter två veckor kollas filmerna utan album igen, men inte de hittade
fm_anrop.clear()
dag15 = nu + timedelta(days=15)
z.hamta_filmmusik(till, dag15, z.iso(dag15))
assert {a for a in fm_anrop if a.startswith("tmdb")} == {"tmdb 1003", "tmdb 1004", "tmdb 1005"}, fm_anrop
# MusicBrainz nere: roboten slutar för den här gången utan att krascha och behåller det den har
fm_mb_fel.append(1)
dag30 = nu + timedelta(days=30)
r5 = z.hamta_filmmusik(till, dag30, z.iso(dag30))
assert [a["film"] for a in r5] == ["Sanden", "Prisfilmen", "Tyst"], r5
fm_mb_fel.clear()
# en ny version av urvalet börjar om
z.FILMMUSIK_VERSION += 1
fm_anrop.clear()
z.hamta_filmmusik(till, dag30, z.iso(dag30))
assert "discover" in fm_anrop and till["filmmusik"]["version"] == z.FILMMUSIK_VERSION
z.FILMMUSIK_VERSION -= 1
# när raden är full kollas bara det vanliga antalet per körning
z.FILMMUSIK_ANTAL, spar_antal, z.MAX_FILMMUSIK_PER_KORNING = 1, z.FILMMUSIK_ANTAL, 1
till2 = {}
fm_anrop.clear()
z.hamta_filmmusik(till2, nu, z.iso(nu))
assert [a for a in fm_anrop if a.startswith("tmdb")] == ["tmdb 1001", "tmdb 1005"], fm_anrop
fm_anrop.clear()
z.hamta_filmmusik(till2, dag15, z.iso(dag15))
assert len([a for a in fm_anrop if a.startswith("tmdb")]) == 1, fm_anrop
z.FILMMUSIK_ANTAL = spar_antal
# omslagen sparas krypterade bredvid flödet: bara riktiga bilder, en gång, och de som inte visas längre tas bort
z.OMSLAG_DIR = os.path.join(tempfile.mkdtemp(), "omslag")
os.makedirs(z.OMSLAG_DIR)
open(os.path.join(z.OMSLAG_DIR, "gammal.bild"), "wb").write(b"ZFX1gammal")
fm_anrop.clear()
album = [dict(a) for a in r2]
z.spara_omslag(album)
assert fm_anrop == ["bild", "bild", "bild"], fm_anrop
sand = album[0]
assert sand["omslag_fil"] == "data/omslag/" + z.omslag_namn("rg-sand-score") and "omslag_fil" not in album[1] and "omslag_fil" not in album[2], album
assert z.omslag_namn("rg-sand-score") != "rg-sand-score" and z.omslag_namn("rg-sand-score").endswith(".bild")
assert os.listdir(z.OMSLAG_DIR) == [z.omslag_namn("rg-sand-score")], os.listdir(z.OMSLAG_DIR)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
krypt = open(os.path.join(z.OMSLAG_DIR, z.omslag_namn("rg-sand-score")), "rb").read()
assert krypt[:4] == b"ZFX1" and AESGCM(z.datanycklar()[0]).decrypt(krypt[4:16], krypt[16:], None) == FM_BILDER["rg-sand-score"]
assert len(krypt) == len(FM_BILDER["rg-sand-score"]) + 4 + 12 + 16, "ingen base64"
fm_anrop.clear()
z.spara_omslag([dict(a) for a in r2])
assert fm_anrop == ["bild", "bild"], "Sandens omslag finns redan, de andra prövas igen"
z.spara_omslag([dict(r2[1])])
assert os.listdir(z.OMSLAG_DIR) == [], "omslag som inte visas tas bort"
# kompositören måste stå som artist på albumet
assert z.av_kompositor("Trent Reznor & Atticus Ross", ["Atticus Ross"]) and not z.av_kompositor("Hans Zimmerman", ["Hans Zimmer"])
assert z.av_kompositor("Hildur Guðnadóttir", ["Hildur Guðnadóttir"]) and not z.av_kompositor("Various Artists", ["Kompis K"])
z.tmdb, z.hamta_webb, z.hamta_mb, z.http, z.MAX_FILMMUSIK_PER_KORNING = spar
print("Filmmusik:", [a["film"] + " / " + a["album"] for a in r2])

# ---------- inga betyg från IMDb ----------
assert not hasattr(z, "imdb_betyg") and not hasattr(z, "IMDB_BETYG_URL"), "betygen kommer bara från TMDB"

print("Alla tester gick igenom")
shutil.rmtree(tmp)
