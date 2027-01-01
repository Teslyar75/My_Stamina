"""Тема экзамена A1 «Досуг»: материал на пяти языках. Только данные, правила — planet_exam.py.

Обозначения и устройство — как в planet_food.py: en | de | fr | es | it | ru | uk; {а;б} — равноправные варианты.
"""
from __future__ import annotations

from stamina.planet_family import _rows

#: Слова темы: приглашения и просьбы друзьям.
WORDS = _rows("""
girl|Come to my party.|{Komm;Kommen Sie} zu meiner {Party;Feier}.|{Viens;Venez} à ma fête.|{Ven;Venga} a mi fiesta.|{Vieni;Venga} alla mia festa.|Приходи на мой праздник.|Приходь на моє свято.
man|Play the guitar, please.|{Spiel bitte Gitarre;Spielen Sie bitte Gitarre;Spiel bitte auf der Gitarre}.|{Joue;Jouez} de la guitare, s'il {te;vous} plaît.|{Toca;Toque} la guitarra, por favor.|{Suona;Suoni} la chitarra, per favore.|Сыграй на гитаре, пожалуйста.|Зіграй на гітарі, будь ласка.
woman|Sing a song with me.|{Sing;Singen Sie} ein Lied mit mir.|{Chante;Chantez} une chanson avec moi.|{Canta;Cante} una canción conmigo.|{Canta;Canti} una canzone con me.|Спой со мной песню.|Заспівай зі мною пісню.
phone|Take a photo, please.|{Mach bitte ein Foto;Machen Sie bitte ein Foto}.|{Prends;Prenez;Fais;Faites} une photo, s'il {te;vous} plaît.|{Haz;Haga;Saca;Saque} una foto, por favor.|{Fai;Faccia} una foto, per favore.|Сделай фото, пожалуйста.|Зроби фото, будь ласка.
paper|Read this book on Sunday.|{Lies;Lesen Sie} dieses Buch am Sonntag.|{Lis;Lisez} ce livre dimanche.|{Lee;Lea} este libro el domingo.|{Leggi;Legga} questo libro domenica.|Прочитай эту книгу в воскресенье.|Прочитай цю книжку в неділю.
coin|Buy two tickets for the film.|{Kauf;Kaufen Sie} zwei Karten für den Film.|{Achète;Achetez} deux {billets;places} pour le film.|{Compra;Compre} dos entradas para la película.|{Compra;Compri} due biglietti per il film.|Купи два билета на фильм.|Купи два квитки на фільм.
phone|Invite your friends.|{Lade deine Freunde ein;Laden Sie Ihre Freunde ein;Lad deine Freunde ein}.|{Invite tes;Invitez vos} amis.|{Invita a tus;Invite a sus} amigos.|{Invita i tuoi;Inviti i Suoi} amici.|Пригласи своих друзей.|Запроси своїх друзів.
woman|Dance with me.|{Tanz;Tanze;Tanzen Sie} mit mir.|{Danse;Dansez} avec moi.|{Baila;Baile} conmigo.|{Balla;Balli} con me.|Потанцуй со мной.|Потанцюй зі мною.
phone|Turn on the music, please.|{Mach bitte die Musik an;Machen Sie bitte die Musik an;Schalte bitte die Musik ein;Schalten Sie bitte die Musik ein}.|{Mets;Mettez} la musique, s'il {te;vous} plaît.|{Pon;Ponga} la música, por favor.|{Accendi;Accenda;Metti;Metta} la musica, per favore.|Включи музыку, пожалуйста.|Увімкни музику, будь ласка.
tree|Meet me in the park at five.|{Triff mich;Treffen Sie mich;Komm;Kommen Sie} um fünf {Uhr ;}{im;in den} Park.|{Retrouve-moi;Retrouvez-moi} au parc à cinq heures.|{Nos vemos en el parque a las cinco;Ven al parque a las cinco;Te espero en el parque a las cinco}.|{Ci vediamo al parco alle cinque;Vieni al parco alle cinque;Ti aspetto al parco alle cinque}.|Встретимся в парке в пять.|Зустріньмося в парку о п'ятій.
bed|Have a rest after work.|{Ruh dich nach der Arbeit aus;Ruhen Sie sich nach der Arbeit aus}.|{Repose-toi;Reposez-vous} après le travail.|{Descansa;Descanse} después del trabajo.|{Riposati dopo il lavoro;Si riposi dopo il lavoro;Riposa dopo il lavoro}.|Отдохни после работы.|Відпочинь після роботи.
clock|Call me on Saturday evening.|{Ruf;Rufen Sie} mich am Samstagabend an.|{Appelle;Appelez}-moi samedi soir.|{Llámame;Llámeme} el sábado por la {noche;tarde}.|{Chiamami;Mi chiami} sabato sera.|Позвони мне в субботу вечером.|Зателефонуй мені в суботу ввечері.
""")

#: Правило темы: «люблю», «умею», «пойдём», планы на выходные.
RULE = _rows("""
woman|I {like dancing;like to dance;love dancing}.|{Ich tanze gern;Ich tanze gerne;Ich mag tanzen}.|J'{aime;adore} danser.|Me {gusta;encanta} bailar.|Mi piace {;molto }ballare.|Я люблю танцевать.|Я люблю танцювати.
boy|Can you swim?|{Kannst du;Können Sie} schwimmen?|{Tu sais;Vous savez;Sais-tu;Savez-vous;Est-ce que tu sais} nager?|¿{Sabes;Sabe} nadar?|{Sai;Sa} nuotare?|Ты умеешь плавать?|Ти вмієш плавати?
man|He plays football well.|Er spielt gut Fußball.|Il joue bien au {football;foot}.|{;Él }juega bien al fútbol.|{;Lui }gioca bene a calcio.|Он хорошо играет в футбол.|Він добре грає у футбол.
clock|The concert {starts;begins} at seven.|Das Konzert beginnt um sieben{; Uhr}.|Le concert commence à sept heures.|El concierto {empieza;comienza} a las siete.|Il concerto {comincia;inizia} alle sette.|Концерт начинается в семь.|Концерт починається о сьомій.
girl|{We are going to the cinema on Saturday;On Saturday we are going to the cinema;We go to the cinema on Saturday}.|{Am Samstag gehen wir ins Kino;Wir gehen am Samstag ins Kino}.|{Samedi, nous allons au cinéma;Nous allons au cinéma samedi;On va au cinéma samedi}.|{El sábado vamos al cine;Vamos al cine el sábado}.|{Sabato andiamo al cinema;Andiamo al cinema sabato}.|В субботу мы идём в кино.|У суботу ми йдемо в кіно.
woman|Do you want to come with us?|{Möchtest du;Willst du;Möchten Sie;Wollen Sie} {mitkommen;mit uns kommen}?|{Tu veux;Vous voulez;Veux-tu;Voulez-vous;Est-ce que tu veux} venir avec nous?|¿{Quieres;Quiere} venir con nosotros?|{Vuoi;Vuole} venire con noi?|Хочешь пойти с нами?|Хочеш піти з нами?
paper|I do not like this film.|{Dieser Film gefällt mir nicht;Mir gefällt dieser Film nicht;Ich mag diesen Film nicht}.|Je n'aime pas ce film.|No me gusta esta película.|{Non mi piace questo film;Questo film non mi piace}.|Мне не нравится этот фильм.|Мені не подобається цей фільм.
sun|I am free tomorrow.|{Ich habe morgen Zeit;Morgen habe ich Zeit;Ich habe morgen frei;Morgen habe ich frei}.|{Je suis libre demain;Demain, je suis libre}.|{Mañana estoy libre;Estoy libre mañana;Mañana tengo tiempo}.|{Domani sono libero;Domani sono libera;Sono libero domani;Sono libera domani}.|Завтра я свободен.|Завтра я вільний.
clock|Sorry, I have no time today.|{Tut mir leid;Entschuldigung}, {ich habe heute keine Zeit;heute habe ich keine Zeit}.|{Désolé;Désolée;Pardon}, je n'ai pas le temps aujourd'hui.|{Lo siento;Perdón}, hoy no tengo tiempo.|{Mi dispiace;Scusa;Scusi}, oggi non ho tempo.|Извини, сегодня у меня нет времени.|Вибач, сьогодні в мене немає часу.
girl|She often reads in the evening.|{Sie liest oft am Abend;Am Abend liest sie oft;Sie liest abends oft}.|{Elle lit souvent le soir;Le soir, elle lit souvent}.|{;Ella }lee {a menudo;mucho} por la {noche;tarde}.|{Legge spesso la sera;La sera legge spesso;Lei legge spesso la sera}.|Она часто читает вечером.|Вона часто читає ввечері.
man|We play chess on Sundays.|{Wir spielen sonntags Schach;Wir spielen am Sonntag Schach;Sonntags spielen wir Schach}.|{Nous jouons;On joue} aux échecs le dimanche.|{Los domingos jugamos al ajedrez;Jugamos al ajedrez los domingos}.|{La domenica giochiamo a scacchi;Giochiamo a scacchi la domenica}.|По воскресеньям мы играем в шахматы.|У неділю ми граємо в шахи.
phone|What do you do in your free time?|{Was machst du;Was machen Sie} in {deiner;der;Ihrer} Freizeit?|{Qu'est-ce que tu fais;Qu'est-ce que vous faites;Que fais-tu;Que faites-vous} pendant {ton;votre} temps libre?|¿Qué {haces;hace} en {tu;su;el} tiempo libre?|{Che cosa;Cosa;Che} {fai;fa} nel {tempo libero;tuo tempo libero;Suo tempo libero}?|Что ты делаешь в свободное время?|Що ти робиш у вільний час?
""")

