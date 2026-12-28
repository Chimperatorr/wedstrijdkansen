"""Bouwt per competitie een data-document (leagues.json) uit openfootball, openliga en fcupdate.
Gebruik: python3 build_leagues.py [pad-naar-openliga-2026-27_de.2.txt]
"""
import json, re, sys, difflib, unicodedata, datetime, os, glob

TODAY = datetime.date.today().isoformat()
HERE = os.path.dirname(os.path.abspath(__file__))
import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument("openliga", nargs="?", help="pad naar openliga 2026-27_de.2.txt")
_ap.add_argument("--update", help="map met bestaande league-docs (<code>.json); historie wordt daaruit overgenomen")
_ap.add_argument("--out", default=None, help="map om per competitie <code>.json te schrijven")
_ap.add_argument("--only", default=None, help="alleen deze competities (komma-gescheiden codes)")
_ap.add_argument("--nl-main", default=None, help="pad naar model/current-JSON: zet b365/nl.txt (Nations League, bet365.com) in odds.bet365 en stop")
ARGS = _ap.parse_args()
OPENLIGA = ARGS.openliga

META = {
  "en1": {"name": "Premier League", "country": "Engeland", "of": "en.1", "tz": 1, "up": None, "down": "en.2"},
  "en2": {"name": "Championship", "country": "Engeland", "of": "en.2", "tz": 1, "up": "en.1", "down": None},
  "it1": {"name": "Serie A", "country": "Italië", "of": "it.1", "tz": 0, "up": None, "down": "it.2"},
  "es1": {"name": "La Liga", "country": "Spanje", "of": "es.1", "tz": 0, "up": None, "down": "es.2"},
  "de1": {"name": "Bundesliga", "country": "Duitsland", "of": "de.1", "tz": 0, "up": None, "down": "de.2"},
  "de2": {"name": "2. Bundesliga", "country": "Duitsland", "openliga": True, "prevof": "de.2", "tz": 0, "up": "de.1", "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt"},
  "fr2": {"name": "Ligue 2", "country": "Frankrijk", "fc": "fr2", "prevof": "fr.2", "tz": 0, "up": "fr.1", "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "es2": {"name": "LaLiga 2", "country": "Spanje", "fc": "es2", "prevof": "es.2", "tz": 0, "up": "es.1", "down": None, "osrc": "sportytrader.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "it2": {"name": "Serie B", "country": "Italië", "fc": "it2", "prevof": "it.2", "tz": 0, "up": "it.1", "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "dk1": {"name": "Superliga", "country": "Denemarken", "fc": "dk1", "tz": 0, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "se1": {"name": "Allsvenskan", "country": "Zweden", "fc": "se1", "tz": 0, "up": None, "down": None, "osrc": "sportytrader.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com", "season": "2026"},
  "pl1": {"name": "Ekstraklasa", "country": "Polen", "fc": "pl1", "tz": 0, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "no1": {"name": "Eliteserien", "country": "Noorwegen", "fc": "no1", "tz": 0, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com", "season": "2026"},
  "at1": {"name": "Bundesliga", "country": "Oostenrijk", "fc": "at1", "tz": 0, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "tr1": {"name": "Süper Lig", "country": "Turkije", "fc": "tr1", "tz": 0, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "ch1": {"name": "Super League", "country": "Zwitserland", "fc": "ch1", "tz": 0, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "fr1": {"name": "Ligue 1", "country": "Frankrijk", "of": "fr.1", "tz": 0, "up": None, "down": "fr.2"},
  "pt1": {"name": "Liga Portugal", "country": "Portugal", "of": "pt.1", "tz": 1, "up": None, "down": None, "osrc": "sportytrader.com (hoogste prijs)", "olabel": "markt"},
  "nl2": {"name": "Keuken Kampioen Divisie", "country": "Nederland", "fc": "nl.2", "tz": 0, "up": "ere", "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt"},
  "be1": {"name": "Pro League", "country": "België", "fc": "be.1", "prevof": "be.1", "tz": 0, "up": None, "down": None, "osrc": "sportytrader.com (hoogste prijs)", "olabel": "markt"},
  "mls": {"name": "MLS", "country": "Verenigde Staten", "fc": "mls", "tz": 0, "up": None, "down": None, "osrc": "oddsportal.com (gemiddelde)", "olabel": "markt", "src": "fixturedownload.com + betexplorer.com", "season": "2026"},
  "ucl": {"name": "Champions League", "country": "Europa", "fc": "ucl", "tz": 0, "eu": True, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "uel": {"name": "Europa League", "country": "Europa", "fc": "uel", "tz": 0, "eu": True, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
  "uecl": {"name": "Conference League", "country": "Europa", "fc": "uecl", "tz": 0, "eu": True, "up": None, "down": None, "osrc": "oddschecker.com (hoogste prijs)", "olabel": "markt", "src": "betexplorer.com"},
}

NAMES = {
  # BetExplorer KKD / Pro League
  "Almere City": "Almere", "Maastricht": "MVV", "Oss": "TOP Oss", "Roda": "Roda JC", "Venlo": "VVV", "Waalwijk": "RKC", "FC Emmen": "Emmen", "Eindhoven FC": "Eindhoven",
  "Cercle Brugge KSV": "Cercle Brugge", "Leuven": "OH Leuven", "Lommel SK": "Lommel", "RAAL La Louviere": "La Louvière", "Royale Union SG": "Union SG",
  "St. Liege": "Standard Luik", "St. Truiden": "Sint-Truiden", "Waregem": "Zulte Waregem",
  # Engeland
  "AFC Bournemouth": "Bournemouth", "Brighton & Hove Albion FC": "Brighton", "Tottenham Hotspur FC": "Tottenham",
  "Wolverhampton Wanderers FC": "Wolves", "Newcastle United FC": "Newcastle", "West Ham United FC": "West Ham",
  "Queens Park Rangers FC": "QPR", "West Bromwich Albion FC": "West Brom", "Preston North End FC": "Preston",
  "Hull City AFC": "Hull City", "Leeds United FC": "Leeds United", "Ipswich Town FC": "Ipswich Town",
  # Duitsland
  "FC Bayern München": "Bayern München", "Bayer 04 Leverkusen": "Bayer Leverkusen", "1. FSV Mainz 05": "Mainz 05",
  "1. FC Union Berlin": "Union Berlin", "SV Werder Bremen": "Werder Bremen", "TSG 1899 Hoffenheim": "Hoffenheim",
  "Borussia Mönchengladbach": "Mönchengladbach", "SC Paderborn 07": "Paderborn", "SV 07 Elversberg": "Elversberg",
  "1. FC Heidenheim 1846": "Heidenheim", "DSC Arminia Bielefeld": "Arminia Bielefeld", "SpVgg Greuther Fürth": "Greuther Fürth",
  "SV Darmstadt 98": "Darmstadt 98", "VfL Wolfsburg": "Wolfsburg", "VfL Bochum": "Bochum", "VfL Osnabrück": "Osnabrück", "FC St. Pauli 1910": "St. Pauli", "FC St. Pauli": "St. Pauli",
  "1. FC Köln": "1. FC Köln", "1. FC Kaiserslautern": "Kaiserslautern", "1. FC Magdeburg": "Magdeburg", "1. FC Nürnberg": "Nürnberg",
  "Energie Cottbus": "Energie Cottbus", "FC Energie Cottbus": "Energie Cottbus",
  # Spanje
  "Club Atlético de Madrid": "Atlético Madrid", "Rayo Vallecano de Madrid": "Rayo Vallecano", "RCD Espanyol de Barcelona": "Espanyol",
  "Real Betis Balompié": "Real Betis", "Real Madrid CF": "Real Madrid", "Real Racing Club de Santander": "Racing Santander",
  "Real Sociedad de Fútbol": "Real Sociedad", "RC Celta de Vigo": "Celta Vigo", "RC Deportivo La Coruña": "Deportivo La Coruña",
  "CA Osasuna": "Osasuna", "Levante UD": "Levante", "Deportivo Alavés": "Alavés", "Athletic Club": "Athletic Bilbao",
  "Málaga CF": "Málaga", "RCD Mallorca": "Mallorca", "UD Las Palmas": "Las Palmas", "Real Valladolid CF": "Real Valladolid",
  "Real Oviedo": "Real Oviedo", "Girona FC": "Girona", "CD Leganés": "Leganés",
  # Italië
  "ACF Fiorentina": "Fiorentina", "FC Internazionale Milano": "Inter", "Genoa CFC": "Genoa", "Parma Calcio 1913": "Parma",
  "SSC Napoli": "Napoli", "Frosinone Calcio": "Frosinone", "Cagliari Calcio": "Cagliari", "Udinese Calcio": "Udinese",
  "US Sassuolo Calcio": "Sassuolo", "US Lecce": "Lecce", "SS Lazio": "Lazio", "Atalanta BC": "Atalanta",
  "Bologna FC 1909": "Bologna", "Juventus FC": "Juventus", "Torino FC": "Torino", "Venezia FC": "Venezia", "AC Monza": "Monza",
  "Como 1907": "Como", "Hellas Verona FC": "Hellas Verona", "AC Pisa 1909": "Pisa", "US Cremonese": "Cremonese",
  # Frankrijk
  "AS Monaco FC": "Monaco", "Angers SCO": "Angers", "ES Troyes AC": "Troyes", "Le Havre AC": "Le Havre", "Lille OSC": "Lille",
  "OGC Nice": "Nice", "Olympique Lyonnais": "Lyon", "Olympique de Marseille": "Marseille", "Paris Saint-Germain FC": "Paris SG",
  "RC Strasbourg Alsace": "Strasbourg", "Racing Club de Lens": "Lens", "Stade Brestois 29": "Brest", "Stade Rennais FC 1901": "Rennes",
  "AJ Auxerre": "Auxerre", "Paris FC": "Paris FC",
  # Portugal
  "Sport Lisboa e Benfica": "Benfica", "Sporting Clube de Portugal": "Sporting CP", "Sporting Clube de Braga": "Braga",
  "GD Estoril Praia": "Estoril", "Casa Pia AC": "Casa Pia", "CD Santa Clara": "Santa Clara", "CD Nacional": "Nacional",
  "CF Estrela da Amadora": "Estrela Amadora", "CS Marítimo": "Marítimo", "Académico de Viseu FC": "Académico Viseu",
  "CD Tondela": "Tondela", "AVS Futebol SAD": "AVS", "Vitória SC": "Vitória Guimarães",
  # België (openfootball vorig seizoen -> fcupdate-namen)
  "Club Brugge KV": "Club Brugge", "KAA Gent": "Gent", "KRC Genk": "Genk", "KV Mechelen": "Mechelen", "KVC Westerlo": "Westerlo",
  "Oud-Heverlee Leuven": "OH Leuven", "RAAL La Louviére": "La Louvière", "RSC Anderlecht": "Anderlecht", "Royal Antwerp FC": "Antwerp",
  "SV Zulte Waregem": "Zulte Waregem", "Sint-Truidense VV": "Sint-Truiden", "Sporting Charleroi": "Charleroi",
  "Standard Liège": "Standard Luik", "Union Saint-Gilloise": "Union SG", "FCV Dender EH": "Dender",
  # fcupdate-afkortingen
  "OHL": "OH Leuven", "R. Union SG": "Union SG", "WB": "Beveren", "ZW": "Zulte Waregem", "Standard": "Standard Luik",
  # Ligue 2 / LaLiga 2 / Serie B (openfootball vorig seizoen + BetExplorer)
  "AS Nancy Lorraine": "Nancy", "AS Saint-Étienne": "Saint-Étienne", "St Etienne": "Saint-Étienne", "Clermont Foot 63": "Clermont",
  "EA Guingamp": "Guingamp", "Grenoble Foot 38": "Grenoble", "Montpellier HSC": "Montpellier", "Rodez AF": "Rodez", "Stade Lavallois": "Laval",
  "Stade de Reims": "Reims", "US Boulogne": "Boulogne", "USL Dunkerque": "Dunkerque", "ESTAC Troyes": "Troyes", "Amiens SC": "Amiens", "SC Bastia": "Bastia",
  "UD Almería": "Almería", "Almeria": "Almería", "SD Eibar": "Eibar", "CD Castellón": "Castellón", "Castellon": "Castellón", "AD Ceuta": "Ceuta",
  "Gijon": "Sporting Gijón", "Burgos CF": "Burgos", "Cordoba": "Córdoba", "Leganes": "Leganés", "Cadiz CF": "Cádiz", "Valladolid": "Real Valladolid",
  "Oviedo": "Real Oviedo", "Granada CF": "Granada", "SD Huesca": "Huesca", "CD Mirandés": "Mirandés", "Real Zaragoza": "Zaragoza",
  "Calcio Padova": "Padova", "Carrarese Calcio": "Carrarese", "Mantova 1911 SSD": "Mantova", "US Avellino": "Avellino", "US Catanzaro": "Catanzaro",
  "Verona": "Hellas Verona", "Sudtirol": "Südtirol", "Entella": "Virtus Entella", "L.R. Vicenza": "Vicenza", "AC Reggiana 1919": "Reggiana",
  "Delfino Pescara": "Pescara", "SSC Bari": "Bari", "Spezia Calcio": "Spezia",
  # Denemarken / Zweden (BetExplorer-namen)
  "FC Copenhagen": "FC København", "Brondby": "Brøndby", "Midtjylland": "FC Midtjylland", "Nordsjaelland": "FC Nordsjælland",
  "Aarhus": "AGF", "Odense": "OB", "Horsens": "AC Horsens", "Sonderjyske": "SønderjyskE",
  "Goteborg": "Göteborg", "Hacken": "Häcken", "Malmo FF": "Malmö FF", "Djurgarden": "Djurgården", "Mjallby": "Mjällby",
  "Vasteras SK": "Västerås SK", "Orgryte": "Örgryte",
  # Polen / Oostenrijk / Noorwegen / Turkije / Zwitserland (BetExplorer-namen)
  "Legia": "Legia Warszawa", "Wisla": "Wisła Kraków", "Wisla Plock": "Wisła Płock", "Widzew Lodz": "Widzew Łódź", "Lech Poznan": "Lech Poznań",
  "Gornik Zabrze": "Górnik Zabrze", "Slask Wroclaw": "Śląsk Wrocław", "Pogon Szczecin": "Pogoń Szczecin", "Rakow": "Raków Częstochowa",
  "Zaglebie": "Zagłębie Lubin", "Zaglebie Lubin": "Zagłębie Lubin", "Wieczysta Krakow": "Wieczysta Kraków", "Jagiellonia": "Jagiellonia Białystok",
  "A. Lustenau": "Austria Lustenau", "Austria Vienna": "Austria Wien", "SK Rapid": "Rapid Wien", "Salzburg": "RB Salzburg", "Tirol": "WSG Tirol", "Ried": "SV Ried",
  "Bodo/Glimt": "Bodø/Glimt", "Valerenga": "Vålerenga", "Tromso": "Tromsø", "Lillestrom": "Lillestrøm",
  "Besiktas": "Beşiktaş", "Fenerbahce": "Fenerbahçe", "Basaksehir": "Başakşehir", "Kasimpasa": "Kasımpaşa", "Goztepe": "Göztepe",
  "Genclerbirligi": "Gençlerbirliği", "Eyupspor": "Eyüpspor", "Corum": "Çorum FK", "Rizespor": "Çaykur Rizespor", "Gaziantep": "Gaziantep FK",
  "Zurich": "FC Zürich", "FC Zürich": "FC Zürich", "FC København": "FC København", "FC Nordsjælland": "FC Nordsjælland",
  "Termalica B-B.": "Bruk-Bet Termalica", "Lechia Gdansk": "Lechia Gdańsk", "Karagumruk": "Fatih Karagümrük", "Stromsgodset": "Strømsgodset",
  "Norrkoping": "Norrköping", "Varnamo": "Värnamo", "Oster": "Öster",
  # Eredivisie vorig seizoen (voor degradanten KKD)
  "Heracles Almelo": "Heracles", "NAC Breda": "NAC", "FC Volendam": "Volendam",
  # aanvulling okt 2026
  "Coventry": "Coventry City", "Hull": "Hull City", "Nottingham": "Nottingham Forest", "Betis": "Real Betis", "Dep. A Coruna": "Deportivo La Coruña",
  "B. Monchengladbach": "Mönchengladbach", "Freiburg": "SC Freiburg", "Koln": "1. FC Köln", "FC Koln": "1. FC Köln", "Schalke": "Schalke 04",
  "Estrela": "Estrela Amadora", "Famalicao": "Famalicão", "Vitoria Guimaraes": "Vitória Guimarães",
}

NAMES.update({
  "Sabah FC": "Sabah Baku", "FC Sabah": "Sabah Baku", "Sabah": "Sabah Baku",
  "Ipswich": "Ipswich Town", "Leeds": "Leeds United", "Manchester Utd": "Manchester United",
  "Birmingham": "Birmingham City", "Blackburn": "Blackburn Rovers", "Bolton": "Bolton Wanderers", "Cardiff": "Cardiff City",
  "Charlton": "Charlton Athletic", "Derby": "Derby County", "Lincoln": "Lincoln City", "Norwich": "Norwich City",
  "Sheffield Utd": "Sheffield United", "Stoke": "Stoke City", "Swansea": "Swansea City",
  "Alaves": "Alavés", "Ath Bilbao": "Athletic Bilbao", "Atl. Madrid": "Atlético Madrid", "Malaga": "Málaga",
  "Bayern Munich": "Bayern München", "Dortmund": "Borussia Dortmund", "Stuttgart": "VfB Stuttgart", "Mainz": "Mainz 05", "PSG": "Paris SG",
  "Nijmegen": "NEC", "AZ Alkmaar": "AZ", "Hertha Berlin": "Hertha BSC", "Academico Viseu": "Académico Viseu", "Maritimo": "Marítimo",
})

def nm(s):
    s = s.strip()
    if s in NAMES: return NAMES[s]
    for suf in (" AFC", " FC", " CF"):
        if s.endswith(suf): s = s[: -len(suf)]
    for pre in ("AFC ", "FC "):
        if s.startswith(pre) and len(s) > len(pre) + 3: s = s[len(pre):]
    return NAMES.get(s, s)

def shift(t, h):
    if not t or not h: return t or ""
    H, M = map(int, t.split(":"))
    return f"{(H + h) % 24:02d}:{M:02d}"

def of_load(path, tz):
    d = json.load(open(path))
    played, fx = [], []
    for m in d["matches"]:
        sc = m.get("score") if isinstance(m.get("score"), dict) else None
        if isinstance(m.get("score"), list) and len(m["score"]) == 2: sc = {"ft": m["score"]}   # openfootball schrijft soms [h, a]
        h, a = nm(m["team1"]), nm(m["team2"])
        if sc and sc.get("ft"):
            played.append([m["date"], h, a, sc["ft"][0], sc["ft"][1]])
        else:
            fx.append([m["date"], h, a, shift(m.get("time", ""), tz)])
    return played, fx

MON = {m: i for i, m in enumerate(["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], 1)}
def openliga_load(path):
    played, fx = [], []
    date, time, year = None, "", 2026
    rx = re.compile(r"^\s+(?:(\d\d:\d\d)\s+)?(\S.*?)\s+v\s+(\S.*?)(?:\s+(\d+)-(\d+)(?:\s+\(.*\))?)?\s*$")
    for line in open(path, encoding="utf-8"):
        dm = re.match(r"^\s*(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\w{3}) (\d+)(?: (\d{4}))?\s*$", line)
        if dm:
            mo = MON[dm.group(2)]
            year = int(dm.group(4)) if dm.group(4) else (2026 if mo >= 7 else 2027)
            date = f"{year}-{mo:02d}-{int(dm.group(3)):02d}"; time = ""
            continue
        if line.lstrip().startswith("(") or line.startswith("▪") or line.startswith("#") or line.startswith("="):
            continue
        m = rx.match(line)
        if not m or not date: continue
        if m.group(1): time = m.group(1)
        h, a = nm(m.group(2)), nm(m.group(3))
        if m.group(4) is not None:
            played.append([date, h, a, int(m.group(4)), int(m.group(5))])
        else:
            fx.append([date, h, a, time])
    return played, fx

# afgebroken duels die bronnen (BetExplorer) toch met een tussenstand tonen: geen uitslag, wel meetellen zodra ze op een nieuwe datum zijn uitgespeeld
ABANDONED = {("2026-12-19", "Basel", "FC Zürich")}   # 1-0 na 15 min. afgebroken (regen); wordt in 2027 vanaf 1-0 hervat

def fc_load(path):
    played, fx = [], []
    for line in open(path, encoding="utf-8"):
        p = [x.strip() for x in line.split("|")]
        if len(p) != 4: continue
        d, h, mid, a = p
        h, a = nm(h), nm(a)
        m = re.match(r"^(\d+)\s*-\s*(\d+)$", mid)
        if (d, h, a) in ABANDONED: continue
        if m: played.append([d, h, a, int(m.group(1)), int(m.group(2))])
        else: fx.append([d, h, a, "" if mid in ("01:00", "", "-") else mid])
    return played, fx

def prevbx_load(code):
    """Vorig seizoen uit prevbx/<code>.txt (BetExplorer: 'DD.MM.[YYYY] | thuis | uit | h-a'; zonder jaar = 2026)."""
    p = f"{HERE}/prevbx/{code}.txt"
    if not os.path.exists(p): return None
    out, seen = [], set()
    for line in open(p, encoding="utf-8"):
        q = [x.strip() for x in line.split("|")]
        if len(q) != 4: continue
        m = re.match(r"(\d{2})\.(\d{2})\.(\d{4})?", q[0]); sc = re.match(r"^(\d+)[-:](\d+)$", q[3])
        if not m or not sc: continue
        h, a = nm(q[1]), nm(q[2])
        if (h, a) in seen: continue
        seen.add((h, a))
        out.append([f"{m.group(3) or '2026'}-{m.group(2)}-{m.group(1)}", h, a, int(sc.group(1)), int(sc.group(2))])
    return sorted(out) or None

def prev_table(matches):
    t = {}
    for d, h, a, hg, ag in matches:
        for team, f, g in ((h, hg, ag), (a, ag, hg)):
            r = t.setdefault(team, [0, 0, 0]); r[0] += 1; r[1] += f; r[2] += g
    return t

def of_prev(code):
    p = f"{HERE}/of/prev/{code}.json"
    if not os.path.exists(p): return None
    pl, _ = of_load(p, 0)
    return pl

# ---------- bet365 ----------
def norm(s):
    s = s.replace("ı", "i").replace("ł", "l").replace("Ł", "L").replace("æ", "ae").replace("Æ", "Ae").replace("ø", "o").replace("Ø", "O")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = s.replace("man utd", "manchester united").replace("man united", "manchester united").replace("d. dresden", "dynamo dresden").replace("man city", "manchester city").replace("nottm", "nottingham")
    s = s.replace("inter milan", "inter").replace("m'gladbach", "monchengladbach").replace("borussia monchengladbach", "monchengladbach").replace("borussia mgladbach", "monchengladbach").replace("cologne", "koln")
    s = s.replace("sheff utd", "sheffield united").replace("sheff wed", "sheffield wednesday").replace("wolverhampton", "wolves")
    s = s.replace("maastricht", "mvv").replace("venlo", "vvv").replace("bruges", "brugge").replace("st. truidense", "sint truiden").replace("st truidense", "sint truiden")
    s = s.replace("standard liege", "standard luik").replace("st. liege", "standard luik").replace("union saint-gilloise", "union sg").replace("oud-heverlee leuven", "oh leuven").replace("royal antwerp", "antwerp")
    s = s.replace("sporting lisbon", "sporting cp").replace("benfica lisbon", "benfica").replace("vitoria sc guimaraes", "vitoria guimaraes").replace("hertha bsc berlin", "hertha")
    s = s.replace("fc copenhagen", "fc kobenhavn").replace("copenhagen", "kobenhavn").replace("agf aarhus", "agf").replace("vasteraas", "vasteras").replace("malmo ff", "malmo").replace("sonderjyske", "sonderjyske")
    s = s.replace("alto adige", "sudtirol").replace("nancy-lorraine", "nancy").replace("red star 93", "red star").replace("real sociedad san sebastian b", "real sociedad b").replace("clermont foot", "clermont")
    s = s.replace("vienna", "wien").replace("lask linz", "lask").replace("wsg swarovski tirol", "wsg tirol").replace("kristiansund bk", "kristiansund").replace("sk brann", "brann").replace("sk sturm", "sturm")
    s = s.replace("psg", "paris sg").replace("paris saint-germain", "paris sg").replace("a coruna", "la coruna")
    s = re.sub(r"\b(fc|afc|cf|sc|ac|as|club|de|calcio|tsg|vfl|vfb|sv|1\.|the)\b", " ", s)
    return re.sub(r"[^a-z ]", " ", s).split()

def sim(a, b):
    A, B = " ".join(norm(a)), " ".join(norm(b))
    if not A or not B: return 0
    r = difflib.SequenceMatcher(None, A, B).ratio()
    if A in B or B in A: r = max(r, 0.9)
    if set(A.split()) & set(B.split()): r = max(r, 0.75)
    return r

def price(x):
    """Decimale (1.85) of Engelse fractionele (11/10, EVS) notatie naar decimaal."""
    x = x.strip().upper()
    if x in ("EVS", "EVENS"): return 2.0
    try:
        if "/" in x:
            a, b = x.split("/"); v = 1 + float(a) / float(b)
        else: v = float(x.replace(",", "."))
    except (ValueError, ZeroDivisionError): return None
    return round(v, 3) if v > 1 else None

def pdate(s):
    """'YYYY-MM-DD ...' of 'DD/MM/YY ...' (bet365.com) naar YYYY-MM-DD."""
    s = s.strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m: return m.group(0)
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})", s)
    if m:
        y = int(m.group(3)); y = y + 2000 if y < 100 else y
        return f"{y:04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return None

def b365_load(code, fixtures):
    path = f"{HERE}/b365/{code}.txt"
    out = {}
    if not os.path.exists(path): return out
    for line in open(path, encoding="utf-8"):
        p = [x.strip() for x in line.split("|")]
        if len(p) != 6: continue
        o = [price(x) for x in p[3:6]]
        if None in o: continue
        d = pdate(p[0])
        if not d: continue
        dd = datetime.date.fromisoformat(d)
        near = {(dd + datetime.timedelta(days=k)).isoformat() for k in (-3, -2, -1, 0, 1, 2, 3)}
        best, bs = None, 0
        for f in fixtures:
            if f[0] not in near: continue
            s = max(sim(p[1], f[1]), sim(nm(p[1]), f[1])) + max(sim(p[2], f[2]), sim(nm(p[2]), f[2]))
            if s > bs: best, bs = f, s
        if best and bs >= 1.4:
            if abs((datetime.date.fromisoformat(best[0]) - dd).days) > 1:
                best[0] = d; best[3] = ""   # bron had een voorlopige datum: neem de datum van de bookmaker over
            out[f"{best[0]}|{best[1]}|{best[2]}"] = o
        else:
            print("  geen match voor bet365:", line.strip(), file=sys.stderr)
    return out


# ---------- blessures (sportsgambler.com / premierinjuries.com -> abs/<code>.txt) ----------
REASONS = [("yellow", "Geschorst (gele kaarten)"), ("2nd yellow", "Geschorst (2e geel)"), ("red card", "Geschorst (rode kaart)"), ("suspen", "Geschorst"),
  ("cruciate", "Kruisbandblessure"), ("knee", "Knieblessure"), ("ankle", "Enkelblessure"), ("hamstring", "Hamstringblessure"), ("thigh", "Bovenbeenblessure"),
  ("muscle", "Spierblessure"), ("calf", "Kuitblessure"), ("groin", "Liesblessure"), ("foot", "Voetblessure"), ("shoulder", "Schouderblessure"),
  ("back", "Rugblessure"), ("neck", "Nekblessure"), ("head", "Hoofdblessure"), ("hip", "Heupblessure"), ("lower leg", "Onderbeenblessure"), ("rib", "Ribblessure"),
  ("illness", "Ziek"), ("wrist", "Polsblessure"), ("hand", "Handblessure"), ("elbow", "Elleboogblessure"), ("abdom", "Buikblessure"), ("knock", "Knock"),
  ("physical", "Fysieke klachten"), ("not registered", "Niet ingeschreven")]
def abs_reason(r):
    r = r.lower()
    if "2nd yellow" in r: return "Geschorst (2e geel)"
    for k, v in REASONS:
        if k in r: return v
    return "Blessure"

def abs_load(code, teams, old_abs):
    """Regels 'Team | Speler | Positie | Reden | Terug (YYYY-MM-DD of -)'. Gewicht 1 (geen speelminuten bekend); 'sinds' blijft die van de eerste keer dat de speler in de lijst stond."""
    path = f"{HERE}/abs/{code}.txt"
    if not os.path.exists(path): return None
    since_old = {(a[0], a[1]): a[4] for a in (old_abs or [])}
    out = {}
    for line in open(path, encoding="utf-8"):
        p = [x.strip() for x in line.split("|")]
        if len(p) < 5 or p[1] in ("", "-") or p[0].lower().startswith("no players"): continue
        team, name, pos, why, ret = p[0], p[1], p[2], p[3], p[4]
        best, bs = None, 0
        for t in teams:
            sc = sim(team, t)
            if sc > bs: best, bs = t, sc
        if bs < 0.8:
            print(f"  blessures {code}: geen club gevonden voor '{team}'", file=sys.stderr); continue
        rd = pdate(ret) if ret not in ("-", "–", "") else None
        if rd and rd <= TODAY: continue
        po = {"G": "D", "D": "D", "M": "M", "F": "A", "A": "A"}.get(pos[:1].upper(), "M")
        key = (best, name)
        row = [best, name, po, 1, since_old.get(key, TODAY), rd, abs_reason(why)]
        if key in out:  # dubbel: houd de langste afwezigheid
            o = out[key]
            if o[5] is None or (rd is not None and o[5] >= rd): continue
        out[key] = row
    return sorted(out.values(), key=lambda a: (a[0], a[1]))

EN = {"Spain":"Spanje","England":"Engeland","France":"Frankrijk","Portugal":"Portugal","Belgium":"België","Netherlands":"Nederland","Holland":"Nederland",
 "Switzerland":"Zwitserland","Norway":"Noorwegen","Croatia":"Kroatië","Germany":"Duitsland","Denmark":"Denemarken","Austria":"Oostenrijk","Turkey":"Turkije","Turkiye":"Turkije","Türkiye":"Turkije",
 "Italy":"Italië","Ukraine":"Oekraïne","Greece":"Griekenland","Scotland":"Schotland","Sweden":"Zweden","Rep of Ireland":"Ierland","Republic of Ireland":"Ierland","Ireland":"Ierland",
 "Kosovo":"Kosovo","Poland":"Polen","Serbia":"Servië","Hungary":"Hongarije","Slovenia":"Slovenië","Wales":"Wales","Czechia":"Tsjechië","Czech Republic":"Tsjechië",
 "Northern Ireland":"Noord-Ierland","Romania":"Roemenië","Georgia":"Georgië","Bosnia-Herzegovina":"Bosnië en Herzegovina","Bosnia and Herzegovina":"Bosnië en Herzegovina","Bosnia":"Bosnië en Herzegovina","Bosnia & Herzegovina":"Bosnië en Herzegovina",
 "Israel":"Israël","North Macedonia":"Noord-Macedonië","Slovakia":"Slowakije","Albania":"Albanië","Iceland":"IJsland","Finland":"Finland","Belarus":"Wit-Rusland",
 "Luxembourg":"Luxemburg","Montenegro":"Montenegro","Bulgaria":"Bulgarije","Kazakhstan":"Kazachstan","Armenia":"Armenië","Faroe Islands":"Faeröer","Estonia":"Estland",
 "Azerbaijan":"Azerbeidzjan","Cyprus":"Cyprus","Lithuania":"Litouwen","Latvia":"Letland","Malta":"Malta","Moldova":"Moldavië","Andorra":"Andorra","Gibraltar":"Gibraltar",
 "Liechtenstein":"Liechtenstein","San Marino":"San Marino"}

def nl_odds(path):
    D = json.load(open(path, encoding="utf-8"))
    fx = D["nl"]["fixtures"]
    odds = D.setdefault("odds", {}).setdefault("bet365", {})
    n = miss = 0
    src = f"{HERE}/b365/nl.txt"
    if not os.path.exists(src): print("geen b365/nl.txt"); return
    for line in open(src, encoding="utf-8"):
        p = [x.strip() for x in line.split("|")]
        if len(p) != 6: continue
        d = pdate(p[0]); o = [price(x) for x in p[3:6]]
        h, a = EN.get(p[1]), EN.get(p[2])
        if not d or None in o or not h or not a: print("  overgeslagen (naam/prijs onbekend):", line.strip(), file=sys.stderr); miss += 1; continue
        dd = datetime.date.fromisoformat(d); near = {(dd + datetime.timedelta(days=k)).isoformat() for k in (-1, 0, 1)}
        f = next((f for f in fx if f[0] in near and f[1] == h and f[2] == a), None)
        if not f: print("  geen fixture:", d, h, a, file=sys.stderr); miss += 1; continue
        odds[f"{f[0]}|{f[1]}|{f[2]}"] = o; n += 1
    today = datetime.date.today().isoformat()
    D["odds"]["bet365"] = {k: v for k, v in odds.items() if k[:10] >= today}
    json.dump(D, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("Nations League-quoteringen:", n, "gezet,", miss, "overgeslagen")

# ---------- Europese toernooien: startsterkte uit de nationale competitie ----------
EU_G = {"en1": .30, "es1": .25, "de1": .22, "it1": .22, "fr1": .12, "pt1": .08, "ere": .05, "be1": -.02, "tr1": -.05, "at1": -.10,
        "ch1": -.15, "no1": -.15, "dk1": -.15, "se1": -.28, "pl1": -.28}
# clubs uit competities die we niet volgen: geschatte netto sterkte (log-schaal, 0 = gemiddeld Europees deelnemer)
EU_UNC = {"Shakhtar Donetsk": .15, "AEK Athens": .05, "Olympiacos Piraeus": .12, "Panathinaikos": -.02, "Slavia Prague": .0, "Sparta Prague": .0,
  "Plzen": -.08, "Jablonec": -.35, "Sabah Baku": -.45, "Slovan Bratislava": -.4, "Ararat-Armenia": -.5, "Kairat Almaty": -.4, "Riga": -.45,
  "Kauno Zalgiris": -.5, "Lincoln Red Imps": -.7, "Inter Escaldes": -.9, "Iberia 1999": -.6, "Egnatia": -.4, "Borac Banja Luka": -.45,
  "Omonia": -.25, "Pafos": -.2, "H. Beer Sheva": -.2, "Celje": -.3, "Din. Zagreb": -.05, "Hajduk Split": -.15, "Crvena zvezda": -.05,
  "Ferencvaros": -.1, "Levski Sofia": -.3, "CSKA Sofia": -.3, "Celtic": -.1, "Hearts": -.2, "Torreense": -.35, "OFI Crete": -.3,
  "KuPS": -.35, "Univ. Craiova": -.25}
EU_POOL = ("en1", "es1", "de1", "it1", "fr1", "pt1", "ere", "be1", "tr1", "at1", "ch1", "no1", "dk1", "se1", "pl1")

def eu_domestic():
    """net sterkte (goals/duel, met vorig seizoen als startpunt) per club van alle gevolgde topcompetities: {(code, club): net}"""
    res = {}
    for code in EU_POOL:
        p = None
        for cand in (f"{ARGS.update}/{'main' if code == 'ere' else code}.json" if ARGS.update else None, f"{HERE}/../data/{'main' if code == 'ere' else code}.json", f"{HERE}/data/{'main' if code == 'ere' else code}.json"):
            if cand and os.path.exists(cand): p = cand; break
        if not p: continue
        d = json.load(open(p))
        net, n = {}, {}
        for m in d.get("matches", []):
            for t, gf, ga in ((m[1], m[3], m[4]), (m[2], m[4], m[3])):
                net[t] = net.get(t, 0) + gf - ga; n[t] = n.get(t, 0) + 1
        K = 20
        # vorm: recente duels wegen zwaarder (halfwaardetijd 45 dagen), 40% van de sterkte
        import datetime as _dt
        ref = max((m[0] for m in d.get("matches", [])), default=None)
        fw, fg = {}, {}
        if ref:
            r0 = _dt.date.fromisoformat(ref)
            for m in d["matches"]:
                w = 0.5 ** ((r0 - _dt.date.fromisoformat(m[0])).days / 45.0)
                for t, gf, ga in ((m[1], m[3], m[4]), (m[2], m[4], m[3])):
                    fw[t] = fw.get(t, 0) + w; fg[t] = fg.get(t, 0) + w * (gf - ga)
        for t in d.get("teams", []):
            pv = (d.get("prev") or {}).get(t)
            pn = (pv[1] - pv[2]) / pv[0] if pv and pv[0] else 0
            season = (net.get(t, 0) + K * pn) / (n.get(t, 0) + K)
            form = (fg.get(t, 0) + 3 * season) / (fw.get(t, 0) + 3)
            res[(code, t)] = (0.6 * season + 0.4 * form) / 1.3 * 0.6 + EU_G[code]
    return res

def eu_prior(teams):
    """-> (prev-tabel [duels, gf, ga] per club, mapping clubnaam -> eigen naam, lijst zonder match)"""
    dom = eu_domestic()
    names = list(dom)
    nets, ren, unk = {}, {}, []
    for t in teams:
        best, bs = None, 0
        for k in names:
            sc = sim(t, k[1])
            if sc > bs: best, bs = k, sc
        if t in EU_UNC: nets[t] = EU_UNC[t]
        elif bs >= 0.8: nets[t] = dom[best]; ren[t] = best[1]
        else: nets[t] = -0.5; unk.append(t)
    mean = sum(nets.values()) / len(nets)
    prev = {}
    for t in teams:
        x = nets[t] - mean                       # log-sterkte t.o.v. gemiddelde deelnemer
        a = max(0.55, min(1.7, pow(2.718281828, x / 2)))   # aanval = e^(x/2), verdediging = e^(-x/2)
        dv = max(0.55, min(1.7, pow(2.718281828, -x / 2)))
        A, D = 1 + (a - 1) / 0.8, 1 + (dv - 1) / 0.8      # pagina krimpt 20% richting 1
        prev[t] = [10, round(10 * 1.3 * A, 1), round(10 * 1.3 * D, 1)]
    return prev, ren, unk

def main():
    if ARGS.nl_main:
        nl_odds(ARGS.nl_main); return
    prev_sets = {}
    for c in ("en.1", "en.2", "de.1", "de.2", "es.1", "es.2", "it.1", "it.2", "fr.1", "fr.2", "pt.1", "be.1"):
        pl = of_prev(c)
        if pl: prev_sets[c] = set(prev_table(pl))
    if of_prev("nl.1"): prev_sets["ere"] = set(prev_table(of_prev("nl.1")))
    out = {}
    only = set(ARGS.only.split(",")) if ARGS.only else None
    for code, M in META.items():
        if only and code not in only: continue
        if M.get("of"):
            played, fx = of_load(f"{HERE}/of/{M['of']}.json", M["tz"])
            prevcode = M["of"]
        elif M.get("openliga"):
            played, fx = openliga_load(OPENLIGA)
            prevcode = M.get("prevof")
        else:
            played, fx = fc_load(f"{HERE}/fc/{M['fc']}.txt")
            prevcode = M.get("prevof")
        xp = f"{HERE}/extra/{code}.txt"
        if os.path.exists(xp):
            xpl, _ = fc_load(xp)
            have = {(m[1], m[2]) for m in played}
            for m in xpl:
                if (m[1], m[2]) not in have: played.append(m)
            done = {(m[1], m[2]) for m in played}
            fx = [f for f in fx if (f[1], f[2]) not in done]
        teams = sorted({m[1] for m in played + fx} | {m[2] for m in played + fx})
        EUP = None
        if M.get("eu"):   # Europees toernooi: sterkte uit nationale competitie, clubnamen gelijk aan die in de nationale competitie
            EUP, ren, unk = eu_prior(teams)
            if unk: print(f"  LET OP {code}: geen sterkte-schatting voor {unk} (EU_UNC aanvullen)", file=sys.stderr)
            rn = lambda t: ren.get(t, t)
            played = [[m[0], rn(m[1]), rn(m[2])] + m[3:] for m in played]; fx = [[f[0], rn(f[1]), rn(f[2])] + f[3:] for f in fx]
            EUP = {rn(t): v for t, v in EUP.items()}
            teams = sorted({m[1] for m in played + fx} | {m[2] for m in played + fx})
        old = None
        if ARGS.update and os.path.exists(f"{ARGS.update}/{code}.json"):
            old = json.load(open(f"{ARGS.update}/{code}.json"))
        if old is not None:
            prevm = old.get("prevMatches") or None
            if not prevm and prevbx_load(code):   # nieuw toegevoegd vorig seizoen
                prevm = prevbx_load(code)
                old = dict(old, prev=prev_table(prevm))
            prev = {t: v for t, v in (old.get("prev") or {}).items() if t in teams}
            rel = [t for t in (old.get("rel") or []) if t in teams]
            unknown = [t for t in teams if t not in old.get("teams", [])]
            if unknown: print(f"  LET OP {code}: onbekende teamnamen {unknown} (naam-mapping in NAMES aanvullen)", file=sys.stderr)
        else:
            prevm = of_prev(prevcode) if prevcode else prevbx_load(code)
            prev = {t: v for t, v in prev_table(prevm).items() if t in teams} if prevm else {}
            up = prev_sets.get(M["up"], set()) if M.get("up") else set()
            rel = [t for t in teams if t not in prev and t in up]
        if EUP is not None: prev, rel, prevm = EUP, [], None
        missing = [t for t in teams if t not in prev and t not in rel]
        fx = [f for f in fx if f[0] >= TODAY]
        fx.sort(key=lambda f: (f[0], f[3]))
        ABS = abs_load(code, teams, (old or {}).get("absences"))
        if ABS is None and old is not None and not old.get("noAbs") and old.get("absences"):   # geen nieuwe bron: oude blessures houden
            ABS = [a for a in old["absences"] if a[0] in teams and (a[5] is None or a[5] > TODAY)]
        odds = b365_load(code, fx)
        fx.sort(key=lambda f: (f[0], f[3]))
        if not odds and old is not None:   # geen nieuwe quoteringen: oude houden voor nog te spelen duels
            keep = {f"{f[0]}|{f[1]}|{f[2]}" for f in fx}
            odds = {k: v for k, v in (old.get("odds", {}).get("bet365") or {}).items() if k in keep}
        doc = {
            "code": code, "name": M["name"], "country": M["country"], "updated": TODAY,
            "season": M.get("season", "2026/27"), "teams": teams, "prev": prev, "rel": rel, "noPrev": not prevm and not prev,
            "euPrior": bool(M.get("eu")), "matches": sorted(played), "prevMatches": sorted(prevm or []), "fixtures": fx,
            "absences": ABS if ABS is not None else [], "noAbs": ABS is None,
            "odds": {"bet365": odds, "updated": TODAY if odds else None, "source": M.get("osrc", "bet365"), "label": M.get("olabel", "bet365")},
            "source": (M["src"] if M.get("src") else "openfootball (github.com/openfootball)" if M.get("of") else
                        "openfootball/openligadb" if M.get("openliga") else "fcupdate.nl"),
        }
        out[code] = doc
        s = len(json.dumps(doc, ensure_ascii=False).encode())
        print(f"{code}: {len(teams)} teams, {len(played)} gespeeld, {len(fx)} te spelen, prev {len(prev)}, rel {rel}, zonder historie {missing if prevm else 'alle'}, odds {len(odds)}, {s//1024} KB")
    json.dump(out, open(f"{HERE}/leagues.json", "w"), ensure_ascii=False, separators=(",", ":"))
    if ARGS.out:
        os.makedirs(ARGS.out, exist_ok=True)
        for k, v in out.items():
            json.dump(v, open(f"{ARGS.out}/{k}.json", "w"), ensure_ascii=False, separators=(",", ":"))

if __name__ == "__main__":
    main()
