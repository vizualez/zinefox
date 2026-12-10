#!/usr/bin/env python3
"""Roboten bakom Zineast (hette tidigare Zinefox): bevakar personer från IMDb och samlar deras nya projekt och nyheter.

Kommandon:
  python3 zinefox.py bevaka   Kolla alla i folj.txt, uppdatera flödet, skicka notiser
  python3 zinefox.py issue    Hantera ett "Följ"/"Sluta följa"-ärende från GitHub, sedan bevaka

Miljövariabler:
  TMDB_KEY       API-nyckel (v3) eller läsnyckel (v4) från themoviedb.org. Krävs.
  NTFY_TOPIC     Ditt hemliga ntfy-ämne för pushnotiser. Utan den skickas inga notiser.
  NTFY_SERVER    Valfri, standard https://ntfy.sh
  NOTIS_NYHETER  "ja" för push även om nyhetsartiklar (standard: bara nya projekt)
"""
import base64
import gzip
import hashlib
import html as htmllib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

ROT = os.path.dirname(os.path.abspath(__file__))
FOLJ_FIL = os.path.join(ROT, "folj.txt")      # används bara om det inte finns några profiler
PROFIL_MAPP = os.path.join(ROT, "profiler")    # en krypterad följlista per profil: profiler/<id>.krypt
TILLSTAND_FIL = os.path.join(ROT, "data", "tillstand.krypt")
FLODE_FIL = os.path.join(ROT, "docs", "data", "flode.krypt")
OMSLAG_DIR = os.path.join(ROT, "docs", "data", "omslag")

TMDB = "https://api.themoviedb.org/3"
SPRAK = "sv-SE"
NYHETSKALLOR = [("en-US", "US", "US:en"), ("sv", "SE", "SE:sv")]
NYHETER_DAGAR = 14
MAX_NYHETER_PER_KORNING = 3
NYHETER_TIMMAR = 8          # hämta nyheter om en person högst så här ofta
MAX_TITLAR = 600            # kommande titlar sparas alltid, utöver detta tak
MAX_NYHETSPOSTER = 250
MAX_KANDA_NYHETER = 300
MAX_BILDSOK_PER_KORNING = 30  # artiklar vars bild letas per körning, äldre nyheter fylls på efter hand
GAMMAL_DAGAR = 365          # titlar äldre än så räknas som efterregistrering, ingen notis
MAX_NOTISER_STYCKVIS = 5    # fler än så blir en samlad notis
SLAPPTA = ("släppt", "avslutad", "inställd")
KANDA_KALLOR = {"variety", "deadline", "the hollywood reporter", "indiewire", "screen daily", "screendaily",
                "collider", "empire", "the guardian", "the new york times", "vulture", "little white lies",
                "sight and sound", "bfi", "svt", "svt nyheter", "dagens nyheter", "dn", "svenska dagbladet",
                "svd", "nöjesguiden", "moviezine", "cineuropa", "the wrap", "thewrap", "ign", "rolling stone"}

NM = re.compile(r"\bnm\d{5,10}\b")
TMDB_ID = re.compile(r"\btmdb:(\d+)\b|themoviedb\.org/person/(\d+)")


def hitta_id(text):
    """Ett IMDb-id (nm…) eller ett TMDB-id (tmdb:123) ur en rad eller länk."""
    m = NM.search(text)
    if m:
        return m.group(0)
    m = TMDB_ID.search(text)
    return f"tmdb:{m.group(1) or m.group(2)}" if m else None


def alla_id(text):
    ut = []
    for rad in re.split(r"[\s,]+", text or ""):
        nyckel = hitta_id(rad)
        if nyckel and nyckel not in ut:
            ut.append(nyckel)
    return ut
PRATSHOWER = {10763, 10764, 10767}  # nyheter, dokusåpa, pratshow
SJALV = re.compile(r"^(self|himself|herself|themselves|sig själv)\b", re.I)

JOBB = {
    "Director": "regi", "Co-Director": "medregi", "Screenplay": "manus", "Writer": "manus",
    "Teleplay": "manus", "Story": "berättelse", "Novel": "förlaga", "Characters": "rollfigurer",
    "Creator": "skapare", "Producer": "producent", "Executive Producer": "exekutiv producent",
    "Co-Producer": "medproducent", "Director of Photography": "foto", "Editor": "klippning",
    "Original Music Composer": "musik", "Music": "musik", "Casting": "rollsättning",
    "Production Design": "scenografi", "Costume Design": "kostym", "Showrunner": "showrunner",
}
STATUS = {
    "Rumored": "ryktas", "Planned": "planerad", "In Production": "under inspelning",
    "Post Production": "efterarbete", "Released": "släppt", "Canceled": "inställd",
    "Returning Series": "pågående serie", "Ended": "avslutad", "Pilot": "pilot",
}
AVDELNING = {
    "Acting": "skådespeleri", "Directing": "regi", "Writing": "manus", "Production": "produktion",
    "Camera": "foto", "Editing": "klippning", "Sound": "musik", "Art": "scenografi",
    "Costume & Make-Up": "kostym och mask", "Crew": "filmteam", "Visual Effects": "visuella effekter",
    "Lighting": "ljus", "Creator": "skapare",
}


# ---------- hjälpfunktioner ----------

def nu():
    return datetime.now(timezone.utc)


def iso(d):
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------- kryptering ----------
# Repot är publikt, så följlistor, flöde och robotens minne sparas krypterade (AES-GCM).
# Nyckeln härleds ur TMDB-nyckeln, som både roboten (hemlighet i GitHub) och appen har.
# Byter du TMDB-nyckel: lägg den gamla som hemligheten TMDB_KEY_GAMMAL under en körning.

def datanycklar():
    ut = []
    for namn in ("TMDB_KEY", "TMDB_KEY_GAMMAL"):
        v = os.environ.get(namn, "").strip()
        if v:
            ut.append(hashlib.sha256(("zinefox-data:" + v).encode()).digest())
    if not ut:
        sys.exit("TMDB_KEY saknas. Lägg in den som hemlighet i GitHub (Settings, Secrets).")
    return ut