KEYS = ("hobby", "when", "with", "where", "music", "watch", "play")
NUMBER = "club"
THING = {"hobby": "sun", "when": "clock", "with": "girl", "where": "house", "music": "phone", "watch": "shop", "play": "man", "club": "paper"}

LABEL = {
    "hobby": ("Hobby", "Hobby", "Loisir", "Afición", "Hobby", "Увлечение", "Захоплення"),
    "when": ("When", "Wann", "Quand", "Cuándo", "Quando", "Когда", "Коли"),
    "with": ("With", "Mit", "Avec", "Con", "Con", "С кем", "З ким"),
    "where": ("Where", "Wo", "Où", "Dónde", "Dove", "Где", "Де"),
    "music": ("Listens to", "Hört", "Écoute", "Escucha", "Ascolta", "Слушает", "Слухає"),
    "watch": ("Watches", "Sieht", "Regarde", "Mira", "Guarda", "Смотрит", "Дивиться"),
    "play": ("Plays", "Spielt", "Joue", "Juega o toca", "Gioca o suona", "Играет", "Грає"),
    "club": ("Club card number", "Nummer der Klubkarte", "Numéro de carte du club", "Número de carné del club", "Numero della tessera del club", "Номер клубной карты", "Номер клубної картки"),
    "name": ("Name", "Name", "Prénom", "Nombre", "Nome", "Имя", "Ім'я"),
    "sport": ("Course", "Kurs", "Cours", "Curso", "Corso", "Кружок", "Гурток"),
    "day": ("Day", "Tag", "Jour", "Día", "Giorno", "День", "День"),
    "partner": ("Comes with", "Kommt mit", "Vient avec", "Viene con", "Viene con", "Придёт с", "Прийде з"),
}

