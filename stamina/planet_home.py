"""Тема экзамена A1 «Жильё»: материал на пяти языках. Только данные, правила — planet_exam.py.

Обозначения и устройство — как в planet_food.py: en | de | fr | es | it | ru | uk; {а;б} — равноправные варианты.
"""
from __future__ import annotations

from stamina.planet_family import _rows

#: Слова темы в приказах.
WORDS = _rows("""
house|Build a small house {by;near;next to} the lake.|{Baue;Bau} ein kleines Haus {am See;beim See}.|Construis une petite maison {près du lac;au bord du lac}.|Construye una casa pequeña {cerca del;junto al;al lado del} lago.|Costruisci una {piccola casa;casa piccola} {vicino al;accanto al;sul} lago.|Построй маленький дом у озера.|Побудуй маленький будинок біля озера.
bed|Put the bed in the bedroom.|{Stell;Stelle} das Bett {ins;in das} Schlafzimmer.|Mets le lit dans la chambre.|Pon la cama en {el dormitorio;la habitación}.|Metti il letto {in camera;nella camera;in camera da letto;nella camera da letto}.|Поставь кровать в спальню.|Постав ліжко в спальню.
window|{Open the window, please;Please open the window}.|{Öffne bitte das Fenster;Mach bitte das Fenster auf;Öffne das Fenster, bitte}.|Ouvre la fenêtre, s'il te plaît.|Abre la ventana, por favor.|Apri la finestra, per favore.|Открой окно, пожалуйста.|Відчини вікно, будь ласка.
door|{Close;Shut} the door.|{Schließ die Tür;Schließe die Tür;Mach die Tür zu}.|Ferme la porte.|Cierra la puerta.|Chiudi la porta.|Закрой дверь.|Зачини двері.
lamp|{Turn on the light in the kitchen;Turn the light on in the kitchen;Switch on the light in the kitchen}.|{Mach das Licht in der Küche an;Mach in der Küche das Licht an;Schalte das Licht in der Küche ein;Schalte das Licht in der Küche an}.|Allume la lumière dans la cuisine.|Enciende la luz {de;en} la cocina.|Accendi la luce {in;nella} cucina.|Включи свет на кухне.|Увімкни світло на кухні.
chair|Bring four chairs {to;into} the living room.|{Bring;Bringe} vier Stühle {ins;in das} Wohnzimmer.|Apporte quatre chaises {dans le;au} salon.|{Lleva;Trae} cuatro sillas {al salón;a la sala}.|Porta quattro sedie {in soggiorno;nel soggiorno;in salotto;nel salotto}.|Принеси четыре стула в гостиную.|Принеси чотири стільці до вітальні.
bath|{Clean;Wash} the bathroom.|{Putz das Bad;Putze das Bad;Putz das Badezimmer;Putze das Badezimmer;Mach das Bad sauber}.|Nettoie la salle de {bains;bain}.|Limpia el {baño;cuarto de baño}.|Pulisci il bagno.|Вымой ванную комнату.|Помий ванну кімнату.
key|Give me the {key;keys} {to;for} the {flat;apartment}.|{Gib mir den Schlüssel für die Wohnung;Gib mir den Schlüssel zur Wohnung;Gib mir den Wohnungsschlüssel}.|Donne-moi {la clé;les clés} de l'appartement.|Dame {la llave;las llaves} del {piso;apartamento}.|Dammi {la chiave;le chiavi} dell'appartamento.|Дай мне ключ от квартиры.|Дай мені ключ від квартири.
garden|Water the flowers in the garden.|{Gieß;Gieße} die Blumen im Garten.|Arrose les fleurs {dans le;du} jardin.|Riega las flores {del;en el} jardín.|Annaffia i fiori {nel;del} giardino.|Полей цветы в саду.|Полий квіти в саду.
sofa|Put the sofa {next to;near;by} the window.|{Stell;Stelle} das Sofa {neben das;ans;an das} Fenster.|Mets le canapé {à côté;près} de la fenêtre.|Pon el sofá {al lado de;junto a;cerca de} la ventana.|Metti il divano {accanto;vicino} alla finestra.|Поставь диван рядом с окном.|Постав диван поруч із вікном.
table|Take the old table to the garage.|{Bring;Bringe} den alten Tisch in die Garage.|{Porte;Apporte;Mets} la vieille table {dans le;au} garage.|Lleva la {mesa vieja;vieja mesa} al garaje.|Porta il {vecchio tavolo;tavolo vecchio} {in;nel} garage.|Отнеси старый стол в гараж.|Віднеси старий стіл у гараж.
tree|Plant a tree in front of the house.|{Pflanz;Pflanze} einen Baum vor {dem;das} Haus.|Plante un arbre devant la maison.|Planta un árbol delante de la casa.|Pianta un albero davanti {alla;a} casa.|Посади дерево перед домом.|Посади дерево перед будинком.
""")

#: Правило темы: «есть, имеется», где что стоит, «нет чего-то», «нельзя».
RULE = _rows("""
house|We live in a small {flat;apartment}.|Wir {wohnen;leben} in einer kleinen Wohnung.|{Nous habitons;On habite;Nous vivons} dans un petit appartement.|{;Nosotros} vivimos en un {piso;apartamento} pequeño.|{;Noi} {abitiamo;viviamo} in un {piccolo appartamento;appartamento piccolo}.|Мы живём в маленькой квартире.|Ми живемо в маленькій квартирі.
tree|{There is a park near the house;There is a park next to the house;Near the house there is a park}.|{Neben dem Haus ist ein Park;Neben dem Haus gibt es einen Park;Es gibt einen Park neben dem Haus;Beim Haus ist ein Park}.|{Il y a un parc près de la maison;Il y a un parc à côté de la maison;Près de la maison, il y a un parc}.|{Hay un parque cerca de la casa;Cerca de la casa hay un parque;Hay un parque al lado de la casa;Al lado de la casa hay un parque}.|{C'è un parco vicino alla casa;Vicino alla casa c'è un parco;C'è un parco accanto alla casa;Accanto alla casa c'è un parco;C'è un parco vicino a casa}.|Рядом с домом есть парк.|Поруч із будинком є парк.
chair|{There are two chairs in the room;In the room there are two chairs}.|{Im Zimmer sind zwei Stühle;Im Zimmer gibt es zwei Stühle;Es gibt zwei Stühle im Zimmer;Es sind zwei Stühle im Zimmer;Im Zimmer stehen zwei Stühle}.|{Il y a deux chaises dans la chambre;Il y a deux chaises dans la pièce;Dans la chambre, il y a deux chaises}.|{Hay dos sillas en la habitación;En la habitación hay dos sillas}.|{Ci sono due sedie nella stanza;Nella stanza ci sono due sedie;Ci sono due sedie nella camera;Nella camera ci sono due sedie}.|В комнате два стула.|У кімнаті два стільці.
table|The table is in the kitchen.|Der Tisch {steht;ist} in der Küche.|La table est dans la cuisine.|La mesa está en la cocina.|Il tavolo è {in;nella} cucina.|Стол стоит на кухне.|Стіл стоїть на кухні.
cat|The cat is under the bed.|Die Katze {ist;liegt;sitzt} unter dem Bett.|{Le chat;La chatte} est sous le lit.|{El gato;La gata} está {debajo de;bajo} la cama.|{Il gatto;La gatta} è sotto il letto.|Кошка под кроватью.|Кішка під ліжком.
coin|The rent is very {high;expensive}.|Die Miete ist sehr {hoch;teuer}.|Le loyer est très {cher;élevé}.|El alquiler es muy {caro;alto}.|L'affitto è molto {caro;alto}.|Аренда очень дорогая.|Оренда дуже дорога.
garden|{We do not have a garden;We have no garden}.|Wir haben keinen Garten.|{Nous n'avons pas;On n'a pas} de jardin.|{;Nosotros} no tenemos jardín.|{;Noi} non abbiamo {un ;il ;}giardino.|У нас нет сада.|У нас немає саду.
sofa|My room is {big;large} and beautiful.|Mein Zimmer ist groß und schön.|Ma chambre est grande et belle.|Mi habitación es grande y {bonita;hermosa}.|La mia {stanza;camera} è grande e bella.|Моя комната большая и красивая.|Моя кімната велика й гарна.
key|The keys are on the table.|Die Schlüssel {sind;liegen} auf dem Tisch.|Les clés sont sur la table.|Las llaves están {en;sobre} la mesa.|Le chiavi sono {sul tavolo;sulla tavola}.|Ключи на столе.|Ключі на столі.
paper|{You cannot smoke here;You can't smoke here;You must not smoke here}.|{Hier darf man nicht rauchen;Man darf hier nicht rauchen;Sie dürfen hier nicht rauchen}.|{On ne peut pas fumer ici;Ici, on ne peut pas fumer;Il ne faut pas fumer ici}.|{No se puede fumar aquí;Aquí no se puede fumar}.|{Qui non si può fumare;Non si può fumare qui}.|Здесь нельзя курить.|Тут не можна курити.
lamp|The lamp does not work.|Die Lampe {funktioniert nicht;geht nicht;ist kaputt}.|La lampe ne {marche;fonctionne} pas.|La lámpara no funciona.|La lampada non funziona.|Лампа не работает.|Лампа не працює.
door|I am looking for {a flat;an apartment}.|Ich suche eine Wohnung.|Je cherche un appartement.|{Busco;Estoy buscando} un {piso;apartamento}.|{Cerco;Sto cercando} un appartamento.|Я ищу квартиру.|Я шукаю квартиру.
""")