def kryptera(data, packa=False):
    """Packade filer (gzip) håller repot litet, eftersom krypterad data inte går att komprimera i efterhand."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    ut = AESGCM(datanycklar()[0]).encrypt(iv, gzip.compress(data, mtime=0) if packa else data, None)
    paket = {"zinefox": 1, "iv": base64.b64encode(iv).decode(), "data": base64.b64encode(ut).decode()}
    if packa:
        paket["gzip"] = True
    return json.dumps(paket) + "\n"


def dekryptera(text):
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    paket = json.loads(text)
    iv, data = base64.b64decode(paket["iv"]), base64.b64decode(paket["data"])
    for nyckel in datanycklar():
        try:
            ut = AESGCM(nyckel).decrypt(iv, data, None)
        except InvalidTag:
            continue
        return gzip.decompress(ut) if paket.get("gzip") else ut
    raise SystemExit("Kunde inte låsa upp krypterad data. Är TMDB_KEY samma som när den sparades?")


def klartext_fil(fil):
    """Den okrypterade föregångaren till en .krypt-fil, till exempel flode.json eller kristian.txt."""
    bas = fil[:-len(".krypt")]
    return bas + (".txt" if os.path.basename(os.path.dirname(fil)) == "profiler" else ".json")


def las_fil(fil):
    """Text ur en fil. .krypt-filer låses upp, och finns bara den gamla klartextfilen läses den."""
    if fil.endswith(".krypt"):
        if os.path.exists(fil):
            with open(fil, encoding="utf-8") as f:
                return dekryptera(f.read()).decode("utf-8")
        fil = klartext_fil(fil)
    if not os.path.exists(fil):
        return None
    with open(fil, encoding="utf-8") as f:
        return f.read()


def skriv_fil(fil, text, packa=False):
    os.makedirs(os.path.dirname(fil), exist_ok=True)
    tmp = fil + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(kryptera(text.encode("utf-8"), packa) if fil.endswith(".krypt") else text)
    os.replace(tmp, fil)
    if fil.endswith(".krypt") and os.path.exists(klartext_fil(fil)):
        os.remove(klartext_fil(fil))


def las_json(fil, standard):
    try:
        text = las_fil(fil)
        return standard if text is None else json.loads(text)
    except json.JSONDecodeError:
        return standard


def spara_json(fil, data):
    if fil.endswith(".krypt"):
        # Oförändrat innehåll skrivs inte om: varje krypterad version är unik och skulle annars fylla repot
        if os.path.exists(fil) and not os.path.exists(klartext_fil(fil)) and las_json(fil, None) == data:
            return
        skriv_fil(fil, json.dumps(data, ensure_ascii=False) + "\n", packa=True)
    else:
        skriv_fil(fil, json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def dolj(url):
    return re.sub(r"api_key=[^&]+", "api_key=***", url)


def http(url, data=None, headers=None, metod=None, forsok=3):
    h = {"User-Agent": "Zinefox/1.0"}
    h.update(headers or {})
    for i in range(forsok):
        try:
            req = urllib.request.Request(url, data=data, headers=h, method=metod)
            with urllib.request.urlopen(req, timeout=25) as svar:
                return svar.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < forsok - 1:
                time.sleep(3 * (i + 1))
                continue
            raise RuntimeError(f"HTTP {e.code} från {dolj(url)}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            if i < forsok - 1:
                time.sleep(3 * (i + 1))
                continue
            raise RuntimeError(f"Nätverksfel mot {dolj(url)}: {e}") from None


def tmdb(sokvag, **param):
    nyckel = os.environ.get("TMDB_KEY", "").strip()
    if not nyckel:
        sys.exit("TMDB_KEY saknas. Lägg in den som hemlighet i GitHub (Settings, Secrets).")
    headers = {"Accept": "application/json"}
    if nyckel.startswith("eyJ"):
        headers["Authorization"] = "Bearer " + nyckel
    else:
        param["api_key"] = nyckel
    time.sleep(0.06)
    return json.loads(http(f"{TMDB}{sokvag}?{urllib.parse.urlencode(param)}", headers=headers))


def hamta_text(url):
    return http(url).decode("utf-8", "replace")


def sidans_adress():
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" not in repo:
        return ""
    agare, namn = repo.split("/", 1)
    return f"https://{agare.lower()}.github.io/{namn}/"


def skicka_notis(rubrik, text, lank=""):
    amne = os.environ.get("NTFY_TOPIC", "").strip()
    if not amne:
        print("  (ingen NTFY_TOPIC, notis ej skickad)")
        return
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    meddelande = {"topic": amne, "title": rubrik, "message": text, "tags": ["clapper"]}
    if lank:
        meddelande["click"] = lank
    sida = sidans_adress()
    if sida:
        meddelande["actions"] = [{"action": "view", "label": "Öppna Zineast", "url": sida}]
    try:
        http(server, data=json.dumps(meddelande).encode("utf-8"),
             headers={"Content-Type": "application/json"}, metod="POST")
    except RuntimeError as e:
        print(f"  Notis misslyckades: {e}")


# ---------- följlistan ----------

PROFIL_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,30}$")
PROFILNAMN = re.compile(r"^\s*#\s*namn:\s*(.+?)\s*$", re.I)
PROFILRAD_ID = re.compile(r"^\s*#\s*id:\s*([a-z0-9][a-z0-9-]{0,30})\s*$", re.I | re.M)


def profil_filnamn(pid):
    """Anonymt filnamn för en profil, så att namnen inte syns i repot. Appen räknar fram samma namn."""
    kalla = os.environ.get("TMDB_KEY", "").strip()
    return hashlib.sha256(f"zinefox-fil:{kalla}:{pid}".encode()).hexdigest()[:20] + ".krypt"


def med_id(text, pid):
    """Profilens id ligger som en rad i den krypterade filen."""
    if PROFILRAD_ID.search(text):
        return text
    rader = text.splitlines()
    plats = 1 if rader and PROFILNAMN.match(rader[0]) else 0
    return "\n".join(rader[:plats] + [f"# id: {pid}"] + rader[plats:]).rstrip("\n") + "\n"


def profilfiler():
    """[(id, fil)] för alla profiler. Gamla klartextlistor krypteras först.
    Utan profilmapp används folj.txt som en enda profil."""
    if os.path.isdir(PROFIL_MAPP):
        for f in sorted(os.listdir(PROFIL_MAPP)):
            if f.endswith(".txt") and PROFIL_ID.match(f[:-4]):
                gammal, ny = os.path.join(PROFIL_MAPP, f), os.path.join(PROFIL_MAPP, f[:-4] + ".krypt")
                if os.path.exists(ny):
                    os.remove(gammal)   # appen har redan sparat den krypterade versionen
                else:
                    with open(gammal, encoding="utf-8") as g:
                        skriv_fil(ny, g.read())
        # Ge varje profil ett anonymt filnamn. Har appen redan sparat under det nya namnet vinner den filen.
        ut = {}
        for f in sorted(os.listdir(PROFIL_MAPP)):
            if not f.endswith(".krypt"):
                continue
            fil = os.path.join(PROFIL_MAPP, f)
            text = las_fil(fil) or ""
            m = PROFILRAD_ID.search(text)
            pid = m.group(1).lower() if m else (f[:-6] if PROFIL_ID.match(f[:-6]) else None)
            if not pid:
                continue
            mal = os.path.join(PROFIL_MAPP, profil_filnamn(pid))
            if fil != mal:
                if not os.path.exists(mal):
                    skriv_fil(mal, med_id(text, pid))
                os.remove(fil)
            ut[pid] = mal
        if ut:
            return sorted(ut.items())
    return [("standard", FOLJ_FIL)]


def las_lista(fil):
    ids, namn = [], ""
    for rad in (las_fil(fil) or "").splitlines():
        m = PROFILNAMN.match(rad)
        if m:
            namn = namn or m.group(1)
            continue
        nyckel = hitta_id(rad.split("#", 1)[0])
        if nyckel and nyckel not in ids:
            ids.append(nyckel)
    return ids, namn


def las_profiler():
    ut = []
    for pid, fil in profilfiler():
        ids, namn = las_lista(fil)
        ut.append({"id": pid, "namn": namn or pid.capitalize(), "folj": ids, "fil": fil})
    return ut


def las_folj():
    """Alla personer som någon profil följer. Varje person bevakas bara en gång."""
    ids = []
    for p in las_profiler():
        ids += [k for k in p["folj"] if k not in ids]
    return ids


def skriv_folj(lagg_till=(), ta_bort=(), namn=None, fil=None):
    """Lägger till och tar bort personer, och skriver namnet som kommentar på rader som saknar det."""
    namn = namn or {}
    fil = fil or profilfiler()[0][1]
    rader = (las_fil(fil) or "").splitlines()
    ut, finns = [], set()
    for rad in rader:
        nm = hitta_id(rad.split("#", 1)[0])
        if nm:
            if nm in ta_bort or nm in finns:
                continue
            finns.add(nm)
            if "#" not in rad and namn.get(nm):
                rad = f"{rad.rstrip()}  # {namn[nm]}"
        ut.append(rad)
    for nm in lagg_till:
        if nm not in finns and nm not in ta_bort:
            rad = nm if nm.startswith("tmdb:") else f"https://www.imdb.com/name/{nm}/"
            ut.append(rad + (f"  # {namn[nm]}" if namn.get(nm) else ""))
            finns.add(nm)
    text = "\n".join(ut).rstrip("\n") + "\n"
    if text != "\n".join(rader).rstrip("\n") + "\n" or not fil.endswith(".krypt") or not os.path.exists(fil):
        skriv_fil(fil, text)


# ---------- TMDB ----------

def hamta_person(tmdb_id):
    return tmdb(f"/person/{tmdb_id}", language=SPRAK, append_to_response="combined_credits")


def hitta_tmdb_id(imdb):
    svar = tmdb(f"/find/{imdb}", external_source="imdb_id", language=SPRAK)
    traffar = svar.get("person_results") or []
    return traffar[0]["id"] if traffar else None


SKIPPA_JOBB = {"Thanks", "Special Thanks", "In Memory Of", "Dedicated To", "Songs", "Archival Footage", "Archive Footage"}


def titel_nyckel(post):
    """'movie:123' ur ett post-id som 't:nm0000001:movie:123' eller 't:tmdb:525:movie:123'."""
    return ":".join(post["id"].split(":")[-2:])


def ar_brus(c, avdelning):
    """TMDB fylls på av användare och ibland hamnar en känd person felaktigt på en okänd titel,
    till exempel som fotograf på en studentfilm. Sådana uppdrag utanför personens yrke,
    utan affisch och nästan utan intresse, hoppar vi över."""
    return bool(avdelning) and bool(c.get("department")) and c.get("department") != avdelning \
        and not c.get("poster_path") and (c.get("popularity") or 0) < 5


def samla_titlar(credits, avdelning=""):
    titlar = {}
    for lista, skadespelare in ((credits.get("cast") or [], True), (credits.get("crew") or [], False)):
        for c in lista:
            media = c.get("media_type")
            if media not in ("movie", "tv") or not c.get("id"):
                continue
            if skadespelare:
                roll = (c.get("character") or "").strip()
                if SJALV.match(roll) or (media == "tv" and PRATSHOWER & set(c.get("genre_ids") or [])):
                    continue
                text = f"som {roll}" if roll else "skådespelare"
            else:
                if ar_brus(c, avdelning) or c.get("job") in SKIPPA_JOBB:
                    continue
                text = JOBB.get(c.get("job"), (c.get("job") or "").lower())
            nyckel = f"{media}:{c['id']}"
            t = titlar.setdefault(nyckel, {
                "media": media,
                "tmdb": c["id"],
                "titel": c.get("title") or c.get("name") or "",
                "original": c.get("original_title") or c.get("original_name") or "",
                "datum": c.get("release_date") or c.get("first_air_date") or "",
                "affisch": c.get("poster_path") or "",
                "roller": [],
                "betyg": round(c.get("vote_average") or 0, 1),
                "roster": c.get("vote_count") or 0,
            })
            if text and text not in t["roller"]:
                t["roller"].append(text)
    return titlar


def unika(namn, max_antal):
    ut = []
    for n in namn:
        if n and n not in ut:
            ut.append(n)
    return ut[:max_antal]


def personer_ur(lista, max_antal, med_roll=False):
    """Unika personer med TMDB-id, namn, porträtt och (för skådespelare) rollfigur, så att de går att följa direkt."""
    ut, sett = [], set()
    for c in lista:
        if not c.get("name") or c.get("id") in sett:
            continue
        sett.add(c.get("id"))
        p = {"id": c.get("id"), "namn": c["name"], "bild": c.get("profile_path") or ""}
        if med_roll:
            roll = (c.get("character") or "").strip()
            if roll and not SJALV.match(roll):
                p["roll"] = roll
        ut.append(p)
        if len(ut) >= max_antal:
            break
    return ut


def samla_team(d):
    """Vilka som står bakom och medverkar i en titel: regi, manus, skapare och de största rollerna."""
    credits = d.get("credits") or {}
    crew = credits.get("crew") or []
    cast = sorted(credits.get("cast") or [], key=lambda c: c.get("order", 999))
    return {
        "regi": personer_ur([c for c in crew if c.get("job") == "Director"], 3),
        "manus": personer_ur([c for c in crew if c.get("job") in ("Screenplay", "Writer", "Teleplay")]
                             or [c for c in crew if c.get("job") in ("Story", "Novel")], 3),
        "skapare": personer_ur(d.get("created_by") or [], 3),
        "medverkande": personer_ur(cast, 6, med_roll=True),
    }


def valj_trailer(d):
    """YouTube-nyckel för den bästa trailern: officiell trailer före teaser, engelska eller svenska först."""
    videor = [v for v in (d.get("videos") or {}).get("results") or [] if v.get("site") == "YouTube" and v.get("key")]
    def poang(v):
        return ((v.get("type") == "Trailer") * 4 + (v.get("type") == "Teaser") * 2 + bool(v.get("official"))
                + (v.get("iso_639_1") in ("en", "sv")), v.get("published_at") or "")
    videor = [v for v in videor if v.get("type") in ("Trailer", "Teaser")]
    return max(videor, key=poang)["key"] if videor else ""


def gammalt_team(post):
    team = post.get("team") or {}
    return any(isinstance(x, str) for lista in team.values() for x in lista) or not team or "trailer" not in post


def titel_detaljer(media, tmdb_id):
    d = tmdb(f"/{media}/{tmdb_id}", language=SPRAK, append_to_response="external_ids,credits,videos",
             include_video_language="en,sv,null")
    imdb = d.get("imdb_id") or (d.get("external_ids") or {}).get("imdb_id") or ""
    oversikt = (d.get("overview") or "").strip()
    if not oversikt:
        try:
            oversikt = (tmdb(f"/{media}/{tmdb_id}", language="en-US").get("overview") or "").strip()
        except RuntimeError:
            pass
    if len(oversikt) > 360:
        oversikt = oversikt[:357].rsplit(" ", 1)[0] + " …"
    return {"status": STATUS.get(d.get("status"), (d.get("status") or "").lower()), "imdb": imdb,
            "oversikt": oversikt, "bakgrund": d.get("backdrop_path") or "", "team": samla_team(d),
            "trailer": valj_trailer(d), "wikidata": (d.get("external_ids") or {}).get("wikidata_id") or ""}


def ar_kommande(t, idag):
    return not t["datum"] or t["datum"] >= idag


def ar_gammal(t, idag_dt):
    if not t["datum"]:
        return False
    try:
        d = datetime.strptime(t["datum"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return False
    return d < idag_dt - timedelta(days=GAMMAL_DAGAR)


def titelpost(imdb, t, typ, tid, info):
    media = "film" if t["media"] == "movie" else "serie"
    if info.get("imdb"):
        lank = f"https://www.imdb.com/title/{info['imdb']}/"
    else:
        lank = f"https://www.themoviedb.org/{t['media']}/{t['tmdb']}"
    return {
        "id": f"t:{imdb}:{t['media']}:{t['tmdb']}",
        "typ": typ,
        "tid": tid,
        "person": imdb,
        "titel": t["titel"],
        "original": t["original"] if t["original"] != t["titel"] else "",
        "media": media,
        "roller": t["roller"][:4],
        "datum": t["datum"],
        "status": info.get("status", ""),
        "affisch": t["affisch"],
        "bakgrund": info.get("bakgrund", ""),
        "oversikt": info.get("oversikt", ""),
        "team": info.get("team", {}),
        "trailer": info.get("trailer", ""),
        "detaljer": iso(nu()),
        "lank": lank,
        "betyg": t.get("betyg", 0),
        "roster": t.get("roster", 0),
        "wikidata": info.get("wikidata", ""),
        "handelse_bas": 1,
        "trailer_bas": 1,
    }


# ---------- Händelser i projekt man redan följer ----------
# Roboten jämför varje uppdatering med förra gången. Börjar inspelningen, kommer en ny trailer eller får
# titeln ett premiärdatum sparas det som en händelse på posten, och appen visar den i För dig.
MAX_HANDELSER = 5
HANDELSE_STATUS = {"under inspelning": "Inspelningen har börjat", "efterarbete": "Inspelningen är klar"}
DETALJ_DAGAR = 3   # kommande titlar hämtas om så här ofta, så att händelserna kommer i tid


def lagg_handelse(post, slag, text, tid):
    """Lägger en händelse först på posten. Samma händelse två gånger i rad sparas bara en gång."""
    h = post.setdefault("handelser", [])
    if h and h[0].get("slag") == slag and h[0].get("text") == text:
        return
    h.insert(0, {"slag": slag, "text": text, "tid": tid})
    del h[MAX_HANDELSER:]


def lank_for(media_kod, tmdb_id, imdb_titel):
    if imdb_titel:
        return f"https://www.imdb.com/title/{imdb_titel}/"
    return f"https://www.themoviedb.org/{media_kod}/{tmdb_id}"


def uppdatera_kommande(poster, idag, nu_dt, max_antal=40):
    """Projekt i tidigt skede får rollista, regi och handling efter hand. Hämta om detaljerna en gång i veckan."""
    cache, antal = {}, 0
    for post in sorted(poster, key=lambda x: x.get("detaljer") or ""):
        if antal >= max_antal or post.get("typ") == "nyhet":
            continue
        uppgradera = gammalt_team(post)  # äldre poster saknar id och rollfigurer
        if not uppgradera and not ar_kommande_post(post, idag):
            continue
        try:
            senast = datetime.strptime(post.get("detaljer") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            if nu_dt - senast < timedelta(days=DETALJ_DAGAR) and not uppgradera:
                continue
        except ValueError:
            pass
        media_kod, tmdb_id = titel_nyckel(post).split(":")
        nyckel = f"{media_kod}:{tmdb_id}"
        try:
            if nyckel not in cache:
                cache[nyckel] = titel_detaljer(media_kod, tmdb_id)
                antal += 1
        except RuntimeError as e:
            print(f"  Kunde inte uppdatera en titel ({type(e).__name__})")
            continue
        info = cache[nyckel]
        # Händelser bara mot en jämförelsepunkt. Trailerns sätts första gången titeln hämtas om, utan händelse,
        # så att inte alla gamla titlar får en "ny trailer" på en gång.
        if post.get("handelse_bas"):
            ny_status = info.get("status") or post.get("status", "")
            if post.get("status") and ny_status != post.get("status") and ny_status in HANDELSE_STATUS:
                lagg_handelse(post, "status", HANDELSE_STATUS[ny_status], iso(nu_dt))
        if post.get("trailer_bas") and info.get("trailer") and info.get("trailer") != post.get("trailer"):
            lagg_handelse(post, "trailer", "Ny trailer", iso(nu_dt))
        post["handelse_bas"] = post["trailer_bas"] = 1
        for falt in ("status", "oversikt", "bakgrund", "team", "wikidata"):
            if info.get(falt):
                post[falt] = info[falt]
        post["trailer"] = info.get("trailer", "")
        post["lank"] = lank_for(media_kod, tmdb_id, info.get("imdb"))
        post["detaljer"] = iso(nu_dt)
    if antal:
        print(f"Uppdaterade detaljer för {antal} kommande titlar")


# ---------- Wikipedia, för Visste du? i appen ----------
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
WIKI_DAGAR = 7          # titlar utan artikel kollas igen efter så här många dagar
MAX_WIKI_PER_KORNING = 40


def wikipedia_lankar(poster, nu_dt, budget=MAX_WIKI_PER_KORNING):
    """Tar reda på vilka titlar som har en artikel på svenska eller engelska Wikipedia, via Wikidata.
    Appen visar Visste du? bara för dem, och hämtar själva texten först när man trycker."""
    def kollad_nyss(post):
        try:
            senast = datetime.strptime(post.get("wiki_kollad") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            return nu_dt - senast < timedelta(days=WIKI_DAGAR)
        except ValueError:
            return False
    att_kolla = [p for p in poster if p.get("typ") != "nyhet" and not p.get("wiki") and not kollad_nyss(p)][:budget]
    for post in att_kolla:
        if "wikidata" in post:
            continue
        media, tmdb_id = titel_nyckel(post).split(":")
        try:
            post["wikidata"] = tmdb(f"/{media}/{tmdb_id}/external_ids").get("wikidata_id") or ""
        except RuntimeError:
            pass
    id_lista = sorted({p["wikidata"] for p in att_kolla if p.get("wikidata")})
    lankar, svarade = {}, set()
    for i in range(0, len(id_lista), 50):
        del_ = id_lista[i:i + 50]
        try:
            svar = json.loads(hamta_webb(WIKIDATA_API + "?" + urllib.parse.urlencode(
                {"action": "wbgetentities", "ids": "|".join(del_), "props": "sitelinks", "sitefilter": "svwiki|enwiki", "format": "json"})))
        except (RuntimeError, ValueError) as e:
            print(f"Wikidata gick inte att nå ({type(e).__name__})")
            continue
        svarade.update(del_)
        for q, ent in (svar.get("entities") or {}).items():
            lankar[q] = {k[:2]: v["title"] for k, v in (ent.get("sitelinks") or {}).items() if k in ("svwiki", "enwiki") and v.get("title")}
    hittade = 0
    for post in att_kolla:
        q = post.get("wikidata")
        if "wikidata" in post and (not q or q in svarade):
            post["wiki_kollad"] = iso(nu_dt)
            if lankar.get(q):
                post["wiki"] = lankar[q]
                hittade += 1
    if att_kolla:
        print(f"Wikipedia: {hittade} av {len(att_kolla)} titlar har en artikel")


# ---------- musik från filmen ----------

MB_API = "https://musicbrainz.org/ws/2"
MB_AGENT = "Zinefox/1.0 ( https://github.com/vizualez/zinefox )"
MUSIK_DAGAR = 14            # titlar utan album kollas igen efter så här många dagar
MUSIK_OM_DAGAR = 45         # hittade album utan direktlänk kollas om ibland, länkarna fylls på i MusicBrainz efter hand
MUSIK_FORE_PREMIAR = 30     # soundtrack släpps ofta strax före premiären
MAX_MUSIK_PER_KORNING = 20
# Ord som får stå efter filmens titel i ett albumnamn, till exempel "Dune (Original Motion Picture Soundtrack)"
SOUNDTRACKORD = {"original", "motion", "picture", "soundtrack", "soundtracks", "music", "from", "the", "score", "scores",
                 "series", "film", "movie", "netflix", "amazon", "apple", "tv", "hbo", "max", "disney", "prime", "video",
                 "official", "songs", "ost", "and", "inspired", "by", "deluxe", "edition", "expanded", "complete", "of",
                 "a", "an", "vol", "volume", "limited", "musik", "fran", "filmen", "originalmusik", "soundtracket"}
QOBUZ_ID = re.compile(r"qobuz\.com/(?:[a-z]{2}-[a-z]{2}/)?album/(?:[^/?#\s]+/)?([a-z0-9]+)/?(?:[?#]|$)", re.I)
SPOTIFY_ID = re.compile(r"open\.spotify\.com/(?:intl-[a-z]+/)?album/([A-Za-z0-9]{22})")
QOBUZ_ALBUMLANK = re.compile(r'/[a-z]{2}-[a-z]{2}/album/([a-z0-9-]+)/([a-z0-9]+)["\'?#]')


def hamta_mb(url):
    # Upptagen (503) betyder att för många anrop kommit från samma adress. GitHub delar adresser mellan många,
    # så roboten väntar en stund och försöker igen innan den ger upp för den här gången.
    for i in range(4):
        try:
            return http(url, headers={"User-Agent": MB_AGENT, "Accept": "application/json"}, forsok=1)[:2000000].decode("utf-8", "replace")
        except RuntimeError as e:
            if "HTTP 503" not in str(e) or i == 3:
                raise
            time.sleep(10 * (i + 1))


def mb(sokvag, **param):
    """MusicBrainz vill ha högst ett anrop i sekunden och ett namn med kontaktadress som avsändare."""
    time.sleep(1.6)
    param["fmt"] = "json"
    text = hamta_mb(f"{MB_API}/{sokvag}?{urllib.parse.urlencode(param)}")
    try:
        return json.loads(text)
    except ValueError:
        raise RuntimeError("MusicBrainz svarade med något annat än JSON") from None


def slugga(s):
    s = unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def ar_soundtrack_titel(album, film):
    """Albumet heter som filmen, eventuellt följt av ord som Original Motion Picture Soundtrack. Dune: Part Two räknas inte till Dune."""
    a = slugga(album).split("-")
    f = slugga(film).split("-")
    if not f or not f[0] or a[:len(f)] != f:
        return False
    return all(o in SOUNDTRACKORD or o.isdigit() for o in a[len(f):])


def qobuz_sok_lank(fras):
    return "https://www.qobuz.com/se-en/search?" + urllib.parse.urlencode({"q": fras, "i": "boutique"})


def sokfras(album):
    """Wikidata döper ibland album som Wikipedia, till exempel Frozen (2013 film soundtrack). Det söker sämre."""
    m = re.match(r"^(.*?)\s*\(([^)]*\b(?:soundtrack|score)\b[^)]*)\)\s*$", album, re.I)
    if m and re.search(r"\d{4}|\bfilm\b|\bseries\b", m.group(2), re.I):
        return f"{m.group(1)} soundtrack"
    return album


WDQS = "https://query.wikidata.org/sparql"


def wikidata_soundtrack(q_lista):
    """Filmens soundtrack enligt Wikidata (egenskapen P406), med Spotify-id (P2205) och MusicBrainz-id (P436) när de finns.
    En enda fråga till Wikidatas frågetjänst, så att hela filmernas uppgifter inte behöver hämtas."""
    q_lista = sorted({q for q in q_lista if re.fullmatch(r"Q\d+", q or "")})
    ut = {}
    for i in range(0, len(q_lista), 50):
        fraga = ("SELECT ?film ?album ?titel ?spotify ?mb WHERE { VALUES ?film { " + " ".join("wd:" + q for q in q_lista[i:i + 50])
                 + " } ?film wdt:P406 ?album . OPTIONAL { ?album rdfs:label ?titel FILTER(LANG(?titel) = 'en') } "
                 "OPTIONAL { ?album wdt:P2205 ?spotify } OPTIONAL { ?album wdt:P436 ?mb } }")
        try:
            svar = json.loads(hamta_webb(WDQS + "?" + urllib.parse.urlencode({"query": fraga, "format": "json"}),
                                         headers={"User-Agent": MB_AGENT, "Accept": "application/sparql-results+json"}))
        except (RuntimeError, ValueError) as e:
            print(f"Wikidata gick inte att nå för musiken ({type(e).__name__})")
            continue
        for rad in (svar.get("results") or {}).get("bindings") or []:
            film = rad["film"]["value"].rsplit("/", 1)[-1]
            info = {"titel": (rad.get("titel") or {}).get("value", ""), "spotify": (rad.get("spotify") or {}).get("value", ""),
                    "mbid": (rad.get("mb") or {}).get("value", "")}
            tidigare = ut.get(film)
            # helst ett album som går att länka till
            if not tidigare or (not info["mbid"], not info["spotify"]) < (not tidigare["mbid"], not tidigare["spotify"]):
                ut[film] = info
    return ut


def mb_via_imdb(lank):
    """Soundtrack i MusicBrainz är ofta kopplade till filmens sida på IMDb."""
    if "imdb.com/title/" not in (lank or ""):
        return []
    try:
        svar = mb("url", resource=lank, inc="release-group-rels")
    except RuntimeError as e:
        if "HTTP 404" in str(e):
            return []  # ingen har kopplat ihop filmen med något album
        raise
    ut = []
    for r in svar.get("relations") or []:
        rg = r.get("release_group") or {}
        typer = rg.get("secondary-types")
        if rg.get("id") and (typer is None or "Soundtrack" in typer):
            ut.append((rg["id"], rg.get("title", "")))
    return ut


def mb_sok_soundtrack(titlar, ar):
    """Sök efter ett soundtrack med filmens namn. Året måste stämma, så att nyinspelningar inte blandas ihop."""
    if not ar:
        return None
    for t in titlar:
        fras = t.replace("\\", " ").replace('"', " ")
        svar = mb("release-group", query=f'releasegroup:"{fras}" AND secondarytype:soundtrack', limit=10)
        for rg in svar.get("release-groups") or []:
            rg_ar = (rg.get("first-release-date") or "")[:4]
            if rg_ar.isdigit() and abs(int(rg_ar) - ar) <= 1 and ar_soundtrack_titel(rg.get("title", ""), t):
                return rg["id"], rg.get("title", "")
    return None


def mb_lankar(rg_id):
    """Länkar till Qobuz och Spotify från albumets utgåvor i MusicBrainz, plus albumets namn och artist."""
    svar = mb("release", **{"release-group": rg_id, "inc": "url-rels artist-credits", "limit": 25})
    qobuz = spotify = artist = titel = ""
    for rel in svar.get("releases") or []:
        titel = titel or rel.get("title", "")
        if not artist and rel.get("artist-credit"):
            artist = (rel["artist-credit"][0] or {}).get("name", "")
        for r in rel.get("relations") or []:
            url = (r.get("url") or {}).get("resource") or ""
            m = QOBUZ_ID.search(url)
            if m and not qobuz:
                qobuz = m.group(1)
            m = SPOTIFY_ID.search(url)
            if m and not spotify:
                spotify = m.group(1)
    return qobuz, spotify, artist, titel


def qobuz_direkt(album, artist):
    """Letar upp albumet i Qobuz egen sökning. Bara om både albumnamn och artist stämmer."""
    if not album or not artist:
        return ""
    sida = hamta_webb(qobuz_sok_lank(album))
    a, k = slugga(album), slugga(artist)
    for slug, aid in QOBUZ_ALBUMLANK.findall(sida):
        if slug.startswith(a + "-") and k in slug[len(a):]:
            return aid
    return ""


def hitta_musik(post, wd=None):
    titlar = [t for t in (post.get("original"), post.get("titel")) if t]
    ar = int(post["datum"][:4]) if (post.get("datum") or "")[:4].isdigit() else 0
    album = (wd or {}).get("titel", "")
    spotify = (wd or {}).get("spotify", "")
    rg = (wd or {}).get("mbid", "")
    fras = sokfras(album) if album else ""
    if not rg:
        kandidater = mb_via_imdb(post.get("lank", ""))
        if not kandidater and not wd:
            traff = mb_sok_soundtrack(titlar, ar)
            kandidater = [traff] if traff else []
        if kandidater:
            rg = kandidater[0][0]
            album = album or kandidater[0][1]
    if not album and not rg:
        return None
    qobuz = artist = ""
    if rg:
        qobuz, s, artist, rel_titel = mb_lankar(rg)
        spotify = spotify or s
        if rel_titel:  # utgåvans riktiga namn söker bäst
            album = fras = rel_titel
    fras = fras or album
    if not album:
        return None
    if not qobuz and artist:
        try:
            qobuz = qobuz_direkt(fras, artist)
        except RuntimeError:
            pass
    return {"album": album,
            "qobuz": f"https://open.qobuz.com/album/{qobuz}" if qobuz else qobuz_sok_lank(fras),
            "qobuz_direkt": bool(qobuz),
            "spotify": f"https://open.spotify.com/album/{spotify}" if spotify else "https://open.spotify.com/search/" + urllib.parse.quote(fras),
            "spotify_direkt": bool(spotify)}


def musik_till_titlar(poster, nu_dt, budget=MAX_MUSIK_PER_KORNING):
    """Hittar soundtrack till släppta titlar och titlar som snart har premiär. Appen visar Lyssna på musiken för dem."""
    grans = (nu_dt + timedelta(days=MUSIK_FORE_PREMIAR)).strftime("%Y-%m-%d")

    def dags(post):
        if post.get("typ") == "nyhet" or not post.get("datum") or post["datum"] > grans:
            return False
        try:
            senast = datetime.strptime(post.get("musik_kollad") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError:
            return True
        m = post.get("musik")
        if m and m.get("qobuz_direkt") and m.get("spotify_direkt"):
            return False
        return nu_dt - senast >= timedelta(days=MUSIK_OM_DAGAR if m else MUSIK_DAGAR)

    att_kolla = sorted((p for p in poster if dags(p)), key=lambda p: p.get("datum") or "", reverse=True)[:budget]
    if not att_kolla:
        return
    album_for = wikidata_soundtrack([p["wikidata"] for p in att_kolla if p.get("wikidata")])
    hittade = kollade = 0
    for post in att_kolla:
        try:
            m = hitta_musik(post, album_for.get(post.get("wikidata")))
        except RuntimeError as e:
            print(f"MusicBrainz svarade inte, resten kollas nästa gång ({str(e)[:160]})")
            break
        post["musik_kollad"] = iso(nu_dt)
        kollade += 1
        if m:
            post["musik"] = m
            hittade += 1
    print(f"Musik: {hittade} av {kollade} titlar har ett album")


# ---------- Årets filmmusik: albumen från årets bästa filmer och de prisade ----------
# Musiken letas upp för filmer med högt betyg från det senaste året och filmer som nominerats eller vunnit
# Oscar, Golden Globe eller BAFTA för sin musik. Bara album av filmens egen kompositör räknas, så att
# samlingar med poplåtar inte smyger in, och bara album med ett riktigt omslag visas.
FILMMUSIK_TIMMAR = 24          # urvalet av filmer byggs om en gång per dygn
FILMMUSIK_ANTAL = 12
FILMMUSIK_KOLLA_DAGAR = 14     # filmer utan album kollas igen efter två veckor
FILMMUSIK_OM_DAGAR = 30        # hittade album kollas om ibland, länkar och omslag fylls på efter hand
MAX_FILMMUSIK_PER_KORNING = 6
FILMMUSIK_VERSION = 2       # höjs när albumen ska letas upp på nytt
FILMMUSIK_URVAL = 2         # höjs när filmerna ska väljas om, utan att albumen letas upp igen
CAA = "https://coverartarchive.org"
# Priskategorierna anges med sina artiklar på engelska Wikipedia, så att Wikidata själv slår upp rätt id
SCORE_PRIS = {
    "Academy_Award_for_Best_Original_Score": ("Oscar", "Vann Oscar", "Oscarsnominerad"),
    "BAFTA_Award_for_Best_Original_Music": ("BAFTA", "Vann BAFTA", "BAFTA-nominerad"),
    "Golden_Globe_Award_for_Best_Original_Score": ("Golden Globe", "Vann Golden Globe", "Golden Globe-nominerad"),
}
PRIS_ORDNING = list(SCORE_PRIS)


def prisade_filmer(nu_dt):
    """Filmer från de senaste två åren som nominerats till eller vunnit något av musikprisen, med TMDB-id.
    Wikidata skriver ibland priset på filmen och ibland på kompositören med filmen som kvalificerare."""
    fran = (nu_dt - timedelta(days=730)).strftime("%Y-%m-%dT00:00:00Z")
    artiklar = " ".join(f"<https://en.wikipedia.org/wiki/{a}>" for a in SCORE_PRIS)
    fraga = ("SELECT DISTINCT ?tmdb ?artikel ?vann WHERE { VALUES ?artikel { " + artiklar + " } ?artikel schema:about ?pris . "
             "{ ?film wdt:P1411 ?pris . BIND(false AS ?vann) } UNION { ?film wdt:P166 ?pris . BIND(true AS ?vann) } "
             "UNION { ?x p:P1411 ?s1 . ?s1 ps:P1411 ?pris ; pq:P1686 ?film . BIND(false AS ?vann) } "
             "UNION { ?x p:P166 ?s2 . ?s2 ps:P166 ?pris ; pq:P1686 ?film . BIND(true AS ?vann) } "
             "?film wdt:P4947 ?tmdb ; wdt:P577 ?datum . FILTER(?datum >= \"" + fran + "\"^^xsd:dateTime) "
             # en nypremiär räknas inte: filmens första datum ska vara nytt
             "FILTER NOT EXISTS { ?film wdt:P577 ?tidigare . FILTER(?tidigare < \"" + fran + "\"^^xsd:dateTime) } }")
    svar = json.loads(hamta_webb(WDQS + "?" + urllib.parse.urlencode({"query": fraga, "format": "json"}),
                                 headers={"User-Agent": MB_AGENT, "Accept": "application/sparql-results+json"}))
    ut = {}
    for rad in (svar.get("results") or {}).get("bindings") or []:
        tmdb_id = (rad.get("tmdb") or {}).get("value", "")
        artikel = (rad.get("artikel") or {}).get("value", "").rsplit("/", 1)[-1]
        if not tmdb_id.isdigit() or artikel not in SCORE_PRIS:
            continue
        vann = (rad.get("vann") or {}).get("value") in ("true", "1")
        nu = (not vann, PRIS_ORDNING.index(artikel))  # vinst före nominering, Oscar före BAFTA och Golden Globe
        tidigare = ut.get(int(tmdb_id))
        if not tidigare or nu < tidigare[0]:
            ut[int(tmdb_id)] = (nu, SCORE_PRIS[artikel][1 if vann else 2])
    return {k: v[1] for k, v in ut.items()}


def filmmusik_kandidater(nu_dt):
    """Filmerna att leta musik till, bäst först. Betyget räknas så att många röster väger in, och
    en prisad film får ett litet lyft."""
    idag, ett_ar = nu_dt.strftime("%Y-%m-%d"), (nu_dt - timedelta(days=365)).strftime("%Y-%m-%d")
    filmer = {}
    for sida in (1, 2, 3):
        svar = tmdb("/discover/movie", language=SPRAK, sort_by="vote_count.desc", include_adult="false", page=sida,
                    **{"primary_release_date.gte": ett_ar, "primary_release_date.lte": idag, "vote_average.gte": 7.0, "vote_count.gte": 200})
        for r in svar.get("results") or []:
            filmer.setdefault(r["id"], {"tmdb": r["id"], "betyg": r.get("vote_average") or 0, "roster": r.get("vote_count") or 0, "pris": ""})
    try:
        prisade = prisade_filmer(nu_dt)
    except (RuntimeError, ValueError) as e:
        print(f"Prisade filmer gick inte att hämta från Wikidata ({type(e).__name__})")
        prisade = {}
    for tmdb_id, pris in prisade.items():
        if tmdb_id not in filmer:
            # en film som bara är med för sitt pris behöver sitt betyg för att hamna rätt i ordningen
            try:
                d = tmdb(f"/movie/{tmdb_id}", language=SPRAK)
            except RuntimeError:
                continue
            if (d.get("release_date") or "0000") < (nu_dt - timedelta(days=730)).strftime("%Y-%m-%d"):
                continue  # en äldre film med ett nytt datum i Wikidata, till exempel en nypremiär
            filmer[tmdb_id] = {"tmdb": tmdb_id, "betyg": d.get("vote_average") or 0, "roster": d.get("vote_count") or 0}
        filmer[tmdb_id]["pris"] = pris
    return list(filmer.values())


def filmmusik_poang(f, m=800, snitt=6.8):
    v, b = f.get("roster") or 0, f.get("betyg") or 0
    lyft = 0.4 if (f.get("pris") or "").startswith("Vann") else 0.2 if f.get("pris") else 0
    return v / (v + m) * b + m / (v + m) * snitt + lyft


def artistnamn(kredit):
    return "".join((k.get("name") or (k.get("artist") or {}).get("name") or "") + (k.get("joinphrase") or "") for k in kredit or [])


def av_kompositor(artist, kompositorer):
    a = "-" + slugga(artist) + "-"
    return any(slugga(k) and "-" + slugga(k) + "-" in a for k in kompositorer)


def mb_sok_score(titlar, ar, kompositorer):
    """Ett soundtrack med filmens namn, från rätt år och av filmens kompositör. Album före singlar."""
    traffar = []
    for t in titlar:
        fras = t.replace("\\", " ").replace('"', " ")
        svar = mb("release-group", query=f'releasegroup:"{fras}" AND secondarytype:soundtrack', limit=25)
        for rg in svar.get("release-groups") or []:
            rg_ar = (rg.get("first-release-date") or "")[:4]
            if not (rg_ar.isdigit() and abs(int(rg_ar) - ar) <= 1 and ar_soundtrack_titel(rg.get("title", ""), t)):
                continue
            if av_kompositor(artistnamn(rg.get("artist-credit")), kompositorer):
                traffar.append((rg.get("primary-type") != "Album", rg["id"], rg.get("title", "")))
        if traffar:
            break
    return min(traffar)[1:] if traffar else ("", "")


def caa_omslag(rg_id):
    """Albumets omslag från Cover Art Archive, i två storlekar. Inget omslag ger None."""
    try:
        svar = json.loads(http(f"{CAA}/release-group/{rg_id}", headers={"User-Agent": MB_AGENT, "Accept": "application/json"}, forsok=2))
    except RuntimeError as e:
        if "HTTP 404" in str(e):
            return None
        raise
    except ValueError:
        return None
    bilder = svar.get("images") or []
    bild = next((b for b in bilder if b.get("front")), None)
    if not bild:
        return None
    tum = bild.get("thumbnails") or {}
    https = lambda u: re.sub(r"^http://", "https://", u or "")
    liten = https(tum.get("500") or tum.get("large") or bild.get("image"))
    stor = https(tum.get("1200") or bild.get("image") or liten)
    return {"omslag": liten, "omslag_stor": stor} if liten else None


def wiki_utdrag(text, max_tecken=220):
    """Första meningarna ur Wikipedias sammanfattning, högst ungefär två meningar."""
    text = re.sub(r"\s+", " ", text or "").strip()
    meningar = re.split(r"(?<=[.!?])\s+(?=[A-ZÅÄÖ0-9\"“])", text)
    ut = ""
    for m in meningar:
        if ut and len(ut) + 1 + len(m) > max_tecken:
            break
        ut = (ut + " " + m).strip()
        if len(ut) >= max_tecken * 0.5:
            break
    if len(ut) > max_tecken:
        ut = ut[:max_tecken - 1].rsplit(" ", 1)[0] + " …"
    return ut


def album_wiki(rg_id):
    """Albumets egen artikel på Wikipedia, svensk i första hand, via albumets koppling i MusicBrainz."""
    svar = mb(f"release-group/{rg_id}", inc="url-rels")
    q = ""
    artiklar = {}
    for r in svar.get("relations") or []:
        url = (r.get("url") or {}).get("resource") or ""
        m = re.search(r"wikidata\.org/wiki/(Q\d+)", url)
        if m:
            q = m.group(1)
        m = re.match(r"https?://(sv|en)\.wikipedia\.org/wiki/(.+)$", url)
        if m:
            artiklar[m.group(1)] = urllib.parse.unquote(m.group(2)).replace("_", " ")
    if q and not artiklar:
        s = json.loads(hamta_webb(WIKIDATA_API + "?" + urllib.parse.urlencode(
            {"action": "wbgetentities", "ids": q, "props": "sitelinks", "sitefilter": "svwiki|enwiki", "format": "json"})))
        lankar = ((s.get("entities") or {}).get(q) or {}).get("sitelinks") or {}
        artiklar = {sprak: lankar[f"{sprak}wiki"]["title"] for sprak in ("sv", "en") if f"{sprak}wiki" in lankar}
    for sprak in ("sv", "en"):
        if sprak not in artiklar:
            continue
        titel = artiklar[sprak]
        sam = json.loads(hamta_webb(f"https://{sprak}.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(titel.replace(" ", "_"), safe="")))
        if sam.get("type") == "disambiguation" or not sam.get("extract"):
            continue
        # MusicBrainz kopplar ibland albumet till filmens artikel. Texten ska handla om musiken.
        forsta = re.split(r"(?<=[.!?])\s", sam["extract"].strip(), maxsplit=1)[0]
        if not re.search(r"\b(album|soundtrack|score|filmmusik|musiken|soundtrackalbum)\b", (sam.get("description") or "") + " " + forsta, re.I):
            continue
        lank = ((sam.get("content_urls") or {}).get("desktop") or {}).get("page") or f"https://{sprak}.wikipedia.org/wiki/" + urllib.parse.quote(titel.replace(" ", "_"))
        return {"text": wiki_utdrag(sam["extract"]), "text_lank": lank, "text_sprak": sprak}
    return None


def hitta_filmmusik(f, d, wd_album=None):
    """Albumet med filmens musik, eller None. f har tmdb-id, betyg och eventuellt pris, d är filmen från TMDB."""
    f["betyg"], f["roster"] = d.get("vote_average") or f.get("betyg") or 0, d.get("vote_count") or f.get("roster") or 0
    kompositorer = list(dict.fromkeys(c.get("name") for c in (d.get("credits") or {}).get("crew") or []
                                      if c.get("job") == "Original Music Composer" and c.get("name")))
    datum = d.get("release_date") or ""
    if not kompositorer or not datum[:4].isdigit():
        return None
    ar = int(datum[:4])
    titel, original = d.get("title") or "", d.get("original_title") or ""
    titlar = list(dict.fromkeys(t for t in (original, titel) if t))
    rg, rg_titel = mb_sok_score(titlar, ar, kompositorer)
    lankar = None
    if not rg:
        imdb = d.get("imdb_id") or (d.get("external_ids") or {}).get("imdb_id") or ""
        kandidater = ([(wd_album["mbid"], wd_album.get("titel", ""))] if (wd_album or {}).get("mbid") else []) + mb_via_imdb(lank_for("movie", f["tmdb"], imdb))
        for kandidat, namn in list(dict.fromkeys(kandidater))[:3]:
            l = mb_lankar(kandidat)
            if av_kompositor(l[2], kompositorer):
                rg, rg_titel, lankar = kandidat, namn, l
                break
    if not rg:
        return None
    omslag = caa_omslag(rg)
    if not omslag:
        return None
    qobuz, spotify, artist, utgava = lankar or mb_lankar(rg)
    # albumets namn i MusicBrainz, inte en enskild utgåva som kan ha till exempel ett japanskt namn
    album = next((t for t in (rg_titel, utgava) if t and re.search(r"[A-Za-zÅÄÖåäö]", t)), "")
    if not album:
        return None
    if not qobuz:
        try:
            qobuz = qobuz_direkt(album, artist)
        except RuntimeError:
            pass
    try:
        wiki = album_wiki(rg)
    except (RuntimeError, ValueError):
        wiki = None
    ut = {"tmdb": f["tmdb"], "film": titel, "original": original if original != titel else "", "ar": ar,
          "affisch": d.get("poster_path") or "", "kompositor": " och ".join(kompositorer[:2]) if len(kompositorer) <= 2 else ", ".join(kompositorer[:2]) + " med flera",
          # kompositörerna med TMDB-id, så att de går att följa direkt från albumet
          "personer": personer_ur([c for c in (d.get("credits") or {}).get("crew") or [] if c.get("job") == "Original Music Composer"], 3),
          "album": album, "mbid": rg, **omslag,
          "qobuz": f"https://open.qobuz.com/album/{qobuz}" if qobuz else qobuz_sok_lank(album), "qobuz_direkt": bool(qobuz),
          "spotify": f"https://open.spotify.com/album/{spotify}" if spotify else "https://open.spotify.com/search/" + urllib.parse.quote(album),
          "spotify_direkt": bool(spotify)}
    if wiki:
        ut.update(wiki)
    return ut


OMSLAG_MAX = 600_000   # byte, ett större omslag hämtas som förut direkt från Cover Art Archive


def omslag_namn(mbid):
    """Anonymt filnamn som byts om TMDB-nyckeln byts, så att en gammal fil aldrig läses med fel nyckel."""
    return hashlib.sha256(datanycklar()[0] + b":omslag:" + mbid.encode()).hexdigest()[:20] + ".bild"


def kryptera_bild(data):
    """Bilden som den är, krypterad. Ingen base64, så att filen inte blir större än bilden."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    return b"ZFX1" + iv + AESGCM(datanycklar()[0]).encrypt(iv, data, None)