#: Карточки: fact — что видит пилот, say — что он отвечает, form — бланк, need — что должно прозвучать в рассказе.
CARDS = {
    "clara": {
        "who": "woman", "club": "2846", "name": "Clara",
        "fact": {
            "hobby": ("swimming", "schwimmen", "nager", "nadar", "nuotare", "плавание", "плавання"),
            "when": ("Saturday", "Samstag", "samedi", "sábado", "sabato", "суббота", "субота"),
            "with": ("sister", "Schwester", "sa sœur", "su hermana", "la sorella", "сестра", "сестра"),
            "where": ("the sea", "Meer", "la mer", "el mar", "il mare", "море", "море"),
            "music": ("jazz", "Jazz", "le jazz", "jazz", "il jazz", "джаз", "джаз"),
            "watch": ("old films", "alte Filme", "de vieux films", "películas antiguas", "vecchi film", "старые фильмы", "старі фільми"),
            "play": ("guitar", "Gitarre", "la guitare", "la guitarra", "la chitarra", "гитара", "гітара"),
            "sport": ("swimming", "schwimmen", "la natation", "natación", "il nuoto", "плавание", "плавання"),
            "day": ("Saturday", "Samstag", "samedi", "sábado", "sabato", "суббота", "субота"),
            "partner": ("sister", "Schwester", "sa sœur", "su hermana", "la sorella", "сестра", "сестра"),
        },
        "say": {
            "hobby": ("{I like swimming;I like to swim;My hobby is swimming;I love swimming}", "{Ich schwimme gern;Ich schwimme gerne;Mein Hobby ist Schwimmen}", "J'{aime;adore} {nager;la natation}", "Me {gusta;encanta} {nadar;la natación}", "{Mi piace nuotare;Mi piace il nuoto}"),
            "when": ("{;I go there ;I swim }on Saturday{;s}", "{Am Samstag;Ich schwimme am Samstag;Samstags}", "{;Je nage }le samedi", "{;Nado }{el sábado;los sábados}", "{;Nuoto }{il sabato;sabato}"),
            "with": ("{;I go ;I swim }with my sister", "{Mit meiner Schwester;Ich schwimme mit meiner Schwester}", "{;Je nage }avec ma sœur", "{;Nado }con mi hermana", "{;Nuoto }con mia sorella"),
            "where": ("{;I swim }in the sea", "{Im Meer;Ich schwimme im Meer}", "{;Je nage }dans la mer", "{;Nado }en el mar", "{;Nuoto }{nel mare;in mare}"),
            "music": ("I {listen to;like} jazz", "Ich höre {;gern ;gerne }Jazz", "J'écoute du jazz", "Escucho jazz", "Ascolto {;il }jazz"),
            "watch": ("I {watch;like} old films", "{Ich sehe;Ich sehe gern;Ich mag} alte Filme", "Je regarde {de vieux;des vieux} films", "{Veo;Miro} películas antiguas", "Guardo {;i }vecchi film"),
            "play": ("I {play;can play} the guitar", "{Ich spiele;Ich kann} Gitarre{; spielen}", "Je joue de la guitare", "{Toco;Sé tocar} la guitarra", "{Suono;So suonare} la chitarra"),
        },
        "form": {"sport": ("swimming", "{Schwimmen;das Schwimmen}", "{la natation;natation;nager}", "{natación;la natación;nadar}", "{il nuoto;nuoto;nuotare}"),
                 "day": ("{Saturday;on Saturday}", "{Samstag;am Samstag}", "{samedi;le samedi}", "{sábado;el sábado}", "{sabato;il sabato}"),
                 "partner": ("{my sister;sister;with my sister}", "{meine Schwester;Schwester;meiner Schwester;mit meiner Schwester}", "{ma sœur;sœur;avec ma sœur}", "{mi hermana;hermana;con mi hermana}", "{mia sorella;sorella;con mia sorella}")},
        "need": {"hobby": ("swimming;swim", "schwimme;schwimmen", "nager;natation;nage", "nadar;natacion;nado", "nuotare;nuoto"), "when": ("saturday;saturdays", "samstag;samstags", "samedi", "sabado;sabados", "sabato"), "with": ("sister", "schwester", "soeur", "hermana", "sorella"),
                 "where": ("sea", "meer", "mer", "mar", "mare"), "music": ("jazz",) * 5, "watch": ("films;film", "filme", "films", "peliculas", "film"), "play": ("guitar", "gitarre", "guitare", "guitarra", "chitarra")},
    },
    "oscar": {
        "who": "man", "club": "7593", "name": "Oscar",
        "fact": {
            "hobby": ("dancing", "tanzen", "danser", "bailar", "ballare", "танцы", "танці"),
            "when": ("Friday evening", "Freitagabend", "vendredi soir", "viernes por la noche", "venerdì sera", "пятница, вечер", "п'ятниця, вечір"),
            "with": ("friends", "Freunde", "des amis", "amigos", "amici", "друзья", "друзі"),
            "where": ("club", "Klub", "au club", "el club", "il club", "клуб", "клуб"),
            "music": ("rock", "Rock", "le rock", "rock", "il rock", "рок", "рок"),
            "watch": ("football", "Fußball", "le football", "fútbol", "il calcio", "футбол", "футбол"),
            "play": ("chess", "Schach", "aux échecs", "ajedrez", "a scacchi", "шахматы", "шахи"),
            "sport": ("dancing", "tanzen", "la danse", "baile", "il ballo", "танцы", "танці"),
            "day": ("Friday", "Freitag", "vendredi", "viernes", "venerdì", "пятница", "п'ятниця"),
            "partner": ("friends", "Freunde", "des amis", "amigos", "amici", "друзья", "друзі"),
        },
        "say": {
            "hobby": ("{I like dancing;I like to dance;My hobby is dancing;I love dancing}", "{Ich tanze gern;Ich tanze gerne;Mein Hobby ist Tanzen}", "J'{aime;adore} {danser;la danse}", "Me {gusta;encanta} {bailar;el baile}", "{Mi piace ballare;Mi piace il ballo}"),
            "when": ("{;I go there ;I dance }on Friday evening{;s}", "{Am Freitagabend;Ich tanze am Freitagabend}", "{;Je danse }le vendredi soir", "{;Bailo }{el viernes;los viernes} por la {noche;tarde}", "{;Ballo }{il ;}venerdì sera"),
            "with": ("{;I go ;I dance }with my friends", "{Mit meinen Freunden;Ich tanze mit meinen Freunden;Mit Freunden}", "{;Je danse }avec {mes;des} amis", "{;Bailo }con {mis ;}amigos", "{;Ballo }con {i miei ;}amici"),
            "where": ("{;I dance }{at;in} the club", "{Im Klub;Ich tanze im Klub}", "{;Je danse }au club", "{;Bailo }en el club", "{;Ballo }{al;nel} club"),
            "music": ("I {listen to;like} rock", "Ich höre {;gern ;gerne }Rock", "J'écoute du rock", "Escucho rock", "Ascolto {;il }rock"),
            "watch": ("I {watch;like} football", "{Ich sehe;Ich sehe gern;Ich mag} Fußball", "Je regarde {le foot;le football;du football}", "{Veo;Miro} {;el }fútbol", "Guardo il calcio"),
            "play": ("I {play;can play} chess", "{Ich spiele;Ich kann} Schach{; spielen}", "Je joue aux échecs", "{Juego;Sé jugar} al ajedrez", "{Gioco;So giocare} a scacchi"),
        },
        "form": {"sport": ("{dancing;dance}", "{Tanzen;das Tanzen;Tanz}", "{la danse;danse;danser}", "{baile;el baile;bailar}", "{il ballo;ballo;ballare}"),
                 "day": ("{Friday;on Friday}", "{Freitag;am Freitag}", "{vendredi;le vendredi}", "{viernes;el viernes}", "{venerdì;il venerdì}"),
                 "partner": ("{my friends;friends;with my friends}", "{meine Freunde;Freunde;meinen Freunden;mit Freunden}", "{mes amis;des amis;amis;avec des amis}", "{mis amigos;amigos;con amigos}", "{i miei amici;amici;con amici}")},
        "need": {"hobby": ("dancing;dance", "tanze;tanzen", "danser;danse", "bailar;baile;bailo", "ballare;ballo"), "when": ("friday;fridays", "freitag;freitags;freitagabend", "vendredi", "viernes", "venerdi"), "with": ("friends", "freunden;freunde", "amis", "amigos", "amici"),
                 "where": ("club", "klub;club", "club", "club", "club"), "music": ("rock",) * 5, "watch": ("football", "fussball", "football;foot", "futbol", "calcio"), "play": ("chess", "schach", "echecs", "ajedrez", "scacchi")},
    },
}

