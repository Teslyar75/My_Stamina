"""Тема экзамена A1 «Работа»: материал на пяти языках. Только данные, правила — planet_exam.py.

Обозначения и устройство — как в planet_food.py: en | de | fr | es | it | ru | uk; {а;б} — равноправные варианты.
"""
from __future__ import annotations

from stamina.planet_family import _rows

#: Слова темы: просьбы на работе.
WORDS = _rows("""
phone|Turn on the computer, please.|{Machen Sie bitte den Computer an;Mach bitte den Computer an;Schalten Sie bitte den Computer ein;Schalte bitte den Computer ein}.|{Allumez;Allume} l'ordinateur, s'il {vous;te} plaît.|{Encienda;Enciende} {el ordenador;la computadora}, por favor.|{Accenda;Accendi} il computer, per favore.|Включите компьютер, пожалуйста.|Увімкніть комп'ютер, будь ласка.
paper|Send the letter today.|{Schicken Sie;Schick} den Brief heute{; ab}.|{Envoyez;Envoie} la lettre aujourd'hui.|{Envíe;Envía;Mande;Manda} la carta hoy.|{Spedisca;Spedisci;Mandi;Manda} la lettera oggi.|Отправьте письмо сегодня.|Надішліть листа сьогодні.
phone|Call the boss, please.|{Rufen Sie bitte den Chef an;Ruf bitte den Chef an;Rufen Sie bitte die Chefin an}.|{Appelez;Appelle} {le chef;le directeur;la directrice}, s'il {vous;te} plaît.|{Llame;Llama} {al jefe;a la jefa}, por favor.|{Chiami;Chiama} {il capo;il direttore}, per favore.|Позвоните начальнику, пожалуйста.|Зателефонуйте керівникові, будь ласка.
paper|Sign here, please.|{Unterschreiben Sie bitte hier;Unterschreib bitte hier}.|{Signez;Signe} ici, s'il {vous;te} plaît.|{Firme;Firma} aquí, por favor.|{Firmi;Firma} qui, per favore.|Подпишите здесь, пожалуйста.|Підпишіть тут, будь ласка.
clock|Come to work on time.|{Kommen Sie;Komm} pünktlich zur Arbeit.|{Venez;Viens;Arrivez;Arrive} au travail à l'heure.|{Venga;Ven;Llegue;Llega} al trabajo a tiempo.|{Venga;Vieni;Arrivi;Arriva} al lavoro in orario.|Приходите на работу вовремя.|Приходьте на роботу вчасно.
cup|Take a break at twelve.|{Machen Sie;Mach} um zwölf {Uhr ;}{eine ;}Pause.|{Faites;Fais} une pause à {midi;douze heures}.|{Haga;Haz} una pausa a las doce.|{Faccia;Fai} una pausa {alle dodici;a mezzogiorno}.|Сделайте перерыв в двенадцать.|Зробіть перерву о дванадцятій.
bag|Bring your documents tomorrow.|{Bringen Sie morgen Ihre Dokumente mit;Bring morgen deine Dokumente mit;Bringen Sie Ihre Dokumente morgen mit;Bringen Sie morgen Ihre Papiere mit}.|{Apportez vos;Apporte tes} {documents;papiers} demain.|{Traiga sus;Trae tus} {documentos;papeles} mañana.|{Porti i Suoi;Porta i tuoi;Porti i;Porta i} documenti domani.|Принесите завтра документы.|Принесіть завтра документи.
woman|Help the new colleague.|{Helfen Sie;Hilf} {dem neuen Kollegen;der neuen Kollegin}.|{Aidez;Aide} {le nouveau collègue;la nouvelle collègue}.|{Ayude;Ayuda} {al nuevo compañero;a la nueva compañera}.|{Aiuti;Aiuta} {il nuovo;la nuova} collega.|Помогите новому коллеге.|Допоможіть новому колезі.
door|Close the office in the evening.|{Schließen Sie am Abend das Büro;Schließ am Abend das Büro;Schließen Sie das Büro am Abend;Machen Sie am Abend das Büro zu}.|{Fermez;Ferme} le bureau le soir.|{Cierre;Cierra} la oficina por la {noche;tarde}.|{Chiuda;Chiudi} l'ufficio la sera.|Закройте офис вечером.|Зачиніть офіс увечері.
phone|Answer the phone, please.|{Gehen Sie bitte ans Telefon;Geh bitte ans Telefon}.|{Répondez;Réponds} au téléphone, s'il {vous;te} plaît.|{Conteste;Contesta;Responda;Responde} al teléfono, por favor.|{Risponda;Rispondi} al telefono, per favore.|Ответьте на звонок, пожалуйста.|Візьміть слухавку, будь ласка.
paper|Write your name on the list.|{Schreiben Sie Ihren Namen auf die Liste;Schreib deinen Namen auf die Liste}.|{Écrivez votre;Écris ton} nom sur la liste.|{Escriba su;Escribe tu} nombre en la lista.|{Scriva il Suo;Scrivi il tuo} nome sulla lista.|Напишите своё имя в списке.|Напишіть своє ім'я у списку.
house|Work from home on Friday.|{Arbeiten Sie am Freitag zu Hause;Arbeite am Freitag zu Hause;Arbeiten Sie am Freitag von zu Hause}.|{Travaillez;Travaille} à la maison vendredi.|{Trabaje;Trabaja} {desde;en} casa el viernes.|{Lavori;Lavora} {da;a} casa venerdì.|Поработайте в пятницу из дома.|Попрацюйте в п'ятницю з дому.
""")

#: Правило темы: кем и где работают, вчера и сегодня.
RULE = _rows("""
man|I am looking for {a job;work}.|Ich suche {Arbeit;eine Arbeit;einen Job;eine Stelle}.|Je cherche {un travail;du travail;un emploi}.|Busco {trabajo;un trabajo;un empleo}.|Cerco {lavoro;un lavoro}.|Я ищу работу.|Я шукаю роботу.
doctor|She works in a hospital.|Sie arbeitet {in einem;im} Krankenhaus.|Elle travaille {dans un ;à l'}hôpital.|{;Ella }trabaja en un hospital.|{;Lei }lavora in {un ;}ospedale.|Она работает в больнице.|Вона працює в лікарні.
clock|I work from nine to five.|Ich arbeite von neun bis fünf{; Uhr}.|Je travaille de neuf heures à {cinq heures;dix-sept heures}.|Trabajo de nueve a cinco.|Lavoro dalle nove alle cinque.|Я работаю с девяти до пяти.|Я працюю з дев'ятої до п'ятої.
bed|I do not work on Sunday{;s}.|{Ich arbeite am Sonntag nicht;Am Sonntag arbeite ich nicht;Ich arbeite sonntags nicht}.|{Je ne travaille pas le dimanche;Le dimanche, je ne travaille pas}.|{No trabajo los domingos;Los domingos no trabajo;No trabajo el domingo;El domingo no trabajo}.|{Non lavoro la domenica;La domenica non lavoro}.|По воскресеньям я не работаю.|У неділю я не працюю.
man|The boss is in the office.|{Der Chef;Die Chefin} ist im Büro.|{Le chef;Le directeur;La directrice} est au bureau.|{El jefe;La jefa} está en la oficina.|{Il capo;Il direttore} è in ufficio.|Начальник в офисе.|Керівник в офісі.
woman|I can speak three languages.|{Ich kann drei Sprachen sprechen;Ich spreche drei Sprachen;Ich kann drei Sprachen}.|Je {parle;sais parler} trois langues.|{Hablo;Sé hablar} tres idiomas.|{Parlo;So parlare} tre lingue.|Я говорю на трёх языках.|Я розмовляю трьома мовами.
clock|When can I start?|Wann kann ich anfangen?|{Quand est-ce que je peux commencer;Je peux commencer quand;Quand puis-je commencer}?|¿Cuándo puedo empezar?|Quando posso {cominciare;iniziare}?|Когда я могу начать?|Коли я можу почати?
phone|We have a meeting at ten.|{Wir haben um zehn eine Besprechung;Wir haben um zehn Uhr eine Besprechung;Um zehn haben wir eine Besprechung;Wir haben um zehn ein Treffen}.|Nous avons une réunion à dix heures.|Tenemos una reunión a las diez.|Abbiamo una riunione alle dieci.|У нас встреча в десять.|У нас зустріч о десятій.
sun|My {job;work} is interesting.|Meine Arbeit ist interessant.|Mon travail est intéressant.|Mi trabajo es interesante.|Il mio lavoro è interessante.|Моя работа интересная.|Моя робота цікава.
boy|He wants to be a doctor.|Er {möchte;will} Arzt werden.|Il veut {être;devenir} médecin.|{;Él }quiere ser médico.|{;Lui }vuole {fare il;diventare} medico.|Он хочет стать врачом.|Він хоче стати лікарем.
shop|{Last year I worked in a shop;I worked in a shop last year}.|{Letztes Jahr habe ich in einem Geschäft gearbeitet;Ich habe letztes Jahr in einem Geschäft gearbeitet}.|{L'année dernière, j'ai travaillé dans un magasin;J'ai travaillé dans un magasin l'année dernière}.|{El año pasado trabajé en una tienda;Trabajé en una tienda el año pasado}.|{L'anno scorso ho lavorato in un negozio;Ho lavorato in un negozio l'anno scorso}.|В прошлом году я работал в магазине.|Торік я працював у магазині.
coin|How much do you {earn;get} a month?|Wie viel {verdienen Sie;verdienst du} im Monat?|{Combien gagnez-vous par mois;Vous gagnez combien par mois;Tu gagnes combien par mois}?|¿Cuánto {gana;ganas} al mes?|Quanto {guadagna;guadagni} al mese?|Сколько вы зарабатываете в месяц?|Скільки ви заробляєте на місяць?
""")

