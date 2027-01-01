"""Тема экзамена A1 «Учёба»: материал на пяти языках. Только данные, правила — planet_exam.py.

Обозначения и устройство — как в planet_food.py: en | de | fr | es | it | ru | uk; {а;б} — равноправные варианты.
"""
from __future__ import annotations

from stamina.planet_family import _rows

#: Слова темы: что говорят на уроке.
WORDS = _rows("""
paper|Open the book, please.|{Öffnen Sie bitte das Buch;Machen Sie bitte das Buch auf;Mach bitte das Buch auf}.|{Ouvrez;Ouvre} le livre, s'il {vous;te} plaît.|{Abra;Abre} el libro, por favor.|{Apra;Apri} il libro, per favore.|Откройте книгу, пожалуйста.|Відкрийте книжку, будь ласка.
paper|Read the first page.|{Lesen Sie;Lies} die erste Seite.|{Lisez;Lis} la première page.|{Lea;Lee} la primera página.|{Legga;Leggi} la prima pagina.|Прочитайте первую страницу.|Прочитайте першу сторінку.
paper|Write the new word.|{Schreiben Sie;Schreib} das neue Wort.|{Écrivez;Écris} le nouveau mot.|{Escriba;Escribe} la palabra nueva.|{Scriva;Scrivi} la parola nuova.|Напишите новое слово.|Напишіть нове слово.
phone|Listen to the text.|{Hören Sie;Hör} den Text{; an}.|{Écoutez;Écoute} le texte.|{Escuche;Escucha} el texto.|{Ascolti;Ascolta} il testo.|Послушайте текст.|Послухайте текст.
woman|Repeat the sentence, please.|{Wiederholen Sie;Wiederhole} bitte den Satz.|{Répétez;Répète} la phrase, s'il {vous;te} plaît.|{Repita;Repite} la frase, por favor.|{Ripeta;Ripeti} la frase, per favore.|Повторите предложение, пожалуйста.|Повторіть речення, будь ласка.
man|Answer my question.|{Antworten Sie;Antworte} auf meine Frage.|{Répondez;Réponds} à ma question.|{Responda;Responde;Conteste;Contesta} a mi pregunta.|{Risponda;Rispondi} alla mia domanda.|Ответьте на мой вопрос.|Дайте відповідь на моє запитання.
woman|Ask your teacher.|{Fragen Sie Ihre Lehrerin;Fragen Sie Ihren Lehrer;Frag deine Lehrerin;Frag deinen Lehrer}.|{Demandez à votre professeure;Demandez à votre professeur;Demande à ta professeure;Demande à ton professeur}.|{Pregunte a su;Pregunta a tu} {profesora;profesor}.|{Chieda;Chiedi} {alla Sua insegnante;al Suo insegnante;alla tua insegnante;al tuo insegnante;all'insegnante}.|Спросите свою учительницу.|Спитайте свою вчительку.
house|Do your homework in the evening.|{Machen Sie Ihre Hausaufgaben am Abend;Machen Sie am Abend Ihre Hausaufgaben;Mach deine Hausaufgaben am Abend;Mach am Abend deine Hausaufgaben}.|{Faites vos;Fais tes} devoirs le soir.|{Haga sus;Haz tus} deberes por la {tarde;noche}.|{Faccia i Suoi;Fai i tuoi;Faccia i;Fai i} compiti la sera.|Делайте домашнее задание вечером.|Робіть домашнє завдання ввечері.
girl|{Speak more slowly, please;Please speak more slowly}.|{Sprechen Sie;Sprich} bitte langsamer.|{Parlez plus lentement, s'il vous plaît;Parle plus lentement, s'il te plaît}.|{Hable;Habla} más despacio, por favor.|{Parli;Parla} più lentamente, per favore.|Говорите медленнее, пожалуйста.|Говоріть повільніше, будь ласка.
clock|Come to the lesson at eight.|{Kommen Sie;Komm} um acht {Uhr ;}zum Unterricht.|{Venez;Viens} au cours à huit heures.|{Venga;Ven} a {clase;la clase} a las ocho.|{Venga;Vieni} a lezione alle otto.|Приходите на урок в восемь.|Приходьте на урок о восьмій.
phone|{Turn;Switch} off your phone.|{Machen Sie Ihr;Mach dein;Schalten Sie Ihr;Schalte dein} {Handy;Telefon} aus.|{Éteignez votre;Éteins ton} téléphone.|{Apague su;Apaga tu;Apague el;Apaga el} {teléfono;móvil}.|{Spenga;Spegni} il {telefono;cellulare}.|Выключите телефон.|Вимкніть телефон.
boy|Learn ten words today.|{Lernen Sie;Lern;Lerne} heute zehn Wörter.|{Apprenez;Apprends} dix mots aujourd'hui.|{Aprenda;Aprende} diez palabras hoy.|{Impari;Impara} dieci parole oggi.|Выучите сегодня десять слов.|Вивчіть сьогодні десять слів.
""")

#: Правило темы: «могу», «должен», «хочу», вопросы о слове.
RULE = _rows("""
girl|She speaks three languages.|Sie spricht drei Sprachen.|Elle parle trois langues.|{;Ella} habla tres idiomas.|{;Lei} parla tre lingue.|Она говорит на трёх языках.|Вона розмовляє трьома мовами.
man|I do not understand this word.|Ich verstehe dieses Wort nicht.|Je ne comprends pas ce mot.|No entiendo esta palabra.|Non capisco questa parola.|Я не понимаю это слово.|Я не розумію цього слова.
paper|What does this word mean?|Was bedeutet dieses Wort?|{Que veut dire ce mot;Qu'est-ce que ce mot veut dire;Ce mot veut dire quoi}?|¿Qué {significa;quiere decir} esta palabra?|{Che cosa;Cosa;Che} {significa;vuol dire} questa parola?|Что значит это слово?|Що означає це слово?
paper|How do you {write;spell} that?|Wie schreibt man das?|{Comment ça s'écrit;Ça s'écrit comment;Comment est-ce que ça s'écrit}?|¿Cómo se escribe{; eso}?|Come si scrive?|Как это пишется?|Як це пишеться?
woman|{Can;Could} you repeat that{;, please}?|{Können;Könnten} Sie das {;bitte }wiederholen?|{Vous pouvez;Pouvez-vous;Est-ce que vous pouvez;Pourriez-vous} répéter{;, s'il vous plaît}?|¿{Puede;Podría} repetir{;, por favor}?|{Può;Potrebbe} ripetere{;, per favore}?|Вы можете это повторить?|Ви можете це повторити?
clock|The lesson {starts;begins} at nine.|{Der Unterricht beginnt um neun;Der Unterricht beginnt um neun Uhr;Der Unterricht fängt um neun an;Der Unterricht fängt um neun Uhr an}.|Le cours commence à neuf heures.|La clase {empieza;comienza} a las nueve.|La lezione {comincia;inizia} alle nove.|Урок начинается в девять.|Урок починається о дев'ятій.
boy|I {have to;must;need to} learn these words.|Ich muss diese Wörter lernen.|Je dois apprendre ces mots.|{Tengo que;Debo} aprender estas palabras.|Devo imparare queste parole.|Мне нужно выучить эти слова.|Мені треба вивчити ці слова.
man|I can read but I cannot write.|Ich kann lesen, aber ich kann nicht schreiben.|Je sais lire, mais je ne sais pas écrire.|Sé leer, pero no sé escribir.|So leggere, ma non so scrivere.|Я умею читать, но не умею писать.|Я вмію читати, але не вмію писати.
girl|We {learn;study} together.|Wir lernen zusammen.|Nous apprenons ensemble.|{;Nosotros }{estudiamos;aprendemos} {juntos;juntas}.|{;Noi }{studiamo;impariamo} insieme.|Мы учимся вместе.|Ми вчимося разом.
woman|The test is not difficult.|{Der Test;Die Prüfung} ist nicht {schwer;schwierig}.|{Le test;L'examen} n'est pas difficile.|El {examen;test} no es difícil.|{L'esame;Il test} non è difficile.|Тест нетрудный.|Тест неважкий.
boy|Who knows the answer?|Wer {weiß;kennt} die Antwort?|Qui {connaît;sait} la réponse?|¿Quién sabe la respuesta?|Chi {sa;conosce} la risposta?|Кто знает ответ?|Хто знає відповідь?
phone|I want to speak well.|Ich {möchte;will} gut sprechen.|Je {veux;voudrais} {parler bien;bien parler}.|{Quiero;Quisiera} hablar bien.|{Voglio;Vorrei} parlare bene.|Я хочу хорошо говорить.|Я хочу добре розмовляти.
""")