QUESTIONS = {
    "hobby": ("{What is your hobby;What do you like doing;What do you like to do}?", "{Was ist Ihr Hobby;Was ist dein Hobby;Was machen Sie gern;Was machst du gern}?", "{Quel est votre loisir;Quel est ton loisir;Qu'est-ce que vous aimez faire;Qu'est-ce que tu aimes faire;Quel est votre passe-temps}?", "{¿Qué le gusta hacer?;¿Qué te gusta hacer?;¿Cuál es su afición?;¿Cuál es tu afición?}",
              "{Che cosa Le piace fare;Che cosa ti piace fare;Qual è il Suo hobby;Qual è il tuo hobby}?"),
    "when": ("When do you {do it;do that;have time}?", "Wann {machen Sie das;machst du das;haben Sie Zeit;hast du Zeit}?", "{Quand faites-vous ça;Vous faites ça quand;Tu fais ça quand;Quand est-ce que vous faites ça}?", "¿Cuándo lo {hace;haces}?", "Quando lo {fa;fai}?"),
    "with": ("Who do you go with?", "Mit wem {machen Sie das;machst du das;gehen Sie}?", "{Avec qui;Vous y allez avec qui;Tu y vas avec qui}?", "¿Con quién {va;vas}?", "Con chi {va;vai;ci va}?"),
    "where": ("Where do you do it?", "Wo machen Sie das?", "Où faites-vous ça?", "¿Dónde lo hace?", "Dove lo fa?"),
    "music": ("What music do you {listen to;like}?", "{Welche Musik;Was für Musik} {hören Sie;hörst du}{; gern}?", "{Quelle musique écoutez-vous;Vous écoutez quelle musique;Tu écoutes quelle musique;Quelle musique est-ce que vous écoutez}?", "¿Qué música {escucha;escuchas}?", "{Che;Quale} musica {ascolta;ascolti}?"),
    "watch": ("What do you watch?", "Was sehen Sie gern?", "Qu'est-ce que vous regardez?", "¿Qué ve usted?", "Che cosa guarda?"),
    "play": ("What can you play?", "Was spielen Sie?", "Vous jouez à quoi?", "¿Qué sabe tocar o jugar?", "Che cosa sa suonare o giocare?"),
    "club": ("What is your club card number?", "Wie ist die Nummer Ihrer Klubkarte?", "Quel est le numéro de votre carte du club?", "¿Cuál es su número de carné?", "Qual è il numero della Sua tessera?"),
    "start": ("{When;What time} does the film {start;begin}?", "{Wann;Um wie viel Uhr} beginnt der Film?", "{À quelle heure commence le film;Le film commence à quelle heure;Quand commence le film;À quelle heure est-ce que le film commence}?", "¿{A qué hora;Cuándo} {empieza;comienza} la película?", "{A che ora;Quando} {comincia;inizia} il film?"),
    "ticket": ("How much {is a ticket;is the ticket;does a ticket cost;are the tickets}?", "{Was;Wie viel} kostet {eine Karte;die Karte;ein Ticket}?", "{Combien coûte un billet;Un billet coûte combien;C'est combien, un billet;Combien coûte le billet;Combien coûte une place}?", "¿Cuánto {cuesta;vale} {una;la} entrada?", "Quanto costa {un;il} biglietto?"),
    "saturday": ("{What are you doing;What do you do} on Saturday?", "{Was machst du;Was machen Sie} am Samstag?", "{Qu'est-ce que tu fais samedi;Qu'est-ce que vous faites samedi;Que fais-tu samedi;Que faites-vous samedi;Tu fais quoi samedi}?", "¿Qué {haces;hace} el sábado?", "{Che cosa;Cosa;Che} {fai;fa} sabato?"),
}
ASK = {
    "hobby": ("Ask about the hobby.", "Fragen Sie nach dem Hobby.", "Demandez ce qu'il aime faire.", "Pregunte qué le gusta hacer.", "Chiedete che cosa gli piace fare.", "Спросите, что собеседник любит делать.", "Спитайте, що співрозмовник любить робити."),
    "when": ("Ask when he does it.", "Fragen Sie, wann er das macht.", "Demandez quand il le fait.", "Pregunte cuándo lo hace.", "Chiedete quando lo fa.", "Спросите, когда он это делает.", "Спитайте, коли він це робить."),
    "with": ("Ask who he goes with.", "Fragen Sie, mit wem er das macht.", "Demandez avec qui il y va.", "Pregunte con quién va.", "Chiedete con chi ci va.", "Спросите, с кем он туда ходит.", "Спитайте, з ким він туди ходить."),
    "music": ("Ask about music.", "Fragen Sie nach der Musik.", "Demandez quelle musique il écoute.", "Pregunte qué música escucha.", "Chiedete che musica ascolta.", "Спросите, какую музыку он слушает.", "Спитайте, яку музику він слухає."),
    "start": ("You are at the cinema. Ask when the film starts.", "Sie sind im Kino. Fragen Sie nach dem Beginn des Films.", "Vous êtes au cinéma. Demandez à quelle heure commence le film.", "Está en el cine. Pregunte a qué hora empieza la película.", "Siete al cinema. Chiedete a che ora comincia il film.", "Вы в кино. Спросите, когда начинается фильм.", "Ви в кіно. Спитайте, коли починається фільм."),
    "ticket": ("Ask the price of a ticket.", "Fragen Sie nach dem Preis einer Karte.", "Demandez le prix d'un billet.", "Pregunte el precio de una entrada.", "Chiedete il prezzo di un biglietto.", "Спросите, сколько стоит билет.", "Спитайте, скільки коштує квиток."),
    "saturday": ("Ask about his plans for Saturday.", "Fragen Sie nach den Plänen für Samstag.", "Demandez ce qu'il fait samedi.", "Pregunte qué hace el sábado.", "Chiedete che cosa fa sabato.", "Спросите, что он делает в субботу.", "Спитайте, що він робить у суботу."),
}
ASK_THING = {"hobby": "sun", "when": "clock", "with": "girl", "music": "phone", "start": "clock", "ticket": "coin", "saturday": "man"}

_BYE = ("{Thank you;Thank you very much;Thanks}. {Goodbye;Bye}.", "{Danke;Vielen Dank;Danke schön}. {Auf Wiedersehen;Tschüss}.", "Merci{; beaucoup}. Au revoir.", "{Gracias;Muchas gracias}. {Adiós;Hasta luego}.",
        "Grazie{; mille}. {Arrivederci;ArrivederLa}.")