KEYS = ("job", "where", "starts", "ends", "days", "does", "likes")
NUMBER = "pass"
THING = {"job": "man", "where": "house", "starts": "clock", "ends": "clock", "days": "sun", "does": "cup", "likes": "woman", "pass": "paper"}

LABEL = {
    "job": ("Job", "Beruf", "Profession", "Profesión", "Professione", "Профессия", "Професія"),
    "where": ("Works in", "Arbeitet in", "Travaille", "Trabaja en", "Lavora", "Работает", "Працює"),
    "starts": ("Starts at", "Beginnt um", "Commence à", "Empieza a las", "Comincia alle", "Начинает в", "Починає о"),
    "ends": ("Finishes at", "Endet um", "Finit à", "Termina a las", "Finisce alle", "Заканчивает в", "Закінчує о"),
    "days": ("Days", "Tage", "Jours", "Días", "Giorni", "Дни", "Дні"),
    "does": ("At work", "Bei der Arbeit", "Au travail", "En el trabajo", "Al lavoro", "На работе", "На роботі"),
    "likes": ("Likes", "Mag", "Aime", "Le gusta", "Ama", "Нравится", "Подобається"),
    "pass": ("Staff number", "Personalnummer", "Numéro d'employé", "Número de empleado", "Numero di dipendente", "Табельный номер", "Табельний номер"),
    "name": ("Name", "Name", "Prénom", "Nombre", "Nome", "Имя", "Ім'я"),
    "position": ("Job", "Beruf", "Profession", "Profesión", "Professione", "Профессия", "Професія"),
    "company": ("Place of work", "Arbeitsort", "Lieu de travail", "Lugar de trabajo", "Luogo di lavoro", "Место работы", "Місце роботи"),
    "begin": ("Work starts at", "Arbeitsbeginn", "Début du travail", "Hora de entrada", "Inizio del lavoro", "Начало работы", "Початок роботи"),
}