def ar_bild(data):
    return data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or (data[:4] == b"RIFF" and data[8:12] == b"WEBP") or data[:4] == b"GIF8"


def spara_omslag(album):
    """Omslagen laddas ner en gång och sparas krypterade bredvid flödet. Då hämtar appen dem från den egna
    sajten i stället för via Cover Art Archive och Internet Archives långsamma servrar. Omslag som inte längre
    visas tas bort, så att mappen bara har de tolv som syns."""
    os.makedirs(OMSLAG_DIR, exist_ok=True)
    behall, nya = set(), 0
    for a in album:
        namn = omslag_namn(a["mbid"])
        fil = os.path.join(OMSLAG_DIR, namn)
        if not os.path.exists(fil):
            try:
                data = http(a["omslag"], headers={"User-Agent": MB_AGENT}, forsok=2)
            except RuntimeError as e:
                print(f"  Omslaget till {a['album']} gick inte att hämta ({str(e)[:120]})")
                continue
            if not ar_bild(data) or len(data) > OMSLAG_MAX:
                continue
            with open(fil + ".tmp", "wb") as f:
                f.write(kryptera_bild(data))
            os.replace(fil + ".tmp", fil)
            nya += 1
        a["omslag_fil"] = "data/omslag/" + namn
        behall.add(namn)
    borta = [f for f in os.listdir(OMSLAG_DIR) if f.endswith(".bild") and f not in behall]
    for f in borta:
        os.remove(os.path.join(OMSLAG_DIR, f))
    if nya or borta:
        print(f"Omslag: {nya} nya sparade, {len(borta)} borttagna")
    return album