KEYS = ("home", "rooms", "near", "with", "favourite", "furniture", "rent")
NUMBER = "postcode"
THING = {"home": "house", "rooms": "door", "near": "tree", "with": "woman", "favourite": "window", "furniture": "bed", "rent": "coin", "postcode": "paper"}

LABEL = {
    "home": ("Home", "Wohnt in", "Logement", "Vivienda", "Casa", "Жильё", "Житло"),
    "rooms": ("Rooms", "Zimmer", "Pièces", "Habitaciones", "Stanze", "Комнат", "Кімнат"),
    "near": ("Nearby", "In der Nähe", "À côté", "Cerca", "Vicino", "Рядом", "Поруч"),
    "with": ("Lives with", "Wohnt mit", "Habite avec", "Vive con", "Abita con", "Живёт", "Живе"),
    "favourite": ("Favourite room", "Lieblingszimmer", "Pièce préférée", "Habitación favorita", "Stanza preferita", "Любимая комната", "Улюблена кімната"),
    "furniture": ("In the room", "Im Zimmer", "Dans la chambre", "En la habitación", "Nella camera", "В комнате", "У кімнаті"),
    "rent": ("Rent", "Miete", "Loyer", "Alquiler", "Affitto", "Аренда", "Оренда"),
    "postcode": ("Postcode", "Postleitzahl", "Code postal", "Código postal", "Codice postale", "Индекс", "Індекс"),
    "name": ("Name", "Name", "Prénom", "Nombre", "Nome", "Имя", "Ім'я"),
    "when": ("Moves in on", "Einzug", "Emménage", "Se muda el", "Trasloco", "День переезда", "День переїзду"),
}

