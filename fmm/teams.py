"""Teamnamen gelijktrekken tussen databronnen."""

TEAM_ALIASES = {
    # Eredivisie
    "pec zwolle":       {"pec zwolle", "fc zwolle", "zwolle"},
    "ajax":             {"ajax", "afc ajax", "ajax amsterdam"},
    "nec":              {"nec", "nec nijmegen"},
    "telstar":          {"telstar", "telstar 1963", "sc telstar", "telstar 1963 velsen"},
    "excelsior":        {"excelsior", "sbv excelsior", "excelsior rotterdam"},
    "cambuur":          {"cambuur", "sc cambuur", "sc cambuur-leeuwarden", "cambuur leeuwarden"},
    "go ahead eagles":  {"go ahead eagles", "go ahead"},
    "willem ii":        {"willem ii", "willem ii tilburg"},
    "psv":              {"psv", "psv eindhoven"},
    "fortuna sittard":  {"fortuna sittard", "fortuna"},
    "az":               {"az", "az alkmaar"},
    "ado den haag":     {"ado den haag", "ado", "den haag"},
    "sparta rotterdam": {"sparta rotterdam", "sparta"},
    "feyenoord":        {"feyenoord", "feyenoord rotterdam"},
    "groningen":        {"groningen", "fc groningen"},
    "fc utrecht":       {"fc utrecht", "utrecht"},
    "heerenveen":       {"heerenveen", "sc heerenveen"},
    "twente":           {"twente", "fc twente", "fc twente '65", "fc twente enschede"},
    # Primeira Liga
    "estoril":          {"estoril", "estoril praia", "gd estoril praia"},
    "famalicao":        {"famalicão", "famalicao", "fc famalicao", "fc famalicão"},
    "maritimo":         {"maritimo", "marítimo", "cs maritimo", "maritimo funchal", "cs marítimo"},
    "casa pia":         {"casa pia", "casa pia ac"},
    "vitoria":          {"vitoria", "vitória", "vitoria sc", "vitória sc", "vitoria guimaraes",
                         "vitória guimarães", "guimaraes"},
    "arouca":           {"arouca", "fc arouca"},
    "estrela":          {"estrela", "estrela amadora", "cf estrela", "cf estrela amadora",
                         "cf estrela da amadora"},
    "sporting":         {"sporting", "sporting cp", "sporting lisbon", "sporting clube de portugal",
                         "sporting lissabon"},
    "porto":            {"porto", "fc porto"},
    "alverca":          {"alverca", "fc alverca"},
    "benfica":          {"benfica", "sl benfica"},
    "viseu":            {"viseu", "academico de viseu", "académico de viseu", "academico viseu",
                         "ac viseu"},
    "moreirense":       {"moreirense", "moreirense fc"},
    "braga":            {"braga", "sc braga", "sporting braga", "sporting clube de braga"},
    "gil vicente":      {"gil vicente", "gil vicente fc"},
    "rio ave":          {"rio ave", "rio ave fc"},
    "santa clara":      {"santa clara", "cd santa clara"},
    "nacional":         {"nacional", "cd nacional", "nacional da madeira", "nacional funchal"},
    # ── Premier League (gevalideerd via check_name_mismatches) ──────────────
    "bournemouth":         {"afc bournemouth", "bournemouth"},
    "arsenal":             {"arsenal", "arsenal fc"},
    "aston villa":         {"aston villa", "aston villa fc"},
    "brentford":           {"brentford", "brentford fc"},
    "chelsea":             {"chelsea", "chelsea fc"},
    "coventry city":       {"coventry city", "coventry city fc"},
    "crystal palace":      {"crystal palace", "crystal palace fc"},
    "everton":             {"everton", "everton fc"},
    "fulham":              {"fulham", "fulham fc"},
    "hull city":           {"hull city", "hull city afc"},
    "ipswich town":        {"ipswich town", "ipswich town fc"},
    "leeds united":        {"leeds united", "leeds united fc"},
    "liverpool":           {"liverpool", "liverpool fc"},
    "manchester city":     {"manchester city", "manchester city fc"},
    "manchester united":   {"manchester united", "manchester united fc"},
    "newcastle united":    {"newcastle united", "newcastle united fc"},
    "nottingham forest":   {"nottingham forest", "nottingham forest fc"},
    "sunderland":          {"sunderland", "sunderland afc"},
    "tottenham hotspur":   {"tottenham hotspur", "tottenham hotspur fc"},
    "brighton":            {"brighton", "brighton & hove albion fc", "brighton and hove albion"},
    # ── Bundesliga ──────────────────────────────────────────────────────────
    "union berlin":        {"1. fc union berlin", "union berlin"},
    "mainz":               {"1. fsv mainz 05", "fsv mainz 05", "mainz"},
    "augsburg":            {"augsburg", "fc augsburg"},
    "sc paderborn":        {"sc paderborn", "sc paderborn 07"},
    "elversberg":          {"elversberg", "sv 07 elversberg"},
    "werder bremen":       {"sv werder bremen", "werder bremen"},
    "bayer leverkusen":    {"bayer 04 leverkusen", "bayer leverkusen"},
    "borussia monchengladbach": {"borussia monchengladbach", "borussia mönchengladbach"},
    "bayern munich":       {"bayern munich", "fc bayern münchen", "fc bayern munchen"},
    "hoffenheim":          {"tsg 1899 hoffenheim", "tsg hoffenheim", "hoffenheim"},
    # ── Serie A ─────────────────────────────────────────────────────────────
    "monza":               {"ac monza", "monza"},
    "fiorentina":          {"acf fiorentina", "fiorentina"},
    "bologna":             {"bologna", "bologna fc 1909"},
    "cagliari":            {"cagliari", "cagliari calcio"},
    "como":                {"como", "como 1907"},
    "frosinone":           {"frosinone", "frosinone calcio"},
    "genoa":               {"genoa", "genoa cfc"},
    "juventus":            {"juventus", "juventus fc"},
    "parma":               {"parma", "parma calcio 1913"},
    "lazio":               {"lazio", "ss lazio"},
    "napoli":              {"napoli", "ssc napoli"},
    "torino":              {"torino", "torino fc"},
    "lecce":               {"lecce", "us lecce"},
    "sassuolo":            {"sassuolo", "us sassuolo calcio"},
    "udinese":             {"udinese", "udinese calcio"},
    "venezia":             {"venezia", "venezia fc"},
    "inter":               {"fc internazionale milano", "inter milan", "inter"},
    # ── La Liga ─────────────────────────────────────────────────────────────
    "alaves":              {"alavés", "alaves", "deportivo alavés", "deportivo alaves"},
    "barcelona":           {"barcelona", "fc barcelona"},
    "getafe":              {"getafe", "getafe cf"},
    "levante":             {"levante", "levante ud"},
    "malaga":              {"málaga", "malaga", "málaga cf", "malaga cf"},
    "deportivo la coruna": {"deportivo la coruña", "deportivo la coruna",
                            "rc deportivo la coruña", "rc deportivo la coruna"},
    "espanyol":            {"espanyol", "rcd espanyol de barcelona", "rcd espanyol"},
    "rayo vallecano":      {"rayo vallecano", "rayo vallecano de madrid"},
    "real betis":          {"real betis", "real betis balompié", "real betis balompie"},
    "real madrid":         {"real madrid", "real madrid cf"},
    "real sociedad":       {"real sociedad", "real sociedad de fútbol", "real sociedad de futbol"},
    "sevilla":             {"sevilla", "sevilla fc"},
    "valencia":            {"valencia", "valencia cf"},
    "villarreal":          {"villarreal", "villarreal cf"},
    "athletic bilbao":     {"athletic bilbao", "athletic club"},
    "atletico madrid":     {"atlético madrid", "atletico madrid", "club atlético de madrid",
                            "club atletico de madrid"},
    "celta vigo":          {"celta vigo", "rc celta de vigo"},
    # ── Ligue 1 ─────────────────────────────────────────────────────────────
    "auxerre":             {"aj auxerre", "auxerre"},
    "as monaco":           {"as monaco", "as monaco fc"},
    "angers":              {"angers", "angers sco"},
    "troyes":              {"es troyes ac", "troyes"},
    "lorient":             {"fc lorient", "lorient"},
    "le havre":            {"le havre", "le havre ac"},
    "lille":               {"lille", "lille osc"},
    "nice":                {"nice", "ogc nice"},
    "lyon":                {"lyon", "olympique lyonnais"},
    "marseille":           {"marseille", "olympique de marseille"},
    "strasbourg":          {"rc strasbourg alsace", "strasbourg"},
    "brest":               {"brest", "stade brestois 29"},
    "toulouse":            {"toulouse", "toulouse fc"},
    "paris saint germain": {"paris saint germain", "paris saint-germain fc", "psg"},
    "lens":                {"rc lens", "racing club de lens", "lens"},
    "rennes":              {"rennes", "stade rennais fc 1901", "stade rennais"},
}

# Omgekeerde index: elke schrijfwijze → canonieke sleutel.
_ALIAS_TO_CANON = {}
for _canon, _variants in TEAM_ALIASES.items():
    for _v in _variants:
        _ALIAS_TO_CANON[_v] = _canon


def canon_team(name):
    """
    Brengt een teamnaam terug naar zijn canonieke sleutel. Onbekende namen
    worden lowercased teruggegeven, zodat vergelijken nooit crasht en een niet-
    gealiaste naam alsnog op zichzelf kan matchen.
    """
    if not name:
        return ""
    nl = name.lower().strip()
    if nl in _ALIAS_TO_CANON:
        return _ALIAS_TO_CANON[nl]
    # ook proberen zonder losse ruis-woorden die vaak verschillen
    return nl