KEYS = ("learn", "school", "days", "start", "teacher", "homework", "likes")
NUMBER = "card"
THING = {"learn": "phone", "school": "house", "days": "sun", "start": "clock", "teacher": "woman", "homework": "paper", "likes": "girl", "card": "paper"}

LABEL = {
    "learn": ("Learns", "Lernt", "Apprend", "Aprende", "Impara", "Учит язык", "Вивчає мову"),
    "school": ("Studies at", "Lernt wo", "Étudie où", "Estudia en", "Studia dove", "Где учится", "Де навчається"),
    "days": ("Lessons on", "Unterricht am", "Cours le", "Clases", "Lezioni", "Дни уроков", "Дні уроків"),
    "start": ("Lessons start", "Beginn", "Début du cours", "Empieza", "Inizio", "Начало урока", "Початок уроку"),
    "teacher": ("Teacher", "Lehrerin", "Professeure", "Profesora", "Insegnante", "Учительница", "Учителька"),
    "homework": ("Homework", "Hausaufgaben", "Devoirs", "Deberes", "Compiti", "Домашнее задание", "Домашнє завдання"),
    "likes": ("Likes", "Mag", "Aime", "Le gusta", "Gli piace", "Любит", "Любить"),
    "card": ("Student card number", "Nummer des Studentenausweises", "Numéro de carte d'étudiant", "Número de carné", "Numero di tessera", "Номер студенческой карты", "Номер студентської картки"),
    "name": ("Name", "Name", "Prénom", "Nombre", "Nome", "Имя", "Ім'я"),
    "language": ("Language", "Sprache", "Langue", "Idioma", "Lingua", "Язык", "Мова"),
    "weekday": ("First lesson on", "Erster Unterricht am", "Premier cours le", "Primera clase", "Prima lezione", "Первый урок", "Перший урок"),
    "likes_most": ("Likes most", "Mag am liebsten", "Préfère", "Lo que más le gusta", "Preferisce", "Больше всего любит", "Найбільше любить"),
}