#: Карточки: fact — что видит пилот, say — что он отвечает, form — бланк, need — что должно прозвучать в рассказе.
CARDS = {
    "iryna": {
        "who": "woman", "postcode": "28046", "name": "Iryna",
        "fact": {
            "home": ("a small flat", "kleine Wohnung", "un petit appartement", "un piso pequeño", "un piccolo appartamento", "маленькая квартира", "маленька квартира"),
            "rooms": ("three", "drei", "trois", "tres", "tre", "три", "три"),
            "near": ("a park", "ein Park", "un parc", "un parque", "un parco", "парк", "парк"),
            "with": ("parents", "Eltern", "ses parents", "sus padres", "i genitori", "с родителями", "з батьками"),
            "favourite": ("the kitchen", "die Küche", "la cuisine", "la cocina", "la cucina", "кухня", "кухня"),
            "furniture": ("a bed and a table", "ein Bett, ein Tisch", "un lit et une table", "una cama y una mesa", "un letto e un tavolo", "кровать и стол", "ліжко і стіл"),
            "rent": ("700 €", "700 €", "700 €", "700 €", "700 €", "700 €", "700 €"),
            "when": ("Monday", "Montag", "lundi", "lunes", "lunedì", "понедельник", "понеділок"),
        },
        "say": {
            "home": ("I live in a small {flat;apartment}", "Ich {wohne;lebe} in einer kleinen Wohnung", "{J'habite;Je vis} dans un petit appartement", "{;Yo} vivo en un {piso;apartamento} pequeño",
                     "{Abito;Vivo} in un {piccolo appartamento;appartamento piccolo}"),
            "rooms": ("{I have;We have;There are;My flat has} three rooms", "{Ich habe drei Zimmer;Wir haben drei Zimmer;Es gibt drei Zimmer;Meine Wohnung hat drei Zimmer}", "{J'ai;Nous avons;Il y a;Mon appartement a} trois pièces",
                      "{Tengo;Tenemos;Hay;Mi piso tiene} tres habitaciones", "{Ho;Abbiamo;Ci sono;Il mio appartamento ha} tre stanze"),
            "near": ("There is a park{; near my home; near my house; near my flat; nearby}", "{Es gibt einen Park;Es gibt einen Park in der Nähe;In der Nähe ist ein Park;In der Nähe gibt es einen Park;Da ist ein Park}", "Il y a un parc{; près de chez moi}",
                     "Hay un parque{; cerca; cerca de mi casa}", "C'è un parco{; vicino a casa mia}"),
            "with": ("I live with my parents", "Ich {wohne;lebe} {mit meinen Eltern;bei meinen Eltern;mit meinen Eltern zusammen}", "{J'habite;Je vis} avec mes parents", "{;Yo} vivo con mis padres", "{Abito;Vivo} con i miei genitori"),
            "favourite": ("{My favourite room is;My favorite room is;It is;I like} the kitchen", "{Mein Lieblingszimmer ist die Küche;Das ist die Küche;Ich mag die Küche}", "{Ma pièce préférée est;C'est;J'aime} la cuisine",
                          "{Mi habitación favorita es;Es;Me gusta} la cocina", "{La mia stanza preferita è;È;Mi piace} la cucina"),
            "furniture": ("{There is;I have;There are} a bed and a table{; in my room}", "{Es gibt ein Bett und einen Tisch;Ich habe ein Bett und einen Tisch;In meinem Zimmer sind ein Bett und ein Tisch;Da sind ein Bett und ein Tisch;In meinem Zimmer gibt es ein Bett und einen Tisch}",
                          "{Il y a;J'ai} un lit et une table{; dans ma chambre}", "{Hay;Tengo} una cama y una mesa{; en mi habitación}", "{Ci sono;C'è;Ho} un letto e un tavolo{; nella mia camera}"),
            "rent": ("{The rent is;It is;I pay;We pay;It costs} {700;seven hundred} euros{; a month; per month}", "{Die Miete ist;Ich zahle;Ich bezahle;Wir zahlen;Die Miete kostet;Sie kostet} {700;siebenhundert} Euro{; im Monat; pro Monat}",
                     "{Le loyer est de;Je paie;Nous payons;C'est;Le loyer coûte} {700;sept cents} euros{; par mois}", "{El alquiler es de;El alquiler son;Pago;Pagamos;Son;El alquiler cuesta} {700;setecientos} euros{; al mes}",
                     "{L'affitto è di;L'affitto è;Pago;Paghiamo;Sono;L'affitto costa} {700;settecento} euro{; al mese}"),
        },
        "form": {"home": ("{flat;a flat;apartment;a small flat}", "{Wohnung;eine Wohnung;kleine Wohnung}", "{appartement;un appartement;un petit appartement}", "{piso;un piso;apartamento;un piso pequeño}", "{appartamento;un appartamento;un piccolo appartamento}"),
                 "rooms": ("{3;three rooms}", "{3;drei Zimmer}", "{3;trois pièces}", "{3;tres habitaciones}", "{3;tre stanze}"),
                 "when": ("{Monday;on Monday}", "{Montag;am Montag}", "{lundi;le lundi}", "{lunes;el lunes}", "{lunedì;il lunedì}")},
        "need": {"home": ("flat;apartment", "wohnung", "appartement", "piso;apartamento", "appartamento"), "rooms": ("three;3", "drei;3", "trois;3", "tres;3", "tre;3"), "near": ("park", "park", "parc", "parque", "parco"),
                 "with": ("parents", "eltern", "parents", "padres", "genitori"), "favourite": ("kitchen", "kuche", "cuisine", "cocina", "cucina"),
                 "furniture": ("bed+table", "bett+tisch", "lit+table", "cama+mesa", "letto+tavolo"), "rent": ("700;seven hundred", "700;siebenhundert", "700;sept cents", "700;setecientos", "700;settecento")},
    },
    "marco": {
        "who": "man", "postcode": "79350", "name": "Marco",
        "fact": {
            "home": ("a big house", "großes Haus", "une grande maison", "una casa grande", "una grande casa", "большой дом", "великий будинок"),
            "rooms": ("five", "fünf", "cinq", "cinco", "cinque", "пять", "п'ять"),
            "near": ("a school", "eine Schule", "une école", "una escuela", "una scuola", "школа", "школа"),
            "with": ("his wife", "seine Frau", "sa femme", "su mujer", "sua moglie", "с женой", "з дружиною"),
            "favourite": ("the living room", "das Wohnzimmer", "le salon", "el salón", "il soggiorno", "гостиная", "вітальня"),
            "furniture": ("a sofa and a lamp", "ein Sofa, eine Lampe", "un canapé et une lampe", "un sofá y una lámpara", "un divano e una lampada", "диван и лампа", "диван і лампа"),
            "rent": ("900 €", "900 €", "900 €", "900 €", "900 €", "900 €", "900 €"),
            "when": ("Friday", "Freitag", "vendredi", "viernes", "venerdì", "пятница", "п'ятниця"),
        },
        "say": {
            "home": ("I live in a {big;large} house", "Ich {wohne;lebe} in einem großen Haus", "{J'habite;Je vis} dans une grande maison", "{;Yo} vivo en una {casa grande;gran casa}", "{Abito;Vivo} in una {grande casa;casa grande}"),
            "rooms": ("{I have;We have;There are;My house has} five rooms", "{Ich habe fünf Zimmer;Wir haben fünf Zimmer;Es gibt fünf Zimmer;Mein Haus hat fünf Zimmer}", "{J'ai;Nous avons;Il y a;Ma maison a} cinq pièces",
                      "{Tengo;Tenemos;Hay;Mi casa tiene} cinco habitaciones", "{Ho;Abbiamo;Ci sono;La mia casa ha} cinque stanze"),
            "near": ("There is a school{; near my home; near my house; nearby}", "{Es gibt eine Schule;Es gibt eine Schule in der Nähe;In der Nähe ist eine Schule;In der Nähe gibt es eine Schule;Da ist eine Schule}", "Il y a une école{; près de chez moi}",
                     "Hay {una escuela;un colegio}{; cerca; cerca de mi casa}", "C'è una scuola{; vicino a casa mia}"),
            "with": ("I live with my wife", "Ich {wohne;lebe} {mit meiner Frau;mit meiner Frau zusammen}", "{J'habite;Je vis} avec ma femme", "{;Yo} vivo con mi {mujer;esposa}", "{Abito;Vivo} con mia moglie"),
            "favourite": ("{My favourite room is;My favorite room is;It is;I like} the living room", "{Mein Lieblingszimmer ist das Wohnzimmer;Das ist das Wohnzimmer;Ich mag das Wohnzimmer}", "{Ma pièce préférée est;C'est;J'aime} le salon",
                          "{Mi habitación favorita es;Es;Me gusta} {el salón;la sala}", "{La mia stanza preferita è;È;Mi piace} il {soggiorno;salotto}"),
            "furniture": ("{There is;I have;There are} a sofa and a lamp{; in my room}", "{Es gibt ein Sofa und eine Lampe;Ich habe ein Sofa und eine Lampe;In meinem Zimmer sind ein Sofa und eine Lampe;Da sind ein Sofa und eine Lampe;In meinem Zimmer gibt es ein Sofa und eine Lampe}",
                          "{Il y a;J'ai} un canapé et une lampe{; dans ma chambre}", "{Hay;Tengo} un sofá y una lámpara{; en mi habitación}", "{Ci sono;C'è;Ho} un divano e una lampada{; nella mia camera}"),
            "rent": ("{The rent is;It is;I pay;We pay;It costs} {900;nine hundred} euros{; a month; per month}", "{Die Miete ist;Ich zahle;Ich bezahle;Wir zahlen;Die Miete kostet;Sie kostet} {900;neunhundert} Euro{; im Monat; pro Monat}",
                     "{Le loyer est de;Je paie;Nous payons;C'est;Le loyer coûte} {900;neuf cents} euros{; par mois}", "{El alquiler es de;El alquiler son;Pago;Pagamos;Son;El alquiler cuesta} {900;novecientos} euros{; al mes}",
                     "{L'affitto è di;L'affitto è;Pago;Paghiamo;Sono;L'affitto costa} {900;novecento} euro{; al mese}"),
        },
        "form": {"home": ("{house;a house;a big house}", "{Haus;ein Haus;großes Haus}", "{maison;une maison;une grande maison}", "{casa;una casa;una casa grande}", "{casa;una casa;una grande casa}"),
                 "rooms": ("{5;five rooms}", "{5;fünf Zimmer}", "{5;cinq pièces}", "{5;cinco habitaciones}", "{5;cinque stanze}"),
                 "when": ("{Friday;on Friday}", "{Freitag;am Freitag}", "{vendredi;le vendredi}", "{viernes;el viernes}", "{venerdì;il venerdì}")},
        "need": {"home": ("house", "haus", "maison", "casa", "casa"), "rooms": ("five;5", "funf;5", "cinq;5", "cinco;5", "cinque;5"), "near": ("school", "schule", "ecole", "escuela;colegio", "scuola"),
                 "with": ("wife", "frau", "femme", "mujer;esposa", "moglie"), "favourite": ("living room", "wohnzimmer", "salon", "salon;sala", "soggiorno;salotto"),
                 "furniture": ("sofa+lamp", "sofa+lampe", "canape+lampe", "sofa+lampara", "divano+lampada"), "rent": ("900;nine hundred", "900;neunhundert", "900;neuf cents", "900;novecientos", "900;novecento")},
    },
}