#: Карточки: fact — что видит пилот, say — что он отвечает, form — бланк, need — что должно прозвучать в рассказе.
CARDS = {
    "laura": {
        "who": "woman", "pass": "4719", "name": "Laura",
        "fact": {
            "job": ("cook", "Köchin", "cuisinière", "cocinera", "cuoca", "повар", "кухарка"),
            "where": ("restaurant", "Restaurant", "dans un restaurant", "un restaurante", "in un ristorante", "в ресторане", "у ресторані"),
            "starts": ("10:00", "10 Uhr", "10 h", "10:00", "10:00", "10:00", "10:00"),
            "ends": ("6:00", "6 Uhr", "6 h", "6:00", "6:00", "6:00", "6:00"),
            "days": ("Tuesday to Saturday", "Dienstag bis Samstag", "du mardi au samedi", "de martes a sábado", "dal martedì al sabato", "со вторника по субботу", "з вівторка по суботу"),
            "does": ("makes soup", "kocht Suppe", "fait de la soupe", "hace sopa", "fa la zuppa", "варит суп", "варить суп"),
            "likes": ("colleagues", "Kollegen", "ses collègues", "sus compañeros", "i colleghi", "коллеги", "колеги"),
            "position": ("cook", "Köchin", "cuisinière", "cocinera", "cuoca", "повар", "кухарка"),
            "company": ("restaurant", "Restaurant", "un restaurant", "un restaurante", "un ristorante", "ресторан", "ресторан"),
            "begin": ("ten", "zehn Uhr", "dix heures", "a las diez", "alle dieci", "десять часов", "десята година"),
        },
        "say": {
            "job": ("I am a cook", "Ich bin Köchin{; von Beruf}", "Je suis cuisinière", "Soy cocinera", "{Sono;Faccio la} cuoca"),
            "where": ("I work in a restaurant", "Ich arbeite {in einem;im} Restaurant", "Je travaille dans un restaurant", "Trabajo en un restaurante", "Lavoro in un ristorante"),
            "starts": ("I start {;work }at ten{; o'clock}", "{Ich beginne um zehn;Ich beginne um zehn Uhr;Ich fange um zehn an;Ich fange um zehn Uhr an}", "Je commence à dix heures", "{Empiezo;Comienzo} a las diez", "{Comincio;Inizio} alle dieci"),
            "ends": ("I {finish;stop} {;work }at six{; o'clock}", "{Ich höre um sechs auf;Ich höre um sechs Uhr auf;Ich arbeite bis sechs;Ich arbeite bis sechs Uhr}", "Je {finis;termine} à six heures", "{Termino;Acabo} a las seis", "{Finisco;Termino} alle sei"),
            "days": ("{;I work }from Tuesday to Saturday", "{Von Dienstag bis Samstag;Ich arbeite von Dienstag bis Samstag}", "{;Je travaille }du mardi au samedi", "{;Trabajo }de martes a sábado", "{;Lavoro }dal martedì al sabato"),
            "does": ("I {make;cook} soup", "Ich {koche;mache} Suppe", "Je {fais;prépare} de la soupe", "{Hago;Preparo;Cocino} sopa", "{Faccio;Preparo;Cucino} la zuppa"),
            "likes": ("I like my colleagues", "Ich mag meine Kollegen", "J'aime {mes;bien mes} collègues", "Me gustan mis compañeros", "Mi piacciono i miei colleghi"),
        },
        "form": {"position": ("{cook;a cook}", "{Köchin;die Köchin}", "{cuisinière;la cuisinière}", "{cocinera;la cocinera}", "{cuoca;la cuoca}"),
                 "company": ("{restaurant;a restaurant;in a restaurant}", "{Restaurant;ein Restaurant;im Restaurant}", "{un restaurant;restaurant;dans un restaurant}", "{un restaurante;restaurante;en un restaurante}", "{un ristorante;ristorante;in un ristorante}"),
                 "begin": ("{ten;ten o'clock;at ten;at ten o'clock}", "{zehn Uhr;um zehn Uhr;zehn;um zehn}", "{dix heures;à dix heures}", "{a las diez;las diez}", "{alle dieci;le dieci}")},
        "need": {"job": ("cook", "kochin", "cuisiniere", "cocinera", "cuoca"), "where": ("restaurant", "restaurant", "restaurant", "restaurante", "ristorante"), "starts": ("ten;10", "zehn;10", "dix;10", "diez;10", "dieci;10"), "ends": ("six;6", "sechs;6", "six;6", "seis;6", "sei;6"),
                 "days": ("tuesday+saturday", "dienstag+samstag", "mardi+samedi", "martes+sabado", "martedi+sabato"), "does": ("soup", "suppe", "soupe", "sopa", "zuppa"), "likes": ("colleagues", "kollegen", "collegues", "companeros", "colleghi")},
    },
    "viktor": {
        "who": "man", "pass": "8302", "name": "Viktor",
        "fact": {
            "job": ("driver", "Fahrer", "chauffeur", "conductor", "autista", "водитель", "водій"),
            "where": ("airport", "Flughafen", "à l'aéroport", "el aeropuerto", "all'aeroporto", "в аэропорту", "в аеропорту"),
            "starts": ("7:00", "7 Uhr", "7 h", "7:00", "7:00", "7:00", "7:00"),
            "ends": ("3:00", "3 Uhr", "3 h", "3:00", "3:00", "3:00", "3:00"),
            "days": ("Monday to Friday", "Montag bis Freitag", "du lundi au vendredi", "de lunes a viernes", "dal lunedì al venerdì", "с понедельника по пятницу", "з понеділка по п'ятницю"),
            "does": ("drives a bus", "fährt einen Bus", "conduit un bus", "conduce un autobús", "guida un autobus", "водит автобус", "водить автобус"),
            "likes": ("people", "Menschen", "les gens", "la gente", "la gente", "люди", "люди"),
            "position": ("driver", "Fahrer", "chauffeur", "conductor", "autista", "водитель", "водій"),
            "company": ("airport", "Flughafen", "l'aéroport", "el aeropuerto", "l'aeroporto", "аэропорт", "аеропорт"),
            "begin": ("seven", "sieben Uhr", "sept heures", "a las siete", "alle sette", "семь часов", "сьома година"),
        },
        "say": {
            "job": ("I am a driver", "Ich bin Fahrer{; von Beruf}", "Je suis {chauffeur;conducteur}", "Soy conductor", "{Sono ;Faccio l'}autista"),
            "where": ("I work at the airport", "Ich arbeite am Flughafen", "Je travaille à l'aéroport", "Trabajo en el aeropuerto", "Lavoro all'aeroporto"),
            "starts": ("I start {;work }at seven{; o'clock}", "{Ich beginne um sieben;Ich beginne um sieben Uhr;Ich fange um sieben an;Ich fange um sieben Uhr an}", "Je commence à sept heures", "{Empiezo;Comienzo} a las siete", "{Comincio;Inizio} alle sette"),
            "ends": ("I {finish;stop} {;work }at three{; o'clock}", "{Ich höre um drei auf;Ich höre um drei Uhr auf;Ich arbeite bis drei;Ich arbeite bis drei Uhr}", "Je {finis;termine} à trois heures", "{Termino;Acabo} a las tres", "{Finisco;Termino} alle tre"),
            "days": ("{;I work }from Monday to Friday", "{Von Montag bis Freitag;Ich arbeite von Montag bis Freitag}", "{;Je travaille }du lundi au vendredi", "{;Trabajo }de lunes a viernes", "{;Lavoro }dal lunedì al venerdì"),
            "does": ("I drive a bus", "Ich fahre {einen ;}Bus", "Je conduis un {bus;autobus}", "Conduzco un {autobús;bus}", "Guido {un autobus;l'autobus}"),
            "likes": ("I like people", "Ich mag {;die }Menschen", "J'aime les gens", "Me gusta la gente", "Mi piace la gente"),
        },
        "form": {"position": ("{driver;a driver}", "{Fahrer;der Fahrer}", "{chauffeur;le chauffeur;conducteur}", "{conductor;el conductor}", "{autista;l'autista}"),
                 "company": ("{airport;the airport;at the airport}", "{Flughafen;der Flughafen;am Flughafen}", "{l'aéroport;aéroport;à l'aéroport}", "{el aeropuerto;aeropuerto;en el aeropuerto}", "{l'aeroporto;aeroporto;all'aeroporto}"),
                 "begin": ("{seven;seven o'clock;at seven;at seven o'clock}", "{sieben Uhr;um sieben Uhr;sieben;um sieben}", "{sept heures;à sept heures}", "{a las siete;las siete}", "{alle sette;le sette}")},
        "need": {"job": ("driver", "fahrer", "chauffeur;conducteur", "conductor", "autista"), "where": ("airport", "flughafen", "aeroport", "aeropuerto", "aeroporto"), "starts": ("seven;7", "sieben;7", "sept;7", "siete;7", "sette;7"), "ends": ("three;3", "drei;3", "trois;3", "tres;3", "tre;3"),
                 "days": ("monday+friday", "montag+freitag", "lundi+vendredi", "lunes+viernes", "lunedi+venerdi"), "does": ("bus", "bus", "bus;autobus", "autobus;bus", "autobus"), "likes": ("people", "menschen", "gens", "gente", "gente")},
    },
}