#: Сценки: (что появится, реплика собеседника, что сделать, что сказать).
SCENES = {
    "birthday": [
        ("girl", ("Hello! It is my birthday on Saturday. I am having a party!", "Hallo! Am Samstag habe ich Geburtstag. Ich mache eine Party!", "Salut! Samedi, c'est mon anniversaire. Je fais une fête!", "¡Hola! El sábado es mi cumpleaños. ¡Hago una fiesta!", "Ciao! Sabato è il mio compleanno. Faccio una festa!"),
         ("Ask when the party starts.", "Fragen Sie, wann die Party beginnt.", "Demandez à quelle heure la fête commence.", "Pregunte a qué hora empieza la fiesta.", "Chiedete a che ora comincia la festa.", "Спросите, когда начинается праздник.", "Спитайте, коли починається свято."),
         ("{When;What time} does {the party;it} {start;begin}?", "{Wann;Um wie viel Uhr} beginnt {die Party;sie;die Feier}?", "{À quelle heure commence la fête;La fête commence à quelle heure;Quand commence la fête;Ça commence à quelle heure}?", "¿{A qué hora;Cuándo} {empieza;comienza}{; la fiesta}?", "{A che ora;Quando} {comincia;inizia}{; la festa}?")),
        ("clock", ("At six. Can you come?", "Um sechs. Kannst du kommen?", "À six heures. Tu peux venir?", "A las seis. ¿Puedes venir?", "Alle sei. Puoi venire?"),
         ("Say yes, you can come.", "Sagen Sie ja, Sie können kommen.", "Dites oui, vous pouvez venir.", "Diga que sí, puede ir.", "Dite di sì, potete venire.", "Скажите «да», вы можете прийти.", "Скажіть «так», ви можете прийти."),
         ("Yes, I can come{; with pleasure;}.", "Ja, ich kann kommen.", "Oui, je peux venir.", "Sí, puedo {ir;venir}.", "Sì, posso venire.")),
        ("phone", ("Great! There will be music, and Jack will dance.", "Super! Es gibt Musik, und Jack tanzt.", "Super! Il y aura de la musique et Jack va danser.", "¡Genial! Habrá música y Jack va a bailar.", "Benissimo! Ci sarà la musica e Jack ballerà."),
         ("Say you like dancing.", "Sagen Sie, dass Sie gern tanzen.", "Dites que vous aimez danser.", "Diga que le gusta bailar.", "Dite che vi piace ballare.", "Скажите, что любите танцевать.", "Скажіть, що любите танцювати."),
         ("I {like dancing;like to dance;love dancing}{; too}.", "{Ich tanze;Ich tanze auch} {gern;gerne}.", "J'{aime;adore} {danser;aussi danser}.", "{Me;A mí también me} {gusta;encanta} bailar.", "{Mi;Anche a me} piace ballare.")),
        ("shop", ("Then we will dance together!", "Dann tanzen wir zusammen!", "Alors on va danser ensemble!", "¡Entonces bailamos juntos!", "Allora balliamo insieme!"),
         ("Ask what you can bring.", "Fragen Sie, was Sie mitbringen können.", "Demandez ce que vous pouvez apporter.", "Pregunte qué puede llevar.", "Chiedete che cosa potete portare.", "Спросите, что вам принести.", "Спитайте, що вам принести."),
         ("What {can;should} I bring?", "Was {kann;soll} ich mitbringen?", "{Qu'est-ce que je peux apporter;Je peux apporter quoi;Qu'est-ce que j'apporte}?", "¿Qué {puedo;tengo que} llevar?", "{Che cosa;Cosa;Che} {posso;devo} portare?")),
        ("bag", ("Bring some fruit, please. Mum is making a cake.", "Bring bitte Obst mit. Mama macht einen Kuchen.", "Apporte des fruits, s'il te plaît. Maman fait un gâteau.", "Trae fruta, por favor. Mamá hace una tarta.", "Porta della frutta, per favore. La mamma fa una torta."),
         ("Say: good, and ask for the address.", "Sagen Sie „gut“ und fragen Sie nach der Adresse.", "Dites « bien » et demandez l'adresse.", "Diga «bien» y pregunte la dirección.", "Dite «bene» e chiedete l'indirizzo.", "Скажите «хорошо» и спросите адрес.", "Скажіть «добре» і спитайте адресу."),
         ("{Good;All right;OK}. What is {the;your} address?", "{Gut;In Ordnung;Okay}. {Wie;Was} ist {die;deine} Adresse?", "{Bien;Très bien;D'accord}. {Quelle est l'adresse;Quelle est ton adresse;C'est quoi, l'adresse}?", "{Bien;Muy bien;Vale;De acuerdo}. ¿Cuál es {la;tu} dirección?", "{Bene;Va bene;D'accordo}. Qual è {l'indirizzo;il tuo indirizzo}?")),
        ("tree", ("It is easy: cabin ten, near the garden. See you on Saturday!", "Ganz einfach: Kabine zehn, neben dem Garten. Bis Samstag!", "C'est facile : cabine dix, près du jardin. À samedi!", "Es fácil: camarote diez, cerca del jardín. ¡Hasta el sábado!", "È facile: cabina dieci, vicino al giardino. A sabato!"),
         ("Thank Ann and say: see you on Saturday.", "Bedanken Sie sich und sagen Sie: bis Samstag.", "Remerciez Ann et dites : à samedi.", "Dé las gracias y diga: hasta el sábado.", "Ringraziate Ann e dite: a sabato.", "Поблагодарите Энн и скажите: до субботы.", "Подякуйте Енн і скажіть: до суботи."),
         ("{Thank you;Thank you very much;Thanks}. {See you on Saturday;See you Saturday;Until Saturday}.", "{Danke;Vielen Dank;Danke schön}. Bis Samstag.", "Merci{; beaucoup}. À samedi.", "{Gracias;Muchas gracias}. Hasta el sábado.", "Grazie{; mille}. A sabato.")),
    ],
    "cinema": [
        ("shop", ("Good evening. What would you like?", "Guten Abend. Was möchten Sie?", "Bonsoir. Vous désirez?", "Buenas noches. ¿Qué desea?", "Buonasera. Che cosa desidera?"),
         ("Say good evening. You want two tickets.", "Grüßen Sie: Sie möchten zwei Karten.", "Dites bonsoir : vous voulez deux billets.", "Salude: quiere dos entradas.", "Salutate: volete due biglietti.", "Поздоровайтесь: вам нужны два билета.", "Привітайтеся: вам потрібні два квитки."),
         ("{Good evening;Hello}. {Two tickets;I would like two tickets;I want two tickets}, please.", "{Guten Abend;Hallo}. {Zwei Karten, bitte;Ich möchte bitte zwei Karten;Ich möchte zwei Karten, bitte}.", "{Bonsoir;Bonjour}. {Deux billets;Je voudrais deux billets;Deux places;Je voudrais deux places}, s'il vous plaît.",
          "{Buenas noches;Buenas tardes;Hola}. {Dos entradas;Quiero dos entradas;Quisiera dos entradas}, por favor.", "{Buonasera;Salve}. {Due biglietti;Vorrei due biglietti}, per favore.")),
        ("paper", ("For which film?", "Für welchen Film?", "Pour quel film?", "¿Para qué película?", "Per quale film?"),
         ("Say: for the film about the stars.", "Sagen Sie: für den Film über die Sterne.", "Dites : pour le film sur les étoiles.", "Diga: para la película sobre las estrellas.", "Dite: per il film sulle stelle.", "Скажите: на фильм о звёздах.", "Скажіть: на фільм про зірки."),
         ("For the film about {the ;}stars{;, please}.", "Für den Film über die Sterne{;, bitte}.", "Pour le film sur les étoiles{;, s'il vous plaît}.", "Para la película {sobre;de} las estrellas{;, por favor}.", "Per il film sulle stelle{;, per favore}.")),
        ("clock", ("It starts at eight. Is that all right?", "Er beginnt um acht. Geht das?", "Il commence à huit heures. Ça va?", "Empieza a las ocho. ¿Está bien?", "Comincia alle otto. Va bene?"),
         ("Say yes and ask how long the film is.", "Sagen Sie ja und fragen Sie, wie lange der Film dauert.", "Dites oui et demandez combien de temps dure le film.", "Diga que sí y pregunte cuánto dura la película.", "Dite di sì e chiedete quanto dura il film.", "Скажите «да» и спросите, сколько длится фильм.", "Скажіть «так» і спитайте, скільки триває фільм."),
         ("Yes{;, that is all right;, that is fine}. How long is {the film;it}?", "Ja{;, das geht}. Wie lange dauert {der Film;er}?", "Oui{;, ça va}. {Combien de temps dure le film;Le film dure combien de temps;Il dure combien de temps}?", "Sí{;, está bien}. ¿Cuánto dura{; la película}?", "Sì{;, va bene}. Quanto dura{; il film}?")),
        ("sun", ("Two hours. Where would you like to sit?", "Zwei Stunden. Wo möchten Sie sitzen?", "Deux heures. Où voulez-vous vous asseoir?", "Dos horas. ¿Dónde quiere sentarse?", "Due ore. Dove vuole sedersi?"),
         ("Say: in the middle, please.", "Sagen Sie: in der Mitte, bitte.", "Dites : au milieu, s'il vous plaît.", "Diga: en el centro, por favor.", "Dite: al centro, per favore.", "Скажите: в середине, пожалуйста.", "Скажіть: посередині, будь ласка."),
         ("In the middle, please.", "In der Mitte, bitte.", "{Au milieu;Au centre}, s'il vous plaît.", "En {el centro;el medio;medio}, por favor.", "{Al centro;In mezzo}, per favore.")),
        ("coin", ("That is eighteen euros.", "Das macht achtzehn Euro.", "Ça fait dix-huit euros.", "Son dieciocho euros.", "Sono diciotto euro."),
         ("Ask if you can pay by card.", "Fragen Sie, ob Sie mit Karte zahlen können.", "Demandez si vous pouvez payer par carte.", "Pregunte si puede pagar con tarjeta.", "Chiedete se potete pagare con la carta.", "Спросите, можно ли заплатить картой.", "Спитайте, чи можна заплатити карткою."),
         ("Can I pay {by;with a} card?", "Kann ich mit Karte {zahlen;bezahlen}?", "{Je peux;Est-ce que je peux;Puis-je} payer par carte?", "¿Puedo pagar con tarjeta?", "Posso pagare con {la ;}carta?")),
        ("coin", ("Of course. Here are your tickets. Enjoy the film!", "Natürlich. Hier sind Ihre Karten. Viel Spaß!", "Bien sûr. Voici vos billets. Bon film!", "Claro. Aquí tiene sus entradas. ¡Que disfrute de la película!", "Certo. Ecco i Suoi biglietti. Buona visione!"),
         ("Thank him and say goodbye.", "Bedanken und verabschieden Sie sich.", "Remerciez et dites au revoir.", "Dé las gracias y despídase.", "Ringraziate e salutate.", "Поблагодарите и попрощайтесь.", "Подякуйте й попрощайтеся."), _BYE),
    ],
}