QUESTIONS = {
    "home": ("Do you live in {a flat or a house;a flat or in a house;a house or a flat;an apartment or a house}?", "{Wohnen Sie;Wohnst du} in {einer Wohnung oder in einem Haus;einem Haus oder in einer Wohnung}?",
             "{Vous habitez;Habitez-vous;Est-ce que vous habitez;Tu habites} dans un appartement ou {dans ;}une maison?", "¿{Vive;Vive usted;Vives} en un {piso;apartamento} o en una casa?", "{Abita;Vive;Abiti;Vivi} in un appartamento o in una casa?"),
    "rooms": ("How many rooms {do you have;are there;does your flat have;does the flat have}?", "Wie viele Zimmer {haben Sie;hast du;gibt es;hat die Wohnung;hat Ihre Wohnung}?",
              "{Combien de pièces avez-vous;Vous avez combien de pièces;Combien de pièces y a-t-il;Il y a combien de pièces;Tu as combien de pièces}?", "¿Cuántas habitaciones {tiene;tienes;hay;tiene el piso;tiene su casa}?", "Quante stanze {ha;hai;ci sono;ha l'appartamento}?"),
    "near": ("What is {near;next to} your {home;house;flat}?", "Was {ist;gibt es} in der Nähe?", "Qu'est-ce qu'il y a près de chez {vous;toi}?", "¿Qué hay cerca{ de su casa; de tu casa;}?", "Che cosa c'è vicino a casa {Sua;tua}?"),
    "with": ("Who do you live with?", "Mit wem {wohnen Sie;wohnst du;leben Sie}?", "{Avec qui habitez-vous;Vous habitez avec qui;Avec qui est-ce que vous habitez;Tu habites avec qui;Avec qui vivez-vous}?", "¿Con quién {vive;vive usted;vives}?", "Con chi {abita;vive;abiti;vivi}?"),
    "favourite": ("What is your {favourite;favorite} room?", "Was ist {Ihr;dein} Lieblingszimmer?", "Quelle est {votre;ta} pièce préférée?", "¿Cuál es {su;tu} habitación favorita?", "Qual è la {Sua;tua} stanza preferita?"),
    "furniture": ("What is {there ;}in your room?", "Was ist in {Ihrem;deinem} Zimmer?", "Qu'est-ce qu'il y a dans {votre;ta} chambre?", "¿Qué hay en {su;tu} habitación?", "Che cosa c'è nella {Sua;tua} camera?"),
    "rent": ("How much is the rent?", "{Wie hoch ist die Miete;Was kostet die Miete;Wie viel kostet die Miete;Wie viel ist die Miete}?", "{Combien coûte le loyer;Le loyer coûte combien;Le loyer est de combien;Quel est le loyer;C'est combien, le loyer}?",
             "¿Cuánto {cuesta;es} el alquiler?", "{Quanto costa l'affitto;Quant'è l'affitto;Quanto è l'affitto}?"),
    "postcode": ("What is your postcode?", "Wie ist Ihre Postleitzahl?", "Quel est votre code postal?", "¿Cuál es su código postal?", "Qual è il Suo codice postale?"),
    "balcony": ("{Is there;Does the flat have;Do you have} a balcony?", "{Gibt es einen Balkon;Hat die Wohnung einen Balkon;Haben Sie einen Balkon}?", "{Il y a;Est-ce qu'il y a;Y a-t-il} un balcon?", "¿{Hay;Tiene;El piso tiene} {;un }balcón?", "{C'è;Ha} {un;il} balcone?"),
    "visit": ("When can I see the {flat;apartment}?", "Wann kann ich die Wohnung {sehen;ansehen;besichtigen}?", "{Quand est-ce que je peux;Quand puis-je} {voir;visiter} l'appartement?", "¿Cuándo puedo {ver;visitar} el {piso;apartamento}?", "Quando posso {vedere;visitare} l'appartamento?"),
    "key": ("Where {is the key;are the keys}?", "Wo {ist der Schlüssel;sind die Schlüssel}?", "Où {est la clé;sont les clés}?", "¿Dónde {está la llave;están las llaves}?", "{Dov'è la chiave;Dove sono le chiavi}?"),
}
ASK = {
    "rooms": ("Ask how many rooms there are.", "Fragen Sie nach der Zahl der Zimmer.", "Demandez combien de pièces il y a.", "Pregunte cuántas habitaciones hay.", "Chiedete quante stanze ci sono.", "Спросите, сколько в квартире комнат.", "Спитайте, скільки у квартирі кімнат."),
    "with": ("Ask who the person lives with.", "Fragen Sie, mit wem er wohnt.", "Demandez avec qui il habite.", "Pregunte con quién vive.", "Chiedete con chi abita.", "Спросите, с кем собеседник живёт.", "Спитайте, з ким співрозмовник живе."),
    "rent": ("Ask about the rent.", "Fragen Sie nach der Miete.", "Demandez le prix du loyer.", "Pregunte por el alquiler.", "Chiedete il prezzo dell'affitto.", "Спросите, сколько стоит аренда.", "Спитайте, скільки коштує оренда."),
    "balcony": ("Ask if there is a balcony.", "Fragen Sie nach einem Balkon.", "Demandez s'il y a un balcon.", "Pregunte si hay balcón.", "Chiedete se c'è un balcone.", "Спросите, есть ли балкон.", "Спитайте, чи є балкон."),
    "visit": ("Ask when you can see the flat.", "Fragen Sie nach einem Termin: Wohnung ansehen.", "Demandez quand vous pouvez voir l'appartement.", "Pregunte cuándo puede ver el piso.", "Chiedete quando potete vedere l'appartamento.",
              "Спросите, когда можно посмотреть квартиру.", "Спитайте, коли можна подивитися квартиру."),
    "key": ("Ask where the key is.", "Fragen Sie, wo der Schlüssel ist.", "Demandez où est la clé.", "Pregunte dónde está la llave.", "Chiedete dov'è la chiave.", "Спросите, где ключ.", "Спитайте, де ключ."),
}
ASK_THING = {"rooms": "door", "with": "man", "rent": "coin", "balcony": "window", "visit": "house", "key": "key"}