QUESTIONS = {
    "job": ("{What do you do;What is your job;What do you do for a living}?", "{Was sind Sie von Beruf;Was machen Sie beruflich;Was bist du von Beruf;Was ist Ihr Beruf}?", "{Quelle est votre profession;Qu'est-ce que vous faites dans la vie;Quel est votre métier;Quelle est ta profession}?", "{¿A qué se dedica;¿A qué te dedicas;¿Cuál es su profesión;¿En qué trabaja}?",
            "{Che lavoro fa;Che lavoro fai;Qual è la Sua professione}?"),
    "where": ("Where do you work?", "Wo {arbeiten Sie;arbeitest du}?", "{Où travaillez-vous;Vous travaillez où;Tu travailles où;Où est-ce que vous travaillez}?", "¿Dónde {trabaja;trabajas}?", "Dove {lavora;lavori}?"),
    "starts": ("{When;What time} do you start{; work}?", "{Wann;Um wie viel Uhr} {beginnen Sie;fangen Sie an;fängst du an;beginnt Ihre Arbeit}?", "{À quelle heure commencez-vous;Vous commencez à quelle heure;Tu commences à quelle heure;À quelle heure est-ce que vous commencez}?", "¿A qué hora {empieza;empiezas;comienza}{; a trabajar}?", "A che ora {comincia;cominci;inizia;inizi}{; a lavorare}?"),
    "ends": ("When do you finish?", "Wann hören Sie auf?", "Vous finissez à quelle heure?", "¿A qué hora termina?", "A che ora finisce?"),
    "days": ("{What;Which} days do you work?", "An welchen Tagen {arbeiten Sie;arbeitest du}?", "{Quels jours travaillez-vous;Vous travaillez quels jours;Tu travailles quels jours;Quels jours est-ce que vous travaillez}?", "¿Qué días {trabaja;trabajas}?", "{In che;Che;Quali;In quali} giorni {lavora;lavori}?"),
    "does": ("What do you do at work?", "Was machen Sie bei der Arbeit?", "Qu'est-ce que vous faites au travail?", "¿Qué hace en el trabajo?", "Che cosa fa al lavoro?"),
    "likes": ("What do you like at work?", "Was gefällt Ihnen bei der Arbeit?", "Qu'est-ce que vous aimez au travail?", "¿Qué le gusta de su trabajo?", "Che cosa Le piace del lavoro?"),
    "pass": ("What is your staff number?", "Wie ist Ihre Personalnummer?", "Quel est votre numéro d'employé?", "¿Cuál es su número de empleado?", "Qual è il Suo numero di dipendente?"),
    "office": ("Where is the {boss's ;director's ;}office?", "Wo ist das Büro{; vom Chef; des Chefs;}?", "{Où est le bureau;Où est le bureau du directeur;Le bureau est où;Où se trouve le bureau}?", "¿Dónde está {la oficina;el despacho;la oficina del jefe}?", "{Dov'è l'ufficio;Dov'è l'ufficio del direttore;Dove si trova l'ufficio}?"),
    "pause": ("When is the {break;lunch break}?", "Wann ist {die ;}{Pause;Mittagspause}?", "{Quand est la pause;La pause est à quelle heure;À quelle heure est la pause;C'est quand, la pause}?", "¿{Cuándo;A qué hora} es {la pausa;el descanso}?", "{Quando;A che ora} è la pausa?"),
}
ASK = {
    "job": ("Ask about the job.", "Fragen Sie nach dem Beruf.", "Demandez sa profession.", "Pregunte por su profesión.", "Chiedete che lavoro fa.", "Спросите, кем он работает.", "Спитайте, ким він працює."),
    "where": ("Ask where he works.", "Fragen Sie nach dem Arbeitsort: wo?", "Demandez où il travaille.", "Pregunte dónde trabaja.", "Chiedete dove lavora.", "Спросите, где он работает.", "Спитайте, де він працює."),
    "starts": ("Ask when he starts work.", "Fragen Sie, wann er anfängt.", "Demandez à quelle heure il commence.", "Pregunte a qué hora empieza.", "Chiedete a che ora comincia.", "Спросите, когда он начинает работу.", "Спитайте, коли він починає роботу."),
    "days": ("Ask which days he works.", "Fragen Sie nach den Arbeitstagen.", "Demandez quels jours il travaille.", "Pregunte qué días trabaja.", "Chiedete in che giorni lavora.", "Спросите, в какие дни он работает.", "Спитайте, у які дні він працює."),
    "office": ("It is your first day. Ask where the office is.", "Es ist Ihr erster Tag. Fragen Sie nach dem Büro.", "C'est votre premier jour. Demandez où est le bureau.", "Es su primer día. Pregunte dónde está la oficina.", "È il vostro primo giorno. Chiedete dov'è l'ufficio.", "Ваш первый день. Спросите, где офис.", "Ваш перший день. Спитайте, де офіс."),
    "pause": ("Ask when the break is.", "Fragen Sie nach der Pause.", "Demandez quand est la pause.", "Pregunte cuándo es la pausa.", "Chiedete quando è la pausa.", "Спросите, когда перерыв.", "Спитайте, коли перерва."),
}
ASK_THING = {"job": "man", "where": "house", "starts": "clock", "days": "sun", "office": "door", "pause": "cup"}

_BYE = ("{Thank you;Thank you very much;Thanks}. {Goodbye;Bye}.", "{Danke;Vielen Dank;Danke schön}. {Auf Wiedersehen;Tschüss}.", "Merci{; beaucoup}. Au revoir.", "{Gracias;Muchas gracias}. {Adiós;Hasta luego}.",
        "Grazie{; mille}. {Arrivederci;ArrivederLa}.")