#: Карточки: fact — что видит пилот, say — что он отвечает, form — бланк, need — что должно прозвучать в рассказе.
CARDS = {
    "nina": {
        "who": "woman", "card": "3817", "name": "Nina",
        "fact": {
            "learn": ("Polish", "Polnisch", "le polonais", "polaco", "il polacco", "польский", "польську"),
            "school": ("university", "Universität", "l'université", "la universidad", "l'università", "университет", "університет"),
            "days": ("Monday and Wednesday", "Montag und Mittwoch", "lundi et mercredi", "lunes y miércoles", "lunedì e mercoledì", "понедельник и среда", "понеділок і середа"),
            "start": ("9:00", "9 Uhr", "9 h", "9:00", "9:00", "9:00", "9:00"),
            "teacher": ("young", "jung", "jeune", "joven", "giovane", "молодая", "молода"),
            "homework": ("reads texts", "liest Texte", "lit des textes", "lee textos", "legge testi", "читает тексты", "читає тексти"),
            "likes": ("music", "Musik", "la musique", "la música", "la musica", "музыка", "музика"),
            "language": ("Polish", "Polnisch", "le polonais", "polaco", "il polacco", "польский", "польська"),
            "weekday": ("Monday", "Montag", "lundi", "lunes", "lunedì", "понедельник", "понеділок"),
            "likes_most": ("music", "Musik", "la musique", "la música", "la musica", "музыка", "музика"),
        },
        "say": {
            "learn": ("I {am learning;learn;study;am studying} Polish", "Ich lerne Polnisch", "J'apprends le polonais", "{Aprendo;Estudio;Estoy aprendiendo} polaco", "{Imparo;Studio} {il;} polacco"),
            "school": ("I {study;am} at {;the }university", "Ich {studiere;lerne;bin} an der {Universität;Uni}", "{J'étudie;Je suis} à l'université", "{Estudio;Estoy} en la universidad", "{Studio;Sono} all'università"),
            "days": ("{;I have lessons ;My lessons are }on Monday and Wednesday", "{Am Montag und Mittwoch;Am Montag und am Mittwoch;Ich habe am Montag und Mittwoch Unterricht;Ich habe am Montag und am Mittwoch Unterricht}", "{;J'ai cours ;J'ai cours le }lundi et{; le} mercredi", "{;Tengo clase ;Tengo clases }{el;los} lunes y {el;los;} miércoles", "{;Ho lezione ;Ho lezione il }lunedì e{; il} mercoledì"),
            "start": ("{It starts;The lesson starts;It begins;The lesson begins} at nine{; o'clock}", "{Er beginnt um;Der Unterricht beginnt um;Um} neun{; Uhr}", "{Il commence;Le cours commence;Ça commence} à neuf heures", "{Empieza;La clase empieza;Comienza} a las nueve", "{Comincia;La lezione comincia;Inizia;La lezione inizia} alle nove"),
            "teacher": ("{She;My teacher} is young", "{Sie;Meine Lehrerin} ist jung", "{Elle;Ma professeure} est jeune", "{;Ella ;Mi profesora }es joven", "{;Lei ;La mia insegnante }è giovane"),
            "homework": ("I read {texts;a text}", "Ich lese {Texte;einen Text}", "Je lis {des textes;un texte}", "Leo {textos;un texto}", "Leggo {testi;dei testi;un testo}"),
            "likes": ("I {like;love} music", "Ich {mag;liebe} Musik", "J'{aime;adore} la musique", "Me {gusta;encanta} la música", "{Mi piace;Amo;Adoro} la musica"),
        },
        "form": {"language": ("Polish", "Polnisch", "{le polonais;polonais}", "{polaco;el polaco}", "{il polacco;polacco}"),
                 "weekday": ("{Monday;on Monday}", "{Montag;am Montag}", "{lundi;le lundi}", "{lunes;el lunes}", "{lunedì;il lunedì}"),
                 "likes_most": ("music", "{Musik;die Musik}", "{la musique;musique}", "{la música;música}", "{la musica;musica}")},
        "need": {"learn": ("polish", "polnisch", "polonais", "polaco", "polacco"), "school": ("university", "universitat;uni", "universite", "universidad", "universita"), "days": ("monday+wednesday", "montag+mittwoch", "lundi+mercredi", "lunes+miercoles", "lunedi+mercoledi"),
                 "start": ("nine;9", "neun;9", "neuf;9", "nueve;9", "nove;9"), "teacher": ("young", "jung", "jeune", "joven", "giovane"), "homework": ("read", "lese", "lis", "leo", "leggo"), "likes": ("music", "musik", "musique", "musica", "musica")},
    },
    "lucas": {
        "who": "man", "card": "6450", "name": "Lucas",
        "fact": {
            "learn": ("Chinese", "Chinesisch", "le chinois", "chino", "il cinese", "китайский", "китайську"),
            "school": ("at home", "zu Hause", "à la maison", "en casa", "a casa", "дома", "удома"),
            "days": ("Tuesday and Friday", "Dienstag und Freitag", "mardi et vendredi", "martes y viernes", "martedì e venerdì", "вторник и пятница", "вівторок і п'ятниця"),
            "start": ("4:00", "4 Uhr", "4 h", "4:00", "4:00", "4:00", "4:00"),
            "teacher": ("very nice", "sehr nett", "très sympathique", "muy simpática", "molto simpatica", "очень приятная", "дуже приємна"),
            "homework": ("writes words", "schreibt Wörter", "écrit des mots", "escribe palabras", "scrive parole", "пишет слова", "пише слова"),
            "likes": ("sport", "Sport", "le sport", "el deporte", "lo sport", "спорт", "спорт"),
            "language": ("Chinese", "Chinesisch", "le chinois", "chino", "il cinese", "китайский", "китайська"),
            "weekday": ("Tuesday", "Dienstag", "mardi", "martes", "martedì", "вторник", "вівторок"),
            "likes_most": ("sport", "Sport", "le sport", "el deporte", "lo sport", "спорт", "спорт"),
        },
        "say": {
            "learn": ("I {am learning;learn;study;am studying} Chinese", "Ich lerne Chinesisch", "J'apprends le chinois", "{Aprendo;Estudio;Estoy aprendiendo} chino", "{Imparo;Studio} {il;} cinese"),
            "school": ("I {study;learn} at home", "Ich lerne zu Hause", "J'{étudie;apprends} à la maison", "{Estudio;Aprendo} en casa", "{Studio;Imparo} a casa"),
            "days": ("{;I have lessons ;My lessons are }on Tuesday and Friday", "{Am Dienstag und Freitag;Am Dienstag und am Freitag;Ich habe am Dienstag und Freitag Unterricht;Ich habe am Dienstag und am Freitag Unterricht}", "{;J'ai cours ;J'ai cours le }mardi et{; le} vendredi", "{;Tengo clase ;Tengo clases }{el;los} martes y {el;los;} viernes", "{;Ho lezione ;Ho lezione il }martedì e{; il} venerdì"),
            "start": ("{It starts;The lesson starts;It begins;The lesson begins} at four{; o'clock}", "{Er beginnt um;Der Unterricht beginnt um;Um} vier{; Uhr}", "{Il commence;Le cours commence;Ça commence} à quatre heures", "{Empieza;La clase empieza;Comienza} a las cuatro", "{Comincia;La lezione comincia;Inizia;La lezione inizia} alle quattro"),
            "teacher": ("{She;My teacher} is very {nice;friendly}", "{Sie;Meine Lehrerin} ist sehr {nett;freundlich}", "{Elle;Ma professeure} est très {sympathique;sympa;gentille}", "{;Ella ;Mi profesora }es muy {simpática;amable}", "{;Lei ;La mia insegnante }è molto {simpatica;gentile}"),
            "homework": ("I write {;new ;the }words", "Ich schreibe {;neue ;die }Wörter", "J'écris {des;les} mots", "Escribo {;las }palabras", "Scrivo {;le ;delle }parole"),
            "likes": ("I {like;love} {sport;sports}", "Ich {mag;liebe} Sport", "J'{aime;adore} le sport", "Me {gusta;encanta} el deporte", "{Mi piace;Amo;Adoro} lo sport"),
        },
        "form": {"language": ("Chinese", "Chinesisch", "{le chinois;chinois}", "{chino;el chino}", "{il cinese;cinese}"),
                 "weekday": ("{Tuesday;on Tuesday}", "{Dienstag;am Dienstag}", "{mardi;le mardi}", "{martes;el martes}", "{martedì;il martedì}"),
                 "likes_most": ("{sport;sports}", "{Sport;der Sport}", "{le sport;sport}", "{el deporte;deporte}", "{lo sport;sport}")},
        "need": {"learn": ("chinese", "chinesisch", "chinois", "chino", "cinese"), "school": ("home", "hause", "maison", "casa", "casa"), "days": ("tuesday+friday", "dienstag+freitag", "mardi+vendredi", "martes+viernes", "martedi+venerdi"),
                 "start": ("four;4", "vier;4", "quatre;4", "cuatro;4", "quattro;4"), "teacher": ("nice;friendly", "nett;freundlich", "sympathique;sympa;gentille", "simpatica;amable", "simpatica;gentile"), "homework": ("write", "schreibe", "ecris", "escribo", "scrivo"),
                 "likes": ("sport;sports", "sport", "sport", "deporte", "sport")},
    },
}