#: Слушание: (что появится, что звучит, вопрос, три ответа — верный первым).
LISTEN = [
    ("clock", ("Dear guests! The concert does not start at six today. It starts at half past seven in the big hall.", "Liebe Gäste! Das Konzert beginnt heute nicht um sechs. Es beginnt um halb acht im großen Saal.", "Chers visiteurs! Aujourd'hui, le concert ne commence pas à six heures. Il commence à sept heures et demie dans la grande salle.",
               "¡Estimados visitantes! Hoy el concierto no empieza a las seis. Empieza a las siete y media en la sala grande.", "Gentili ospiti! Oggi il concerto non comincia alle sei. Comincia alle sette e mezza nella sala grande."),
     ("When does the concert start?", "Wann beginnt das Konzert?", "À quelle heure commence le concert ?", "¿A qué hora empieza el concierto?", "A che ora comincia il concerto?", "Когда начинается концерт?", "Коли починається концерт?"),
     ("7:30", "6:00", "8:30")),
    ("man", ("Do you play football, Jack? — No, I only watch it on television. But I play chess every Sunday.", "Spielst du Fußball, Jack? — Nein, ich sehe es nur im Fernsehen. Aber ich spiele jeden Sonntag Schach.", "Tu joues au football, Jack? — Non, je le regarde seulement à la télévision. Mais je joue aux échecs chaque dimanche.",
             "¿Juegas al fútbol, Jack? — No, solo lo veo en la televisión. Pero juego al ajedrez cada domingo.", "Giochi a calcio, Jack? — No, lo guardo solo in televisione. Ma gioco a scacchi ogni domenica."),
     ("What does Jack play?", "Was spielt Jack?", "À quoi joue Jack ?", "¿A qué juega Jack?", "A che cosa gioca Jack?", "Во что играет Джек?", "У що грає Джек?"),
     (("chess", "Schach", "aux échecs", "al ajedrez", "a scacchi", "в шахматы", "у шахи"), ("football", "Fußball", "au football", "al fútbol", "a calcio", "в футбол", "у футбол"), ("the guitar", "Gitarre", "de la guitare", "la guitarra", "la chitarra", "на гитаре", "на гітарі"))),
    ("girl", ("Shall we go to the cinema on Friday? — On Friday I have no time. On Saturday? — Yes, Saturday is good.", "Gehen wir am Freitag ins Kino? — Am Freitag habe ich keine Zeit. Am Samstag? — Ja, Samstag ist gut.", "On va au cinéma vendredi? — Vendredi, je n'ai pas le temps. Samedi? — Oui, samedi, c'est bien.",
              "¿Vamos al cine el viernes? — El viernes no tengo tiempo. ¿El sábado? — Sí, el sábado está bien.", "Andiamo al cinema venerdì? — Venerdì non ho tempo. Sabato? — Sì, sabato va bene."),
     ("When are they going to the cinema?", "Wann gehen sie ins Kino?", "Quand vont-ils au cinéma ?", "¿Cuándo van al cine?", "Quando vanno al cinema?", "Когда они идут в кино?", "Коли вони йдуть у кіно?"),
     (("Saturday", "am Samstag", "samedi", "el sábado", "sabato", "в субботу", "у суботу"), ("Friday", "am Freitag", "vendredi", "el viernes", "venerdì", "в пятницу", "у п'ятницю"), ("Sunday", "am Sonntag", "dimanche", "el domingo", "domenica", "в воскресенье", "у неділю"))),
    ("coin", ("Two tickets, please. — For adults? — One adult and one child. — Nine euros and five euros, fourteen together.", "Zwei Karten, bitte. — Für Erwachsene? — Ein Erwachsener und ein Kind. — Neun Euro und fünf Euro, zusammen vierzehn.", "Deux billets, s'il vous plaît. — Pour des adultes? — Un adulte et un enfant. — Neuf euros et cinq euros, quatorze en tout.",
              "Dos entradas, por favor. — ¿Para adultos? — Un adulto y un niño. — Nueve euros y cinco euros, catorce en total.", "Due biglietti, per favore. — Per adulti? — Un adulto e un bambino. — Nove euro e cinque euro, quattordici in tutto."),
     ("How much is a ticket for a child?", "Was kostet die Karte für ein Kind?", "Combien coûte le billet pour un enfant ?", "¿Cuánto cuesta la entrada de niño?", "Quanto costa il biglietto per un bambino?", "Сколько стоит детский билет?", "Скільки коштує дитячий квиток?"),
     ("5 €", "9 €", "14 €")),
    ("paper", ("What are you reading, Ann? — A book about animals. Yesterday I read about the stars.", "Was liest du, Ann? — Ein Buch über Tiere. Gestern habe ich über die Sterne gelesen.", "Qu'est-ce que tu lis, Ann? — Un livre sur les animaux. Hier, j'ai lu un livre sur les étoiles.",
               "¿Qué lees, Ann? — Un libro sobre animales. Ayer leí sobre las estrellas.", "Che cosa leggi, Ann? — Un libro sugli animali. Ieri ho letto delle stelle."),
     ("What is Ann reading about today?", "Worüber liest Ann heute?", "Sur quoi lit Ann aujourd'hui ?", "¿Sobre qué lee Ann hoy?", "Di che cosa legge oggi Ann?", "О чём Энн читает сегодня?", "Про що Енн читає сьогодні?"),
     (("animals", "über Tiere", "les animaux", "animales", "animali", "о животных", "про тварин"), ("stars", "über Sterne", "les étoiles", "estrellas", "stelle", "о звёздах", "про зірки"), ("music", "über Musik", "la musique", "música", "musica", "о музыке", "про музику"))),
    ("house", ("Hello, this is the sports club. The swimming course on Tuesday is full. There are places on Thursday at five.", "Guten Tag, hier ist der Sportklub. Der Schwimmkurs am Dienstag ist voll. Am Donnerstag um fünf gibt es noch Plätze.", "Bonjour, ici le club de sport. Le cours de natation du mardi est complet. Il y a des places jeudi à cinq heures.",
               "Buenos días, es el club deportivo. El curso de natación del martes está completo. Hay plazas el jueves a las cinco.", "Buongiorno, è il club sportivo. Il corso di nuoto di martedì è pieno. Ci sono posti giovedì alle cinque."),
     ("When are there places?", "Wann gibt es Plätze?", "Quand y a-t-il des places ?", "¿Cuándo hay plazas?", "Quando ci sono posti?", "Когда есть места?", "Коли є місця?"),
     (("Thursday, 5:00", "Donnerstag, 5 Uhr", "jeudi, 5 h", "jueves, 5:00", "giovedì, 5:00", "четверг, 5:00", "четвер, 5:00"), ("Tuesday, 5:00", "Dienstag, 5 Uhr", "mardi, 5 h", "martes, 5:00", "martedì, 5:00", "вторник, 5:00", "вівторок, 5:00"),
      ("Thursday, 6:00", "Donnerstag, 6 Uhr", "jeudi, 6 h", "jueves, 6:00", "giovedì, 6:00", "четверг, 6:00", "четвер, 6:00"))),
]