#: Сценки: (что появится, реплика собеседника, что сделать, что сказать).
SCENES = {
    "newjob": [
        ("door", ("Good morning. Please sit down. What is your name?", "Guten Morgen. Nehmen Sie bitte Platz. Wie heißen Sie?", "Bonjour. Asseyez-vous, s'il vous plaît. Comment vous appelez-vous?", "Buenos días. Siéntese, por favor. ¿Cómo se llama?", "Buongiorno. Si sieda, per favore. Come si chiama?"),
         ("Say good morning. Your name is Alex.", "Grüßen Sie. Sie heißen Alex.", "Saluez. Vous vous appelez Alex.", "Salude. Se llama Alex.", "Salutate. Vi chiamate Alex.", "Поздоровайтесь. Вас зовут Alex.", "Привітайтеся. Вас звати Alex."),
         ("{Good morning;Hello}. {My name is;I am} Alex.", "{Guten Morgen;Guten Tag}. {Ich heiße;Mein Name ist;Ich bin} Alex.", "Bonjour. {Je m'appelle;Je suis} Alex.", "{Buenos días;Hola}. {Me llamo;Soy;Mi nombre es} Alex.", "{Buongiorno;Salve}. {Mi chiamo;Sono;Il mio nome è} Alex.")),
        ("man", ("Nice to meet you, Alex. Where did you work before?", "Freut mich, Alex. Wo haben Sie früher gearbeitet?", "Enchanté, Alex. Où avez-vous travaillé avant?", "Mucho gusto, Alex. ¿Dónde trabajó antes?", "Piacere, Alex. Dove ha lavorato prima?"),
         ("Say: you worked in a shop.", "Sagen Sie: Sie haben in einem Geschäft gearbeitet.", "Dites : vous avez travaillé dans un magasin.", "Diga: trabajó en una tienda.", "Dite: avete lavorato in un negozio.", "Скажите: вы работали в магазине.", "Скажіть: ви працювали в магазині."),
         ("I worked in a shop.", "Ich habe in einem {Geschäft;Laden} gearbeitet.", "J'ai travaillé dans un magasin.", "Trabajé en una tienda.", "Ho lavorato in un negozio.")),
        ("phone", ("Good. Can you work with a computer?", "Gut. Können Sie mit dem Computer arbeiten?", "Bien. Vous savez travailler avec un ordinateur?", "Bien. ¿Sabe trabajar con el ordenador?", "Bene. Sa lavorare con il computer?"),
         ("Say yes. You also speak three languages.", "Sagen Sie ja. Sie sprechen auch drei Sprachen.", "Dites oui. Vous parlez aussi trois langues.", "Diga que sí. También habla tres idiomas.", "Dite di sì. Parlate anche tre lingue.", "Скажите «да». Ещё вы говорите на трёх языках.", "Скажіть «так». Ще ви розмовляєте трьома мовами."),
         ("{Yes;Yes, I can}. {I also speak;I speak} three languages{; too;}.", "{Ja;Ja, das kann ich}. Ich spreche {auch ;}drei Sprachen.", "Oui. Je parle {aussi ;}trois langues.", "Sí. {También hablo;Hablo también;Hablo} tres idiomas.", "Sì. Parlo {anche ;}tre lingue.")),
        ("sun", ("Excellent! We need you from Monday to Friday.", "Ausgezeichnet! Wir brauchen Sie von Montag bis Freitag.", "Excellent! Nous avons besoin de vous du lundi au vendredi.", "¡Excelente! Lo necesitamos de lunes a viernes.", "Ottimo! Abbiamo bisogno di Lei dal lunedì al venerdì."),
         ("Ask when you can start.", "Fragen Sie, wann Sie anfangen können.", "Demandez quand vous pouvez commencer.", "Pregunte cuándo puede empezar.", "Chiedete quando potete cominciare.", "Спросите, когда вы можете начать.", "Спитайте, коли ви можете почати."),
         ("When can I start?", "Wann kann ich {anfangen;beginnen}?", "{Quand est-ce que je peux commencer;Je peux commencer quand;Quand puis-je commencer}?", "¿Cuándo puedo {empezar;comenzar}?", "Quando posso {cominciare;iniziare}?")),
        ("clock", ("Next Monday at eight. Do you have any questions?", "Nächsten Montag um acht. Haben Sie noch Fragen?", "Lundi prochain à huit heures. Vous avez des questions?", "El próximo lunes a las ocho. ¿Tiene preguntas?", "Lunedì prossimo alle otto. Ha domande?"),
         ("Ask how much you will earn a month.", "Fragen Sie, wie viel Sie im Monat verdienen.", "Demandez combien vous gagnez par mois.", "Pregunte cuánto gana al mes.", "Chiedete quanto guadagnate al mese.", "Спросите, сколько вы будете получать в месяц.", "Спитайте, скільки ви отримуватимете на місяць."),
         ("How much {do I earn;will I earn;do I get;will I get} a month?", "Wie viel {verdiene;bekomme} ich im Monat?", "{Je gagne combien par mois;Combien est-ce que je gagne par mois;Combien je gagne par mois}?", "¿Cuánto {gano;voy a ganar} al mes?", "Quanto {guadagno;prendo} al mese?")),
        ("coin", ("Two thousand euros. Welcome to the team!", "Zweitausend Euro. Willkommen im Team!", "Deux mille euros. Bienvenue dans l'équipe!", "Dos mil euros. ¡Bienvenido al equipo!", "Duemila euro. Benvenuto nella squadra!"),
         ("Thank him and say: see you on Monday.", "Bedanken Sie sich und sagen Sie: bis Montag.", "Remerciez et dites : à lundi.", "Dé las gracias y diga: hasta el lunes.", "Ringraziate e dite: a lunedì.", "Поблагодарите и скажите: до понедельника.", "Подякуйте й скажіть: до понеділка."),
         ("{Thank you;Thank you very much;Thanks}. {See you on Monday;See you Monday;Until Monday}.", "{Danke;Vielen Dank;Danke schön}. Bis Montag.", "Merci{; beaucoup}. À lundi.", "{Gracias;Muchas gracias}. Hasta el lunes.", "Grazie{; mille}. A lunedì.")),
    ],
    "call": [
        ("phone", ("Star Company, good morning.", "Firma Stern, guten Morgen.", "Société Étoile, bonjour.", "Empresa Estrella, buenos días.", "Ditta Stella, buongiorno."),
         ("Say good morning. You want to speak to the boss.", "Grüßen Sie. Sie möchten mit dem Chef sprechen.", "Saluez. Vous voulez parler au directeur.", "Salude. Quiere hablar con el jefe.", "Salutate. Volete parlare con il direttore.", "Поздоровайтесь. Вы хотите поговорить с начальником.", "Привітайтеся. Ви хочете поговорити з керівником."),
         ("{Good morning;Hello}. {I would like to;I want to;Can I} speak to the {boss;director}{;, please}{.;?}", "{Guten Morgen;Guten Tag}. {Ich möchte;Kann ich} {;bitte }mit {dem Chef;der Chefin} sprechen{.;?}", "Bonjour. {Je voudrais;Je peux;Est-ce que je peux} parler {au directeur;au chef;à la directrice}{;, s'il vous plaît}{.;?}", "{Buenos días;Hola}. {Quiero;Quisiera;Puedo} hablar con {el jefe;la jefa;el director}{;, por favor}{.;?}", "{Buongiorno;Salve}. {Vorrei;Posso} parlare con il {direttore;capo}{;, per favore}{.;?}")),
        ("man", ("He is not in the office now. Who is calling?", "Er ist jetzt nicht im Büro. Wer spricht, bitte?", "Il n'est pas au bureau maintenant. Qui est à l'appareil?", "Ahora no está en la oficina. ¿Quién llama?", "Adesso non è in ufficio. Chi parla?"),
         ("Say your name is Alex. You are a new colleague.", "Sagen Sie: Sie heißen Alex und sind neu hier.", "Dites que vous vous appelez Alex et que vous êtes nouveau.", "Diga que se llama Alex y es nuevo.", "Dite che vi chiamate Alex e siete nuovi.", "Скажите, что вас зовут Alex и вы новенький.", "Скажіть, що вас звати Alex і ви новенький."),
         ("{My name is;I am;This is} Alex. I am {new;new here;a new colleague;the new colleague}.", "{Ich heiße;Mein Name ist;Ich bin;Hier ist} Alex. Ich bin {neu;neu hier;der neue Kollege;die neue Kollegin;ein neuer Kollege}.", "{Je m'appelle;Je suis;C'est} Alex. Je suis {nouveau;nouvelle;le nouveau collègue;la nouvelle collègue}.", "{Me llamo;Soy} Alex. Soy {nuevo;nueva;el nuevo compañero;la nueva compañera}.", "{Mi chiamo;Sono} Alex. Sono {nuovo;nuova;il nuovo collega;la nuova collega}.")),
        ("clock", ("I see. What can I do for you?", "Ach so. Was kann ich für Sie tun?", "Je vois. Qu'est-ce que je peux faire pour vous?", "Ya veo. ¿Qué puedo hacer por usted?", "Capisco. Che cosa posso fare per Lei?"),
         ("Say you are coming later today: you are at the doctor's.", "Sagen Sie: Sie kommen heute später, Sie sind beim Arzt.", "Dites que vous venez plus tard aujourd'hui : vous êtes chez le médecin.", "Diga que hoy llega más tarde: está en el médico.", "Dite che oggi venite più tardi: siete dal medico.", "Скажите, что сегодня придёте позже: вы у врача.", "Скажіть, що сьогодні прийдете пізніше: ви в лікаря."),
         ("{I am coming later today;Today I am coming later;I will come later today;I will be late today}. I am at the {doctor's;doctor}.", "{Ich komme heute später;Heute komme ich später}. Ich bin beim Arzt.", "{Je viens plus tard aujourd'hui;Aujourd'hui, je viens plus tard;J'arrive plus tard aujourd'hui}. Je suis chez le {médecin;docteur}.", "Hoy {llego;voy;vengo} más tarde. Estoy en el médico.", "Oggi {vengo;arrivo} più tardi. Sono dal {medico;dottore}.")),
        ("doctor", ("All right. When are you coming?", "In Ordnung. Wann kommen Sie?", "D'accord. Vous venez à quelle heure?", "De acuerdo. ¿Cuándo viene?", "Va bene. Quando viene?"),
         ("Say: at eleven o'clock.", "Sagen Sie: um elf Uhr.", "Dites : à onze heures.", "Diga: a las once.", "Dite: alle undici.", "Скажите: в одиннадцать часов.", "Скажіть: об одинадцятій годині."),
         ("{;I am coming }at eleven{; o'clock}.", "{;Ich komme }um elf{; Uhr}.", "{;Je viens }à onze heures.", "{;Vengo ;Llego }a las once.", "{;Vengo ;Arrivo }alle undici.")),
        ("paper", ("Good. I will tell him. Do you have his number?", "Gut. Ich sage es ihm. Haben Sie seine Nummer?", "Bien. Je le lui dis. Vous avez son numéro?", "Bien. Se lo digo. ¿Tiene su número?", "Bene. Glielo dico. Ha il suo numero?"),
         ("Say no and ask for the number.", "Sagen Sie nein und fragen Sie nach der Nummer.", "Dites non et demandez le numéro.", "Diga que no y pregunte el número.", "Dite di no e chiedete il numero.", "Скажите «нет» и спросите номер.", "Скажіть «ні» і спитайте номер."),
         ("No. What is {his;the} {number;phone number}?", "Nein. {Wie;Was} ist {seine;die} {Nummer;Telefonnummer}?", "Non. {Quel est son numéro;Quel est le numéro;C'est quoi, son numéro}?", "No. ¿Cuál es {su;el} número?", "No. Qual è il {suo ;}numero?")),
        ("phone", ("It is four, zero, seven. Get well soon!", "Vier, null, sieben. Gute Besserung!", "C'est le quatre, zéro, sept. Bon rétablissement!", "Es el cuatro, cero, siete. ¡Que se mejore!", "È quattro, zero, sette. Buona guarigione!"),
         ("Thank them and say goodbye.", "Bedanken und verabschieden Sie sich.", "Remerciez et dites au revoir.", "Dé las gracias y despídase.", "Ringraziate e salutate.", "Поблагодарите и попрощайтесь.", "Подякуйте й попрощайтеся."), _BYE),
    ],
}

