"""Тематические группы для A1 лексики (deutsche A1 topics)."""
# topic_id -> название на русском
A1_TOPICS = {
    "dom_i_vesci": "Дом и вещи",
    "hobby_i_dosug": "Хобби и досуг",
    "gorod_i_magaziny": "Город и магазины",
    "eda_i_napitki": "Еда и напитки",
    "semya": "Семья",
    "rabota": "Работа",
    "puteshestviya": "Путешествия",
    "ucheba": "Учёба",
    "odezhda": "Одежда",
    "o_sebe": "О себе",
    "strany": "Страны",
    "tsveta": "Цвета",
    "lex_nouns": "Лексика: существительные",
    "lex_function": "Лексика: служебные слова",
    "lex_adj": "Лексика: прилагательные",
    "lex_verbs": "Лексика: глаголы",
    "lex_adv": "Лексика: наречия",
}

# Эвристика: правила для автоматического назначения тем
# Ключ — topic_id, значение — список ключевых слов (lemmas) или POS-фильтры
TOPIC_RULES = [
    # Семантические группы (по леммам)
    ("dom_i_vesci", ["haus", "wohnung", "zimmer", "kueche", "bad", "bett", "tisch", "stuhl", "tuer", "fenster", "schluessel", "lampe", "teppich", "gardine", "spiegel", "schrank", "regal", "sofa", "couch", "decke", "kissen", "handtuch", "seife", "zahnbuerste", "foehn", "waesche", "buegeln", "staubsaugen", "wischen", "putzen", "aufräumen"]),
    ("hobby_i_dosug", ["hobby", "sport", "fussball", "tennis", "schwimmen", "lesen", "musik", "hören", "fernsehen", "kino", "theater", "museum", "park", "spazieren", "radfahren", "joggen", "tanzen", "singen", "malen", "zeichnen", "basteln", "fotografieren", "spielen", "gewinnen", "verlieren", "mannschaft", "verein", "training", "wettkampf"]),
    ("gorod_i_magaziny", ["stadt", "dorf", "strasse", "platz", "bahnhof", "flughafen", "bushaltestelle", "u-bahn", "s-bahn", "strassenbahn", "taxi", "auto", "fahrrad", "motorrad", "roller", "tanken", "parken", "fahren", "laufen", "gehen", "ueberqueren", "ampel", "zebrastreifen", "kaufhaus", "supermarkt", "baeckerei", "metzgerei", "apotheke", "buchhandlung", "blumenladen", "kaufen", "verkaufen", "bezahlen", "kasse", "quittung", "tüte", "einkaufen", "einkaufsliste", "angebot", "preis", "günstig", "teuer", "billig", "rabatt", "aktion"]),
    ("eda_i_napitki", ["essen", "trinken", "frühstück", "mittagessen", "abendessen", "brot", "brötchen", "butter", "käse", "wurst", "schinken", "eier", "milch", "kaffee", "tee", "saft", "wasser", "bier", "wein", "obst", "apfel", "birne", "banane", "orange", "traube", "erdbeere", "gemüse", "tomate", "gurke", "karotte", "kartoffel", "zwiebel", "knoblauch", "salat", "suppe", "nudeln", "reis", "fleisch", "fisch", "huhn", "rind", "schwein", "süss", "sauer", "salzig", "scharf", "lecker", "ekelhaft", "hunger", "durst", "satt", "voll", "kochen", "backen", "braten", "grillen", "dünsten", "schneiden", "schälen", "waschen"]),
    ("semya", ["familie", "mutter", "vater", "eltern", "kind", "kinder", "sohn", "tochter", "bruder", "schwester", "opa", "oma", "grosseltern", "onkel", "tante", "cousin", "cousine", "neffe", "nichte", "mann", "frau", "ehemann", "ehefrau", "partner", "partnerin", "verlobter", "verlobte", "single", "ledig", "verheiratet", "geschieden", "verwitwet", "geburtstag", "hochzeit", "jubiläum", "feiern", "schenken", "besuchen", "anrufen", "schreiben", "post", "brief", "karte", "email", "whatsapp"]),
    ("rabota", ["arbeit", "job", "beruf", "berufe", "arzt", "ärztin", "lehrer", "lehrerin", "polizist", "polizistin", "feuerwehrmann", "krankenschwester", "pfleger", "verkäufer", "verkäuferin", "bäcker", "bäckerin", "metzger", "friseur", "friseurin", "mechaniker", "ingenieur", "architekt", "programmierer", "sekretärin", "manager", "chef", "kollege", "kollegin", "kunde", "kundin", "termin", "meeting", "büro", "fabrik", "krankenhaus", "schule", "universität", "restaurant", "hotel", "gehalts", "lohn", "gehalt", "überstunden", "urlaub", "krank", "krankmelden", "bewerben", "vorstellungsgespräch", "lebenslauf", "zeugnis", "ausbildung", "studium", "praktikum", "nebenjob", "vollzeit", "teilzeit", "schicht", "frühschicht", "spätschicht", "nachtschicht"]),
    ("puteshestviya", ["reisen", "reise", "urlaub", "ferien", "koffer", "tasche", "rucksack", "pass", "visum", "ticket", "flug", "zug", "bus", "schiff", "fähre", "hotel", "hostel", "camping", "zelt", "strand", "meer", "see", "berg", "wanderung", "spaziergang", "sehenswürdigkeit", "museum", "kirche", "schloss", "burg", "park", "zoo", "aquarium", "botanischer", "garten", "stadtführung", "foto", "kamera", "selfie", "souvenir", "postkarte", "brieffreund", "fremdsprache", "verständigen", "verloren", "finden", "karte", "plan", "navigation", "gps", "roaming", "sim-karte", "wlan", "hotspot"]),
    ("ucheba", ["schule", "unterricht", "stunde", "pause", "lehrer", "lehrerin", "schüler", "schülerin", "klasse", "klassenzimmer", "tafel", "kreide", "stift", "kugelschreiber", "bleistift", "radiergummi", "lineal", "heft", "buch", "lehrbuch", "arbeitsheft", "hausaufgabe", "aufgabe", "übung", "test", "prüfung", "note", "zeugnis", "ferien", "semester", "jahr", "klasse", "stufe", "grundschule", "hauptschule", "realschule", "gymnasium", "universität", "hochschule", "studium", "vorlesung", "seminar", "bibliothek", "lesen", "schreiben", "rechnen", "mathe", "deutsch", "englisch", "französisch", "geschichte", "geografie", "biologie", "chemie", "physik", "sport", "kunst", "musik", "religion", "ethik", "informatik", "projekt", "referat", "vortrag", "plakat", "gruppe", "partnerarbeit", "einzelarbeit", "vordruck", "bogen", "zettel", "mappe", "ordner", "register", "klarsichthülle", "loch", "lochen", "abheften", "sortieren"]),
    ("odezhda", ["kleidung", "kleiden", "anziehen", "ausziehen", "hemd", "bluse", "t-shirt", "pullover", "strickjacke", "jacke", "mantel", "weste", "hose", "jeans", "rock", "kleid", "anzug", "krawatte", "schuhe", "stiefel", "sandalen", "turnschuhe", "pantoffeln", "socken", "strümpfe", "unterhose", "bh", "unterwäsche", "pyjama", "bademantel", "handschuhe", "schal", "mütze", "hut", "kappe", "gürtel", "tasche", "rucksack", "koffer", "regenschirm", "regenjacke", "schneehose", "ski", "schneestiefel", "handschuh", "fäustling", "ohrenschützer", "grösse", "klein", "mittel", "gross", "extra", "farbe", "muster", "streifen", "kariert", "blumen", "einfarbig", "bunt", "hell", "dunkel", "neu", "alt", "sauber", "schmutzig", "waschen", "bügeln", "falten", "hängen", "legen"]),
    ("o_sebe", ["ich", "du", "er", "sie", "es", "wir", "ihr", "sie", "mich", "dich", "ihn", "uns", "euch", "mir", "dir", "ihm", "ihr", "mein", "dein", "sein", "ihr", "unser", "euer", "ihr", "name", "vorname", "nachname", "alter", "jahre", "geboren", "geburtstag", "wohnung", "haus", "stadt", "land", "nationalität", "sprache", "sprachen", "deutsch", "englisch", "beruf", "hobby", "interesse", "lieblings", "farbe", "essen", "trinken", "film", "buch", "musik", "band", "sänger", "schauspieler", "serie", "sport", "mannschaft", "verein", "freund", "freundin", "bekannt", "verliebt", "single", "glücklich", "traurig", "müde", "wach", "hungrig", "durstig", "krank", "gesund", "fit", "schlapp", "stark", "schwach", "gross", "klein", "dünn", "dick", "schön", "hässlich", "jung", "alt", "neu", "altmodisch", "modern", "klassisch", "modisch", "teuer", "billig", "günstig"]),
    ("strany", ["deutschland", "österreich", "schweiz", "frankreich", "spanien", "italien", "niederlande", "belgien", "luxemburg", "polen", "tschechien", "slowakei", "ungarn", "rumänien", "bulgarien", "griechenland", "türkei", "russland", "ukraine", "weissrussland", "litauen", "lettland", "estland", "finnland", "schweden", "norwegen", "dänemark", "island", "grossbritannien", "irland", "usa", "kanada", "mexiko", "brasilien", "argentinien", "chile", "kolumbien", "peru", "china", "japan", "korea", "indien", "australien", "neuseeland", "südafrika", "ägypten", "marokko", "tunesien", "algerien", "israel", "palästina", "libanon", "syrien", "irak", "iran", "afghanistan", "pakistan", "thailand", "vietnam", "indonesien", "philippinen", "malaysia", "singapur"]),
    ("tsveta", ["farbe", "farben", "rot", "blau", "grün", "gelb", "orange", "violett", "lila", "rosa", "weiss", "schwarz", "grau", "braun", "beige", "gold", "silber", "kupfer", "bronze", "hell", "dunkel", "bunt", "einfarbig", "gestreift", "kariert", "gepunktet", "blumen", "muster", "design", "stil", "mode", "trend", "klassisch", "modern", "vintage", "retro"]),
    # POS-группы (остальное)
    ("lex_nouns", ["noun"]),
    ("lex_verbs", ["verb"]),
    ("lex_adj", ["adj", "adjective"]),
    ("lex_adv", ["adv", "adverb"]),
    ("lex_function", ["pron", "det", "conj", "prep", "art", "part", "num"]),
]

# Дефолтная тема для слов, не попавших ни под одно правило
DEFAULT_TOPIC = "lex_nouns"