QUESTIONS = {
    "learn": ("{What;Which} language {are you learning;do you learn;do you study;are you studying}?", "Welche Sprache {lernen Sie;lernst du}?", "{Quelle langue apprenez-vous;Vous apprenez quelle langue;Quelle langue est-ce que vous apprenez;Tu apprends quelle langue}?", "¿Qué {idioma;lengua} {aprende;estudia;aprendes;estudias}?",
              "{Che;Quale} lingua {impara;studia;impari;studi}?"),
    "school": ("Where do you study?", "Wo {lernen Sie;lernst du;studieren Sie}?", "{Où étudiez-vous;Vous étudiez où;Où est-ce que vous étudiez;Tu étudies où}?", "¿Dónde {estudia;estudias}?", "Dove {studia;studi}?"),
    "days": ("{When;What days;On what days} do you have lessons?", "{Wann;An welchen Tagen} haben Sie Unterricht?", "{Quels jours avez-vous cours;Quand avez-vous cours;Vous avez cours quand;Vous avez cours quels jours}?", "¿{Qué días;Cuándo} tiene {clase;clases}?", "{Quando;In che giorni;Che giorni} ha lezione?"),
    "start": ("{When;What time} does the lesson {start;begin}?", "{Wann;Um wie viel Uhr} beginnt der Unterricht?", "{À quelle heure commence le cours;Le cours commence à quelle heure;Quand commence le cours;À quelle heure est-ce que le cours commence}?", "¿{A qué hora;Cuándo} {empieza;comienza} la clase?", "{A che ora;Quando} {comincia;inizia} la lezione?"),
    "teacher": ("What is your teacher like?", "Wie ist Ihre Lehrerin?", "Comment est votre professeure?", "¿Cómo es su profesora?", "Com'è la Sua insegnante?"),
    "homework": ("What do you do for homework?", "Was machen Sie als Hausaufgabe?", "Qu'est-ce que vous faites comme devoirs?", "¿Qué hace de deberes?", "Che compiti fa a casa?"),
    "likes": ("What do you like?", "Was {mögen Sie;magst du}?", "{Qu'est-ce que vous aimez;Vous aimez quoi;Qu'aimez-vous;Qu'est-ce que tu aimes}?", "¿Qué {le;te} gusta?", "{Che cosa;Cosa;Che} {Le;ti} piace?"),
    "card": ("What is your student card number?", "Wie ist die Nummer Ihres Studentenausweises?", "Quel est le numéro de votre carte d'étudiant?", "¿Cuál es su número de carné?", "Qual è il Suo numero di tessera?"),
    "room": ("Where is the classroom?", "Wo ist {der Klassenraum;das Klassenzimmer;der Kursraum}?", "{Où est la salle de classe;Où est la salle;La salle est où;Où se trouve la salle}?", "¿Dónde está {el aula;la clase}?", "{Dov'è l'aula;Dove si trova l'aula;Dov'è la classe}?"),
    "price": ("How much {is the course;does the course cost}?", "{Was;Wie viel} kostet der Kurs?", "{Combien coûte le cours;Le cours coûte combien;C'est combien, le cours}?", "¿Cuánto {cuesta;vale} el curso?", "Quanto costa il corso?"),
    "pen": ("{Do you have;Have you got;Can I have} a pen{;, please}?", "{Haben Sie;Hast du} {;bitte }einen {Stift;Kugelschreiber;Kuli}?", "{Vous avez;Avez-vous;Tu as;Est-ce que vous avez} un stylo?", "¿{Tiene;Tienes} un {bolígrafo;boli}?", "{Ha;Hai} una penna?"),
}
ASK = {
    "learn": ("Ask which language they are learning.", "Fragen Sie, welche Sprache gelernt wird.", "Demandez quelle langue votre interlocuteur apprend.", "Pregunte qué idioma aprende.", "Chiedete che lingua impara.", "Спросите, какой язык учит собеседник.", "Спитайте, яку мову вивчає співрозмовник."),
    "school": ("Ask where they study.", "Fragen Sie nach dem Ort: wo?", "Demandez où il étudie.", "Pregunte dónde estudia.", "Chiedete dove studia.", "Спросите, где он учится.", "Спитайте, де він навчається."),
    "start": ("Ask when the lesson starts.", "Fragen Sie nach dem Beginn des Unterrichts.", "Demandez à quelle heure le cours commence.", "Pregunte a qué hora empieza la clase.", "Chiedete a che ora comincia la lezione.", "Спросите, когда начинается урок.", "Спитайте, коли починається урок."),
    "likes": ("Ask what they like.", "Fragen Sie, was Ihr Partner mag.", "Demandez ce qu'il aime.", "Pregunte qué le gusta.", "Chiedete che cosa gli piace.", "Спросите, что он любит.", "Спитайте, що він любить."),
    "room": ("You are at the school. Ask where the classroom is.", "Sie sind in der Schule. Fragen Sie nach dem Klassenraum.", "Vous êtes à l'école. Demandez où est la salle.", "Está en la escuela. Pregunte dónde está el aula.", "Siete a scuola. Chiedete dov'è l'aula.", "Вы в школе. Спросите, где класс.", "Ви в школі. Спитайте, де клас."),
    "price": ("Ask the price of the course.", "Fragen Sie nach dem Preis des Kurses.", "Demandez le prix du cours.", "Pregunte el precio del curso.", "Chiedete il prezzo del corso.", "Спросите, сколько стоит курс.", "Спитайте, скільки коштує курс."),
    "pen": ("You have nothing to write with. Ask for a pen.", "Sie haben nichts zum Schreiben. Fragen Sie nach einem Stift.", "Vous n'avez rien pour écrire. Demandez un stylo.", "No tiene con qué escribir. Pida un bolígrafo.", "Non avete niente per scrivere. Chiedete una penna.", "Вам нечем писать. Спросите, есть ли ручка.", "Вам нема чим писати. Спитайте, чи є ручка."),
}
ASK_THING = {"learn": "phone", "school": "house", "start": "clock", "likes": "girl", "room": "door", "price": "coin", "pen": "paper"}

_BYE = ("{Thank you;Thank you very much;Thanks}. {Goodbye;Bye}.", "{Danke;Vielen Dank;Danke schön}. {Auf Wiedersehen;Tschüss}.", "Merci{; beaucoup}. Au revoir.", "{Gracias;Muchas gracias}. {Adiós;Hasta luego}.",
        "Grazie{; mille}. {Arrivederci;ArrivederLa}.")