#: Слушание: (что появится, что звучит, вопрос, три ответа — верный первым).
LISTEN = [
    ("clock", ("Dear colleagues! The meeting is not at nine today. It is at eleven, in the big room.", "Liebe Kollegen! Die Besprechung ist heute nicht um neun. Sie ist um elf, im großen Raum.", "Chers collègues! La réunion n'est pas à neuf heures aujourd'hui. Elle est à onze heures, dans la grande salle.",
               "¡Queridos compañeros! La reunión no es hoy a las nueve. Es a las once, en la sala grande.", "Cari colleghi! La riunione oggi non è alle nove. È alle undici, nella sala grande."),
     ("When is the meeting?", "Wann ist die Besprechung?", "À quelle heure est la réunion ?", "¿A qué hora es la reunión?", "A che ora è la riunione?", "Когда встреча?", "Коли зустріч?"),
     ("11:00", "9:00", "10:00")),
    ("man", ("Are you an engineer, Jack? — Yes. My father was a teacher, and my brother is a cook.", "Sind Sie Ingenieur, Jack? — Ja. Mein Vater war Lehrer, und mein Bruder ist Koch.", "Vous êtes ingénieur, Jack? — Oui. Mon père était professeur et mon frère est cuisinier.",
             "¿Es usted ingeniero, Jack? — Sí. Mi padre era profesor y mi hermano es cocinero.", "Lei è ingegnere, Jack? — Sì. Mio padre era insegnante e mio fratello è cuoco."),
     ("What is Jack's brother?", "Was ist Jacks Bruder von Beruf?", "Quelle est la profession du frère de Jack ?", "¿Qué es el hermano de Jack?", "Che lavoro fa il fratello di Jack?", "Кем работает брат Джека?", "Ким працює брат Джека?"),
     (("a cook", "Koch", "cuisinier", "cocinero", "cuoco", "поваром", "кухарем"), ("a teacher", "Lehrer", "professeur", "profesor", "insegnante", "учителем", "учителем"), ("an engineer", "Ingenieur", "ingénieur", "ingeniero", "ingegnere", "инженером", "інженером"))),
    ("shop", ("We are looking for a shop assistant for Friday and Saturday, from two to eight. Please call us.", "Wir suchen einen Verkäufer für Freitag und Samstag, von zwei bis acht Uhr. Bitte rufen Sie uns an.", "Nous cherchons un vendeur pour le vendredi et le samedi, de deux heures à huit heures. Appelez-nous, s'il vous plaît.",
              "Buscamos un vendedor para el viernes y el sábado, de dos a ocho. Llámenos, por favor.", "Cerchiamo un commesso per venerdì e sabato, dalle due alle otto. Ci chiami, per favore."),
     ("When does the assistant work?", "Wann arbeitet der Verkäufer?", "Quels jours travaille le vendeur ?", "¿Qué días trabaja el vendedor?", "In che giorni lavora il commesso?", "В какие дни работает продавец?", "У які дні працює продавець?"),
     (("Friday and Saturday", "Freitag und Samstag", "vendredi et samedi", "viernes y sábado", "venerdì e sabato", "пятница и суббота", "п'ятниця і субота"), ("Monday and Friday", "Montag und Freitag", "lundi et vendredi", "lunes y viernes", "lunedì e venerdì", "понедельник и пятница", "понеділок і п'ятниця"),
      ("Saturday and Sunday", "Samstag und Sonntag", "samedi et dimanche", "sábado y domingo", "sabato e domenica", "суббота и воскресенье", "субота й неділя"))),
    ("bag", ("How do you get to work, Betty? — By bus. I like to walk, but it is too far. My husband takes the car.", "Wie kommen Sie zur Arbeit, Betty? — Mit dem Bus. Ich gehe gern zu Fuß, aber es ist zu weit. Mein Mann nimmt das Auto.", "Comment allez-vous au travail, Betty? — En bus. J'aime marcher, mais c'est trop loin. Mon mari prend la voiture.",
             "¿Cómo va al trabajo, Betty? — En autobús. Me gusta caminar, pero está demasiado lejos. Mi marido va en coche.", "Come va al lavoro, Betty? — In autobus. Mi piace camminare, ma è troppo lontano. Mio marito prende la macchina."),
     ("How does Betty get to work?", "Wie kommt Betty zur Arbeit?", "Comment Betty va-t-elle au travail ?", "¿Cómo va Betty al trabajo?", "Come va al lavoro Betty?", "Как Бетти добирается на работу?", "Як Бетті дістається на роботу?"),
     (("by bus", "mit dem Bus", "en bus", "en autobús", "in autobus", "на автобусе", "автобусом"), ("on foot", "zu Fuß", "à pied", "a pie", "a piedi", "пешком", "пішки"), ("by car", "mit dem Auto", "en voiture", "en coche", "in macchina", "на машине", "машиною"))),
    ("coin", ("How much is the lunch in your office? — Seven euros. And coffee? — Coffee is free.", "Was kostet das Mittagessen in Ihrem Büro? — Sieben Euro. Und der Kaffee? — Kaffee ist kostenlos.", "Combien coûte le déjeuner dans votre bureau? — Sept euros. Et le café? — Le café est gratuit.",
              "¿Cuánto cuesta la comida en su oficina? — Siete euros. ¿Y el café? — El café es gratis.", "Quanto costa il pranzo nel Suo ufficio? — Sette euro. E il caffè? — Il caffè è gratis."),
     ("How much is the coffee?", "Was kostet der Kaffee?", "Combien coûte le café ?", "¿Cuánto cuesta el café?", "Quanto costa il caffè?", "Сколько стоит кофе?", "Скільки коштує кава?"),
     ("0 €", "7 €", "2 €")),
    ("house", ("Hello, this is Laura. I am ill today and I am staying at home. I am coming back on Wednesday.", "Guten Tag, hier ist Laura. Ich bin heute krank und bleibe zu Hause. Am Mittwoch komme ich wieder.", "Bonjour, c'est Laura. Je suis malade aujourd'hui et je reste à la maison. Je reviens mercredi.",
               "Buenos días, soy Laura. Hoy estoy enferma y me quedo en casa. Vuelvo el miércoles.", "Buongiorno, sono Laura. Oggi sono malata e resto a casa. Torno mercoledì."),
     ("When is Laura coming back to work?", "Wann kommt Laura wieder zur Arbeit?", "Quand Laura revient-elle au travail ?", "¿Cuándo vuelve Laura al trabajo?", "Quando torna al lavoro Laura?", "Когда Лаура вернётся на работу?", "Коли Лаура повернеться на роботу?"),
     (("Wednesday", "am Mittwoch", "mercredi", "el miércoles", "mercoledì", "в среду", "у середу"), ("today", "heute", "aujourd'hui", "hoy", "oggi", "сегодня", "сьогодні"), ("Monday", "am Montag", "lundi", "el lunes", "lunedì", "в понедельник", "у понеділок"))),
]