#: Сценки: (что появится, реплика собеседника, что сделать, что сказать).
SCENES = {
    "viewing": [
        ("door", ("Good afternoon. Can I help you?", "Guten Tag. Kann ich Ihnen helfen?", "Bonjour. Je peux vous aider?", "Buenas tardes. ¿Puedo ayudarle?", "Buongiorno. Posso aiutarLa?"),
         ("Say hello and say you are looking for a flat.", "Grüßen Sie: Sie suchen eine Wohnung.", "Saluez : vous cherchez un appartement.", "Salude y diga que busca un piso.", "Salutate: cercate un appartamento.",
          "Поздоровайтесь и скажите, что ищете квартиру.", "Привітайтеся й скажіть, що шукаєте квартиру."),
         ("{Hello;Good afternoon;Hi}. I am looking for {a flat;an apartment}.", "{Guten Tag;Hallo}. Ich suche eine Wohnung.", "Bonjour. Je cherche un appartement.", "{Buenas tardes;Hola;Buenos días}. {Busco;Estoy buscando} un {piso;apartamento}.",
          "{Buongiorno;Salve}. {Cerco;Sto cercando} un appartamento.")),
        ("house", ("I have a very nice flat for you.", "Ich habe eine sehr schöne Wohnung für Sie.", "J'ai un très bel appartement pour vous.", "Tengo un piso muy bonito para usted.", "Ho un appartamento molto bello per Lei."),
         ("Ask how many rooms there are.", "Fragen Sie nach der Zahl der Zimmer.", "Demandez combien de pièces il y a.", "Pregunte cuántas habitaciones hay.", "Chiedete quante stanze ci sono.", "Спросите, сколько в ней комнат.", "Спитайте, скільки в ній кімнат."),
         ("How many rooms {are there;does it have;does the flat have}?", "Wie viele Zimmer {gibt es;hat sie;hat die Wohnung}?", "{Il y a combien de pièces;Combien de pièces y a-t-il;Combien de pièces est-ce qu'il y a;Il a combien de pièces}?",
          "¿Cuántas habitaciones {hay;tiene;tiene el piso}?", "Quante stanze {ci sono;ha;ha l'appartamento}?")),
        ("coin", ("Three rooms and a kitchen.", "Drei Zimmer und eine Küche.", "Trois pièces et une cuisine.", "Tres habitaciones y una cocina.", "Tre stanze e una cucina."),
         ("Ask how much the rent is.", "Fragen Sie nach der Miete.", "Demandez le prix du loyer.", "Pregunte cuánto cuesta el alquiler.", "Chiedete quanto costa l'affitto.", "Спросите, сколько стоит аренда.", "Спитайте, скільки коштує оренда."),
         ("How much is {the rent;it}?", "{Wie hoch ist die Miete;Was kostet die Miete;Wie viel kostet die Miete;Was kostet die Wohnung;Was kostet sie}?", "{Combien coûte le loyer;Le loyer coûte combien;Quel est le loyer;Le loyer est de combien;C'est combien}?",
          "¿Cuánto {cuesta el alquiler;es el alquiler;cuesta}?", "{Quanto costa l'affitto;Quant'è l'affitto;Quanto costa}?")),
        ("sofa", ("Eight hundred euros. This is the living room.", "Achthundert Euro. Das ist das Wohnzimmer.", "Huit cents euros. Voici le salon.", "Ochocientos euros. Este es el salón.", "Ottocento euro. Questo è il soggiorno."),
         ("Say you like the flat.", "Sagen Sie, dass Ihnen die Wohnung gefällt.", "Dites que l'appartement vous plaît.", "Diga que le gusta el piso.", "Dite che l'appartamento vi piace.", "Скажите, что квартира вам нравится.", "Скажіть, що квартира вам подобається."),
         ("I like {the flat;the apartment;it}.", "{Die Wohnung gefällt mir;Die Wohnung gefällt mir gut;Ich mag die Wohnung;Mir gefällt die Wohnung}.", "{L'appartement me plaît;J'aime l'appartement;J'aime cet appartement;J'aime bien l'appartement}.",
          "Me gusta {;mucho }{el;este} {piso;apartamento}.", "{Mi piace;Mi piace molto} {l'appartamento;questo appartamento}.")),
        ("dog", ("Do you have a dog or a cat?", "Haben Sie einen Hund oder eine Katze?", "Vous avez un chien ou un chat?", "¿Tiene perro o gato?", "Ha un cane o un gatto?"),
         ("Say no, you have no animals.", "Verneinen Sie: keine Tiere.", "Dites non : vous n'avez pas d'animaux.", "Diga que no tiene animales.", "Dite di no: non avete animali.", "Скажите «нет»: животных у вас нет.", "Скажіть «ні»: тварин у вас немає."),
         ("No, I {do not have any;do not have;have no} {animals;pets}.", "Nein, ich habe keine {Tiere;Haustiere}.", "Non, je n'ai pas d'{animaux;animal}.", "No, no tengo {animales;mascotas}.", "No, non ho animali{; domestici}.")),
        ("key", ("Very good. When do you want to move in?", "Sehr gut. Wann möchten Sie einziehen?", "Très bien. Quand voulez-vous emménager?", "Muy bien. ¿Cuándo quiere mudarse?", "Molto bene. Quando vuole venire ad abitare qui?"),
         ("Say: on Monday, and thank him.", "Sagen Sie: am Montag. Bedanken Sie sich.", "Dites : lundi, et remerciez.", "Diga que el lunes y dé las gracias.", "Dite lunedì e ringraziate.", "Скажите «в понедельник» и поблагодарите.", "Скажіть «у понеділок» і подякуйте."),
         ("On Monday. {Thank you;Thank you very much;Thanks}.", "Am Montag. {Danke;Vielen Dank;Danke schön}.", "Lundi. Merci{; beaucoup}.", "El lunes. {Gracias;Muchas gracias}.", "Lunedì. Grazie{; mille}.")),
    ],
    "neighbour": [
        ("woman", ("Good evening. Who are you?", "Guten Abend. Wer sind Sie?", "Bonsoir. Qui êtes-vous?", "Buenas noches. ¿Quién es usted?", "Buonasera. Chi è Lei?"),
         ("Say good evening: you are the new neighbour.", "Grüßen Sie: Sie sind neu im Haus, der Nachbar.", "Saluez : vous êtes le nouveau voisin.", "Salude: usted es el nuevo vecino.", "Salutate: siete il nuovo vicino.",
          "Поздоровайтесь: вы новый сосед или соседка.", "Привітайтеся: ви новий сусід або сусідка."),
         ("{Good evening;Hello;Hi}. I am {your;the} new {neighbour;neighbor}.", "{Guten Abend;Hallo;Guten Tag}. Ich bin {der neue Nachbar;die neue Nachbarin;Ihr neuer Nachbar;Ihre neue Nachbarin}.",
          "{Bonsoir;Bonjour}. Je suis {le nouveau voisin;la nouvelle voisine;votre nouveau voisin;votre nouvelle voisine}.", "{Buenas noches;Hola;Buenas tardes}. Soy {el nuevo vecino;la nueva vecina;su nuevo vecino;su nueva vecina}.",
          "{Buonasera;Salve;Buongiorno}. Sono {il nuovo vicino;la nuova vicina;il Suo nuovo vicino;la Sua nuova vicina}.")),
        ("door", ("Nice to meet you! In which flat do you live?", "Freut mich! In welcher Wohnung wohnen Sie?", "Enchantée! Vous habitez dans quel appartement?", "¡Mucho gusto! ¿En qué piso vive?", "Piacere! In quale appartamento abita?"),
         ("Say you live in flat number five.", "Sagen Sie: Wohnung Nummer fünf.", "Dites : l'appartement numéro cinq.", "Diga: el piso número cinco.", "Dite: l'appartamento numero cinque.", "Скажите, что живёте в квартире номер пять.", "Скажіть, що живете у квартирі номер п'ять."),
         ("{I live in ;In }{flat;apartment} {number ;}five.", "{Ich wohne in ;In }{;der }Wohnung {Nummer ;}fünf.", "{J'habite dans ;J'habite à ;Dans }l'appartement {numéro ;}cinq.", "{Vivo en ;En }el {piso;apartamento} {número ;}cinco.", "{Abito nell';Vivo nell';Nell'}appartamento {numero ;}cinque.")),
        ("bath", ("And is everything all right in the flat?", "Und ist in der Wohnung alles in Ordnung?", "Et tout va bien dans l'appartement?", "¿Y está todo bien en el piso?", "E va tutto bene nell'appartamento?"),
         ("Say there is no hot water.", "Sagen Sie: kein warmes Wasser.", "Dites qu'il n'y a pas d'eau chaude.", "Diga que no hay agua caliente.", "Dite che non c'è acqua calda.", "Скажите, что нет горячей воды.", "Скажіть, що немає гарячої води."),
         ("{No, there;There} is no hot water.", "{Nein, es;Es} gibt kein {warmes;heißes} Wasser.", "{Non, il;Il} n'y a pas d'eau chaude.", "{No, no;No} hay agua caliente.", "{No, non;Non} c'è {;l'}acqua calda.")),
        ("phone", ("Oh! Then you must call Mr Weber.", "Oh! Dann müssen Sie Herrn Weber anrufen.", "Oh! Alors, il faut appeler monsieur Weber.", "¡Oh! Entonces tiene que llamar al señor Weber.", "Oh! Allora deve chiamare il signor Weber."),
         ("Ask for his phone number.", "Fragen Sie nach seiner Telefonnummer.", "Demandez son numéro de téléphone.", "Pregunte su número de teléfono.", "Chiedete il suo numero di telefono.", "Спросите номер его телефона.", "Спитайте номер його телефону."),
         ("What is his {phone number;telephone number;number}?", "{Wie;Was} ist seine {Telefonnummer;Nummer}?", "Quel est son numéro{ de téléphone;}?", "¿Cuál es su número{ de teléfono;}?", "Qual è il suo numero{ di telefono;}?")),
        ("cup", ("Here is the number. Would you like a coffee?", "Hier ist die Nummer. Möchten Sie einen Kaffee?", "Voici le numéro. Vous voulez un café?", "Aquí tiene el número. ¿Quiere un café?", "Ecco il numero. Vuole un caffè?"),
         ("Say no, thank you. You have to work.", "Lehnen Sie höflich ab: Sie müssen arbeiten.", "Refusez poliment : vous devez travailler.", "Diga que no, gracias: tiene que trabajar.", "Rifiutate con cortesia: dovete lavorare.",
          "Вежливо откажитесь: вам нужно работать.", "Ввічливо відмовтеся: вам треба працювати."),
         ("No, {thank you;thanks}. I {have to;must;need to} work.", "Nein, danke. Ich muss arbeiten.", "Non, merci. Je dois travailler.", "No, gracias. {Tengo que;Debo} trabajar.", "No, grazie. Devo lavorare.")),
        ("tree", ("Then come on Saturday!", "Dann kommen Sie am Samstag!", "Alors, venez samedi!", "¡Entonces venga el sábado!", "Allora venga sabato!"),
         ("Thank her and say: see you on Saturday.", "Bedanken Sie sich: bis Samstag.", "Remerciez et dites : à samedi.", "Dé las gracias y diga: hasta el sábado.", "Ringraziate e dite: a sabato.", "Поблагодарите и скажите: «До субботы».", "Подякуйте й скажіть: «До суботи»."),
         ("{Thank you;Thanks;Thank you very much}. See you {on ;}Saturday.", "{Danke;Vielen Dank}. Bis Samstag.", "Merci{; beaucoup}. À samedi.", "{Gracias;Muchas gracias}. Hasta el sábado.", "Grazie{; mille}. A sabato.")),
    ],
}