#: Сценки: (что появится, реплика собеседника, что сделать, что сказать).
SCENES = {
    "lesson": [
        ("clock", ("Good morning. The lesson started at nine. It is ten past nine.", "Guten Morgen. Der Unterricht hat um neun begonnen. Es ist zehn nach neun.", "Bonjour. Le cours a commencé à neuf heures. Il est neuf heures dix.", "Buenos días. La clase empezó a las nueve. Son las nueve y diez.", "Buongiorno. La lezione è cominciata alle nove. Sono le nove e dieci."),
         ("Say good morning and say sorry.", "Grüßen Sie und entschuldigen Sie sich.", "Saluez et excusez-vous.", "Salude y pida perdón.", "Salutate e chiedete scusa.", "Поздоровайтесь и извинитесь.", "Привітайтеся й вибачтеся."),
         ("{Good morning;Hello}. {Sorry;I am sorry;I am very sorry}.", "{Guten Morgen;Guten Tag;Hallo}. {Entschuldigung;Entschuldigen Sie;Es tut mir leid;Tut mir leid}.", "Bonjour. {Excusez-moi;Pardon;Je suis désolé;Je suis désolée;Désolé;Désolée}.", "{Buenos días;Hola}. {Perdón;Perdone;Lo siento;Disculpe}.",
          "{Buongiorno;Salve}. {Scusi;Mi scusi;Mi dispiace}.")),
        ("paper", ("All right. Open your book at page twelve, please.", "Schon gut. Öffnen Sie bitte das Buch auf Seite zwölf.", "Ce n'est pas grave. Ouvrez votre livre à la page douze, s'il vous plaît.", "No pasa nada. Abra el libro en la página doce, por favor.", "Non importa. Apra il libro a pagina dodici, per favore."),
         ("Say you do not have a book.", "Sagen Sie, dass Sie kein Buch haben.", "Dites que vous n'avez pas de livre.", "Diga que no tiene libro.", "Dite che non avete il libro.", "Скажите, что у вас нет книги.", "Скажіть, що у вас немає книжки."),
         ("I {do not have;have not got} {a;my;the} book.", "Ich habe {kein Buch;mein Buch nicht}.", "Je n'ai pas {de;mon;le} livre.", "No tengo {;el ;mi }libro.", "Non ho {il;un;il mio} libro.")),
        ("girl", ("You can read with Ann. What does the first word mean?", "Sie können mit Ann lesen. Was bedeutet das erste Wort?", "Vous pouvez lire avec Ann. Que veut dire le premier mot?", "Puede leer con Ann. ¿Qué significa la primera palabra?", "Può leggere con Ann. Che cosa significa la prima parola?"),
         ("Say you do not know.", "Sagen Sie, dass Sie es nicht wissen.", "Dites que vous ne savez pas.", "Diga que no lo sabe.", "Dite che non lo sapete.", "Скажите, что не знаете.", "Скажіть, що не знаєте."),
         ("{Sorry, ;}I do not know.", "{;Entschuldigung, }ich weiß {es;das} nicht.", "{;Pardon, }je ne sais pas.", "{;Perdón, }no {;lo }sé.", "{;Scusi, }non {;lo }so.")),
        ("sun", ("It means \"star\". Now write a sentence with this word.", "Es bedeutet „Stern“. Schreiben Sie jetzt einen Satz mit diesem Wort.", "Il veut dire « étoile ». Maintenant, écrivez une phrase avec ce mot.", "Significa «estrella». Ahora escriba una frase con esta palabra.", "Significa «stella». Adesso scriva una frase con questa parola."),
         ("You did not catch it. Ask her to repeat.", "Sie haben es nicht verstanden. Bitten Sie um Wiederholung.", "Vous n'avez pas compris. Demandez de répéter.", "No lo ha entendido. Pida que lo repita.", "Non avete capito. Chiedete di ripetere.", "Вы не расслышали. Попросите повторить.", "Ви не розчули. Попросіть повторити."),
         ("{Can;Could} you repeat {that;it}{;, please}?", "{Können;Könnten} Sie das {;bitte }wiederholen?", "{Vous pouvez;Pouvez-vous;Est-ce que vous pouvez;Pourriez-vous} répéter{;, s'il vous plaît}?", "¿{Puede;Podría} repetir{;, por favor}?", "{Può;Potrebbe} ripetere{;, per favore}?")),
        ("house", ("Write a sentence, please. You can finish it at home.", "Schreiben Sie bitte einen Satz. Sie können ihn zu Hause fertig schreiben.", "Écrivez une phrase, s'il vous plaît. Vous pouvez finir à la maison.", "Escriba una frase, por favor. Puede terminarla en casa.", "Scriva una frase, per favore. Può finirla a casa."),
         ("Ask when the next lesson is.", "Fragen Sie nach dem nächsten Unterricht.", "Demandez quand est le prochain cours.", "Pregunte cuándo es la próxima clase.", "Chiedete quando è la prossima lezione.", "Спросите, когда следующий урок.", "Спитайте, коли наступний урок."),
         ("When is the next lesson?", "Wann ist {der nächste Unterricht;die nächste Stunde}?", "{Quand est le prochain cours;Le prochain cours est quand;C'est quand, le prochain cours}?", "¿Cuándo es la próxima clase?", "{Quando è;Quand'è} la prossima lezione?")),
        ("tree", ("On Thursday at nine. You work very well!", "Am Donnerstag um neun. Sie arbeiten sehr gut!", "Jeudi à neuf heures. Vous travaillez très bien!", "El jueves a las nueve. ¡Trabaja muy bien!", "Giovedì alle nove. Lavora molto bene!"),
         ("Thank the teacher and say goodbye.", "Bedanken und verabschieden Sie sich.", "Remerciez et dites au revoir.", "Dé las gracias y despídase.", "Ringraziate e salutate.", "Поблагодарите учительницу и попрощайтесь.", "Подякуйте вчительці й попрощайтеся."), _BYE),
    ],
    "course": [
        ("door", ("Good afternoon. How can I help you?", "Guten Tag. Wie kann ich Ihnen helfen?", "Bonjour. Je peux vous aider?", "Buenas tardes. ¿En qué puedo ayudarle?", "Buongiorno. Come posso aiutarLa?"),
         ("Say hello. You want to take a language course.", "Grüßen Sie: Sie möchten einen Sprachkurs machen.", "Saluez : vous voulez faire un cours de langue.", "Salude: quiere hacer un curso de idiomas.", "Salutate: volete fare un corso di lingua.", "Поздоровайтесь: вы хотите пройти языковой курс.", "Привітайтеся: ви хочете пройти мовний курс."),
         ("{Hello;Good afternoon;Hi}. I {want;would like} to {take;do} a language course.", "{Guten Tag;Hallo}. Ich {möchte;will} einen Sprachkurs machen.", "Bonjour. Je {voudrais;veux} {faire;suivre;prendre} un cours de langue.", "{Buenas tardes;Hola;Buenos días}. {Quiero;Quisiera} hacer un curso de {idiomas;idioma}.",
          "{Buongiorno;Salve}. {Vorrei;Voglio} fare un corso di {lingua;lingue}.")),
        ("sun", ("Gladly. When can you come: in the morning or in the evening?", "Gern. Wann können Sie kommen: am Morgen oder am Abend?", "Avec plaisir. Quand pouvez-vous venir : le matin ou le soir?", "Con mucho gusto. ¿Cuándo puede venir: por la mañana o por la tarde?", "Volentieri. Quando può venire: la mattina o la sera?"),
         ("Say you can come in the morning.", "Sagen Sie: am Morgen.", "Dites : le matin.", "Diga que por la mañana.", "Dite: la mattina.", "Скажите: утром.", "Скажіть: уранці."),
         ("{;I can come }in the morning.", "{Am Morgen;Ich kann am Morgen kommen}.", "{;Je peux venir }le matin.", "{;Puedo venir }por la mañana.", "{;Posso venire }{la mattina;di mattina}.")),
        ("paper", ("Good. Morning lessons are on Monday and Thursday.", "Gut. Am Morgen ist Unterricht am Montag und Donnerstag.", "Bien. Le matin, il y a cours le lundi et le jeudi.", "Bien. Por la mañana hay clase los lunes y los jueves.", "Bene. La mattina c'è lezione il lunedì e il giovedì."),
         ("Ask how much the course is.", "Fragen Sie nach dem Preis.", "Demandez le prix du cours.", "Pregunte el precio del curso.", "Chiedete il prezzo del corso.", "Спросите, сколько стоит курс.", "Спитайте, скільки коштує курс."),
         ("How much {is the course;does the course cost;is it;does it cost}?", "{Was;Wie viel} kostet {der Kurs;das;er}?", "{Combien coûte le cours;Le cours coûte combien;C'est combien;Ça coûte combien}?", "¿Cuánto {cuesta;vale}{; el curso}?", "Quanto costa{; il corso}?")),
        ("coin", ("Eighty euros a month. The book is included.", "Achtzig Euro im Monat. Das Buch ist inklusive.", "Quatre-vingts euros par mois. Le livre est compris.", "Ochenta euros al mes. El libro está incluido.", "Ottanta euro al mese. Il libro è compreso."),
         ("Say: good, and ask when the course starts.", "Sagen Sie „gut“ und fragen Sie nach dem Beginn.", "Dites « bien » et demandez quand le cours commence.", "Diga «bien» y pregunte cuándo empieza el curso.", "Dite «bene» e chiedete quando comincia il corso.", "Скажите «хорошо» и спросите, когда начинается курс.", "Скажіть «добре» і спитайте, коли починається курс."),
         ("{Good;All right;OK}. When does {the course;it} {start;begin}?", "{Gut;In Ordnung;Okay}. Wann beginnt {der Kurs;er}?", "{Bien;Très bien;D'accord}. {Quand commence le cours;Le cours commence quand;Quand est-ce que le cours commence;Ça commence quand}?", "{Bien;Muy bien;Vale;De acuerdo}. ¿Cuándo {empieza;comienza}{; el curso}?",
          "{Bene;Va bene;D'accordo}. Quando {comincia;inizia}{; il corso}?")),
        ("clock", ("Next Monday at ten. What is your name?", "Nächsten Montag um zehn. Wie heißen Sie?", "Lundi prochain à dix heures. Comment vous appelez-vous?", "El próximo lunes a las diez. ¿Cómo se llama?", "Lunedì prossimo alle dieci. Come si chiama?"),
         ("Say your name is Alex.", "Sagen Sie: Ihr Name ist Alex.", "Dites que vous vous appelez Alex.", "Diga que se llama Alex.", "Dite che vi chiamate Alex.", "Скажите, что вас зовут Alex.", "Скажіть, що вас звати Alex."),
         ("{My name is;I am} Alex.", "{Ich heiße;Mein Name ist;Ich bin} Alex.", "{Je m'appelle;Je suis;Mon nom est} Alex.", "{Me llamo;Mi nombre es;Soy} Alex.", "{Mi chiamo;Il mio nome è;Sono} Alex.")),
        ("tree", ("Thank you, Alex. See you on Monday!", "Danke, Alex. Bis Montag!", "Merci, Alex. À lundi!", "Gracias, Alex. ¡Hasta el lunes!", "Grazie, Alex. A lunedì!"),
         ("Thank her and say goodbye.", "Bedanken und verabschieden Sie sich.", "Remerciez et dites au revoir.", "Dé las gracias y despídase.", "Ringraziate e salutate.", "Поблагодарите и попрощайтесь.", "Подякуйте й попрощайтеся."), _BYE),
    ],
}