#: Чтение: текст и шесть утверждений (верно ли, что появится, утверждение).
READ = [
    (("CITY MUSIC FESTIVAL, 12 and 13 June. On Saturday there is jazz in the park from 16 to 22. On Sunday there is a concert for children at 11. Tickets for Saturday cost 10 euros, on Sunday the entrance is free. You can buy food and drinks in the park. Please do not bring dogs. If it rains, the concerts are in the school.",
      "MUSIKFEST IN DER STADT, 12. und 13. Juni. Am Samstag gibt es Jazz im Park von 16 bis 22 Uhr. Am Sonntag um 11 Uhr ist ein Konzert für Kinder. Karten für Samstag kosten 10 Euro, am Sonntag ist der Eintritt frei. Im Park kann man Essen und Getränke kaufen. Bitte keine Hunde mitbringen. Bei Regen sind die Konzerte in der Schule.",
      "FÊTE DE LA MUSIQUE, 12 et 13 juin. Samedi, il y a du jazz dans le parc de 16 h à 22 h. Dimanche à 11 h, il y a un concert pour les enfants. Les billets pour samedi coûtent 10 euros ; dimanche, l'entrée est gratuite. On peut acheter à manger et à boire dans le parc. Les chiens ne sont pas admis. S'il pleut, les concerts ont lieu à l'école.",
      "FIESTA DE LA MÚSICA, 12 y 13 de junio. El sábado hay jazz en el parque de 16 a 22. El domingo a las 11 hay un concierto para niños. Las entradas del sábado cuestan 10 euros; el domingo la entrada es gratis. En el parque se puede comprar comida y bebida. No se permiten perros. Si llueve, los conciertos son en la escuela.",
      "FESTA DELLA MUSICA, 12 e 13 giugno. Sabato c'è il jazz nel parco dalle 16 alle 22. Domenica alle 11 c'è un concerto per bambini. I biglietti per sabato costano 10 euro, domenica l'ingresso è gratuito. Nel parco si possono comprare cibo e bevande. Non si possono portare cani. Se piove, i concerti sono nella scuola."),
     [(True, "girl", ("The concert for children is on Sunday", "Das Konzert für Kinder ist am Sonntag", "Le concert pour enfants est dimanche", "El concierto para niños es el domingo", "Il concerto per bambini è domenica")),
      (False, "coin", ("You must pay on Sunday", "Am Sonntag muss man bezahlen", "Dimanche, il faut payer", "El domingo hay que pagar", "Domenica bisogna pagare")),
      (True, "cup", ("There is something to drink in the park", "Im Park gibt es etwas zu trinken", "On peut boire quelque chose dans le parc", "En el parque hay algo de beber", "Nel parco c'è qualcosa da bere")),
      (False, "tree", ("You can come with your dog", "Man kann mit dem Hund kommen", "On peut venir avec son chien", "Se puede venir con el perro", "Si può venire con il cane")),
      (True, "house", ("If it rains, the music is in the school", "Bei Regen ist die Musik in der Schule", "S'il pleut, la musique est à l'école", "Si llueve, la música es en la escuela", "Se piove, la musica è nella scuola")),
      (False, "clock", ("The jazz starts in the morning", "Der Jazz beginnt am Morgen", "Le jazz commence le matin", "El jazz empieza por la mañana", "Il jazz comincia la mattina"))]),
    (("Hi Billy! Thank you for the book, it is very interesting. I read it every evening. On Sunday I was at the sea with my family. We swam and played football. My brother took many photos. Next Saturday we are going to the cinema. Do you want to come with us? The film starts at five. After the film we can eat pizza. Call me! Ann",
      "Hallo Billy! Danke für das Buch, es ist sehr interessant. Ich lese jeden Abend darin. Am Sonntag war ich mit meiner Familie am Meer. Wir sind geschwommen und haben Fußball gespielt. Mein Bruder hat viele Fotos gemacht. Nächsten Samstag gehen wir ins Kino. Möchtest du mitkommen? Der Film beginnt um fünf. Nach dem Film können wir Pizza essen. Ruf mich an! Ann",
      "Salut Billy! Merci pour le livre, il est très intéressant. Je le lis chaque soir. Dimanche, j'étais à la mer avec ma famille. Nous avons nagé et joué au football. Mon frère a pris beaucoup de photos. Samedi prochain, nous allons au cinéma. Tu veux venir avec nous? Le film commence à cinq heures. Après le film, on peut manger une pizza. Appelle-moi! Ann",
      "¡Hola, Billy! Gracias por el libro, es muy interesante. Lo leo cada noche. El domingo estuve en el mar con mi familia. Nadamos y jugamos al fútbol. Mi hermano hizo muchas fotos. El próximo sábado vamos al cine. ¿Quieres venir con nosotros? La película empieza a las cinco. Después de la película podemos comer pizza. ¡Llámame! Ann",
      "Ciao Billy! Grazie per il libro, è molto interessante. Lo leggo ogni sera. Domenica ero al mare con la mia famiglia. Abbiamo nuotato e giocato a calcio. Mio fratello ha fatto molte foto. Sabato prossimo andiamo al cinema. Vuoi venire con noi? Il film comincia alle cinque. Dopo il film possiamo mangiare una pizza. Chiamami! Ann"),
     [(True, "paper", ("Ann likes the book", "Ann gefällt das Buch", "Le livre plaît à Ann", "A Ann le gusta el libro", "Ad Ann piace il libro")),
      (False, "sun", ("On Sunday Ann was at home", "Am Sonntag war Ann zu Hause", "Dimanche, Ann était à la maison", "El domingo Ann estuvo en casa", "Domenica Ann era a casa")),
      (True, "boy", ("Her brother took the photos", "Ihr Bruder hat die Fotos gemacht", "Son frère a pris les photos", "Su hermano hizo las fotos", "Suo fratello ha fatto le foto")),
      (False, "clock", ("The film starts at seven", "Der Film beginnt um sieben", "Le film commence à sept heures", "La película empieza a las siete", "Il film comincia alle sette")),
      (True, "girl", ("Ann invites Billy to the cinema", "Ann lädt Billy ins Kino ein", "Ann invite Billy au cinéma", "Ann invita a Billy al cine", "Ann invita Billy al cinema")),
      (False, "phone", ("They want to eat before the film", "Sie wollen vor dem Film essen", "Ils veulent manger avant le film", "Quieren comer antes de la película", "Vogliono mangiare prima del film"))]),
]