#: Слушание: (что появится, что звучит, вопрос, три ответа — верный первым).
LISTEN = [
    ("coin", ("How much is the flat? — Seven hundred euros a month. — And the water? — Fifty euros.", "Was kostet die Wohnung? — Siebenhundert Euro im Monat. — Und das Wasser? — Fünfzig Euro.",
              "Combien coûte l'appartement? — Sept cents euros par mois. — Et l'eau? — Cinquante euros.", "¿Cuánto cuesta el piso? — Setecientos euros al mes. — ¿Y el agua? — Cincuenta euros.",
              "Quanto costa l'appartamento? — Settecento euro al mese. — E l'acqua? — Cinquanta euro."),
     ("How much is the water?", "Was kostet das Wasser?", "Combien coûte l'eau ?", "¿Cuánto cuesta el agua?", "Quanto costa l'acqua?", "Сколько стоит вода?", "Скільки коштує вода?"),
     ("50 €", "700 €", "15 €")),
    ("window", ("The flat has two rooms, a kitchen and a balcony. But there is no garden.", "Die Wohnung hat zwei Zimmer, eine Küche und einen Balkon. Aber es gibt keinen Garten.", "L'appartement a deux pièces, une cuisine et un balcon. Mais il n'y a pas de jardin.",
                "El piso tiene dos habitaciones, una cocina y un balcón. Pero no hay jardín.", "L'appartamento ha due stanze, una cucina e un balcone. Ma non c'è il giardino."),
     ("What does the flat not have?", "Was gibt es nicht?", "Qu'est-ce qu'il n'y a pas ?", "¿Qué no hay?", "Che cosa non c'è?", "Чего в квартире нет?", "Чого у квартирі немає?"),
     (("a garden", "einen Garten", "un jardin", "jardín", "il giardino", "сада", "саду"), ("a balcony", "einen Balkon", "un balcon", "balcón", "il balcone", "балкона", "балкона"), ("a kitchen", "eine Küche", "une cuisine", "cocina", "la cucina", "кухни", "кухні"))),
    ("key", ("Where are the keys? On the table? — No, they are in my bag.", "Wo sind die Schlüssel? Auf dem Tisch? — Nein, sie sind in meiner Tasche.", "Où sont les clés? Sur la table? — Non, elles sont dans mon sac.",
             "¿Dónde están las llaves? ¿En la mesa? — No, están en mi bolso.", "Dove sono le chiavi? Sul tavolo? — No, sono nella mia borsa."),
     ("Where are the keys?", "Wo sind die Schlüssel?", "Où sont les clés ?", "¿Dónde están las llaves?", "Dove sono le chiavi?", "Где ключи?", "Де ключі?"),
     (("in the bag", "in der Tasche", "dans le sac", "en el bolso", "nella borsa", "в сумке", "у сумці"), ("on the table", "auf dem Tisch", "sur la table", "en la mesa", "sul tavolo", "на столе", "на столі"), ("in the door", "in der Tür", "sur la porte", "en la puerta", "nella porta", "в двери", "у дверях"))),
    ("bath", ("Dear neighbours! Tomorrow there is no water in the house from nine to twelve.", "Liebe Nachbarn! Morgen gibt es im Haus von neun bis zwölf Uhr kein Wasser.", "Chers voisins! Demain, il n'y a pas d'eau dans la maison de neuf heures à midi.",
              "Estimados vecinos: mañana no hay agua en la casa de nueve a doce.", "Gentili vicini! Domani non c'è acqua in casa dalle nove alle dodici."),
     ("When is there no water?", "Wann gibt es kein Wasser?", "Quand n'y a-t-il pas d'eau ?", "¿Cuándo no hay agua?", "Quando non c'è acqua?", "Когда не будет воды?", "Коли не буде води?"),
     (("tomorrow, 9–12", "morgen, 9–12 Uhr", "demain, 9 h–12 h", "mañana, 9–12", "domani, 9–12", "завтра, 9–12", "завтра, 9–12"), ("today, 9–12", "heute, 9–12 Uhr", "aujourd'hui, 9 h–12 h", "hoy, 9–12", "oggi, 9–12", "сегодня, 9–12", "сьогодні, 9–12"),
      ("tomorrow, 12–19", "morgen, 12–19 Uhr", "demain, 12 h–19 h", "mañana, 12–19", "domani, 12–19", "завтра, 12–19", "завтра, 12–19"))),
    ("sofa", ("Do we put the sofa next to the door? — No, next to the window, please.", "Stellen wir das Sofa neben die Tür? — Nein, neben das Fenster, bitte.", "On met le canapé à côté de la porte? — Non, à côté de la fenêtre, s'il te plaît.",
              "¿Ponemos el sofá al lado de la puerta? — No, al lado de la ventana, por favor.", "Mettiamo il divano accanto alla porta? — No, accanto alla finestra, per favore."),
     ("Where do they put the sofa?", "Wohin kommt das Sofa?", "Où mettent-ils le canapé ?", "¿Dónde ponen el sofá?", "Dove mettono il divano?", "Куда ставят диван?", "Куди ставлять диван?"),
     (("next to the window", "neben das Fenster", "à côté de la fenêtre", "al lado de la ventana", "accanto alla finestra", "к окну", "до вікна"), ("next to the door", "neben die Tür", "à côté de la porte", "al lado de la puerta", "accanto alla porta", "к двери", "до дверей"),
      ("next to the table", "neben den Tisch", "à côté de la table", "al lado de la mesa", "accanto al tavolo", "к столу", "до столу"))),
    ("house", ("My flat is small and old, but it is near the station.", "Meine Wohnung ist klein und alt, aber sie ist in der Nähe vom Bahnhof.", "Mon appartement est petit et vieux, mais il est près de la gare.", "Mi piso es pequeño y viejo, pero está cerca de la estación.",
               "Il mio appartamento è piccolo e vecchio, ma è vicino alla stazione."),
     ("What is good about the flat?", "Was ist gut an der Wohnung?", "Quel est l'avantage de l'appartement ?", "¿Qué tiene de bueno el piso?", "Che cosa ha di buono l'appartamento?", "Чем квартира хороша?", "Чим квартира добра?"),
     (("the station is near", "der Bahnhof ist nah", "la gare est près", "la estación está cerca", "la stazione è vicina", "вокзал рядом", "вокзал поруч"), ("it is big", "sie ist groß", "il est grand", "es grande", "è grande", "она большая", "вона велика"),
      ("it is new", "sie ist neu", "il est neuf", "es nuevo", "è nuovo", "она новая", "вона нова"))),
]