#: Слушание: (что появится, что звучит, вопрос, три ответа — верный первым).
LISTEN = [
    ("clock", ("Attention, please! Today the lesson does not start at nine. It starts at ten, in room five.", "Achtung, bitte! Heute beginnt der Unterricht nicht um neun. Er beginnt um zehn, in Raum fünf.", "Votre attention, s'il vous plaît! Aujourd'hui, le cours ne commence pas à neuf heures. Il commence à dix heures, salle cinq.",
               "¡Atención, por favor! Hoy la clase no empieza a las nueve. Empieza a las diez, en el aula cinco.", "Attenzione, per favore! Oggi la lezione non comincia alle nove. Comincia alle dieci, nell'aula cinque."),
     ("When does the lesson start today?", "Wann beginnt heute der Unterricht?", "À quelle heure commence le cours aujourd'hui ?", "¿A qué hora empieza hoy la clase?", "A che ora comincia oggi la lezione?", "Когда сегодня начинается урок?", "Коли сьогодні починається урок?"),
     ("10:00", "9:00", "5:00")),
    ("paper", ("For Friday, read the text on page twenty and learn ten words. You do not have to write anything.", "Lesen Sie bis Freitag den Text auf Seite zwanzig und lernen Sie zehn Wörter. Schreiben müssen Sie nichts.", "Pour vendredi, lisez le texte à la page vingt et apprenez dix mots. Vous n'avez rien à écrire.",
               "Para el viernes, lea el texto de la página veinte y aprenda diez palabras. No tiene que escribir nada.", "Per venerdì legga il testo a pagina venti e impari dieci parole. Non deve scrivere niente."),
     ("What is the homework?", "Was ist die Hausaufgabe?", "Quels sont les devoirs ?", "¿Qué deberes hay?", "Quali sono i compiti?", "Что задано на дом?", "Що задано додому?"),
     (("read and learn words", "lesen und Wörter lernen", "lire et apprendre des mots", "leer y aprender palabras", "leggere e imparare parole", "читать и учить слова", "читати й учити слова"), ("write a text", "einen Text schreiben", "écrire un texte", "escribir un texto", "scrivere un testo", "написать текст", "написати текст"),
      ("only read", "nur lesen", "seulement lire", "solo leer", "solo leggere", "только читать", "лише читати"))),
    ("boy", ("Do you like school, Tommy? — Yes, but not everything. I like music. I do not like sport.", "Magst du die Schule, Tommy? — Ja, aber nicht alles. Ich mag Musik. Sport mag ich nicht.", "Tu aimes l'école, Tommy? — Oui, mais pas tout. J'aime la musique. Je n'aime pas le sport.",
             "¿Te gusta la escuela, Tommy? — Sí, pero no todo. Me gusta la música. El deporte no me gusta.", "Ti piace la scuola, Tommy? — Sì, ma non tutto. Mi piace la musica. Lo sport non mi piace."),
     ("What does Tommy like?", "Was mag Tommy?", "Qu'est-ce que Tommy aime ?", "¿Qué le gusta a Tommy?", "Che cosa piace a Tommy?", "Что любит Томми?", "Що любить Томмі?"),
     (("music", "Musik", "la musique", "la música", "la musica", "музыку", "музику"), ("sport", "Sport", "le sport", "el deporte", "lo sport", "спорт", "спорт"), ("everything", "alles", "tout", "todo", "tutto", "всё", "усе"))),
    ("coin", ("How much is the course? — Ninety euros. And the book? — The book is fifteen euros.", "Was kostet der Kurs? — Neunzig Euro. Und das Buch? — Das Buch kostet fünfzehn Euro.", "Combien coûte le cours? — Quatre-vingt-dix euros. Et le livre? — Le livre coûte quinze euros.", "¿Cuánto cuesta el curso? — Noventa euros. ¿Y el libro? — El libro cuesta quince euros.",
              "Quanto costa il corso? — Novanta euro. E il libro? — Il libro costa quindici euro."),
     ("How much is the book?", "Was kostet das Buch?", "Combien coûte le livre ?", "¿Cuánto cuesta el libro?", "Quanto costa il libro?", "Сколько стоит книга?", "Скільки коштує книжка?"),
     ("15 €", "50 €", "5 €")),
    ("girl", ("Ann, how many languages do you speak? — Two. And now I am learning the third one.", "Ann, wie viele Sprachen sprichst du? — Zwei. Und jetzt lerne ich die dritte.", "Ann, tu parles combien de langues? — Deux. Et maintenant, j'apprends la troisième.", "Ann, ¿cuántos idiomas hablas? — Dos. Y ahora aprendo el tercero.",
              "Ann, quante lingue parli? — Due. E adesso imparo la terza."),
     ("How many languages does Ann speak already?", "Wie viele Sprachen spricht Ann schon?", "Combien de langues Ann parle-t-elle déjà ?", "¿Cuántos idiomas habla ya Ann?", "Quante lingue parla già Ann?", "На скольких языках Энн уже говорит?", "Скількома мовами Енн уже розмовляє?"),
     ("2", "3", "4")),
    ("house", ("Hello, this is the language school. The test is not on Wednesday. It is on Saturday at eleven. Please bring a pen.", "Guten Tag, hier ist die Sprachschule. Der Test ist nicht am Mittwoch. Er ist am Samstag um elf. Bitte bringen Sie einen Stift mit.", "Bonjour, ici l'école de langues. Le test n'est pas mercredi. Il a lieu samedi à onze heures. Apportez un stylo, s'il vous plaît.",
               "Buenos días, es la escuela de idiomas. El examen no es el miércoles. Es el sábado a las once. Traiga un bolígrafo, por favor.", "Buongiorno, è la scuola di lingue. Il test non è mercoledì. È sabato alle undici. Porti una penna, per favore."),
     ("When is the test?", "Wann ist der Test?", "Quand est le test ?", "¿Cuándo es el examen?", "Quando è il test?", "Когда тест?", "Коли тест?"),
     (("Saturday, 11:00", "Samstag, 11 Uhr", "samedi, 11 h", "sábado, 11:00", "sabato, 11:00", "суббота, 11:00", "субота, 11:00"), ("Wednesday, 11:00", "Mittwoch, 11 Uhr", "mercredi, 11 h", "miércoles, 11:00", "mercoledì, 11:00", "среда, 11:00", "середа, 11:00"),
      ("Saturday, 12:00", "Samstag, 12 Uhr", "samedi, 12 h", "sábado, 12:00", "sabato, 12:00", "суббота, 12:00", "субота, 12:00"))),
]