#: Чтение: текст и шесть утверждений (верно ли, что появится, утверждение).
READ = [
    (("HOTEL STAR IS LOOKING FOR A WAITER. You work five days a week, from 16 to 23. You have two free days. You must speak English and one other language. You do not need experience: we teach you everything. You get 1,800 euros a month and dinner every day. Please write to us before 30 April. The work starts on 15 May.",
      "HOTEL STERN SUCHT EINEN KELLNER. Sie arbeiten fünf Tage in der Woche, von 16 bis 23 Uhr. Sie haben zwei freie Tage. Sie müssen Englisch und noch eine Sprache sprechen. Erfahrung brauchen Sie nicht: Wir zeigen Ihnen alles. Sie bekommen 1800 Euro im Monat und jeden Tag ein Abendessen. Schreiben Sie uns bitte bis zum 30. April. Die Arbeit beginnt am 15. Mai.",
      "L'HÔTEL ÉTOILE CHERCHE UN SERVEUR. Vous travaillez cinq jours par semaine, de 16 h à 23 h. Vous avez deux jours libres. Vous devez parler anglais et une autre langue. Vous n'avez pas besoin d'expérience : nous vous apprenons tout. Vous recevez 1 800 euros par mois et un dîner chaque jour. Écrivez-nous avant le 30 avril. Le travail commence le 15 mai.",
      "EL HOTEL ESTRELLA BUSCA UN CAMARERO. Trabaja cinco días a la semana, de 16 a 23. Tiene dos días libres. Tiene que hablar inglés y otro idioma. No necesita experiencia: le enseñamos todo. Recibe 1800 euros al mes y la cena cada día. Escríbanos antes del 30 de abril. El trabajo empieza el 15 de mayo.",
      "L'HOTEL STELLA CERCA UN CAMERIERE. Lavora cinque giorni alla settimana, dalle 16 alle 23. Ha due giorni liberi. Deve parlare inglese e un'altra lingua. Non serve esperienza: Le insegniamo tutto. Riceve 1800 euro al mese e la cena ogni giorno. Ci scriva entro il 30 aprile. Il lavoro comincia il 15 maggio."),
     [(True, "clock", ("You work in the evening", "Man arbeitet am Abend", "On travaille le soir", "Se trabaja por la noche", "Si lavora la sera")),
      (False, "sun", ("You work every day", "Man arbeitet jeden Tag", "On travaille tous les jours", "Se trabaja todos los días", "Si lavora tutti i giorni")),
      (True, "phone", ("You must speak two languages", "Man muss zwei Sprachen sprechen", "Il faut parler deux langues", "Hay que hablar dos idiomas", "Bisogna parlare due lingue")),
      (False, "man", ("You need experience", "Man braucht Erfahrung", "Il faut avoir de l'expérience", "Hace falta experiencia", "Serve esperienza")),
      (True, "cup", ("You can eat there", "Man kann dort essen", "On peut manger sur place", "Se puede comer allí", "Si può mangiare lì")),
      (False, "paper", ("The work starts in April", "Die Arbeit beginnt im April", "Le travail commence en avril", "El trabajo empieza en abril", "Il lavoro comincia ad aprile"))]),
    (("Hi Walter! I have a new job. I work in a big library in the centre. I start at nine and finish at four. My colleagues are very nice, and the boss is young. I help people to find books. On Wednesday I read to the children. I do not earn much, but I like the work. On Saturday I am free. Do you want to drink coffee with me? Margaret",
      "Hallo Walter! Ich habe eine neue Arbeit. Ich arbeite in einer großen Bibliothek im Zentrum. Ich beginne um neun und höre um vier auf. Meine Kollegen sind sehr nett, und die Chefin ist jung. Ich helfe den Leuten, Bücher zu finden. Am Mittwoch lese ich den Kindern vor. Ich verdiene nicht viel, aber die Arbeit gefällt mir. Am Samstag habe ich frei. Möchtest du mit mir Kaffee trinken? Margaret",
      "Salut Walter! J'ai un nouveau travail. Je travaille dans une grande bibliothèque au centre. Je commence à neuf heures et je finis à quatre heures. Mes collègues sont très sympathiques et la directrice est jeune. J'aide les gens à trouver des livres. Le mercredi, je lis pour les enfants. Je ne gagne pas beaucoup, mais j'aime ce travail. Samedi, je suis libre. Tu veux boire un café avec moi? Margaret",
      "¡Hola, Walter! Tengo un trabajo nuevo. Trabajo en una biblioteca grande en el centro. Empiezo a las nueve y termino a las cuatro. Mis compañeros son muy simpáticos y la jefa es joven. Ayudo a la gente a encontrar libros. El miércoles leo para los niños. No gano mucho, pero me gusta el trabajo. El sábado estoy libre. ¿Quieres tomar un café conmigo? Margaret",
      "Ciao Walter! Ho un nuovo lavoro. Lavoro in una grande biblioteca in centro. Comincio alle nove e finisco alle quattro. I miei colleghi sono molto simpatici e la direttrice è giovane. Aiuto la gente a trovare i libri. Il mercoledì leggo per i bambini. Non guadagno molto, ma il lavoro mi piace. Sabato sono libera. Vuoi prendere un caffè con me? Margaret"),
     [(True, "house", ("Margaret works in a library", "Margaret arbeitet in einer Bibliothek", "Margaret travaille dans une bibliothèque", "Margaret trabaja en una biblioteca", "Margaret lavora in una biblioteca")),
      (False, "clock", ("She works until six", "Sie arbeitet bis sechs", "Elle travaille jusqu'à six heures", "Trabaja hasta las seis", "Lavora fino alle sei")),
      (True, "woman", ("Her colleagues are nice", "Ihre Kollegen sind nett", "Ses collègues sont sympathiques", "Sus compañeros son simpáticos", "I suoi colleghi sono simpatici")),
      (False, "coin", ("She earns a lot of money", "Sie verdient viel Geld", "Elle gagne beaucoup d'argent", "Gana mucho dinero", "Guadagna molti soldi")),
      (True, "girl", ("On Wednesday she reads to the children", "Am Mittwoch liest sie den Kindern vor", "Le mercredi, elle lit pour les enfants", "El miércoles lee para los niños", "Il mercoledì legge per i bambini")),
      (False, "sun", ("She works on Saturday", "Am Samstag arbeitet sie", "Elle travaille le samedi", "El sábado trabaja", "Sabato lavora"))]),
]