#: Чтение: текст и шесть утверждений (верно ли, что появится, утверждение).
READ = [
    (("FLAT FOR RENT. Three rooms, a big kitchen and a bathroom. The flat is near the metro. There is a balcony, but there is no garage. The rent is 800 euros a month. No dogs or cats, please. You can see the flat on Saturday from 10 to 14.",
      "WOHNUNG ZU VERMIETEN. Drei Zimmer, eine große Küche und ein Bad. Die Wohnung ist in der Nähe der U-Bahn. Es gibt einen Balkon, aber keine Garage. Die Miete ist 800 Euro im Monat. Bitte keine Hunde oder Katzen. Sie können die Wohnung am Samstag von 10 bis 14 Uhr ansehen.",
      "APPARTEMENT À LOUER. Trois pièces, une grande cuisine et une salle de bains. L'appartement est près du métro. Il y a un balcon, mais il n'y a pas de garage. Le loyer est de 800 euros par mois. Pas de chiens ni de chats, s'il vous plaît. Vous pouvez visiter l'appartement samedi de 10 h à 14 h.",
      "SE ALQUILA PISO. Tres habitaciones, una cocina grande y un baño. El piso está cerca del metro. Hay balcón, pero no hay garaje. El alquiler es de 800 euros al mes. Sin perros ni gatos, por favor. Puede ver el piso el sábado de 10 a 14 horas.",
      "AFFITTASI APPARTAMENTO. Tre stanze, una grande cucina e un bagno. L'appartamento è vicino alla metro. C'è un balcone, ma non c'è il garage. L'affitto è di 800 euro al mese. Niente cani o gatti, per favore. Si può vedere l'appartamento sabato dalle 10 alle 14."),
     [(True, "door", ("The flat has three rooms", "Die Wohnung hat drei Zimmer", "L'appartement a trois pièces", "El piso tiene tres habitaciones", "L'appartamento ha tre stanze")),
      (False, "table", ("The kitchen is small", "Die Küche ist klein", "La cuisine est petite", "La cocina es pequeña", "La cucina è piccola")),
      (True, "house", ("The flat is near the metro", "Die Wohnung ist in der Nähe der U-Bahn", "L'appartement est près du métro", "El piso está cerca del metro", "L'appartamento è vicino alla metro")),
      (False, "road", ("There is a garage", "Es gibt eine Garage", "Il y a un garage", "Hay garaje", "C'è il garage")),
      (False, "dog", ("You can live there with a dog", "Man kann dort mit einem Hund wohnen", "On peut y habiter avec un chien", "Se puede vivir allí con un perro", "Ci si può abitare con un cane")),
      (True, "key", ("You can see the flat on Saturday", "Man kann die Wohnung am Samstag ansehen", "On peut visiter l'appartement samedi", "Se puede ver el piso el sábado", "Si può vedere l'appartamento sabato"))]),
    (("Hi Marta! I have a new house! There is a garden with old trees. The kitchen and the living room are downstairs, and there are three bedrooms upstairs. My room is small, but the window is big. We do not have a sofa yet. Come on Sunday with your children! Lukas",
      "Hallo Marta! Ich habe ein neues Haus! Es gibt einen Garten mit alten Bäumen. Die Küche und das Wohnzimmer sind unten, und oben gibt es drei Schlafzimmer. Mein Zimmer ist klein, aber das Fenster ist groß. Wir haben noch kein Sofa. Komm am Sonntag mit deinen Kindern! Lukas",
      "Salut Marta! J'ai une nouvelle maison! Il y a un jardin avec de vieux arbres. La cuisine et le salon sont en bas, et il y a trois chambres en haut. Ma chambre est petite, mais la fenêtre est grande. Nous n'avons pas encore de canapé. Viens dimanche avec tes enfants! Lukas",
      "¡Hola, Marta! ¡Tengo una casa nueva! Hay un jardín con árboles viejos. La cocina y el salón están abajo, y arriba hay tres dormitorios. Mi habitación es pequeña, pero la ventana es grande. Todavía no tenemos sofá. ¡Ven el domingo con tus hijos! Lukas",
      "Ciao Marta! Ho una casa nuova! C'è un giardino con alberi vecchi. La cucina e il soggiorno sono giù, e su ci sono tre camere. La mia camera è piccola, ma la finestra è grande. Non abbiamo ancora il divano. Vieni domenica con i tuoi figli! Lukas"),
     [(True, "house", ("Lukas has a new house", "Lukas hat ein neues Haus", "Lukas a une nouvelle maison", "Lukas tiene una casa nueva", "Lukas ha una casa nuova")),
      (False, "garden", ("There is no garden", "Es gibt keinen Garten", "Il n'y a pas de jardin", "No hay jardín", "Non c'è il giardino")),
      (False, "table", ("The kitchen is upstairs", "Die Küche ist oben", "La cuisine est en haut", "La cocina está arriba", "La cucina è su")),
      (True, "bed", ("There are three bedrooms", "Es gibt drei Schlafzimmer", "Il y a trois chambres", "Hay tres dormitorios", "Ci sono tre camere")),
      (False, "window", ("Lukas has a big room", "Lukas hat ein großes Zimmer", "Lukas a une grande chambre", "Lukas tiene una habitación grande", "Lukas ha una camera grande")),
      (True, "woman", ("Marta can come on Sunday", "Marta kann am Sonntag kommen", "Marta peut venir dimanche", "Marta puede venir el domingo", "Marta può venire domenica"))]),
]