#: Чтение: текст и шесть утверждений (верно ли, что появится, утверждение).
READ = [
    (("STAR LANGUAGE SCHOOL. New courses for beginners start on 5 September. Lessons are on Monday and Wednesday from 18 to 20. There are only eight students in a group. The first lesson is free. The course costs 80 euros a month, the book is 15 euros. On Saturday the school is open from 10 to 14, on Sunday it is closed.",
      "SPRACHSCHULE STERN. Neue Kurse für Anfänger beginnen am 5. September. Der Unterricht ist am Montag und Mittwoch von 18 bis 20 Uhr. In einer Gruppe sind nur acht Personen. Die erste Stunde ist kostenlos. Der Kurs kostet 80 Euro im Monat, das Buch 15 Euro. Am Samstag ist die Schule von 10 bis 14 Uhr geöffnet, am Sonntag geschlossen.",
      "ÉCOLE DE LANGUES ÉTOILE. Les nouveaux cours pour débutants commencent le 5 septembre. Les cours ont lieu le lundi et le mercredi de 18 h à 20 h. Il y a seulement huit personnes par groupe. Le premier cours est gratuit. Le cours coûte 80 euros par mois, le livre 15 euros. Le samedi, l'école est ouverte de 10 h à 14 h ; le dimanche, elle est fermée.",
      "ESCUELA DE IDIOMAS ESTRELLA. Los nuevos cursos para principiantes empiezan el 5 de septiembre. Las clases son los lunes y miércoles de 18 a 20. En cada grupo hay solo ocho personas. La primera clase es gratis. El curso cuesta 80 euros al mes y el libro, 15 euros. El sábado la escuela abre de 10 a 14; el domingo está cerrada.",
      "SCUOLA DI LINGUE STELLA. I nuovi corsi per principianti cominciano il 5 settembre. Le lezioni sono il lunedì e il mercoledì dalle 18 alle 20. In ogni gruppo ci sono solo otto persone. La prima lezione è gratis. Il corso costa 80 euro al mese, il libro 15 euro. Il sabato la scuola è aperta dalle 10 alle 14, la domenica è chiusa."),
     [(True, "sun", ("The courses start in September", "Die Kurse beginnen im September", "Les cours commencent en septembre", "Los cursos empiezan en septiembre", "I corsi cominciano a settembre")),
      (False, "clock", ("The lessons are in the morning", "Der Unterricht ist am Morgen", "Les cours sont le matin", "Las clases son por la mañana", "Le lezioni sono di mattina")),
      (True, "coin", ("You do not pay for the first lesson", "Die erste Stunde kostet nichts", "On ne paie pas le premier cours", "La primera clase no se paga", "La prima lezione non si paga")),
      (False, "girl", ("There are twenty students in a group", "In einer Gruppe sind zwanzig Personen", "Il y a vingt personnes par groupe", "En cada grupo hay veinte personas", "In ogni gruppo ci sono venti persone")),
      (True, "door", ("The school is closed on Sunday", "Am Sonntag ist die Schule geschlossen", "L'école est fermée le dimanche", "La escuela está cerrada el domingo", "La scuola è chiusa la domenica")),
      (False, "paper", ("The book is free", "Das Buch ist kostenlos", "Le livre est gratuit", "El libro es gratis", "Il libro è gratis"))]),
    (("Hi Tommy! My new course is very good. There are ten of us, and our teacher is called Margaret. We speak a lot and sing songs. Writing is difficult, but reading is easy. We have a test on Friday. Can we learn together on Thursday after lunch? I have the book, please bring your computer. See you soon! Nina",
      "Hallo Tommy! Mein neuer Kurs ist sehr gut. Wir sind zehn Personen, und unsere Lehrerin heißt Margaret. Wir sprechen viel und singen Lieder. Schreiben ist schwer, aber Lesen ist leicht. Am Freitag haben wir einen Test. Können wir am Donnerstag nach dem Mittagessen zusammen lernen? Ich habe das Buch, bring bitte deinen Computer mit. Bis bald! Nina",
      "Salut Tommy! Mon nouveau cours est très bien. Nous sommes dix, et notre professeure s'appelle Margaret. Nous parlons beaucoup et nous chantons. Écrire, c'est difficile, mais lire, c'est facile. Vendredi, nous avons un test. On peut travailler ensemble jeudi après le déjeuner? J'ai le livre, apporte ton ordinateur, s'il te plaît. À bientôt! Nina",
      "¡Hola, Tommy! Mi nuevo curso es muy bueno. Somos diez y nuestra profesora se llama Margaret. Hablamos mucho y cantamos canciones. Escribir es difícil, pero leer es fácil. El viernes tenemos un examen. ¿Podemos estudiar juntos el jueves después de comer? Yo tengo el libro; trae tu ordenador, por favor. ¡Hasta pronto! Nina",
      "Ciao Tommy! Il mio nuovo corso è molto bello. Siamo in dieci e la nostra insegnante si chiama Margaret. Parliamo molto e cantiamo canzoni. Scrivere è difficile, ma leggere è facile. Venerdì abbiamo un test. Possiamo studiare insieme giovedì dopo pranzo? Io ho il libro, porta il tuo computer, per favore. A presto! Nina"),
     [(True, "woman", ("The teacher is called Margaret", "Die Lehrerin heißt Margaret", "La professeure s'appelle Margaret", "La profesora se llama Margaret", "L'insegnante si chiama Margaret")),
      (False, "paper", ("Reading is difficult for Nina", "Lesen ist für Nina schwer", "Lire est difficile pour Nina", "Leer es difícil para Nina", "Leggere è difficile per Nina")),
      (True, "clock", ("The test is on Friday", "Der Test ist am Freitag", "Le test est vendredi", "El examen es el viernes", "Il test è venerdì")),
      (False, "boy", ("Tommy must bring the book", "Tommy soll das Buch mitbringen", "Tommy doit apporter le livre", "Tommy tiene que traer el libro", "Tommy deve portare il libro")),
      (True, "girl", ("They sing in the lessons", "Im Unterricht singen sie", "Ils chantent en cours", "En clase cantan", "A lezione cantano")),
      (False, "sun", ("Nina wants to study on Saturday", "Nina möchte am Samstag lernen", "Nina veut travailler samedi", "Nina quiere estudiar el sábado", "Nina vuole studiare sabato"))]),
]