#: Второй рассказ: пункт и что должно прозвучать (обозначения — planet_exam.covered).
STORY = (
    (("What you like doing", "Was Sie gern machen", "Ce que vous aimez faire", "Qué le gusta hacer", "Che cosa vi piace fare", "Что вы любите делать", "Що ви любите робити"),
     ("like;love;hobby;enjoy", "gern;gerne;mag;hobby;liebe", "aime;adore;loisir", "gusta;encanta;aficion", "piace;amo;hobby")),
    (("When you have free time", "Wann Sie frei haben", "Quand vous avez du temps libre", "Cuándo tiene tiempo libre", "Quando avete tempo libero", "Когда у вас есть свободное время", "Коли у вас є вільний час"),
     ("weekend;saturday;sunday;evening;evenings;friday;afternoon;day", "wochenende;samstag;sonntag;abend;abends;freitag;nachmittag;tag", "week end;samedi;dimanche;soir;vendredi;apres midi;jour", "fin de semana;sabado;domingo;sabados;domingos;noche;tarde;viernes;dia", "fine settimana;sabato;domenica;sera;venerdi;pomeriggio;giorno")),
    (("Who you spend it with", "Mit wem Sie sie verbringen", "Avec qui vous le passez", "Con quién lo pasa", "Con chi lo passate", "С кем вы его проводите", "З ким ви його проводите"),
     ("with;alone", "mit;allein", "avec;seul;seule", "con;solo;sola", "con;solo;sola")),
    (("What you watch, read or listen to", "Was Sie sehen, lesen oder hören", "Ce que vous regardez, lisez ou écoutez", "Qué ve, lee o escucha", "Che cosa guardate, leggete o ascoltate", "Что вы смотрите, читаете или слушаете", "Що ви дивитеся, читаєте чи слухаєте"),
     ("watch;read;listen;music;books;films", "sehe;lese;hore;musik;bucher;filme", "regarde;lis;ecoute;musique;livres;films", "veo;leo;escucho;musica;libros;peliculas", "guardo;leggo;ascolto;musica;libri;film")),
    (("What you want to learn or try", "Was Sie lernen möchten", "Ce que vous voulez apprendre", "Qué quiere aprender", "Che cosa volete imparare", "Чему вы хотите научиться", "Чого ви хочете навчитися"),
     ("want;would like", "mochte;will", "veux;voudrais", "quiero;quisiera;gustaria", "voglio;vorrei")),
)
LETTER = (
    (("Greet your friend", "Begrüßen Sie Ihren Freund", "Saluez votre ami", "Salude a su amigo", "Salutate l'amico", "Поздоровайтесь с другом", "Привітайтеся з другом"),
     ("hi;hello;dear", "hallo;lieber;liebe", "salut;cher;chere;bonjour", "hola;querido;querida", "ciao;caro;cara")),
    (("Invite him to your birthday", "Laden Sie ihn zum Geburtstag ein", "Invitez-le à votre anniversaire", "Invítelo a su cumpleaños", "Invitatelo al vostro compleanno", "Пригласите на день рождения", "Запросіть на день народження"),
     ("birthday;party", "geburtstag;party", "anniversaire;fete", "cumpleanos;fiesta", "compleanno;festa")),
    (("Say when it is", "Schreiben Sie, wann", "Dites quand", "Diga cuándo es", "Dite quando è", "Напишите, когда", "Напишіть, коли"),
     ("monday;tuesday;wednesday;thursday;friday;saturday;sunday;at", "montag;dienstag;mittwoch;donnerstag;freitag;samstag;sonntag;uhr", "lundi;mardi;mercredi;jeudi;vendredi;samedi;dimanche;heures", "lunes;martes;miercoles;jueves;viernes;sabado;domingo;a las", "lunedi;martedi;mercoledi;giovedi;venerdi;sabato;domenica;alle")),
    (("Say where it is", "Schreiben Sie, wo", "Dites où", "Diga dónde es", "Dite dove è", "Напишите, где", "Напишіть, де"),
     ("home;house;cafe;restaurant;park;garden;place", "hause;cafe;restaurant;park;garten;mir", "maison;cafe;restaurant;parc;jardin;moi", "casa;cafe;restaurante;parque;jardin", "casa;bar;ristorante;parco;giardino;me")),
    (("Ask if he can come", "Fragen Sie, ob er kommen kann", "Demandez s'il peut venir", "Pregunte si puede venir", "Chiedete se può venire", "Спросите, сможет ли он прийти", "Спитайте, чи зможе він прийти"),
     ("?+come", "?+kommen;?+komm;?+kommst", "?+venir;?+viens", "?+venir;?+vienes", "?+venire;?+vieni")),
    (("Say goodbye", "Verabschieden Sie sich", "Dites au revoir", "Despídase", "Salutate alla fine", "Попрощайтесь", "Попрощайтеся"),
     ("bye;goodbye;see you;best wishes;love", "tschuss;grusse;bis bald;wiedersehen", "a bientot;au revoir;amities;bises", "adios;saludos;hasta;abrazo", "ciao+presto;a presto;saluti;arrivederci;abbraccio")),
)
#: Образцы: по ним тесты проверяют, что хорошему ответу хватает слов и пунктов.
SAMPLE = {
    "story": ("I like cooking and walking. I have free time at the weekend. On Sunday I go to the park with my family. In the evening I read books and listen to music. I want to learn to play the guitar.",
              "Ich koche gern und gehe gern spazieren. Am Wochenende habe ich frei. Am Sonntag gehe ich mit meiner Familie in den Park. Am Abend lese ich und höre Musik. Ich möchte Gitarre spielen lernen.",
              "J'aime cuisiner et marcher. J'ai du temps libre le week-end. Dimanche, je vais au parc avec ma famille. Le soir, je lis et j'écoute de la musique. Je veux apprendre la guitare.",
              "Me gusta cocinar y pasear. Tengo tiempo libre el fin de semana. El domingo voy al parque con mi familia. Por la noche leo y escucho música. Quiero aprender a tocar la guitarra.",
              "Mi piace cucinare e camminare. Ho tempo libero il fine settimana. La domenica vado al parco con la mia famiglia. La sera leggo e ascolto musica. Voglio imparare a suonare la chitarra."),
    "letter": ("Hi Tommy, it is my birthday on Saturday. I am having a party at home at six o'clock. We have a big cake and good music. Can you come? You can bring your guitar. See you soon, Ann",
               "Hallo Tommy, am Samstag habe ich Geburtstag. Ich mache um sechs Uhr eine Party bei mir zu Hause. Es gibt Kuchen und gute Musik. Kannst du kommen? Bring bitte deine Gitarre mit. Bis bald und liebe Grüße, Ann",
               "Salut Tommy, samedi, c'est mon anniversaire. Je fais une fête à la maison à six heures. Il y a un grand gâteau et de la bonne musique. Tu peux venir? Tu peux apporter ta guitare. À bientôt, Ann",
               "Hola, Tommy: El sábado es mi cumpleaños. Hago una fiesta en casa a las seis. Hay una tarta grande y buena música. ¿Puedes venir? Puedes traer tu guitarra. Un abrazo y hasta pronto, Ann",
               "Ciao Tommy, sabato è il mio compleanno. Faccio una festa a casa alle sei. C'è una torta grande e buona musica. Puoi venire? Puoi portare la tua chitarra. Un abbraccio e a presto, Ann"),
}

FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "sport": ("Course", "Kurs", "Cours", "Curso", "Corso"),
    "day": ("Day", "Tag", "Jour", "Día", "Giorno"), "partner": ("Who is coming with you?", "Wer kommt mit?", "Qui vient avec vous?", "¿Quién viene con usted?", "Chi viene con Lei?"),
    "club": ("Club card number", "Nummer der Klubkarte", "Numéro de carte du club", "Número de carné del club", "Numero della tessera del club"),
}

#: Задания рассказов и письма на языке интерфейса.
PROMPT = {
    "self": ("Talk about your free time, using the card.", "Erzählen Sie nach der Karte von Ihrer Freizeit.", "Parlez de votre temps libre d'après la carte.", "Hable de su tiempo libre según la tarjeta.", "Parlate del vostro tempo libero secondo la scheda.",
             "Расскажите по карточке о свободном времени.", "Розкажіть за карткою про вільний час."),
    "story": ("Say how you relax.", "Erzählen Sie, wie Sie sich erholen.", "Dites comment vous vous détendez.", "Cuente cómo descansa.", "Raccontate come vi rilassate.", "Расскажите, как вы отдыхаете.", "Розкажіть, як ви відпочиваєте."),
    "letter": ("You have a birthday. Invite your friend Tommy.", "Sie haben Geburtstag. Laden Sie Ihren Freund Tommy ein.", "C'est votre anniversaire. Invitez votre ami Tommy.", "Es su cumpleaños. Invite a su amigo Tommy.", "È il vostro compleanno. Invitate l'amico Tommy.",
               "У вас день рождения. Пригласите друга Томми.", "У вас день народження. Запросіть друга Томмі."),
}