#: Второй рассказ: пункт и что должно прозвучать (обозначения — planet_exam.covered).
STORY = (
    (("What you do or want to be", "Was Sie sind oder werden möchten", "Ce que vous faites ou voulez devenir", "Qué es o qué quiere ser", "Che lavoro fate o volete fare", "Кто вы по профессии или кем хотите стать", "Хто ви за професією або ким хочете стати"),
     ("i am;want to be;would like to be;work as", "ich bin;werden;arbeite als", "je suis;devenir;etre", "soy;quiero ser;trabajo de;trabajo como", "sono;faccio;fare;diventare")),
    (("Where people with this job work", "Wo man in diesem Beruf arbeitet", "Où l'on fait ce travail", "Dónde se hace ese trabajo", "Dove si fa questo lavoro", "Где работают люди этой профессии", "Де працюють люди цієї професії"),
     ("in;at", "in;im;am;bei", "dans;a;au;chez", "en", "in;a;al;all")),
    (("When you work or study", "Wann Sie arbeiten oder lernen", "Quand vous travaillez ou étudiez", "Cuándo trabaja o estudia", "Quando lavorate o studiate", "Когда вы работаете или учитесь", "Коли ви працюєте чи навчаєтеся"),
     ("from;at;day;monday;morning;week", "von;um;tag;montag;morgen;woche", "de;jour;lundi;matin;semaine;heures", "de;dia;lunes;manana;semana;las", "dalle;giorno;lunedi;mattina;settimana;alle")),
    (("What you can do well", "Was Sie gut können", "Ce que vous savez bien faire", "Qué sabe hacer bien", "Che cosa sapete fare bene", "Что вы хорошо умеете", "Що ви добре вмієте"),
     ("can;know how;good at", "kann;konnen", "sais;peux", "se;puedo", "so;posso")),
    (("What you like about work", "Was Ihnen an der Arbeit gefällt", "Ce que vous aimez au travail", "Qué le gusta del trabajo", "Che cosa vi piace del lavoro", "Что вам нравится в работе", "Що вам подобається в роботі"),
     ("like;love;interesting", "mag;gefallt;gern;interessant", "aime;plait;interessant", "gusta;gustan;encanta;interesante", "piace;piacciono;amo;interessante")),
)
LETTER = (
    (("Greet the company", "Begrüßen Sie die Firma", "Saluez l'entreprise", "Salude a la empresa", "Salutate la ditta", "Поздоровайтесь", "Привітайтеся"),
     ("hello;dear;good morning;good afternoon", "guten tag;guten morgen;sehr geehrte;hallo", "bonjour;madame;monsieur", "hola;buenos dias;buenas tardes;estimados;estimada;estimado", "buongiorno;salve;gentile;gentili")),
    (("Say you are looking for a job", "Schreiben Sie, dass Sie Arbeit suchen", "Dites que vous cherchez un travail", "Diga que busca trabajo", "Dite che cercate lavoro", "Напишите, что ищете работу", "Напишіть, що шукаєте роботу"),
     ("job;work", "arbeit;job;stelle", "travail;emploi", "trabajo;empleo", "lavoro")),
    (("Say where you worked or studied", "Schreiben Sie, wo Sie gearbeitet oder gelernt haben", "Dites où vous avez travaillé ou étudié", "Diga dónde trabajó o estudió", "Dite dove avete lavorato o studiato", "Напишите, где работали или учились", "Напишіть, де працювали або навчалися"),
     ("worked;work in;work at;studied;was", "gearbeitet;gelernt;studiert;war", "travaille;etudie;etais", "trabaje;estudie;he trabajado;trabajo en", "lavorato;studiato;ero")),
    (("Say what you can do", "Schreiben Sie, was Sie können", "Dites ce que vous savez faire", "Diga qué sabe hacer", "Dite che cosa sapete fare", "Напишите, что вы умеете", "Напишіть, що ви вмієте"),
     ("can;speak;know", "kann;spreche", "sais;parle;peux", "se;hablo;puedo", "so;parlo;posso")),
    (("Ask when you can start", "Fragen Sie, wann Sie anfangen können", "Demandez quand vous pouvez commencer", "Pregunte cuándo puede empezar", "Chiedete quando potete cominciare", "Спросите, когда можно начать", "Спитайте, коли можна почати"),
     ("?+start;?+begin;?+when", "?+anfangen;?+beginnen;?+wann", "?+commencer;?+quand", "?+empezar;?+cuando", "?+cominciare;?+iniziare;?+quando")),
    (("Thank them and say goodbye", "Bedanken und verabschieden Sie sich", "Remerciez et dites au revoir", "Dé las gracias y despídase", "Ringraziate e salutate", "Поблагодарите и попрощайтесь", "Подякуйте й попрощайтеся"),
     ("thank;thanks;goodbye;best wishes;regards", "danke;dank;grusse;grussen;wiedersehen", "merci;au revoir;cordialement", "gracias;adios;saludos;saludo", "grazie;arrivederci;saluti")),
)
#: Образцы: по ним тесты проверяют, что хорошему ответу хватает слов и пунктов.
SAMPLE = {
    "story": ("I am a teacher and I work in a small school. I work from Monday to Friday, from eight to three. I can sing and I speak two languages. I like the children. My work is very interesting.",
              "Ich bin Lehrerin und arbeite in einer kleinen Schule. Ich arbeite von Montag bis Freitag, von acht bis drei Uhr. Ich kann gut singen und spreche zwei Sprachen. Ich mag die Kinder. Meine Arbeit ist interessant.",
              "Je suis professeur et je travaille dans une petite école. Je travaille du lundi au vendredi, de huit heures à trois heures. Je sais chanter et je parle deux langues. J'aime les enfants et mon travail.",
              "Soy profesora y trabajo en una escuela pequeña. Trabajo de lunes a viernes, de ocho a tres. Sé cantar y hablo dos idiomas. Me gustan los niños. Mi trabajo es muy interesante.",
              "Sono insegnante e lavoro in una piccola scuola. Lavoro dal lunedì al venerdì, dalle otto alle tre. So cantare e parlo due lingue. Mi piacciono i bambini. Il mio lavoro è molto interessante."),
    "letter": ("Good morning, I am looking for a job in your restaurant. Last year I worked in a small cafe. I can cook and I speak two languages. When can I start? Thank you very much. Best wishes, Alex",
               "Guten Tag, ich suche Arbeit in Ihrem Restaurant. Letztes Jahr habe ich in einem kleinen Café gearbeitet. Ich kann gut kochen und spreche zwei Sprachen. Wann kann ich anfangen? Vielen Dank und viele Grüße, Alex",
               "Bonjour, je cherche un travail dans votre restaurant. L'année dernière, j'ai travaillé dans un petit café. Je sais cuisiner et je parle deux langues. Quand est-ce que je peux commencer? Merci beaucoup et au revoir, Alex",
               "Buenos días: Busco trabajo en su restaurante. El año pasado trabajé en un café pequeño. Sé cocinar bien y hablo dos idiomas. ¿Cuándo puedo empezar? Muchas gracias por su tiempo y un saludo, Alex",
               "Buongiorno, cerco lavoro nel vostro ristorante. L'anno scorso ho lavorato in un piccolo bar. So cucinare bene e parlo due lingue. Quando posso cominciare? Grazie mille per il vostro tempo e cordiali saluti, Alex"),
}

FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "position": ("Job", "Beruf", "Profession", "Profesión", "Professione"),
    "company": ("Place of work", "Arbeitsort", "Lieu de travail", "Lugar de trabajo", "Luogo di lavoro"), "begin": ("When do you start work?", "Wann beginnen Sie?", "À quelle heure commencez-vous?", "¿A qué hora empieza?", "A che ora comincia?"),
    "pass": ("Staff number", "Personalnummer", "Numéro d'employé", "Número de empleado", "Numero di dipendente"),
}

#: Задания рассказов и письма на языке интерфейса.
PROMPT = {
    "self": ("Talk about your work, using the card.", "Erzählen Sie nach der Karte von Ihrer Arbeit.", "Parlez de votre travail d'après la carte.", "Hable de su trabajo según la tarjeta.", "Parlate del vostro lavoro secondo la scheda.",
             "Расскажите по карточке о своей работе.", "Розкажіть за карткою про свою роботу."),
    "story": ("Talk about your job or your dream job.", "Erzählen Sie von Ihrer Arbeit oder Ihrem Traumberuf.", "Parlez de votre travail ou du travail de vos rêves.", "Hable de su trabajo o del trabajo de sus sueños.", "Parlate del vostro lavoro o del lavoro dei vostri sogni.",
              "Расскажите о своей работе или о работе мечты.", "Розкажіть про свою роботу або про роботу мрії."),
    "letter": ("You are looking for a job. Write to a restaurant.", "Sie suchen Arbeit. Schreiben Sie an ein Restaurant.", "Vous cherchez un travail. Écrivez à un restaurant.", "Busca trabajo. Escriba a un restaurante.", "Cercate lavoro. Scrivete a un ristorante.",
               "Вы ищете работу. Напишите в ресторан.", "Ви шукаєте роботу. Напишіть до ресторану."),
}