#: Второй рассказ: пункт и что должно прозвучать (обозначения — planet_exam.covered).
STORY = (
    (("What you are learning", "Was Sie lernen", "Ce que vous apprenez", "Qué aprende", "Che cosa imparate", "Что вы учите", "Що ви вивчаєте"),
     ("learn;learning;study;studying", "lerne", "apprends;etudie", "aprendo;estudio;aprendiendo;estudiando", "imparo;studio")),
    (("When you study", "Wann Sie lernen", "Quand vous étudiez", "Cuándo estudia", "Quando studiate", "Когда вы занимаетесь", "Коли ви займаєтеся"),
     ("day;morning;evening;weekend;afternoon;week;monday;night", "tag;morgen;abend;wochenende;nachmittag;woche;montag", "jour;matin;soir;semaine;lundi;apres midi", "dia;dias;manana;tarde;noche;semana;lunes", "giorno;giorni;mattina;sera;settimana;lunedi;pomeriggio")),
    (("How you learn: read, listen, write", "Wie Sie lernen: lesen, hören, schreiben", "Comment : lire, écouter, écrire", "Cómo: leer, escuchar, escribir", "Come: leggere, ascoltare, scrivere", "Как учите: читаете, слушаете, пишете", "Як вивчаєте: читаєте, слухаєте, пишете"),
     ("read;listen;write;repeat;watch", "lese;hore;schreibe;wiederhole;sehe", "lis;ecoute;ecris;repete;regarde", "leo;escucho;escribo;repito;veo", "leggo;ascolto;scrivo;ripeto;guardo")),
    (("What is difficult or easy for you", "Was schwer oder leicht ist", "Ce qui est difficile ou facile", "Qué es difícil o fácil", "Che cosa è difficile o facile", "Что для вас трудно или легко", "Що для вас важко чи легко"),
     ("difficult;easy;hard", "schwer;leicht;schwierig;einfach", "difficile;facile", "dificil;facil", "difficile;facile")),
    (("Why you are learning", "Warum Sie lernen", "Pourquoi vous apprenez", "Por qué aprende", "Perché studiate", "Зачем вам это", "Навіщо вам це"),
     ("because;want;would like;need;like", "weil;mochte;will;brauche;denn", "parce;veux;voudrais;besoin;pour", "porque;quiero;quisiera;necesito;para", "perche;voglio;vorrei;bisogno;per")),
)
LETTER = (
    (("Greet the school", "Begrüßen Sie die Schule", "Saluez l'école", "Salude a la escuela", "Salutate la scuola", "Поздоровайтесь", "Привітайтеся"),
     ("hello;dear;good morning;good afternoon;hi", "guten tag;guten morgen;hallo;sehr geehrte;liebe", "bonjour;madame;monsieur", "hola;buenos dias;buenas tardes;estimados;estimada", "buongiorno;salve;gentile;gentili")),
    (("Say you want to take a course", "Schreiben Sie, dass Sie einen Kurs machen möchten", "Dites que vous voulez faire un cours", "Diga que quiere hacer un curso", "Dite che volete fare un corso", "Напишите, что хотите пройти курс", "Напишіть, що хочете пройти курс"),
     ("want+course;would like+course", "mochte+kurs;will+kurs;mochte+sprachkurs", "voudrais+cours;veux+cours", "quiero+curso;quisiera+curso", "vorrei+corso;voglio+corso")),
    (("Say what you can already do", "Schreiben Sie, was Sie schon können", "Dites ce que vous savez déjà faire", "Diga qué sabe ya", "Dite che cosa sapete già fare", "Напишите, что вы уже умеете", "Напишіть, що ви вже вмієте"),
     ("can;know;speak;understand", "kann;spreche;verstehe", "sais;peux;parle;comprends", "se;puedo;hablo;entiendo", "so;posso;parlo;capisco")),
    (("Say when you have time", "Schreiben Sie, wann Sie Zeit haben", "Dites quand vous avez le temps", "Diga cuándo tiene tiempo", "Dite quando avete tempo", "Напишите, когда у вас есть время", "Напишіть, коли у вас є час"),
     ("morning;evening;afternoon;monday;tuesday;wednesday;thursday;friday;saturday;weekend", "morgen;abend;nachmittag;montag;dienstag;mittwoch;donnerstag;freitag;samstag;wochenende", "matin;soir;apres midi;lundi;mardi;mercredi;jeudi;vendredi;samedi;week end", "manana;tarde;noche;lunes;martes;miercoles;jueves;viernes;sabado",
      "mattina;sera;pomeriggio;lunedi;martedi;mercoledi;giovedi;venerdi;sabato")),
    (("Ask the price", "Fragen Sie nach dem Preis", "Demandez le prix", "Pregunte el precio", "Chiedete il prezzo", "Спросите цену", "Спитайте ціну"),
     ("?+how much;?+price;?+cost", "?+kostet;?+preis", "?+combien;?+prix;?+coute", "?+cuanto;?+precio;?+cuesta", "?+quanto;?+prezzo;?+costa")),
    (("Thank them and say goodbye", "Bedanken und verabschieden Sie sich", "Remerciez et dites au revoir", "Dé las gracias y despídase", "Ringraziate e salutate", "Поблагодарите и попрощайтесь", "Подякуйте й попрощайтеся"),
     ("thank;thanks;bye;goodbye;best wishes;regards", "danke;dank;grusse;grussen;wiedersehen", "merci;au revoir;cordialement", "gracias;adios;saludos;saludo", "grazie;arrivederci;saluti")),
)
#: Образцы: по ним тесты проверяют, что хорошему ответу хватает слов и пунктов.
SAMPLE = {
    "story": ("I am learning a new language. I study every evening after work. I read short texts, listen to songs and write new words. Reading is easy, but speaking is difficult. I want to travel.",
              "Ich lerne eine neue Sprache. Ich lerne jeden Abend nach der Arbeit. Ich lese kurze Texte, höre Lieder und schreibe neue Wörter. Lesen ist leicht, aber Sprechen ist schwer. Ich möchte viel reisen.",
              "J'apprends une nouvelle langue. J'étudie chaque soir après le travail. Je lis des textes courts, j'écoute des chansons et j'écris des mots. Lire est facile, mais parler est difficile. Je veux voyager.",
              "Aprendo un idioma nuevo. Estudio cada noche después del trabajo. Leo textos cortos, escucho canciones y escribo palabras nuevas. Leer es fácil, pero hablar es difícil. Quiero viajar mucho.",
              "Imparo una lingua nuova. Studio ogni sera dopo il lavoro. Leggo testi brevi, ascolto canzoni e scrivo parole nuove. Leggere è facile, ma parlare è difficile. Voglio viaggiare molto."),
    "letter": ("Hello, I would like to take a language course at your school. I can read and understand short texts. I have time on Monday and on Friday evening. How much is the course? Thank you very much. Best wishes, Alex",
               "Guten Tag, ich möchte einen Kurs an Ihrer Schule machen. Ich kann schon kurze Texte lesen und verstehen. Am Montag und am Freitag habe ich am Abend Zeit. Was kostet der Kurs? Vielen Dank und viele Grüße, Alex",
               "Bonjour, je voudrais faire un cours de langue dans votre école. Je sais déjà lire des textes courts. J'ai le temps le lundi et le vendredi soir. Combien coûte le cours? Merci beaucoup et au revoir, Alex",
               "Buenos días: Quisiera hacer un curso de idiomas en su escuela. Ya sé leer textos cortos y entiendo un poco. Tengo tiempo los lunes y los viernes por la tarde. ¿Cuánto cuesta el curso? Muchas gracias y saludos, Alex",
               "Buongiorno, vorrei fare un corso di lingua nella vostra scuola. So già leggere testi brevi e capisco un po'. Ho tempo il lunedì e il venerdì sera. Quanto costa il corso? Grazie mille e cordiali saluti, Alex"),
}

FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "language": ("Language", "Sprache", "Langue", "Idioma", "Lingua"),
    "weekday": ("Day of the first lesson", "Tag des ersten Unterrichts", "Jour du premier cours", "Día de la primera clase", "Giorno della prima lezione"), "likes_most": ("Interests", "Interessen", "Centres d'intérêt", "Intereses", "Interessi"),
    "card": ("Student card number", "Nummer des Studentenausweises", "Numéro de carte d'étudiant", "Número de carné", "Numero di tessera"),
}

#: Задания рассказов и письма на языке интерфейса.
PROMPT = {
    "self": ("Say how you study, using the card.", "Erzählen Sie nach der Karte, wie Sie lernen.", "Parlez de vos études d'après la carte.", "Hable de sus estudios según la tarjeta.", "Parlate dei vostri studi secondo la scheda.",
             "Расскажите по карточке, как вы учитесь.", "Розкажіть за карткою, як ви вчитеся."),
    "story": ("Say how you learn languages.", "Erzählen Sie, wie Sie Sprachen lernen.", "Dites comment vous apprenez les langues.", "Cuente cómo aprende idiomas.", "Raccontate come imparate le lingue.",
              "Расскажите, как вы учите языки.", "Розкажіть, як ви вивчаєте мови."),
    "letter": ("You want to take a language course. Write to the school.", "Sie möchten einen Sprachkurs machen. Schreiben Sie an die Schule.", "Vous voulez faire un cours de langue. Écrivez à l'école.", "Quiere hacer un curso de idiomas. Escriba a la escuela.", "Volete fare un corso di lingua. Scrivete alla scuola.",
               "Вы хотите пройти языковой курс. Напишите в школу.", "Ви хочете пройти мовний курс. Напишіть до школи."),
}