#: Второй рассказ: пункт и что должно прозвучать (обозначения — planet_exam.covered).
STORY = (
    (("Where the house is", "Wo das Haus ist", "Où est la maison", "Dónde está la casa", "Dov'è la casa", "Где стоит дом", "Де стоїть будинок"),
     ("city;town;village;sea;lake;river;forest;mountains;centre;center", "stadt;dorf;meer;see;fluss;wald;berge;bergen;zentrum;land", "ville;village;mer;lac;riviere;foret;montagne;centre;campagne", "ciudad;pueblo;mar;lago;rio;bosque;montana;centro;campo",
      "citta;paese;mare;lago;fiume;bosco;montagna;centro;campagna")),
    (("How many rooms it has", "Wie viele Zimmer es gibt", "Combien de pièces il y a", "Cuántas habitaciones hay", "Quante stanze ci sono", "Сколько в нём комнат", "Скільки в ньому кімнат"),
     ("room;rooms;bedrooms", "zimmer;schlafzimmer", "piece;pieces;chambre;chambres", "habitacion;habitaciones;dormitorios", "stanza;stanze;camere;camera")),
    (("Two pieces of furniture", "Zwei Möbelstücke", "Deux meubles", "Dos muebles", "Due mobili", "Два предмета мебели", "Два предмети меблів"),
     ("2:bed table sofa chair chairs lamp desk wardrobe armchair", "2:bett tisch sofa stuhl stuhle lampe schrank sessel betten", "2:lit table canape chaise chaises lampe armoire bureau fauteuil", "2:cama mesa sofa silla sillas lampara armario sillon escritorio",
      "2:letto tavolo divano sedia sedie lampada armadio poltrona scrivania")),
    (("What is near the house", "Was in der Nähe ist", "Ce qu'il y a près de la maison", "Qué hay cerca de la casa", "Che cosa c'è vicino", "Что есть рядом", "Що є поруч"),
     ("near;next to;garden;park", "nahe;neben;garten;park", "pres;a cote;jardin;parc", "cerca;al lado;jardin;parque", "vicino;accanto;giardino;parco")),
    (("Who you want to live with", "Mit wem Sie wohnen möchten", "Avec qui vous voulez habiter", "Con quién quiere vivir", "Con chi volete abitare", "С кем вы хотите жить", "З ким ви хочете жити"),
     ("with;alone", "mit;allein;bei", "avec;seul;seule", "con;solo;sola", "con;solo;sola;da solo")),
)
LETTER = (
    (("Greet your friend", "Begrüßen Sie Ihren Freund", "Saluez votre ami", "Salude a su amigo", "Salutate il vostro amico", "Поздоровайтесь", "Привітайтеся"),
     ("hi;hello;dear", "hallo;liebe;lieber;guten tag", "salut;bonjour;cher;chere", "hola;querido;querida", "ciao;caro;cara;salve")),
    (("Say you have a new flat or house", "Schreiben Sie, dass Sie eine neue Wohnung haben", "Dites que vous avez un nouveau logement", "Diga que tiene casa nueva", "Dite che avete una casa nuova", "Сообщите, что у вас новое жильё", "Повідомте, що у вас нове житло"),
     ("new+flat;new+house;new+apartment;new+home", "neue+wohnung;neues+haus", "nouvel+appartement;nouvelle+maison", "nueva+casa;nuevo+piso;nuevo+apartamento", "nuova+casa;nuovo+appartamento")),
    (("Say what it is like", "Beschreiben Sie sie", "Décrivez-le", "Diga cómo es", "Dite com'è", "Напишите, какое оно", "Напишіть, яке воно"),
     ("big;small;large;beautiful;nice;old;bright;quiet;rooms", "gross;klein;schon;hell;alt;ruhig;zimmer;grosse;kleine", "grand;grande;petit;petite;beau;belle;calme;pieces", "grande;pequeno;pequena;bonito;bonita;tranquilo;habitaciones", "grande;piccolo;piccola;bello;bella;tranquillo;stanze")),
    (("Say where it is", "Schreiben Sie, wo sie ist", "Dites où il est", "Diga dónde está", "Dite dov'è", "Напишите, где оно находится", "Напишіть, де воно розташоване"),
     ("near;street;next to;centre;center;city;park", "nahe;strasse;neben;zentrum;stadt;park", "pres;rue;a cote;centre;ville;parc", "cerca;calle;al lado;centro;ciudad;parque", "vicino;via;accanto;centro;citta;parco")),
    (("Invite your friend to visit", "Laden Sie Ihren Freund ein", "Invitez votre ami", "Invite a su amigo", "Invitate il vostro amico", "Пригласите друга в гости", "Запросіть друга в гості"),
     ("come;visit;invite", "komm;kommen;kommst;besuch;besuche;einladen;lade", "viens;venir;invite", "ven;venir;invito;visita", "vieni;venire;invito")),
    (("Say goodbye", "Verabschieden Sie sich", "Terminez par une formule d'adieu", "Despídase", "Salutate alla fine", "Попрощайтесь", "Попрощайтеся"),
     ("bye;goodbye;best wishes;see you;love;regards", "tschuss;liebe grusse;viele grusse;bis bald;bis dann;auf wiedersehen", "au revoir;a bientot;bises;bisous;amities;amicalement", "adios;un abrazo;hasta pronto;hasta luego;besos;saludos",
      "a presto;un abbraccio;baci;saluti;arrivederci")),
)
#: Образцы: по ним тесты проверяют, что хорошему ответу хватает слов и пунктов.
SAMPLE = {
    "story": ("I want to live in a house by the sea. The house has four rooms and a big kitchen. In my room there is a bed and a table. There is a garden near the house. I want to live there with my family.",
              "Ich möchte in einem Haus am Meer wohnen. Das Haus hat vier Zimmer und eine große Küche. In meinem Zimmer sind ein Bett und ein Tisch. Neben dem Haus ist ein Garten. Ich möchte dort mit meiner Familie wohnen.",
              "Je voudrais habiter dans une maison près de la mer. La maison a quatre pièces et une grande cuisine. Dans ma chambre, il y a un lit et une table. Il y a aussi un jardin. Je voudrais habiter là avec ma famille.",
              "Quiero vivir en una casa cerca del mar. La casa tiene cuatro habitaciones y una cocina grande. En mi habitación hay una cama y una mesa. También hay un jardín. Quiero vivir allí con mi familia.",
              "Vorrei abitare in una casa vicino al mare. La casa ha quattro stanze e una grande cucina. Nella mia camera ci sono un letto e un tavolo. C'è anche un giardino. Vorrei abitare lì con la mia famiglia."),
    "letter": ("Hi Paul! I have a new flat. It is small, but very beautiful. There are two rooms and a kitchen. The flat is in the city centre, near the park. Come and visit me on Sunday! See you soon, Anna",
               "Hallo Paul! Ich habe eine neue Wohnung. Sie ist klein, aber sehr schön. Es gibt zwei Zimmer und eine Küche. Die Wohnung ist im Zentrum, neben dem Park. Komm am Sonntag zu mir! Liebe Grüße und bis bald, Anna",
               "Salut Paul! J'ai un nouvel appartement. Il est petit, mais très beau. Il y a deux pièces et une cuisine. L'appartement est dans le centre, près du parc. Viens chez moi dimanche! À bientôt, Anna",
               "¡Hola, Paul! Tengo un nuevo piso. Es pequeño, pero muy bonito. Hay dos habitaciones y una cocina grande. El piso está en el centro, cerca del parque. ¡Ven a mi casa el domingo! Hasta pronto, un abrazo, Anna",
               "Ciao Paul! Ho un nuovo appartamento. È piccolo, ma molto bello. Ci sono due stanze e una cucina grande. L'appartamento è in centro, vicino al parco. Vieni a casa mia domenica! A presto, un abbraccio, Anna"),
}

FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "home": ("Flat or house", "Wohnung oder Haus", "Appartement ou maison", "Piso o casa", "Appartamento o casa"),
    "rooms": ("Number of rooms", "Zahl der Zimmer", "Nombre de pièces", "Número de habitaciones", "Numero di stanze"), "when": ("Moving-in day", "Einzugstag", "Jour d'arrivée", "Día de entrada", "Giorno di arrivo"),
    "postcode": ("Postcode", "Postleitzahl", "Code postal", "Código postal", "Codice postale"),
}

#: Задания рассказов и письма на языке интерфейса.
PROMPT = {
    "self": ("Talk about your home. Use the card.", "Erzählen Sie nach der Karte, wie Sie wohnen.", "Parlez de votre logement d'après la carte.", "Hable de su casa según la tarjeta.", "Parlate della vostra casa secondo la scheda.",
             "Расскажите по карточке о своём жилье.", "Розкажіть за карткою про своє житло."),
    "story": ("Describe the house you want to live in.", "Beschreiben Sie Ihr Traumhaus.", "Décrivez la maison de vos rêves.", "Describa la casa de sus sueños.", "Descrivete la casa dei vostri sogni.",
              "Опишите дом, в котором хотите жить.", "Опишіть будинок, у якому хочете жити."),
    "letter": ("You have moved. Write to a friend.", "Sie sind umgezogen. Schreiben Sie einem Freund.", "Vous avez déménagé. Écrivez à un ami.", "Se ha mudado. Escriba a un amigo.", "Avete cambiato casa. Scrivete a un amico.",
               "Вы переехали. Напишите другу.", "Ви переїхали. Напишіть другові."),
}