def hamta_filmmusik(tillstand, nu_dt, tidpunkt):
    """Bygger raden Årets filmmusik. Filmerna väljs en gång per dygn och albumen letas upp några i taget,
    så att MusicBrainz inte får för många frågor på en gång. Det som redan hittats sparas i tillståndet."""
    lager = tillstand.setdefault("filmmusik", {})
    if lager.get("version") != FILMMUSIK_VERSION:
        lager.clear()
        lager["version"] = FILMMUSIK_VERSION
    filmer = lager.setdefault("filmer", {})
    try:
        senast = datetime.strptime(lager.get("valda") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        gammal = nu_dt - senast >= timedelta(hours=FILMMUSIK_TIMMAR)
    except ValueError:
        gammal = True
    if gammal or not lager.get("kandidater") or lager.get("urval") != FILMMUSIK_URVAL:
        try:
            lager["kandidater"] = filmmusik_kandidater(nu_dt)
            lager["valda"], lager["urval"] = tidpunkt, FILMMUSIK_URVAL
        except RuntimeError as e:
            print(f"Filmmusik: filmerna gick inte att hämta ({type(e).__name__})")
    # en film som bara kommit med för sitt pris har inget betyg från urvalet, men har fått det när den kollades
    for f in lager.get("kandidater") or []:
        k = filmer.get(str(f["tmdb"])) or {}
        if not f.get("roster") and k.get("roster"):
            f["betyg"], f["roster"] = k.get("betyg") or 0, k["roster"]
    kandidater = sorted(lager.get("kandidater") or [], key=filmmusik_poang, reverse=True)

    def dags(f):
        k = filmer.get(str(f["tmdb"]))
        if not k:
            return True
        try:
            kollad = datetime.strptime(k.get("kollad") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError:
            return True
        a = k.get("album")
        if a and a.get("qobuz_direkt") and a.get("spotify_direkt"):
            return nu_dt - kollad >= timedelta(days=FILMMUSIK_OM_DAGAR * 3)
        return nu_dt - kollad >= timedelta(days=FILMMUSIK_OM_DAGAR if a else FILMMUSIK_KOLLA_DAGAR)

    # de bäst rankade först, men bara så många som behövs för att fylla raden med marginal
    hittills = sum(1 for f in kandidater if (filmer.get(str(f["tmdb"])) or {}).get("album"))
    budget = MAX_FILMMUSIK_PER_KORNING * (2 if hittills < FILMMUSIK_ANTAL else 1)  # fyll raden fortare första gången
    att_kolla = [f for f in kandidater[:FILMMUSIK_ANTAL * 4] if dags(f)][:budget]
    if att_kolla:
        detaljer = {}
        for f in att_kolla:
            try:
                detaljer[f["tmdb"]] = tmdb(f"/movie/{f['tmdb']}", language=SPRAK, append_to_response="credits,external_ids")
            except RuntimeError as e:
                print(f"  Filmmusik: film {f['tmdb']} gick inte att hämta ({type(e).__name__})")
        # soundtracket enligt Wikidata, i en enda fråga för alla filmerna
        q_for = {t: (d.get("external_ids") or {}).get("wikidata_id") or "" for t, d in detaljer.items()}
        per_q = wikidata_soundtrack([q for q in q_for.values() if q])
        hittade = kollade = 0
        for f in att_kolla:
            if f["tmdb"] not in detaljer:
                continue
            try:
                album = hitta_filmmusik(f, detaljer[f["tmdb"]], per_q.get(q_for[f["tmdb"]]))
            except RuntimeError as e:
                print(f"Filmmusik: MusicBrainz eller TMDB svarade inte, resten kollas nästa gång ({str(e)[:160]})")
                break
            filmer[str(f["tmdb"])] = {"kollad": tidpunkt, "album": album, "betyg": f.get("betyg") or 0, "roster": f.get("roster") or 0}
            hittade += bool(album)
            kollade += 1
        print(f"Filmmusik: {hittade} av {kollade} filmer har ett album med omslag")
        kandidater.sort(key=filmmusik_poang, reverse=True)  # betygen kan ha fyllts på
    # filmer som inte längre är aktuella glöms efter ett halvår
    aktuella = {str(f["tmdb"]) for f in kandidater}
    for k in [k for k, v in filmer.items() if k not in aktuella and (v.get("kollad") or "") < iso(nu_dt - timedelta(days=180))]:
        del filmer[k]
    ut = []
    for f in kandidater:
        a = (filmer.get(str(f["tmdb"])) or {}).get("album")
        if a and "personer" not in a:
            # album som hittades innan kompositörerna gick att följa får sina TMDB-id i efterhand
            try:
                crew = tmdb(f"/movie/{f['tmdb']}/credits").get("crew") or []
                a["personer"] = personer_ur([c for c in crew if c.get("job") == "Original Music Composer"], 3)
            except RuntimeError:
                pass
        if a and not any(x["mbid"] == a["mbid"] for x in ut):
            ut.append({**a, "pris": f.get("pris") or ""})
        if len(ut) >= FILMMUSIK_ANTAL:
            break
    return ut


# ---------- IMDb-betyg ----------
# IMDb delar en fil med betyg och antal röster för alla titlar, för personligt och icke-kommersiellt bruk. Den uppdateras
# varje dag. Roboten hämtar den högst en gång per dag, plus när nya titlar dykt upp, och plockar ut betygen för titlarna i
# flödet och för hela filmografin hos alla som följs, så att betyget finns direkt när man börjar följa någon.
# TMDB-titlarna kopplas till IMDb via Wikidata i stora frågor, och det som saknas där via TMDB några i taget.
# Kopplingarna sparas i det krypterade tillståndet, och betygen läggs i det krypterade flödet.
IMDB_BETYG_URL = "https://datasets.imdbws.com/title.ratings.tsv.gz"
IMDB_MIN_ROSTER = 25
IMDB_WD_BATCH = 200
IMDB_TMDB_BUDGET = 80
IMDB_PROVA_IGEN_DAGAR = 30


def imdb_koppla(nycklar, koppling, tom, nu_dt):
    """Fyller koppling[nyckel] = 'tt…'. Titlar utan IMDb-id antecknas i tom med datum och prövas igen efter en månad,
    eftersom nya titlar ofta får sitt id efter hand. Wikidata först, sedan TMDB för det som saknas."""
    idag = nu_dt.strftime("%Y-%m-%d")
    gammal = (nu_dt - timedelta(days=IMDB_PROVA_IGEN_DAGAR)).strftime("%Y-%m-%d")
    saknas = [k for k in nycklar if not koppling.get(k) and tom.get(k, "") < gammal]
    if not saknas:
        return 0
    hittade = 0
    for media, prop in (("movie", "P4947"), ("tv", "P4983")):
        ids = [k.split(":")[1] for k in saknas if k.startswith(media + ":")]
        for i in range(0, len(ids), IMDB_WD_BATCH):
            varden = " ".join(f'"{x}"' for x in ids[i:i + IMDB_WD_BATCH] if x.isdigit())
            if not varden:
                continue
            fraga = f"SELECT ?tmdb ?imdb WHERE {{ VALUES ?tmdb {{ {varden} }} ?item wdt:{prop} ?tmdb ; wdt:P345 ?imdb . }}"
            try:
                svar = json.loads(hamta_webb(WDQS + "?" + urllib.parse.urlencode({"query": fraga, "format": "json"}),
                                             headers={"User-Agent": MB_AGENT, "Accept": "application/sparql-results+json"}))
            except (RuntimeError, ValueError) as e:
                print(f"IMDb: Wikidata svarade inte ({type(e).__name__}), resten kopplas nästa gång")
                break
            for rad in (svar.get("results") or {}).get("bindings") or []:
                tt, nr = (rad.get("imdb") or {}).get("value", ""), (rad.get("tmdb") or {}).get("value", "")
                k = f"{media}:{nr}"
                if re.fullmatch(r"tt\d+", tt) and nr and not koppling.get(k):
                    koppling[k] = tt
                    tom.pop(k, None)
                    hittade += 1
    # det Wikidata inte kände till frågas TMDB om, några i taget
    for k in [k for k in saknas if not koppling.get(k)][:IMDB_TMDB_BUDGET]:
        media, nr = k.split(":")
        try:
            tt = (tmdb(f"/{media}/{nr}/external_ids").get("imdb_id") or "").strip()
        except RuntimeError:
            continue
        if re.fullmatch(r"tt\d+", tt):
            koppling[k] = tt
            tom.pop(k, None)
            hittade += 1
        else:
            tom[k] = idag
    return hittade


def imdb_las_betyg(tt_ids):
    """Betyg och röster för de efterfrågade titlarna ur IMDb:s dagliga fil."""
    data = gzip.decompress(http(IMDB_BETYG_URL, headers={"Accept-Encoding": "identity"}, forsok=2)).decode("utf-8", "replace")
    ut = {}
    for rad in data.split("\n"):
        flik = rad.find("\t")
        if flik < 0 or rad[:flik] not in tt_ids:
            continue
        delar = rad.split("\t")
        try:
            ut[delar[0]] = [round(float(delar[1]), 1), int(delar[2])]
        except (IndexError, ValueError):
            continue
    return ut


def imdb_betyg(tillstand, nycklar, nu_dt, forra=None):
    """{'movie:123': [7.9, 245000], …} för titlarna som har ett IMDb-betyg med tillräckligt många röster.
    Filen hämtas högst en gång per dag, och igen samma dag bara om urvalet av titlar ändrats. Annars, och om
    hämtningen misslyckas, används betygen från förra flödet. Själva betygen sparas inte i tillståndet, så att det
    inte skrivs om varje dag."""
    lager = tillstand.setdefault("imdb", {})
    koppling, tom = lager.setdefault("id", {}), lager.setdefault("tom", {})
    nycklar = sorted(set(nycklar))
    try:
        ny = imdb_koppla(nycklar, koppling, tom, nu_dt)
        if ny:
            print(f"IMDb: {ny} titlar kopplade")
    except RuntimeError as e:
        print(f"IMDb: kopplingen gick inte ({type(e).__name__})")
    tt_ids = {koppling[k] for k in nycklar if koppling.get(k)}
    idag = nu_dt.strftime("%Y-%m-%d")
    urval = hashlib.sha256(" ".join(sorted(tt_ids)).encode()).hexdigest()[:12]
    forra = forra or {}
    if tt_ids and (lager.get("datum") != idag or lager.get("urval") != urval or not forra):
        try:
            betyg = imdb_las_betyg(tt_ids)
            lager["datum"], lager["urval"] = idag, urval
            print(f"IMDb: betyg för {len(betyg)} av {len(tt_ids)} titlar")
            return {k: betyg[koppling[k]] for k in nycklar if koppling.get(k) in betyg and betyg[koppling[k]][1] >= IMDB_MIN_ROSTER}
        except (RuntimeError, OSError, EOFError) as e:
            print(f"IMDb: betygen gick inte att hämta ({str(e)[:120]}), förra flödets används")
    return {k: v for k, v in forra.items() if k in set(nycklar)}


# ---------- nyheter ----------

def normalisera(s):
    return re.sub(r"[^a-z0-9åäöéü]+", " ", s.lower()).strip()


def namn_i_rubrik(rubrik, namn):
    """Hela namnet, eller bara efternamnet om det inte står ett annat förnamn framför (Melinda Kinnaman ≠ Joel Kinnaman)."""
    if namn.lower() in rubrik.lower():
        return True
    delar = namn.split()
    if len(delar) < 2:
        return False
    fornamn, efternamn = delar[0].lower(), delar[-1]
    for m in re.finditer(r"(?:(\S+)\s+)?" + re.escape(efternamn) + r"\b", rubrik, re.I):
        fore = (m.group(1) or "").strip("\"'“”‘’(«»:")
        if not fore or not fore[0].isupper() or fore.lower() == fornamn:
            return True
    return False


# Källor som aldrig tas med i nyheterna, jämförs med källans namn och adress
BLOCKERADE_KALLOR = ("facebook", "fb.com")

# Nyheterna kommer bara från seriösa källor: de stora branschtidningarna, The Guardian och svenska SVT, DN, SvD och Filminstitutet.
# Allt annat, som skvallersajter och sajter som samlar ihop andras texter, hoppas över.
BETRODDA_KALLOR = {
    "deadline.com": ("deadline",),
    "variety.com": ("variety",),
    "hollywoodreporter.com": ("the hollywood reporter", "hollywood reporter"),
    "indiewire.com": ("indiewire",),
    "screendaily.com": ("screen daily", "screendaily", "screen international"),
    "svt.se": ("svt", "svt nyheter", "svt.se"),
    "filminstitutet.se": ("svenska filminstitutet", "filminstitutet", "swedish film institute"),
    "theguardian.com": ("the guardian", "guardian"),
    "dn.se": ("dagens nyheter", "dn", "dn.se"),
    "svd.se": ("svenska dagbladet", "svd", "svd.se"),
}
KALLVERSION = 4  # höjs när källorna ändras, så hämtas nyheterna om direkt och tidigare sedda rubriker får en ny chans


def blockerad_kalla(kalla, adress=""):
    text = f"{kalla} {adress}".lower()
    return any(b in text for b in BLOCKERADE_KALLOR)


def betrodd_kalla(kalla, doman=""):
    """Sant om nyheten kommer från en av de betrodda källorna, enligt sajtens adress eller källans namn hos Google Nyheter."""
    d = (doman or "").lower()
    if d.startswith("www."):
        d = d[4:]
    if d and any(d == b or d.endswith("." + b) for b in BETRODDA_KALLOR):
        return True
    namn = (kalla or "").strip().lower()
    return any(namn in alias for alias in BETRODDA_KALLOR.values())


def hamta_nyheter(namn):
    ut, sedda = [], set()
    sokningar = [(f'"{namn}" when:{NYHETER_DAGAR}d', hl, gl, ceid) for hl, gl, ceid in NYHETSKALLOR]
    # De svenska källorna syns sällan i den vanliga sökningen, så de får en egen
    sokningar.append((f'"{namn}" (site:svt.se OR site:filminstitutet.se OR site:dn.se OR site:svd.se) when:{NYHETER_DAGAR}d', "sv", "SE", "SE:sv"))
    for fraga, hl, gl, ceid in sokningar:
        q = urllib.parse.quote(fraga)
        url = f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"
        try:
            rot = ET.fromstring(hamta_text(url))
        except (RuntimeError, ET.ParseError) as e:
            print(f"  Nyheter ({gl}) gick inte att hämta för en person ({type(e).__name__})")
            continue
        for item in rot.iter("item"):
            rubrik = (item.findtext("title") or "").strip()
            lank = (item.findtext("link") or "").strip()
            kalla = (item.findtext("source") or "").strip()
            kalla_el = item.find("source")
            kalla_url = kalla_el.get("url", "") if kalla_el is not None else ""
            if blockerad_kalla(kalla, kalla_url) or not betrodd_kalla(kalla, doman_ur(kalla_url)):
                continue
            if kalla and rubrik.endswith(" - " + kalla):
                rubrik = rubrik[: -len(kalla) - 3].strip()
            if not rubrik or not lank:
                continue
            if not namn_i_rubrik(rubrik, namn):
                continue
            nyckel = normalisera(rubrik)
            if nyckel in sedda:
                continue
            sedda.add(nyckel)
            try:
                tid = iso(parsedate_to_datetime(item.findtext("pubDate") or ""))
            except (TypeError, ValueError):
                tid = iso(nu())
            vikt = (2 if namn.lower() in rubrik.lower() else 0) + 1
            doman = doman_ur(kalla_el.get("url", "") if kalla_el is not None else "")
            ut.append({"guid": (item.findtext("guid") or lank).strip(), "nyckel": nyckel,
                       "rubrik": rubrik, "lank": lank, "kalla": kalla, "doman": doman, "tid": tid, "vikt": vikt})
    ut.sort(key=lambda n: n["tid"], reverse=True)
    return ut


# ---------- bilder till nyheterna ----------
# Varje nyhet får en bild i tre lager: en scenbild från TMDB om rubriken nämner en titel personen är med i,
# artikelns egen delningsbild (samma som syns när länken delas i en chatt) och i appen personens porträtt som reserv.

ROBOT_AGENT = "Mozilla/5.0 (compatible; ZinefoxBot/1.0; +https://github.com/vizualez/zinefox)"
VANLIGA_ORD = {"the", "this", "that", "home", "love", "star", "stars", "news", "first", "last", "next", "new", "here",
               "there", "now", "time", "life", "family", "world", "man", "woman", "girl", "boy", "night", "day", "after",
               "before", "black", "white", "house", "her", "him", "them", "us", "we", "you", "me", "it", "more", "best",
               "award", "awards", "oscar", "oscars", "trailer", "film", "movie", "series", "season", "show", "cast", "role",
               "actor", "director", "hollywood", "netflix", "today", "tonight", "live", "friends", "secret", "back", "together",
               "inside", "out", "up", "down", "big", "little", "old", "young", "one", "two", "three", "people", "stories"}
GN_ARTIKEL = re.compile(r"news\.google\.com/(?:rss/)?articles/([A-Za-z0-9_-]+)")
META_TAGG = re.compile(r"<meta\b[^>]*>", re.I)
META_ATTR = re.compile(r"""([a-zA-Z:-]+)\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)""")


def hamta_webb(url, data=None, headers=None):
    """Hämtar en vanlig webbsida. Ett försök, med robotens eget namn som avsändare."""
    h = {"User-Agent": ROBOT_AGENT, "Accept-Language": "en-US,en;q=0.8,sv;q=0.6"}
    h.update(headers or {})
    return http(url, data=data, headers=h, forsok=1)[:800000].decode("utf-8", "replace")


def doman_ur(url):
    try:
        d = (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""
    return d[4:] if d.startswith("www.") else d


def titelkandidater(credits, namn):
    """Titlar personen är med i, med bilder från TMDB, så att de kan kännas igen i rubriker."""
    ut, sedda = [], set()
    for lista, skadespelare in ((credits.get("cast") or [], True), (credits.get("crew") or [], False)):
        for c in lista:
            if c.get("media_type") not in ("movie", "tv") or not (c.get("backdrop_path") or c.get("poster_path")):
                continue
            if skadespelare and (SJALV.match(c.get("character") or "") or PRATSHOWER & set(c.get("genre_ids") or [])):
                continue
            for t in {(c.get("title") or c.get("name") or "").strip(), (c.get("original_title") or c.get("original_name") or "").strip()}:
                nyckel = (t.lower(), c["media_type"], c["id"])
                if not t or nyckel in sedda or t.lower() in namn.lower():
                    continue
                sedda.add(nyckel)
                ut.append({"titel": t, "bakgrund": c.get("backdrop_path") or "", "affisch": c.get("poster_path") or "",
                           "pop": c.get("popularity") or 0})
    return ut


def titel_i_rubrik(rubrik, kandidater, namn=""):
    """Titeln som rubriken nämner, eller None. Personens eget namn räknas inte, och titlar på ett ord
    måste stå med samma stora och små bokstäver som titeln, så att 'Heat' inte hittas i 'heat wave'."""
    text = re.sub(re.escape(namn), " ", rubrik, flags=re.I) if namn else rubrik
    traffar = []
    for k in kandidater:
        t = k["titel"]
        ett_ord = len(t.split()) == 1
        if ett_ord and (len(t) < 4 or t.lower() in VANLIGA_ORD):
            continue
        monster = r"(?<!\w)" + re.escape(t) + r"(?!\w)"
        if re.search(monster, text, 0 if ett_ord else re.I):
            traffar.append(k)
    return max(traffar, key=lambda k: (len(k["titel"]), k["pop"])) if traffar else None


def google_artikel(lank):
    """Den riktiga artikeladressen bakom en länk från Google Nyheter, eller tom text."""
    m = GN_ARTIKEL.search(lank or "")
    if not m:
        return lank if (lank or "").startswith("http") else ""
    gid = m.group(1)
    # Äldre länkar har adressen inbakad direkt i id:t
    try:
        ra = base64.urlsafe_b64decode(gid + "=" * (-len(gid) % 4))
        hit = re.search(rb"https?://[\x21-\x7e]+", ra)
        if hit and b"AU_yqL" not in ra:
            return hit.group(0).decode("ascii", "replace")
    except (ValueError, TypeError):
        pass
    # Nyare länkar avkodas av Google, med en signatur som står på artikelsidan
    sida = hamta_webb(f"https://news.google.com/rss/articles/{gid}")
    sg, ts = re.search(r'data-n-a-sg="([^"]+)"', sida), re.search(r'data-n-a-ts="([^"]+)"', sida)
    if not (sg and ts):
        return ""
    fraga = [[["Fbv4je", '["garturlreq",[["X","X",["X","X"],null,null,1,1,"US:en",null,1,null,null,null,null,null,0,1],'
                         f'"X","X",1,[1,1,1],1,1,null,0,0,null,0],"{gid}",{ts.group(1)},"{sg.group(1)}"]']]]
    svar = hamta_webb("https://news.google.com/_/DotsSplashUi/data/batchexecute",
                      data=("f.req=" + urllib.parse.quote(json.dumps(fraga, separators=(",", ":")))).encode(),
                      headers={"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"})
    try:
        for rad in json.loads(svar.split("\n\n", 1)[1])[:-2]:
            adress = json.loads(rad[2])[1]
            if isinstance(adress, str) and adress.startswith("http"):
                return adress
    except (IndexError, ValueError, TypeError, KeyError):
        pass
    hit = re.search(r'garturlres\\",\\"(https?://[^\\"]+)', svar)
    return hit.group(1) if hit else ""


def delningsbild(sida, adress):
    """Artikelns delningsbild (og:image eller twitter:image), bara https och inga logotyper."""
    funna = {}
    for tagg in META_TAGG.findall(sida):
        attr = {k.lower(): v.strip("\"'") for k, v in META_ATTR.findall(tagg)}
        namn = (attr.get("property") or attr.get("name") or "").lower()
        if attr.get("content"):
            funna.setdefault(namn, htmllib.unescape(attr["content"]).strip())
    for namn in ("og:image:secure_url", "og:image", "og:image:url", "twitter:image", "twitter:image:src"):
        url = funna.get(namn)
        if not url:
            continue
        url = urllib.parse.urljoin(adress, url)
        if url.startswith("http://"):
            url = "https://" + url[7:]
        vag = urllib.parse.urlsplit(url).path.lower()
        if url.startswith("https://") and len(url) < 1000 and not re.search(r"logo|favicon|placeholder|default[-_]?(image|og|share)", vag):
            return url
    return ""


def bildsatt_nyheter(poster, imdb, namn, kandidater, budget):
    """Ger personens nyheter bilder. TMDB-matchningen är billig och görs alltid, artikelbilden letas
    en gång per nyhet så länge körningens budget räcker. Returnerar det som är kvar av budgeten."""
    for post in sorted((x for x in poster if x.get("person") == imdb and x.get("typ") == "nyhet"),
                       key=lambda x: x.get("tid", ""), reverse=True):
        if "bild_tmdb" not in post and kandidater:
            k = titel_i_rubrik(post.get("titel", ""), kandidater, namn)
            post["bild_tmdb"] = (k["bakgrund"] or k["affisch"]) if k else ""
            if k:
                post["bild_titel"] = k["titel"]
        if post.get("bild_provad") or budget <= 0:
            continue
        budget -= 1
        post["bild_provad"] = iso(nu())
        try:
            adress = google_artikel(post.get("lank", ""))
            if adress:
                post["artikel"] = adress
                post["doman"] = post.get("doman") or doman_ur(adress)
                bild = delningsbild(hamta_webb(adress, headers={"Accept": "text/html,application/xhtml+xml"}), adress)
                if bild:
                    post["bild"] = bild
        except RuntimeError as e:
            print(f"  En artikelbild gick inte att hämta ({str(e).split(' från ')[0][:40]})")
        time.sleep(0.4)
    return budget


# ---------- huvudflödet ----------

def ar_kommande_post(post, idag):
    return post.get("typ") != "nyhet" and (not post.get("datum") or post["datum"] >= idag) \
        and post.get("status") not in SLAPPTA


def nyheter_dags(p, nu_dt):
    senast = p.get("nyheter_hamtade")
    if not senast or p.get("kallversion") != KALLVERSION:
        return True
    try:
        d = datetime.strptime(senast, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    return nu_dt - d >= timedelta(hours=NYHETER_TIMMAR)


def kommande_poster(imdb, titlar, idag, tidpunkt, finns):
    kommande = sorted([t for t in titlar.values() if ar_kommande(t, idag)], key=lambda t: t["datum"] or "9999")
    ut = []
    for t in kommande[:12]:
        if f"t:{imdb}:{t['media']}:{t['tmdb']}" in finns:
            continue
        try:
            info = titel_detaljer(t["media"], t["tmdb"])
        except RuntimeError:
            continue
        if info["status"] in SLAPPTA:
            continue
        ut.append(titelpost(imdb, t, "kommande", tidpunkt, info))
    return ut


def senaste_poster(imdb, titlar, nu_dt, tidpunkt, max_antal=3):
    """Upp till tre aktuella titlar: filmer från de senaste två åren och pågående serier."""
    idag = nu_dt.strftime("%Y-%m-%d")
    tva_ar = (nu_dt - timedelta(days=730)).strftime("%Y-%m-%d")
    atta_ar = (nu_dt - timedelta(days=365 * 8)).strftime("%Y-%m-%d")
    filmer = sorted([t for t in titlar.values() if t["media"] == "movie" and t["datum"] and tva_ar <= t["datum"] < idag],
                    key=lambda t: t["datum"], reverse=True)[:2]
    serier = sorted([t for t in titlar.values() if t["media"] == "tv" and t["datum"] and atta_ar <= t["datum"] < idag],
                    key=lambda t: t["datum"], reverse=True)[:3]
    ut = []
    for t in filmer + serier:
        if len(ut) >= max_antal:
            break
        try:
            info = titel_detaljer(t["media"], t["tmdb"])
        except RuntimeError:
            continue
        if t["media"] == "tv" and info["status"] not in ("pågående serie", "under inspelning", "planerad"):
            continue
        ut.append(titelpost(imdb, t, "senaste", tidpunkt, info))
    return ut


# Storfilmer (årets mest väntade filmer) är avstängt: appen ska bara visa det som rör dem man följer.
# Sätt till True för att börja hämta topplistan igen.
STORFILMER_PA = False
STORFILMER_TIMMAR = 24
ANTAL_STORFILMER = 24


def svensk_premiar(d):
    """Biopremiär i Sverige om den finns, annars filmens första premiärdatum."""
    for land in (d.get("release_dates") or {}).get("results") or []:
        if land.get("iso_3166_1") == "SE":
            datum = sorted((r.get("release_date") or "")[:10] for r in land.get("release_dates") or []
                           if r.get("type") in (2, 3) and r.get("release_date"))
            if datum:
                return datum[0], True
    return d.get("release_date") or "", False


def hamta_storfilmer(nu_dt):
    """De mest efterlängtade filmerna som har premiär inom ett år, sorterade efter popularitet på TMDB."""
    fran = nu_dt.strftime("%Y-%m-%d")
    till = (nu_dt + timedelta(days=365)).strftime("%Y-%m-%d")
    traffar, sett = [], set()
    for sida in (1, 2, 3):
        svar = tmdb("/discover/movie", language=SPRAK, sort_by="popularity.desc", include_adult="false",
                    include_video="false", page=sida, with_release_type="2|3",
                    **{"primary_release_date.gte": fran, "primary_release_date.lte": till})
        for r in svar.get("results") or []:
            if r.get("id") not in sett and r.get("poster_path"):
                sett.add(r["id"])
                traffar.append(r)
    ut = []
    for r in traffar:
        if len(ut) >= ANTAL_STORFILMER:
            break
        try:
            d = tmdb(f"/movie/{r['id']}", language=SPRAK, append_to_response="external_ids,credits,release_dates,videos",
                     include_video_language="en,sv,null")
        except RuntimeError as e:
            print(f"  Storfilm {r.get('title')}: {e}")
            continue
        oversikt = (d.get("overview") or "").strip()
        if not oversikt:
            try:
                oversikt = (tmdb(f"/movie/{r['id']}", language="en-US").get("overview") or "").strip()
            except RuntimeError:
                pass
        if len(oversikt) > 360:
            oversikt = oversikt[:357].rsplit(" ", 1)[0] + " …"
        # Storfilm = går på bio i Sverige eller USA, inte bara populär på en hemmamarknad
        bio = {land.get("iso_3166_1") for land in (d.get("release_dates") or {}).get("results") or []
               if any(x.get("type") in (2, 3) for x in land.get("release_dates") or [])}
        if not bio & {"SE", "US"}:
            continue
        datum, svensk = svensk_premiar(d)
        imdb = d.get("imdb_id") or (d.get("external_ids") or {}).get("imdb_id") or ""
        titel = d.get("title") or r.get("title") or ""
        original = d.get("original_title") or ""
        ut.append({
            "rank": len(ut) + 1,
            "tmdb": r["id"],
            "titel": titel,
            "original": original if original != titel else "",
            "datum": datum,
            "svensk_premiar": svensk,
            "affisch": d.get("poster_path") or r.get("poster_path") or "",
            "bakgrund": d.get("backdrop_path") or "",
            "oversikt": oversikt,
            "team": samla_team(d),
            "trailer": valj_trailer(d),
            "lank": lank_for("movie", r["id"], imdb),
        })
    return ut


# ---------- Utforska: nytt utanför dem man följer ----------
UTFORSKA_TIMMAR = 24        # raderna hämtas om en gång per dygn
UTFORSKA_BIO_DAGAR = 120    # Snart på bio: premiärer i Sverige inom så här många dagar
UTFORSKA_PER_RAD = 10
UTFORSKA_VERSION = 3        # höjs när urvalet ändras, så hämtas raderna om direkt
UTFORSKA_SKIPPA_GENRER = {10763, 10764, 10766, 10767}  # nyheter, dokusåpa, såpa och pratshow


def utforska_titel(media, r, nu_dt):
    """En titel i Utforska, i samma form som titlarna i flödet så att appen kan visa dem likadant."""
    d = tmdb(f"/{media}/{r['id']}", language=SPRAK, include_video_language="en,sv,null",
             append_to_response="external_ids,credits,videos" + (",release_dates" if media == "movie" else ""))
    oversikt = (d.get("overview") or "").strip()
    titel = d.get("title") or d.get("name") or r.get("title") or r.get("name") or ""
    # Saknas svensk text, eller är titeln skriven med till exempel japanska tecken, används den engelska
    if not oversikt or not re.search(r"[A-Za-zÅÄÖåäö]", titel):
        try:
            en = tmdb(f"/{media}/{r['id']}", language="en-US")
            oversikt = oversikt or (en.get("overview") or "").strip()
            if not re.search(r"[A-Za-zÅÄÖåäö]", titel):
                titel = en.get("title") or en.get("name") or titel
        except RuntimeError:
            pass
    if len(oversikt) > 360:
        oversikt = oversikt[:357].rsplit(" ", 1)[0] + " …"
    datum, svensk = svensk_premiar(d) if media == "movie" else (d.get("first_air_date") or "", False)
    imdb = d.get("imdb_id") or (d.get("external_ids") or {}).get("imdb_id") or ""
    original = d.get("original_title") or d.get("original_name") or ""
    return {
        "id": f"u:{media}:{r['id']}", "typ": "utforska", "media": "film" if media == "movie" else "serie",
        "titel": titel, "original": original if original != titel else "", "datum": datum, "svensk_premiar": svensk,
        "status": STATUS.get(d.get("status"), (d.get("status") or "").lower()),
        "affisch": d.get("poster_path") or r.get("poster_path") or "", "bakgrund": d.get("backdrop_path") or "",
        "oversikt": oversikt, "team": samla_team(d), "trailer": valj_trailer(d), "lank": lank_for(media, r["id"], imdb),
        "betyg": round(d.get("vote_average") or 0, 1), "roster": d.get("vote_count") or 0,
        "wikidata": (d.get("external_ids") or {}).get("wikidata_id") or "",
    }


def hamta_utforska(nu_dt, tidigare=None):
    """Raderna i Utforska: snart på bio i Sverige, högst betyg det senaste året, mest omtalat just nu,
    nytt att streama i Sverige, svenskt just nu och klassiker att upptäcka.
    Bygger inte på någon följlista, så den är lika för alla profiler."""
    idag = nu_dt.strftime("%Y-%m-%d")
    sett = set()
    gamla = {t["id"]: t for rad in (tidigare or {}).get("rader") or [] for t in rad.get("titlar") or []}

    def fyll(kandidater, villkor=lambda t: True):
        ut = []
        for media, r in kandidater:
            nyckel = f"{media}:{r.get('id')}"
            if len(ut) >= UTFORSKA_PER_RAD or nyckel in sett or not r.get("poster_path"):
                continue
            if UTFORSKA_SKIPPA_GENRER & set(r.get("genre_ids") or []):
                continue
            try:
                t = utforska_titel(media, r, nu_dt)
            except RuntimeError as e:
                print(f"  En titel i Utforska gick inte att hämta ({type(e).__name__})")
                continue
            if not villkor(t):
                continue
            for falt in ("wiki", "wiki_kollad", "musik", "musik_kollad"):  # Wikipedia och musiken kollas inte om varje dygn
                if falt in gamla.get(t["id"], {}):
                    t[falt] = gamla[t["id"]][falt]
            sett.add(nyckel)
            ut.append(t)
        return ut

    till = (nu_dt + timedelta(days=UTFORSKA_BIO_DAGAR)).strftime("%Y-%m-%d")
    bio = []
    for sida in (1, 2):
        svar = tmdb("/discover/movie", language=SPRAK, region="SE", sort_by="popularity.desc", include_adult="false",
                    page=sida, with_release_type="2|3", **{"release_date.gte": idag, "release_date.lte": till})
        bio += [("movie", r) for r in svar.get("results") or []]
    rad_bio = fyll(bio, lambda t: t["svensk_premiar"] and idag <= t["datum"] <= till)
    rad_bio.sort(key=lambda t: t["datum"])

    trend = tmdb("/trending/all/week", language=SPRAK)
    rad_trend = fyll([(r.get("media_type"), r) for r in trend.get("results") or [] if r.get("media_type") in ("movie", "tv")])

    # Högst betyg: de mest röstade titlarna med högt snitt, rankade så att många röster väger in.
    # Annars hamnar smala titlar med några hundra entusiastiska röster överst.
    ett_ar = (nu_dt - timedelta(days=365)).strftime("%Y-%m-%d")
    kandidater = []
    for sida in (1, 2):
        filmer = tmdb("/discover/movie", language=SPRAK, sort_by="vote_count.desc", include_adult="false", page=sida,
                      **{"primary_release_date.gte": ett_ar, "primary_release_date.lte": idag, "vote_average.gte": 7.2, "vote_count.gte": 300})
        serier = tmdb("/discover/tv", language=SPRAK, sort_by="vote_count.desc", page=sida, without_genres="10763,10764,10766,10767",
                      **{"first_air_date.gte": ett_ar, "first_air_date.lte": idag, "vote_average.gte": 7.5, "vote_count.gte": 150})
        kandidater += [("movie", r) for r in filmer.get("results") or []] + [("tv", r) for r in serier.get("results") or []]
    def poang(r, m=800, snitt=6.8):
        v, b = r.get("vote_count") or 0, r.get("vote_average") or 0
        return v / (v + m) * b + m / (v + m) * snitt
    rad_betyg = fyll(sorted(kandidater, key=lambda x: poang(x[1]), reverse=True))

    # De nya raderna hämtas var för sig, så att ett fel i en av dem inte stoppar resten av Utforska
    def rad(namn, hamta):
        try:
            return hamta()
        except RuntimeError as e:
            print(f"  Raden {namn} i Utforska gick inte att hämta ({type(e).__name__})")
            return []

    # Nytt att streama i Sverige: filmer som släppts digitalt och serier som haft premiär de senaste två månaderna,
    # på tjänster som ingår i ett abonnemang här
    def strommat():
        fore = (nu_dt - timedelta(days=60)).strftime("%Y-%m-%d")
        film = tmdb("/discover/movie", language=SPRAK, region="SE", watch_region="SE", with_watch_monetization_types="flatrate",
                    sort_by="popularity.desc", include_adult="false", with_release_type="4", **{"release_date.gte": fore, "release_date.lte": idag})
        tv = tmdb("/discover/tv", language=SPRAK, watch_region="SE", with_watch_monetization_types="flatrate", sort_by="popularity.desc",
                  without_genres="10763,10764,10766,10767", **{"first_air_date.gte": fore, "first_air_date.lte": idag})
        return fyll(sorted([("movie", r) for r in film.get("results") or []] + [("tv", r) for r in tv.get("results") or []],
                           key=lambda x: x[1].get("popularity") or 0, reverse=True))

    # Svenskt just nu: svenska filmer och serier från det senaste året och halvåret framåt
    def svenskt():
        fran, till_sv = (nu_dt - timedelta(days=365)).strftime("%Y-%m-%d"), (nu_dt + timedelta(days=180)).strftime("%Y-%m-%d")
        film = tmdb("/discover/movie", language=SPRAK, with_origin_country="SE", sort_by="popularity.desc", include_adult="false",
                    **{"primary_release_date.gte": fran, "primary_release_date.lte": till_sv})
        tv = tmdb("/discover/tv", language=SPRAK, with_origin_country="SE", sort_by="popularity.desc", without_genres="10763,10764,10766,10767",
                  **{"first_air_date.gte": fran, "first_air_date.lte": till_sv})
        return fyll(sorted([("movie", r) for r in film.get("results") or []] + [("tv", r) for r in tv.get("results") or []],
                           key=lambda x: x[1].get("popularity") or 0, reverse=True))

    # Klassiker att upptäcka: högt rankade filmer som är minst 25 år gamla. Urvalet roterar från dag till dag.
    def klassiker():
        gamla_tider = (nu_dt - timedelta(days=365 * 25)).strftime("%Y-%m-%d")
        lista = []
        for sida in (1, 2, 3):
            svar = tmdb("/discover/movie", language=SPRAK, sort_by="vote_count.desc", include_adult="false", page=sida,
                        **{"primary_release_date.lte": gamla_tider, "vote_average.gte": 7.8, "vote_count.gte": 3000})
            lista += [("movie", r) for r in svar.get("results") or []]
        if lista:
            start = (nu_dt.timetuple().tm_yday * UTFORSKA_PER_RAD) % len(lista)
            lista = lista[start:] + lista[:start]
        return fyll(lista)

    rad_strom, rad_svenskt, rad_klassiker = rad("strom", strommat), rad("svenskt", svenskt), rad("klassiker", klassiker)

    return {"version": UTFORSKA_VERSION, "rader": [
        {"id": "bio", "rubrik": "Snart på bio i Sverige", "titlar": rad_bio},
        {"id": "betyg", "rubrik": "Högst betyg senaste året", "titlar": rad_betyg},
        {"id": "omtalat", "rubrik": "Mest omtalat just nu", "titlar": rad_trend},
        {"id": "strom", "rubrik": "Nytt att streama i Sverige", "titlar": rad_strom},
        {"id": "svenskt", "rubrik": "Svenskt just nu", "titlar": rad_svenskt},
        {"id": "klassiker", "rubrik": "Klassiker att upptäcka", "titlar": rad_klassiker},
    ]}


def bevaka():
    folj = las_folj()
    tillstand = las_json(TILLSTAND_FIL, {"personer": {}})
    flode = las_json(FLODE_FIL, {"poster": []})
    personer = tillstand.setdefault("personer", {})
    poster = [p for p in flode.get("poster", []) if p.get("person") in folj]
    post_id = {p["id"] for p in poster}
    # Status och premiärdatum i flödet är redan senast kända läge och duger som jämförelsepunkt direkt.
    # Trailern får sin jämförelsepunkt först när titeln hämtas om (se uppdatera_kommande).
    for p in poster:
        if p.get("typ") != "nyhet":
            p.setdefault("handelse_bas", 1)
    notiser = []
    tidpunkt = iso(nu())
    idag_dt = nu()
    idag = idag_dt.strftime("%Y-%m-%d")

    for borttagen in [nm for nm in personer if nm not in folj]:
        del personer[borttagen]

    print(f"Zinefox kollar {len(folj)} personer")
    bildbudget = MAX_BILDSOK_PER_KORNING
    for imdb in folj:
        p = personer.setdefault(imdb, {"titlar": [], "nyheter": []})
        try:
            if not p.get("tmdb") and imdb.startswith("tmdb:"):
                p["tmdb"] = int(imdb[5:])
            if not p.get("tmdb"):
                p["tmdb"] = hitta_tmdb_id(imdb)
                if not p["tmdb"]:
                    p["hittad"] = False
                    p.setdefault("namn", imdb)
                    print("- en person finns inte på TMDB än")
                    continue
            data = hamta_person(p["tmdb"])
        except RuntimeError as e:
            print(f"- en person gick inte att hämta ({type(e).__name__})")
            continue

        p.update({"hittad": True, "namn": data.get("name") or p.get("namn") or imdb, "imdb_id": data.get("imdb_id") or "",
                  "bild": data.get("profile_path") or "", "avdelning": data.get("known_for_department") or ""})
        namn = p["namn"]
        titlar = samla_titlar(data.get("combined_credits") or {}, data.get("known_for_department") or "")
        kandidater = titelkandidater(data.get("combined_credits") or {}, namn)
        kanda = set(p.get("titlar") or [])
        forsta = not p.get("baslinje")
        nya = [titlar[k] for k in titlar if k not in kanda]
        bort = []
        for post in poster:  # datum, affisch och titel kan ändras på TMDB efter hand
            if post.get("person") == imdb and post.get("typ") != "nyhet":
                t = titlar.get(titel_nyckel(post))
                if not t:
                    bort.append(post["id"])  # borttagen på TMDB eller filtrerad som brus
                else:
                    ny_datum = t["datum"] or post.get("datum", "")
                    if post.get("handelse_bas") and ny_datum and ny_datum != post.get("datum") and ny_datum >= idag:
                        lagg_handelse(post, "datum", "Nytt premiärdatum" if post.get("datum") else "Har fått premiärdatum", tidpunkt)
                    post["datum"] = ny_datum
                    post["affisch"] = t["affisch"] or post.get("affisch", "")
                    post["titel"] = t["titel"] or post.get("titel", "")
                    post["roller"] = t["roller"][:4] or post.get("roller", [])
                    post["betyg"], post["roster"] = t.get("betyg", 0), t.get("roster", 0)  # publikbetyget på TMDB
        bort += [x["id"] for x in poster if x.get("person") == imdb and x.get("typ") == "nyhet"
                 and (not namn_i_rubrik(x.get("titel", ""), namn) or blockerad_kalla(x.get("kalla", ""))
                      or not betrodd_kalla(x.get("kalla", ""), x.get("doman", "")))]
        if bort and (titlar or all(b.startswith("n:") for b in bort)):
            poster[:] = [x for x in poster if x["id"] not in bort]
            post_id.difference_update(bort)
        print(f"- {len(titlar)} titlar, {len(nya)} nya{' (första körningen)' if forsta else ''}")

        if forsta:
            for post in kommande_poster(imdb, titlar, idag, tidpunkt, post_id):
                poster.append(post)
                post_id.add(post["id"])
            p["baslinje"] = tidpunkt
        if p.get("version", 0) < 3:
            # Det senaste personen gjort, så att man direkt ser vad de är aktuella med
            nya_poster = senaste_poster(imdb, titlar, idag_dt, tidpunkt)
            if not forsta:  # äldre personer: se till att kommande titlar finns kvar
                nya_poster += kommande_poster(imdb, titlar, idag, tidpunkt, post_id)
            for post in nya_poster:
                if post["id"] not in post_id:
                    poster.append(post)
                    post_id.add(post["id"])
            p["version"] = 3
        if not forsta:
            for t in nya:
                if ar_gammal(t, idag_dt):
                    continue
                post = titelpost(imdb, t, "projekt", tidpunkt, titel_detaljer(t["media"], t["tmdb"]))
                if post["id"] in post_id:
                    continue
                poster.append(post)
                post_id.add(post["id"])
                detalj = ", ".join(x for x in [", ".join(post["roller"]), post["media"],
                                               post["datum"][:4], post["status"]] if x)
                notiser.append((f"{namn}: {post['titel']}", detalj, post["lank"]))
        p["titlar"] = sorted(kanda | set(titlar))

        if not nyheter_dags(p, idag_dt):
            bildbudget = bildsatt_nyheter(poster, imdb, namn, kandidater, bildbudget)
            continue
        nya_kallor = p.get("kallversion") != KALLVERSION
        p["nyheter_hamtade"] = tidpunkt
        p["kallversion"] = KALLVERSION
        # Med nya källor glöms vilka rubriker som redan setts, så att de betrodda kan komma med. Dubletter stoppas ändå av id:t.
        kanda_nyheter = [] if nya_kallor else (p.get("nyheter") or [])
        sedda = set(kanda_nyheter)
        nya_nyheter = [n for n in hamta_nyheter(namn) if n["guid"] not in sedda and n["nyckel"] not in sedda]
        for n in nya_nyheter[: (5 if forsta or nya_kallor else MAX_NYHETER_PER_KORNING)]:
            post = {"id": "n:" + imdb + ":" + n["nyckel"][:80], "typ": "nyhet", "tid": n["tid"], "person": imdb,
                    "titel": n["rubrik"], "kalla": n["kalla"], "lank": n["lank"], "vikt": n["vikt"]}
            if n.get("doman"):
                post["doman"] = n["doman"]
            if post["id"] not in post_id:
                poster.append(post)
                post_id.add(post["id"])
                if not forsta and os.environ.get("NOTIS_NYHETER", "nej").lower() == "ja":
                    notiser.append((f"{namn} i nyheterna", n["rubrik"], n["lank"]))
        p["nyheter"] = ([n["guid"] for n in nya_nyheter] + [n["nyckel"] for n in nya_nyheter]
                        + kanda_nyheter)[:MAX_KANDA_NYHETER]
        bildbudget = bildsatt_nyheter(poster, imdb, namn, kandidater, bildbudget)

    uppdatera_kommande(poster, idag, idag_dt)
    wikipedia_lankar(poster, idag_dt)
    musik_till_titlar(poster, idag_dt)
    poster.sort(key=lambda x: x["tid"], reverse=True)
    kommande = [x for x in poster if ar_kommande_post(x, idag)]
    ovriga_titlar = [x for x in poster if x.get("typ") != "nyhet" and not ar_kommande_post(x, idag)]
    nyheter = [x for x in poster if x.get("typ") == "nyhet"]
    poster = kommande + ovriga_titlar[:max(0, MAX_TITLAR - len(kommande))] + nyheter[:MAX_NYHETSPOSTER]
    poster.sort(key=lambda x: x["tid"], reverse=True)
    stor = flode.get("storfilmer") or []
    stor_tid = tillstand.get("storfilmer_hamtade")
    try:
        gammal = not stor or not stor_tid or idag_dt - datetime.strptime(stor_tid, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc) >= timedelta(hours=STORFILMER_TIMMAR)
    except ValueError:
        gammal = True
    if stor and any(gammalt_team(f) for f in stor):
        gammal = True
    if not STORFILMER_PA:
        stor, gammal = [], False
        tillstand.pop("storfilmer_hamtade", None)
    if gammal and os.environ.get("TMDB_KEY"):
        try:
            stor = hamta_storfilmer(idag_dt) or stor
            tillstand["storfilmer_hamtade"] = tidpunkt
            print(f"Hämtade {len(stor)} storfilmer")
        except RuntimeError as e:
            print(f"Storfilmer gick inte att hämta: {e}")
    stor = [f for f in stor if not f.get("datum") or f["datum"] >= idag]

    utforska = flode.get("utforska") or {}
    try:
        u_tid = datetime.strptime(tillstand.get("utforska_hamtad") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        u_gammal = idag_dt - u_tid >= timedelta(hours=UTFORSKA_TIMMAR)
    except ValueError:
        u_gammal = True
    if u_gammal or not utforska.get("rader") or utforska.get("version") != UTFORSKA_VERSION:
        try:
            utforska = hamta_utforska(idag_dt, utforska)
            tillstand["utforska_hamtad"] = tidpunkt
            print("Utforska: " + ", ".join(f"{len(r['titlar'])} {r['id']}" for r in utforska["rader"]))
        except RuntimeError as e:
            print(f"Utforska gick inte att hämta ({type(e).__name__})")
    wikipedia_lankar([t for r in utforska.get("rader") or [] for t in r["titlar"]], idag_dt)
    musik_till_titlar([t for r in utforska.get("rader") or [] for t in r["titlar"]], idag_dt, budget=10)
    try:
        filmmusik = spara_omslag(hamta_filmmusik(tillstand, idag_dt, tidpunkt))
    except RuntimeError as e:
        print(f"Filmmusik gick inte att bygga ({type(e).__name__})")
        filmmusik = flode.get("filmmusik") or []

    # IMDb-betyg för titlarna i flödet och hela filmografin hos alla som följs
    imdb_nycklar = {t for p in tillstand.get("personer", {}).values() for t in (p.get("titlar") or [])}
    imdb_nycklar |= {titel_nyckel(x) for x in poster if x.get("typ") != "nyhet"}
    imdb_nycklar |= {titel_nyckel(t) for r in utforska.get("rader") or [] for t in r["titlar"]}
    imdb_nycklar |= {titel_nyckel(t) for t in stor if t.get("id")}
    imdb_nycklar |= {f"movie:{a['tmdb']}" for a in filmmusik if a.get("tmdb")}
    imdb_nycklar = {k for k in imdb_nycklar if re.fullmatch(r"(movie|tv):\d+", k)}
    try:
        imdb = imdb_betyg(tillstand, imdb_nycklar, idag_dt, flode.get("imdb"))
    except Exception as e:  # betygen får aldrig stoppa flödet
        print(f"IMDb: något gick fel ({type(e).__name__})")
        imdb = flode.get("imdb") or {}

    flode = {
        "uppdaterad": tidpunkt,
        "storfilmer": stor,
        "utforska": utforska,
        "filmmusik": filmmusik,
        "imdb": imdb,
        "profiler": [{"id": pr["id"], "namn": pr["namn"], "folj": pr["folj"]} for pr in las_profiler()],
        "personer": [{"imdb": nm, "tmdb": personer.get(nm, {}).get("tmdb"), "imdb_id": personer.get(nm, {}).get("imdb_id") or (nm if nm.startswith("nm") else ""),
                      "namn": personer.get(nm, {}).get("namn", nm),
                      "bild": personer.get(nm, {}).get("bild", ""),
                      "avdelning": AVDELNING.get(personer.get(nm, {}).get("avdelning", ""), ""),
                      "hittad": personer.get(nm, {}).get("hittad", False)} for nm in folj],
        "poster": poster,
    }
    # Bara tidsstämpeln ändrad? Behåll den gamla, så skrivs flödet inte om i onödan.
    tidigare = las_json(FLODE_FIL, None)
    if tidigare and {k: v for k, v in tidigare.items() if k != "uppdaterad"} == {k: v for k, v in flode.items() if k != "uppdaterad"}:
        flode["uppdaterad"] = tidigare.get("uppdaterad", flode.get("uppdaterad"))
    spara_json(FLODE_FIL, flode)
    spara_json(TILLSTAND_FIL, tillstand)
    namnen = {nm: personer[nm]["namn"] for nm in folj if personer.get(nm, {}).get("hittad")}
    for prof in las_profiler():
        skriv_folj(namn=namnen, fil=prof["fil"])

    if len(notiser) > MAX_NOTISER_STYCKVIS:
        skicka_notis(f"{len(notiser)} nya projekt", "; ".join(n[0] for n in notiser[:8]), sidans_adress())
    else:
        for rubrik, text, lank in notiser:
            skicka_notis(rubrik, text, lank)
    skriv_nyckel_id()
    print(f"Klart: {len(notiser)} notiser, {len(flode['poster'])} poster i flödet")
    return flode


def skriv_nyckel_id():
    """Ett fingeravtryck av TMDB-nyckeln, så att appen kan se att den har samma nyckel som roboten.
    Avtrycket är en hash och avslöjar inte nyckeln."""
    import hashlib
    nyckel = os.environ.get("TMDB_KEY", "").strip()
    if not nyckel:
        return
    fil = os.path.join(os.path.dirname(FLODE_FIL), "nyckel.json")
    with open(fil, "w", encoding="utf-8") as f:
        json.dump({"id": hashlib.sha256(("zinefox-id:" + nyckel).encode()).hexdigest()[:16]}, f)


# ---------- GitHub-ärenden ----------

def github(metod, sokvag, data):
    token = os.environ.get("GITHUB_TOKEN", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not token or not repo:
        print("  (ingen GITHUB_TOKEN, hoppar över svar på ärendet)")
        return
    try:
        http(f"https://api.github.com/repos/{repo}{sokvag}", data=json.dumps(data).encode("utf-8"),
             metod=metod, headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                   "Content-Type": "application/json"})
    except RuntimeError as e:
        print(f"  GitHub svarade med fel: {e}")


def tolka_arende(rubrik, text):
    """Returnerar ('folj'|'sluta', [nm-id]) eller (None, [])."""
    r = (rubrik or "").strip().lower()
    if r.startswith(("sluta följa", "sluta folja", "avfölj", "unfollow")):
        atgard = "sluta"
    elif r.startswith(("följ", "folj", "follow")):
        atgard = "folj"
    else:
        return None, []
    return atgard, alla_id(f"{rubrik}\n{text or ''}")


def hantera_arende():
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        handelse = json.load(f)
    arende = handelse.get("issue") or {}
    nummer = arende.get("number")
    atgard, ids = tolka_arende(arende.get("title"), arende.get("body"))
    if not atgard:
        print("Ärendet gäller inte Zinefox, rör det inte.")
        return
    if not ids:
        github("POST", f"/issues/{nummer}/comments", {"body": "Jag hittade ingen IMDb-länk (nm…) i ärendet. "
                                                                "Klistra in länken till personens IMDb-sida och försök igen."})
        return
    profiler = las_profiler()
    m = re.search(r"profil:\s*([a-z0-9-]+)", arende.get("body") or "", re.I)
    profil = next((p for p in profiler if m and p["id"] == m.group(1).lower()), profiler[0])
    if atgard == "folj":
        skriv_folj(lagg_till=ids, fil=profil["fil"])
    else:
        skriv_folj(ta_bort=ids, fil=profil["fil"])
    flode = bevaka()
    namn = {p["imdb"]: p["namn"] for p in flode["personer"]}
    if atgard == "folj":
        rader = []
        for nm in ids:
            if any(p["imdb"] == nm and not p["hittad"] for p in flode["personer"]):
                rader.append(f"- {nm} finns inte på TMDB än. Jag fortsätter leta vid varje körning.")
            else:
                rader.append(f"- Du följer nu **{namn.get(nm, nm)}**.")
        svar = "\n".join(rader) + "\n\nKommande projekt syns i flödet om en liten stund."
    else:
        svar = "Klart, du följer inte längre " + ", ".join(ids) + "."
    github("POST", f"/issues/{nummer}/comments", {"body": svar})
    github("PATCH", f"/issues/{nummer}", {"state": "closed", "state_reason": "completed"})


if __name__ == "__main__":
    kommando = sys.argv[1] if len(sys.argv) > 1 else "bevaka"
    if kommando == "issue":
        hantera_arende()
    elif kommando == "bevaka":
        bevaka()
    else:
        sys.exit(__doc__)
