"""Тема экзамена A1 «Поездки»: материал на пяти языках. Только данные, правила — planet_exam.py.

Обозначения и устройство — как в planet_food.py: en | de | fr | es | it | ru | uk; {а;б} — равноправные варианты.
"""
from __future__ import annotations

from stamina.planet_family import _rows

#: Слова темы в приказах.
WORDS = _rows("""
ticket|Buy two tickets to Rome.|{Kauf;Kaufe} zwei {Fahrkarten;Tickets} nach Rom.|Achète deux billets pour Rome.|Compra dos {billetes;boletos} {a;para} Roma.|Compra due biglietti per Roma.|Купи два билета до Рима.|Купи два квитки до Рима.
suitcase|{Take;Bring} my suitcase to the hotel.|{Bring;Bringe} meinen Koffer {ins;zum;in das} Hotel.|{Apporte;Porte} ma valise à l'hôtel.|{Lleva;Trae} mi maleta al hotel.|Porta la mia valigia {in albergo;all'albergo;in hotel;all'hotel}.|Отнеси мой чемодан в гостиницу.|Віднеси мою валізу в готель.
car|{Call a taxi, please;Please call a taxi}.|{Ruf bitte ein Taxi;Rufe bitte ein Taxi;Ruf ein Taxi, bitte}.|Appelle un taxi, s'il te plaît.|{Llama un taxi;Llama a un taxi;Pide un taxi}, por favor.|Chiama un taxi, per favore.|Вызови такси, пожалуйста.|Виклич таксі, будь ласка.
train|Wait for me at the station.|{Warte am Bahnhof auf mich;Warte auf mich am Bahnhof}.|Attends-moi à la gare.|Espérame en la estación.|Aspettami {alla;in} stazione.|Подожди меня на вокзале.|Почекай на мене на вокзалі.
road|Go straight{ on; ahead;} and then {turn ;go ;}left.|{Geh;Gehe} geradeaus und dann {nach ;}links.|Va tout droit{ et ensuite; et puis;, puis} {tourne ;}à gauche.|{Sigue;Ve} {todo ;}recto y {luego;después} {gira ;}a la izquierda.|{Vai;Va'} {sempre ;}dritto e poi {gira ;}a sinistra.|Иди прямо, а потом налево.|Іди прямо, а потім ліворуч.
bridge|Build a bridge over the river.|{Baue;Bau} eine Brücke über den Fluss.|Construis un pont sur {la rivière;le fleuve}.|Construye un puente sobre el río.|Costruisci un ponte {sul;sopra il} fiume.|Построй мост через реку.|Побудуй міст через річку.
map|Show me the city on the map.|{Zeig;Zeige} mir die Stadt auf {der Karte;dem Stadtplan}.|Montre-moi la ville sur {la carte;le plan}.|{Muéstrame;Enséñame} la ciudad en el mapa.|Mostrami la città sulla {mappa;cartina;carta}.|Покажи мне город на карте.|Покажи мені місто на карті.
paper|Do not forget {your;the} passport.|Vergiss {deinen;den} {Pass;Reisepass} nicht.|N'oublie pas {ton;le} passeport.|No olvides {tu;el} pasaporte.|Non dimenticare il {tuo ;}passaporto.|Не забудь паспорт.|Не забудь паспорт.
bus|{Take the bus to the airport;Go to the airport by bus}.|{Nimm den Bus zum Flughafen;Fahr mit dem Bus zum Flughafen}.|{Prends le bus pour l'aéroport;Va à l'aéroport en bus}.|{Toma el autobús al aeropuerto;Ve al aeropuerto en autobús;Coge el autobús al aeropuerto}.|{Prendi l'autobus per l'aeroporto;Vai all'aeroporto in autobus}.|Поезжай в аэропорт на автобусе.|Їдь до аеропорту автобусом.
clock|Wake me {up ;}at seven{; o'clock}.|Weck mich um sieben{; Uhr}.|Réveille-moi à sept heures.|Despiértame a las siete.|Svegliami alle sette.|Разбуди меня в семь.|Розбуди мене о сьомій.
plane|Take a photo of the plane.|{Mach;Mache} ein Foto {vom;von dem} Flugzeug.|{Prends;Fais} une photo de l'avion.|{Haz;Saca;Toma} una foto del avión.|{Fai;Scatta} una foto {dell';all'}aereo.|Сфотографируй самолёт.|Сфотографуй літак.
tower|Find a cheap hotel near the station.|{Such;Suche;Finde} ein {billiges;günstiges} Hotel {am;beim} Bahnhof.|{Trouve;Cherche} un hôtel {pas cher;bon marché} près de la gare.|{Busca;Encuentra} un hotel barato cerca de la estación.|{Trova;Cerca} un {albergo;hotel} economico vicino alla stazione.|Найди дешёвую гостиницу рядом с вокзалом.|Знайди дешевий готель поруч із вокзалом.
""")

#: Правило темы: время, «как пройти», «нужно», «не могу», на чём едем.
RULE = _rows("""
train|The train leaves at eight{; o'clock}.|Der Zug fährt um acht{; Uhr}{; ab}.|Le train part à huit heures.|El tren sale a las ocho.|Il treno parte alle otto.|Поезд отправляется в восемь.|Поїзд відправляється о восьмій.
map|How {do;can} I get to the station?|Wie komme ich zum Bahnhof?|{Comment aller à la gare;Comment est-ce que je vais à la gare;Comment je vais à la gare;Pour aller à la gare}?|¿Cómo {llego;voy;se va;puedo llegar} a la estación?|Come {arrivo;vado;si arriva;posso arrivare} alla stazione?|Как пройти к вокзалу?|Як пройти до вокзалу?
ticket|I {want;would like} to buy a ticket to Berlin.|Ich {möchte;will} {eine Fahrkarte;ein Ticket} nach Berlin kaufen.|Je {voudrais;veux} acheter un billet pour Berlin.|{Quiero;Quisiera} comprar un {billete;boleto} {a;para} Berlín.|{Voglio;Vorrei} comprare un biglietto per Berlino.|Я хочу купить билет до Берлина.|Я хочу купити квиток до Берліна.
bus|We {are going;go} {to the sea by bus;by bus to the sea}.|Wir fahren mit dem Bus {ans;zum} Meer.|{Nous allons à la mer en bus;On va à la mer en bus}.|{;Nosotros} vamos al mar en autobús.|{;Noi} andiamo al mare in autobus.|Мы едем на море на автобусе.|Ми їдемо на море автобусом.
suitcase|My suitcase is very heavy.|Mein Koffer ist sehr schwer.|Ma valise est très lourde.|Mi maleta {es muy pesada;está muy pesada;pesa mucho}.|La mia valigia è molto pesante.|Мой чемодан очень тяжёлый.|Моя валіза дуже важка.
clock|The bus {comes;arrives;is coming;will come} in ten minutes.|Der Bus kommt in zehn Minuten.|Le bus {arrive;vient} dans dix minutes.|El autobús {llega;viene} en diez minutos.|L'autobus arriva {tra;fra} dieci minuti.|Автобус придёт через десять минут.|Автобус прийде за десять хвилин.
paper|I {cannot;can't} find my passport.|{Ich finde meinen Pass nicht;Ich kann meinen Pass nicht finden;Ich finde meinen Reisepass nicht;Ich kann meinen Reisepass nicht finden}.|{Je ne trouve pas;Je ne peux pas trouver} mon passeport.|No {encuentro;puedo encontrar} mi pasaporte.|Non {trovo;riesco a trovare} il {mio ;}passaporto.|Я не могу найти паспорт.|Я не можу знайти паспорт.
tower|The hotel is on the right.|Das Hotel ist {rechts;auf der rechten Seite}.|L'hôtel est {à droite;sur la droite}.|El hotel está a la derecha.|{L'albergo;L'hotel} è {a;sulla} destra.|Гостиница справа.|Готель праворуч.
plane|{In summer we are going to Italy;In summer we go to Italy;In the summer we are going to Italy;We are going to Italy in summer;We are going to Italy in the summer}.|{Im Sommer fahren wir nach Italien;Wir fahren im Sommer nach Italien}.|{En été, nous allons en Italie;Nous allons en Italie en été;En été, on va en Italie}.|{En verano vamos a Italia;Vamos a Italia en verano}.|{In estate andiamo in Italia;D'estate andiamo in Italia;Andiamo in Italia in estate}.|Летом мы едем в Италию.|Улітку ми їдемо до Італії.
car|You {have to;must;need to} wait here.|{Sie müssen;Du musst} hier warten.|{Vous devez;Il faut;Tu dois} attendre ici.|{Tiene que;Tienes que;Hay que;Debe} esperar aquí.|{Deve;Devi;Bisogna} aspettare qui.|Вам нужно подождать здесь.|Вам треба почекати тут.
chair|Is this {seat;place} free?|{Ist dieser Platz frei;Ist der Platz frei;Ist hier noch frei;Ist dieser Platz noch frei}?|{Cette place est libre;Est-ce que cette place est libre;La place est libre}?|¿{Está libre este asiento;Este asiento está libre;Está libre}?|{È libero questo posto;Questo posto è libero;È libero}?|Это место свободно?|Це місце вільне?
road|I do not know this {city;town}.|Ich kenne diese Stadt nicht.|Je ne connais pas cette ville.|{;Yo} no conozco esta ciudad.|{;Io} non conosco questa città.|Я не знаю этот город.|Я не знаю цього міста.
""")

KEYS = ("where", "how", "when", "with", "stay", "long", "do")
NUMBER = "ticket"
THING = {"where": "map", "how": "train", "when": "clock", "with": "suitcase", "stay": "tower", "long": "bed", "do": "boat", "ticket": "ticket"}

LABEL = {
    "where": ("Going to", "Reiseziel", "Destination", "Destino", "Destinazione", "Куда", "Куди"),
    "how": ("Travels by", "Fährt mit", "Transport", "Transporte", "Mezzo", "На чём", "Чим"),
    "when": ("Month", "Monat", "Mois", "Mes", "Mese", "Когда", "Коли"),
    "with": ("Travels with", "Reist mit", "Voyage avec", "Viaja con", "Viaggia con", "С кем", "З ким"),
    "stay": ("Stays", "Übernachtet", "Dort", "Duerme", "Dorme", "Где живёт", "Де живе"),
    "long": ("How long", "Wie lange", "Durée", "Cuánto tiempo", "Quanto tempo", "На сколько", "На скільки"),
    "do": ("Wants to", "Möchte", "Veut", "Quiere", "Vuole", "Хочет", "Хоче"),
    "ticket": ("Ticket number", "Ticketnummer", "Numéro de billet", "Número de billete", "Numero del biglietto", "Номер билета", "Номер квитка"),
    "name": ("Name", "Name", "Prénom", "Nombre", "Nome", "Имя", "Ім'я"),
    "city": ("City", "Stadt", "Ville", "Ciudad", "Città", "Город", "Місто"),
    "by": ("Transport", "Verkehrsmittel", "Transport", "Transporte", "Mezzo", "Транспорт", "Транспорт"),
    "days": ("Days", "Tage", "Jours", "Días", "Giorni", "Дней", "Днів"),
}

#: Карточки: fact — что видит пилот, say — что он отвечает, form — бланк, need — что должно прозвучать в рассказе.
CARDS = {
    "sofia": {
        "who": "woman", "ticket": "4058", "name": "Sofia",
        "fact": {
            "where": ("Barcelona", "Barcelona", "Barcelone", "Barcelona", "Barcellona", "Барселона", "Барселона"),
            "how": ("train", "Zug", "le train", "tren", "treno", "на поезде", "поїздом"),
            "when": ("July", "Juli", "juillet", "julio", "luglio", "в июле", "у липні"),
            "with": ("her sister", "die Schwester", "sa sœur", "su hermana", "sua sorella", "с сестрой", "із сестрою"),
            "stay": ("in a hotel", "im Hotel", "à l'hôtel", "en un hotel", "in albergo", "в гостинице", "у готелі"),
            "long": ("one week", "eine Woche", "une semaine", "una semana", "una settimana", "на неделю", "на тиждень"),
            "do": ("swim in the sea", "im Meer schwimmen", "nager dans la mer", "nadar en el mar", "nuotare nel mare", "плавать в море", "плавати в морі"),
            "city": ("Barcelona", "Barcelona", "Barcelone", "Barcelona", "Barcellona", "Барселона", "Барселона"),
            "by": ("train", "Zug", "train", "tren", "treno", "поезд", "поїзд"), "days": ("7",) * 7,
        },
        "say": {
            "where": ("I {am going;go;am travelling;am traveling;want to go} to Barcelona", "Ich {fahre;reise} nach Barcelona", "Je {vais;voyage;pars} à Barcelone", "{Voy;Viajo} a Barcelona", "{Vado;Viaggio} a Barcellona"),
            "how": ("I {am going by train;go by train;travel by train;am travelling by train;am traveling by train;take the train;am taking the train}", "Ich {fahre mit dem Zug;reise mit dem Zug;nehme den Zug}",
                    "Je {voyage en train;prends le train;vais en train;pars en train}", "{Viajo en tren;Voy en tren;Tomo el tren}", "{Viaggio in treno;Vado in treno;Prendo il treno}"),
            "when": ("I {am going;go;am travelling;am traveling;travel;am leaving} in July", "Ich {fahre;reise} im Juli", "Je {pars;voyage;vais} en juillet", "{Viajo;Voy;Salgo} en julio", "{Parto;Viaggio;Vado} {a;in} luglio"),
            "with": ("I {am going;go;am travelling;am traveling;travel} with my sister", "Ich {fahre;reise} mit meiner Schwester", "Je {voyage;pars;vais} avec ma sœur", "{Viajo;Voy} con mi hermana", "{Viaggio;Vado;Parto} con mia sorella"),
            "stay": ("I {am staying;stay;sleep;am sleeping} {in;at} a hotel", "Ich {wohne;schlafe;übernachte} {im;in einem} Hotel", "Je {dors;loge;reste} {à l'hôtel;dans un hôtel}", "{Duermo;Me quedo;Me alojo} en un hotel",
                     "{Dormo;Sto;Alloggio} in {albergo;hotel;un albergo;un hotel}"),
            "long": ("I {am staying;stay} {for ;}{one;a} week", "Ich bleibe eine Woche{; dort}", "Je reste une semaine", "{Me quedo;Estoy} una semana", "{Resto;Rimango;Sto} una settimana"),
            "do": ("I {want;would like} to swim in the sea", "Ich {möchte;will} im Meer {schwimmen;baden}", "Je {veux;voudrais} {nager;me baigner} dans la mer", "{Quiero;Quisiera} {nadar;bañarme} en el mar",
                   "{Voglio;Vorrei} {nuotare nel mare;nuotare in mare;fare il bagno nel mare;fare il bagno in mare}"),
        },
        "form": {"city": ("Barcelona", "Barcelona", "Barcelone", "Barcelona", "Barcellona"), "by": ("{train;by train}", "{Zug;mit dem Zug}", "{train;en train}", "{tren;en tren}", "{treno;in treno}"),
                 "days": ("{7;7 days;one week}", "{7;7 Tage;eine Woche}", "{7;7 jours;une semaine}", "{7;7 días;una semana}", "{7;7 giorni;una settimana}")},
        "need": {"where": ("barcelona", "barcelona", "barcelone", "barcelona", "barcellona"), "how": ("train", "zug", "train", "tren", "treno"), "when": ("july", "juli", "juillet", "julio", "luglio"),
                 "with": ("sister", "schwester", "soeur", "hermana", "sorella"), "stay": ("hotel", "hotel", "hotel", "hotel", "albergo;hotel"), "long": ("week;7 days;seven days", "woche;7 tage;sieben tage", "semaine;7 jours;sept jours", "semana;7 dias;siete dias", "settimana;7 giorni;sette giorni"),
                 "do": ("swim;swimming", "schwimmen;baden", "nager;baigner", "nadar;banarme", "nuotare;bagno")},
    },
    "peter": {
        "who": "man", "ticket": "9364", "name": "Peter",
        "fact": {
            "where": ("Paris", "Paris", "Paris", "París", "Parigi", "Париж", "Париж"),
            "how": ("plane", "Flugzeug", "l'avion", "avión", "aereo", "на самолёте", "літаком"),
            "when": ("May", "Mai", "mai", "mayo", "maggio", "в мае", "у травні"),
            "with": ("his son", "der Sohn", "son fils", "su hijo", "suo figlio", "с сыном", "із сином"),
            "stay": ("with friends", "bei Freunden", "chez des amis", "en casa de amigos", "da amici", "у друзей", "у друзів"),
            "long": ("three days", "drei Tage", "trois jours", "tres días", "tre giorni", "на три дня", "на три дні"),
            "do": ("visit a museum", "ein Museum besuchen", "visiter un musée", "visitar un museo", "visitare un museo", "посетить музей", "відвідати музей"),
            "city": ("Paris", "Paris", "Paris", "París", "Parigi", "Париж", "Париж"),
            "by": ("plane", "Flugzeug", "avion", "avión", "aereo", "самолёт", "літак"), "days": ("3",) * 7,
        },
        "say": {
            "where": ("I {am going;go;am travelling;am traveling;am flying;want to go} to Paris", "Ich {fliege;reise;fahre} nach Paris", "Je {vais;voyage;pars} à Paris", "{Voy;Viajo} a París", "{Vado;Viaggio} a Parigi"),
            "how": ("I {am going by plane;go by plane;travel by plane;am travelling by plane;am traveling by plane;take the plane;am taking the plane}", "Ich {nehme das Flugzeug;fliege;reise mit dem Flugzeug;fliege mit dem Flugzeug}",
                    "Je {voyage en avion;prends l'avion;vais en avion;pars en avion}", "{Viajo en avión;Voy en avión;Tomo el avión}", "{Viaggio in aereo;Vado in aereo;Prendo l'aereo}"),
            "when": ("I {am going;go;am travelling;am traveling;travel;am leaving;am flying} in May", "Ich {fliege;reise;fahre} im Mai", "Je {pars;voyage;vais} en mai", "{Viajo;Voy;Salgo} en mayo", "{Parto;Viaggio;Vado} {a;in} maggio"),
            "with": ("I {am going;go;am travelling;am traveling;travel;am flying} with my son", "Ich {fliege;reise;fahre} mit meinem Sohn", "Je {voyage;pars;vais} avec mon fils", "{Viajo;Voy} con mi hijo", "{Viaggio;Vado;Parto} con mio figlio"),
            "stay": ("I {am staying;stay;sleep;am sleeping} with {;my }friends", "Ich {wohne;schlafe;übernachte} bei {;meinen }Freunden", "Je {dors;loge;reste} chez {des;mes} amis", "{Duermo;Me quedo;Me alojo} {en casa de amigos;en casa de unos amigos;en casa de mis amigos;con amigos}",
                     "{Dormo;Sto;Alloggio} {da amici;dai miei amici;con amici}"),
            "long": ("I {am staying;stay} {for ;}three days", "Ich bleibe drei Tage{; dort}", "Je reste trois jours", "{Me quedo;Estoy} tres días", "{Resto;Rimango;Sto} tre giorni"),
            "do": ("I {want;would like} to {visit;see} a museum", "Ich {möchte;will} ein Museum {besuchen;sehen}", "Je {veux;voudrais} {visiter;voir} un musée", "{Quiero;Quisiera} {visitar;ver} un museo", "{Voglio;Vorrei} {visitare;vedere} un museo"),
        },
        "form": {"city": ("Paris", "Paris", "Paris", "París", "Parigi"), "by": ("{plane;by plane}", "{Flugzeug;mit dem Flugzeug}", "{avion;en avion}", "{avión;en avión}", "{aereo;in aereo}"),
                 "days": ("{3;3 days}", "{3;3 Tage}", "{3;3 jours}", "{3;3 días}", "{3;3 giorni}")},
        "need": {"where": ("paris", "paris", "paris", "paris", "parigi"), "how": ("plane;fly;flying", "flugzeug;fliege", "avion", "avion", "aereo"), "when": ("may", "mai", "mai", "mayo", "maggio"),
                 "with": ("son", "sohn", "fils", "hijo", "figlio"), "stay": ("friends", "freunden", "amis", "amigos", "amici"), "long": ("three;3", "drei;3", "trois;3", "tres;3", "tre;3"),
                 "do": ("museum", "museum", "musee", "museo", "museo")},
    },
}

QUESTIONS = {
    "where": ("Where {are you going;do you want to go;are you travelling;are you traveling}?", "Wohin {fahren Sie;fährst du;reisen Sie;reist du}?", "{Où allez-vous;Vous allez où;Où est-ce que vous allez;Tu vas où}?", "¿{Adónde;A dónde} {va;vas;viaja;viajas}?", "Dove {va;vai}?"),
    "how": ("How {are you travelling;are you traveling;do you travel;are you going;are you going there;are you getting there}?", "Wie {reisen Sie;fahren Sie;reist du;fährst du}{; dorthin}?",
            "{Comment voyagez-vous;Vous voyagez comment;Comment est-ce que vous voyagez;Tu voyages comment}?", "¿Cómo {viaja;viajas}?", "Come {viaggia;viaggi}?"),
    "when": ("When {are you going;do you travel;are you leaving;do you leave;are you travelling;are you traveling}?", "Wann {fahren Sie;reisen Sie;fährst du;reist du}?", "{Quand partez-vous;Vous partez quand;Quand est-ce que vous partez;Tu pars quand}?",
             "¿Cuándo {viaja;viajas;va;vas;sale;sales}?", "Quando {parte;parti;viaggia;viaggi}?"),
    "with": ("Who {are you travelling;are you traveling;are you going;do you travel} with?", "Mit wem {reisen Sie;fahren Sie;reist du;fährst du}?", "{Avec qui voyagez-vous;Vous voyagez avec qui;Avec qui partez-vous;Avec qui est-ce que vous voyagez;Tu voyages avec qui}?",
             "¿Con quién {viaja;viajas;va;vas}?", "Con chi {viaggia;viaggi;va;vai;parte;parti}?"),
    "stay": ("Where {are you staying;do you stay}?", "Wo {übernachten Sie;wohnen Sie;schlafen Sie;übernachtest du;wohnst du}{; dort}?", "{Où dormez-vous;Vous dormez où;Où est-ce que vous dormez;Où logez-vous;Tu dors où}?",
             "¿Dónde {se queda;duerme;se aloja;te quedas;duermes}?", "Dove {dorme;alloggia;dormi;alloggi}?"),
    "long": ("How long {are you staying;do you stay}?", "Wie lange {bleiben Sie;bleibst du}?", "{Combien de temps restez-vous;Vous restez combien de temps;Combien de temps est-ce que vous restez;Tu restes combien de temps}?",
             "¿Cuánto tiempo {se queda;te quedas}?", "Quanto tempo {resta;rimane;sta;resti;rimani}?"),
    "do": ("What do you want to do there?", "Was {möchten;wollen} Sie dort machen?", "Qu'est-ce que vous voulez faire là-bas?", "¿Qué quiere hacer allí?", "Che cosa vuole fare lì?"),
    "ticket": ("What is your ticket number?", "Wie ist Ihre Ticketnummer?", "Quel est votre numéro de billet?", "¿Cuál es su número de billete?", "Qual è il numero del Suo biglietto?"),
    "price": ("{How much is the ticket;How much is a ticket;How much does the ticket cost;How much does a ticket cost}?", "{Was;Wie viel} kostet {die Fahrkarte;eine Fahrkarte;das Ticket;ein Ticket}?", "{Combien coûte le billet;Le billet coûte combien;C'est combien, le billet;Combien coûte un billet}?",
              "¿Cuánto {cuesta;vale} {el;un} {billete;boleto}?", "Quanto costa {il;un} biglietto?"),
    "time": ("{When;What time} does the train leave?", "{Wann;Um wie viel Uhr} fährt der Zug{; ab}?", "{À quelle heure part le train;Le train part à quelle heure;Quand part le train;À quelle heure est-ce que le train part}?",
             "¿{A qué hora;Cuándo} sale el tren?", "{A che ora;Quando} parte il treno?"),
    "stop": ("Where is the bus stop?", "Wo ist die {Bushaltestelle;Haltestelle}?", "Où {est;se trouve} l'arrêt de bus?", "¿Dónde está la parada {de autobús;del autobús}?", "Dov'è la fermata dell'autobus?"),
    "room": ("{Do you have a free room;Is there a free room;Have you got a free room;Do you have a room}?", "{Haben Sie ein Zimmer frei;Haben Sie ein freies Zimmer;Haben Sie noch ein Zimmer frei}?",
             "{Vous avez;Avez-vous;Est-ce que vous avez} une chambre{ libre;}?", "¿{Tiene;Tienen;Hay} una habitación libre?", "{Ha;Avete;C'è} una camera libera?"),
}
ASK = {
    "where": ("Ask where the person is going.", "Fragen Sie nach dem Reiseziel.", "Demandez où il va.", "Pregunte adónde va.", "Chiedete dove va.", "Спросите, куда едет собеседник.", "Спитайте, куди їде співрозмовник."),
    "when": ("Ask when the person is leaving.", "Fragen Sie nach der Reisezeit.", "Demandez quand il part.", "Pregunte cuándo viaja.", "Chiedete quando parte.", "Спросите, когда он едет.", "Спитайте, коли він їде."),
    "long": ("Ask how long the person is staying.", "Fragen Sie, wie lange er bleibt.", "Demandez combien de temps il reste.", "Pregunte cuánto tiempo se queda.", "Chiedete quanto tempo resta.", "Спросите, на сколько он там останется.", "Спитайте, на скільки він там залишиться."),
    "price": ("Ask the price of the ticket.", "Fragen Sie nach dem Preis der Fahrkarte.", "Demandez le prix du billet.", "Pregunte el precio del billete.", "Chiedete il prezzo del biglietto.", "Спросите, сколько стоит билет.", "Спитайте, скільки коштує квиток."),
    "time": ("Ask when the train leaves.", "Fragen Sie nach der Abfahrt des Zuges.", "Demandez l'heure de départ du train.", "Pregunte la hora de salida del tren.", "Chiedete l'ora di partenza del treno.", "Спросите, когда отправляется поезд.", "Спитайте, коли відправляється поїзд."),
    "stop": ("Ask where the bus stop is.", "Fragen Sie nach der Bushaltestelle.", "Demandez où est l'arrêt de bus.", "Pregunte dónde está la parada de autobús.", "Chiedete dov'è la fermata dell'autobus.", "Спросите, где остановка автобуса.", "Спитайте, де зупинка автобуса."),
    "room": ("Ask if there is a free room.", "Fragen Sie nach einem freien Zimmer.", "Demandez s'il y a une chambre libre.", "Pregunte si hay una habitación libre.", "Chiedete se c'è una camera libera.", "Спросите, есть ли свободный номер.", "Спитайте, чи є вільний номер."),
}
ASK_THING = {"where": "map", "when": "clock", "long": "suitcase", "price": "ticket", "time": "train", "stop": "bus", "room": "bed"}

_BYE = ("{Thank you;Thank you very much;Thanks}. {Goodbye;Bye}.", "{Danke;Vielen Dank;Danke schön}. {Auf Wiedersehen;Tschüss}.", "Merci{; beaucoup}. Au revoir.", "{Gracias;Muchas gracias}. {Adiós;Hasta luego}.",
        "Grazie{; mille}. {Arrivederci;ArrivederLa}.")
#: Сценки: (что появится, реплика собеседника, что сделать, что сказать).
SCENES = {
    "station": [
        ("ticket", ("Good morning. Where do you want to go?", "Guten Morgen. Wohin möchten Sie fahren?", "Bonjour. Où voulez-vous aller?", "Buenos días. ¿Adónde quiere ir?", "Buongiorno. Dove vuole andare?"),
         ("Say hello and ask for a ticket to Berlin.", "Grüßen Sie: eine Fahrkarte nach Berlin.", "Saluez et demandez un billet pour Berlin.", "Salude y pida un billete a Berlín.", "Salutate e chiedete un biglietto per Berlino.",
          "Поздоровайтесь и попросите билет до Берлина.", "Привітайтеся й попросіть квиток до Берліна."),
         ("{Good morning;Hello;Hi}. {A ticket to Berlin;One ticket to Berlin;I would like a ticket to Berlin;Can I have a ticket to Berlin}, please.",
          "{Guten Morgen;Guten Tag;Hallo}. {Eine Fahrkarte nach Berlin, bitte;Ein Ticket nach Berlin, bitte;Ich möchte bitte eine Fahrkarte nach Berlin;Ich möchte eine Fahrkarte nach Berlin;Ich hätte gern eine Fahrkarte nach Berlin}.",
          "Bonjour. {Un billet pour Berlin;Je voudrais un billet pour Berlin}, s'il vous plaît.", "{Buenos días;Hola}. {Un billete;Quiero un billete;Quisiera un billete} {a;para} Berlín, por favor.",
          "{Buongiorno;Salve}. {Un biglietto per Berlino;Vorrei un biglietto per Berlino}, per favore.")),
        ("train", ("One way or return?", "Einfach oder hin und zurück?", "Aller simple ou aller-retour?", "¿Solo ida o ida y vuelta?", "Solo andata o andata e ritorno?"),
         ("You also want to come back. Answer.", "Sie möchten auch zurückfahren. Antworten Sie.", "Vous voulez aussi revenir. Répondez.", "Usted también quiere volver. Responda.", "Volete anche tornare. Rispondete.",
          "Вам нужен билет туда и обратно. Ответьте.", "Вам потрібен квиток туди й назад. Дайте відповідь."),
         ("{Return;A return ticket;Return ticket;A return}, please.", "Hin und zurück, bitte.", "{Aller-retour;Un aller-retour}, s'il vous plaît.", "{Ida y vuelta;De ida y vuelta}, por favor.", "Andata e ritorno, per favore.")),
        ("clock", ("There is a train at ten and a train at twelve.", "Es gibt einen Zug um zehn und einen um zwölf.", "Il y a un train à dix heures et un train à midi.", "Hay un tren a las diez y otro a las doce.", "C'è un treno alle dieci e uno alle dodici."),
         ("Choose the train at ten.", "Nehmen Sie den Zug um zehn.", "Choisissez le train de dix heures.", "Elija el tren de las diez.", "Scegliete il treno delle dieci.", "Выберите поезд в десять часов.", "Виберіть поїзд о десятій."),
         ("{At ten;The train at ten;I take the train at ten;I would like the train at ten}, please.", "{Um zehn, bitte;Um zehn Uhr, bitte;Den Zug um zehn, bitte;Den Zug um zehn Uhr, bitte;Ich nehme den Zug um zehn;Ich nehme den Zug um zehn Uhr}.",
          "{À dix heures;Le train de dix heures;Je prends le train de dix heures;Le train à dix heures}, s'il vous plaît.", "{A las diez;El tren de las diez;El de las diez}, por favor.", "{Alle dieci;Il treno delle dieci;Quello delle dieci}, per favore.")),
        ("coin", ("That is forty euros, please.", "Das macht vierzig Euro, bitte.", "Ça fait quarante euros, s'il vous plaît.", "Son cuarenta euros, por favor.", "Sono quaranta euro, per favore."),
         ("Ask which platform the train leaves from.", "Fragen Sie nach dem Gleis.", "Demandez de quel quai part le train.", "Pregunte de qué andén sale el tren.", "Chiedete da che binario parte il treno.",
          "Спросите, с какой платформы идёт поезд.", "Спитайте, з якої платформи йде поїзд."),
         ("{Which platform does the train leave from;What platform does the train leave from;Which platform is it;From which platform does the train leave}?", "{Von welchem Gleis fährt der Zug;Von welchem Gleis fährt der Zug ab;Auf welchem Gleis fährt der Zug;Welches Gleis ist das}?",
          "{De quel quai part le train;Le train part de quel quai;C'est quel quai;De quelle voie part le train}?", "¿De qué {andén;vía} sale el tren?", "Da {che;quale} binario parte il treno?")),
        ("road", ("From platform seven.", "Von Gleis sieben.", "Du quai numéro sept.", "Del andén siete.", "Dal binario sette."),
         ("Ask if it is far.", "Fragen Sie, ob es weit ist.", "Demandez si c'est loin.", "Pregunte si está lejos.", "Chiedete se è lontano.", "Спросите, далеко ли это.", "Спитайте, чи це далеко."),
         ("Is {it;that} far{; from here; away}?", "Ist {das;es} weit{; von hier; weg}?", "{C'est loin;Est-ce que c'est loin}{; d'ici}?", "¿Está lejos{; de aquí}?", "È lontano{; da qui}?")),
        ("suitcase", ("No, it is here on the left. Have a good trip!", "Nein, es ist hier links. Gute Reise!", "Non, c'est ici à gauche. Bon voyage!", "No, está aquí a la izquierda. ¡Buen viaje!", "No, è qui a sinistra. Buon viaggio!"),
         ("Thank him and say goodbye.", "Bedanken und verabschieden Sie sich.", "Remerciez et dites au revoir.", "Dé las gracias y despídase.", "Ringraziate e salutate.", "Поблагодарите и попрощайтесь.", "Подякуйте й попрощайтеся."), _BYE),
    ],
    "hotel": [
        ("tower", ("Good evening. Do you have a reservation?", "Guten Abend. Haben Sie eine Reservierung?", "Bonsoir. Vous avez une réservation?", "Buenas noches. ¿Tiene una reserva?", "Buonasera. Ha una prenotazione?"),
         ("Say good evening and yes, you have a reservation.", "Grüßen Sie: ja, Sie haben eine Reservierung.", "Saluez et dites que vous avez une réservation.", "Salude y diga que tiene una reserva.", "Salutate e dite che avete una prenotazione.",
          "Поздоровайтесь и скажите, что у вас есть бронь.", "Привітайтеся й скажіть, що у вас є бронювання."),
         ("{Good evening;Hello;Hi}. Yes, I have a reservation.", "{Guten Abend;Hallo;Guten Tag}. Ja, ich habe {eine Reservierung;ein Zimmer reserviert}.", "{Bonsoir;Bonjour}. Oui, j'ai une réservation.", "{Buenas noches;Hola;Buenas tardes}. Sí, tengo una reserva.",
          "{Buonasera;Salve;Buongiorno}. Sì, ho una prenotazione.")),
        ("bed", ("How many nights are you staying?", "Wie viele Nächte bleiben Sie?", "Vous restez combien de nuits?", "¿Cuántas noches se queda?", "Quante notti resta?"),
         ("Say: three nights.", "Sagen Sie: drei Nächte.", "Dites : trois nuits.", "Diga: tres noches.", "Dite: tre notti.", "Скажите, что на три ночи.", "Скажіть, що на три ночі."),
         ("{Three nights;For three nights;I am staying three nights;I am staying for three nights}.", "{Drei Nächte;Ich bleibe drei Nächte;Für drei Nächte;Wir bleiben drei Nächte}.", "{Trois nuits;Je reste trois nuits;Pour trois nuits}.", "{Tres noches;Me quedo tres noches}.",
          "{Tre notti;Resto tre notti;Per tre notti}.")),
        ("cup", ("Very good. Here is the key.", "Sehr gut. Hier ist der Schlüssel.", "Très bien. Voici la clé.", "Muy bien. Aquí tiene la llave.", "Molto bene. Ecco la chiave."),
         ("Ask when breakfast is.", "Fragen Sie nach der Frühstückszeit.", "Demandez l'heure du petit déjeuner.", "Pregunte a qué hora es el desayuno.", "Chiedete a che ora è la colazione.", "Спросите, когда завтрак.", "Спитайте, коли сніданок."),
         ("{When;What time} is breakfast?", "{Wann;Um wie viel Uhr} {gibt es Frühstück;ist das Frühstück;ist Frühstück}?", "{À quelle heure est le petit déjeuner;Le petit déjeuner est à quelle heure;Quand est le petit déjeuner;C'est à quelle heure, le petit déjeuner}?",
          "¿{A qué hora;Cuándo} es el desayuno?", "{A che ora;Quando} {è;c'è} la colazione?")),
        ("bath", ("From seven to ten. Is everything all right in the room?", "Von sieben bis zehn. Ist im Zimmer alles in Ordnung?", "De sept heures à dix heures. Tout va bien dans la chambre?", "De siete a diez. ¿Está todo bien en la habitación?", "Dalle sette alle dieci. Va tutto bene in camera?"),
         ("Say the shower does not work.", "Sagen Sie, dass die Dusche nicht funktioniert.", "Dites que la douche ne marche pas.", "Diga que la ducha no funciona.", "Dite che la doccia non funziona.", "Скажите, что душ не работает.", "Скажіть, що душ не працює."),
         ("{No, the;The} shower {does not work;is not working;is broken}.", "{Nein, die;Die} Dusche {funktioniert nicht;geht nicht;ist kaputt}.", "{Non, la;La} douche ne {marche;fonctionne} pas.", "{No, la;La} ducha no funciona.", "{No, la;La} doccia non funziona.")),
        ("key", ("I am sorry! You can have another room.", "Das tut mir leid! Sie bekommen ein anderes Zimmer.", "Je suis désolé! Je vous donne une autre chambre.", "¡Lo siento! Le doy otra habitación.", "Mi dispiace! Le do un'altra camera."),
         ("Thank him and ask if the room is quiet.", "Bedanken Sie sich und fragen Sie, ob es ruhig ist.", "Remerciez et demandez si la chambre est calme.", "Dé las gracias y pregunte si es tranquila.", "Ringraziate e chiedete se la camera è tranquilla.",
          "Поблагодарите и спросите, тихий ли номер.", "Подякуйте й спитайте, чи номер тихий."),
         ("{Thank you;Thanks}. Is {the room;it} quiet?", "{Danke;Vielen Dank}. Ist {das Zimmer;es} ruhig?", "Merci. {La chambre est calme;Est-ce que la chambre est calme;Elle est calme;Est-ce qu'elle est calme}?", "Gracias. ¿{La habitación es tranquila;Es tranquila;Es tranquila la habitación}?",
          "Grazie. {La camera è tranquilla;È tranquilla}?")),
        ("clock", ("Yes, very quiet. When are you leaving?", "Ja, sehr ruhig. Wann reisen Sie ab?", "Oui, très calme. Quand partez-vous?", "Sí, muy tranquila. ¿Cuándo se va?", "Sì, molto tranquilla. Quando parte?"),
         ("Say: on Sunday, and say good night.", "Sagen Sie: am Sonntag. Wünschen Sie gute Nacht.", "Dites : dimanche, et bonne nuit.", "Diga que el domingo y dé las buenas noches.", "Dite domenica e augurate la buonanotte.",
          "Скажите «в воскресенье» и пожелайте доброй ночи.", "Скажіть «у неділю» і побажайте доброї ночі."),
         ("On Sunday. Good night.", "Am Sonntag. Gute Nacht.", "Dimanche. Bonne nuit.", "El domingo. Buenas noches.", "Domenica. {Buonanotte;Buona notte}.")),
    ],
}

#: Слушание: (что появится, что звучит, вопрос, три ответа — верный первым).
LISTEN = [
    ("train", ("Attention, please! Today the train to Berlin leaves from platform five, not from platform three.", "Achtung, bitte! Der Zug nach Berlin fährt heute von Gleis fünf, nicht von Gleis drei.", "Attention, s'il vous plaît! Aujourd'hui, le train pour Berlin part du quai cinq, et non du quai trois.",
               "¡Atención, por favor! Hoy el tren a Berlín sale del andén cinco, no del andén tres.", "Attenzione, prego! Oggi il treno per Berlino parte dal binario cinque, non dal binario tre."),
     ("Which platform does the train leave from?", "Von welchem Gleis fährt der Zug?", "De quel quai part le train ?", "¿De qué andén sale el tren?", "Da che binario parte il treno?", "С какой платформы идёт поезд?", "З якої платформи йде поїзд?"),
     (("platform 5", "Gleis 5", "quai 5", "andén 5", "binario 5", "платформа 5", "платформа 5"), ("platform 3", "Gleis 3", "quai 3", "andén 3", "binario 3", "платформа 3", "платформа 3"), ("platform 8", "Gleis 8", "quai 8", "andén 8", "binario 8", "платформа 8", "платформа 8"))),
    ("bus", ("When does the bus leave? — At nine. But it is full. The next bus is at ten.", "Wann fährt der Bus? — Um neun Uhr. Aber er ist voll. Der nächste Bus fährt um zehn.", "Le bus part à quelle heure? — À neuf heures. Mais il est complet. Le prochain bus est à dix heures.",
             "¿A qué hora sale el autobús? — A las nueve. Pero está completo. El próximo sale a las diez.", "A che ora parte l'autobus? — Alle nove. Ma è pieno. Il prossimo parte alle dieci."),
     ("Which bus can you take?", "Welchen Bus kann man nehmen?", "Quel bus peut-on prendre ?", "¿Qué autobús se puede tomar?", "Quale autobus si può prendere?", "На каком автобусе можно поехать?", "Яким автобусом можна поїхати?"),
     ("10:00", "9:00", "12:00")),
    ("road", ("Excuse me, where is the museum? — Go straight on and then turn right.", "Entschuldigung, wo ist das Museum? — Gehen Sie geradeaus und dann nach rechts.", "Excusez-moi, où est le musée? — Allez tout droit, puis tournez à droite.",
              "Perdón, ¿dónde está el museo? — Siga todo recto y luego gire a la derecha.", "Scusi, dov'è il museo? — Vada sempre dritto e poi giri a destra."),
     ("How do you get to the museum?", "Wie kommt man zum Museum?", "Comment va-t-on au musée ?", "¿Cómo se va al museo?", "Come si arriva al museo?", "Как пройти к музею?", "Як пройти до музею?"),
     (("straight on, then right", "geradeaus, dann rechts", "tout droit, puis à droite", "recto y luego a la derecha", "dritto, poi a destra", "прямо, потом направо", "прямо, потім праворуч"),
      ("straight on, then left", "geradeaus, dann links", "tout droit, puis à gauche", "recto y luego a la izquierda", "dritto, poi a sinistra", "прямо, потом налево", "прямо, потім ліворуч"),
      ("only straight on", "nur geradeaus", "seulement tout droit", "solo recto", "solo dritto", "только прямо", "лише прямо"))),
    ("plane", ("Dear passengers! The plane to Rome is two hours late.", "Liebe Fluggäste! Das Flugzeug nach Rom kommt zwei Stunden später.", "Chers passagers! L'avion pour Rome a deux heures de retard.", "Estimados pasajeros: el avión a Roma llega dos horas tarde.", "Gentili passeggeri! L'aereo per Roma è in ritardo di due ore."),
     ("What about the plane to Rome?", "Was ist mit dem Flugzeug nach Rom?", "Que se passe-t-il avec l'avion pour Rome ?", "¿Qué pasa con el avión a Roma?", "Che cosa succede all'aereo per Roma?", "Что с самолётом в Рим?", "Що з літаком до Рима?"),
     (("2 hours late", "2 Stunden später", "2 heures de retard", "2 horas tarde", "2 ore di ritardo", "опоздает на 2 часа", "запізниться на 2 години"), ("12 hours late", "12 Stunden später", "12 heures de retard", "12 horas tarde", "12 ore di ritardo", "опоздает на 12 часов", "запізниться на 12 годин"),
      ("it is on time", "es ist pünktlich", "il est à l'heure", "llega a tiempo", "è in orario", "прилетит вовремя", "прилетить вчасно"))),
    ("car", ("Do we go to the sea by car? — No, the car is too small. We take the train.", "Fahren wir mit dem Auto ans Meer? — Nein, das Auto ist zu klein. Wir nehmen den Zug.", "On va à la mer en voiture? — Non, la voiture est trop petite. On prend le train.",
             "¿Vamos al mar en coche? — No, el coche es demasiado pequeño. Tomamos el tren.", "Andiamo al mare in macchina? — No, la macchina è troppo piccola. Prendiamo il treno."),
     ("How do they travel?", "Wie fahren sie?", "Comment voyagent-ils ?", "¿Cómo viajan?", "Come viaggiano?", "На чём они едут?", "Чим вони їдуть?"),
     (("by train", "mit dem Zug", "en train", "en tren", "in treno", "на поезде", "поїздом"), ("by car", "mit dem Auto", "en voiture", "en coche", "in macchina", "на машине", "машиною"), ("by bus", "mit dem Bus", "en bus", "en autobús", "in autobus", "на автобусе", "автобусом"))),
    ("bed", ("A room for two nights, please. — With breakfast? — No, without breakfast.", "Ein Zimmer für zwei Nächte, bitte. — Mit Frühstück? — Nein, ohne Frühstück.", "Une chambre pour deux nuits, s'il vous plaît. — Avec le petit déjeuner? — Non, sans petit déjeuner.",
             "Una habitación para dos noches, por favor. — ¿Con desayuno? — No, sin desayuno.", "Una camera per due notti, per favore. — Con la colazione? — No, senza colazione."),
     ("What does the guest want?", "Was möchte der Gast?", "Que veut le client ?", "¿Qué quiere el cliente?", "Che cosa vuole il cliente?", "Чего хочет гость?", "Чого хоче гість?"),
     (("2 nights without breakfast", "2 Nächte ohne Frühstück", "2 nuits sans petit déjeuner", "2 noches sin desayuno", "2 notti senza colazione", "2 ночи без завтрака", "2 ночі без сніданку"),
      ("2 nights with breakfast", "2 Nächte mit Frühstück", "2 nuits avec petit déjeuner", "2 noches con desayuno", "2 notti con colazione", "2 ночи с завтраком", "2 ночі зі сніданком"),
      ("1 night without breakfast", "1 Nacht ohne Frühstück", "1 nuit sans petit déjeuner", "1 noche sin desayuno", "1 notte senza colazione", "1 ночь без завтрака", "1 ніч без сніданку"))),
]

#: Чтение: текст и шесть утверждений (верно ли, что появится, утверждение).
READ = [
    (("HOTEL BY THE SEA. Our hotel is next to the beach and ten minutes from the station. A room costs 60 euros a night, with breakfast. Breakfast is from 7 to 10. The bus to the city stops in front of the hotel. We have no restaurant, but there is a small café.",
      "HOTEL AM MEER. Unser Hotel ist direkt am Strand und zehn Minuten vom Bahnhof. Ein Zimmer kostet 60 Euro pro Nacht, mit Frühstück. Frühstück gibt es von 7 bis 10 Uhr. Der Bus in die Stadt hält vor dem Hotel. Wir haben kein Restaurant, aber ein kleines Café.",
      "HÔTEL DE LA MER. Notre hôtel est à côté de la plage et à dix minutes de la gare. Une chambre coûte 60 euros par nuit, avec le petit déjeuner. Le petit déjeuner est de 7 h à 10 h. Le bus pour la ville s'arrête devant l'hôtel. Nous n'avons pas de restaurant, mais il y a un petit café.",
      "HOTEL DEL MAR. Nuestro hotel está al lado de la playa y a diez minutos de la estación. Una habitación cuesta 60 euros por noche, con desayuno. El desayuno es de 7 a 10. El autobús a la ciudad para delante del hotel. No tenemos restaurante, pero hay un café pequeño.",
      "HOTEL DEL MARE. Il nostro albergo è accanto alla spiaggia e a dieci minuti dalla stazione. Una camera costa 60 euro a notte, con la colazione. La colazione è dalle 7 alle 10. L'autobus per la città si ferma davanti all'albergo. Non abbiamo un ristorante, ma c'è un piccolo caffè."),
     [(True, "boat", ("The hotel is near the beach", "Das Hotel ist am Strand", "L'hôtel est près de la plage", "El hotel está cerca de la playa", "L'albergo è vicino alla spiaggia")),
      (True, "coin", ("A room costs 60 euros a night", "Ein Zimmer kostet 60 Euro pro Nacht", "Une chambre coûte 60 euros par nuit", "Una habitación cuesta 60 euros por noche", "Una camera costa 60 euro a notte")),
      (False, "cup", ("Breakfast starts at eight", "Das Frühstück beginnt um acht", "Le petit déjeuner commence à huit heures", "El desayuno empieza a las ocho", "La colazione comincia alle otto")),
      (False, "table", ("There is a restaurant in the hotel", "Im Hotel gibt es ein Restaurant", "Il y a un restaurant dans l'hôtel", "Hay un restaurante en el hotel", "Nell'albergo c'è un ristorante")),
      (True, "bus", ("The bus stops in front of the hotel", "Der Bus hält vor dem Hotel", "Le bus s'arrête devant l'hôtel", "El autobús para delante del hotel", "L'autobus si ferma davanti all'albergo")),
      (False, "train", ("The station is one hour from the hotel", "Der Bahnhof ist eine Stunde vom Hotel", "La gare est à une heure de l'hôtel", "La estación está a una hora del hotel", "La stazione è a un'ora dall'albergo"))]),
    (("Dear Nina! I am in Barcelona with my brother. The weather is very good. Our hotel is small, but it is near the beach. In the morning we swim, and in the evening we walk in the city. The food is good, but expensive. We are coming home on Friday by plane. See you soon! Tom",
      "Liebe Nina! Ich bin mit meinem Bruder in Barcelona. Das Wetter ist sehr gut. Unser Hotel ist klein, aber es ist am Strand. Am Morgen schwimmen wir, und am Abend gehen wir in die Stadt. Das Essen ist gut, aber teuer. Wir kommen am Freitag mit dem Flugzeug nach Hause. Bis bald! Tom",
      "Chère Nina! Je suis à Barcelone avec mon frère. Il fait très beau. Notre hôtel est petit, mais il est près de la plage. Le matin, nous nageons, et le soir, nous marchons dans la ville. La cuisine est bonne, mais chère. Nous rentrons vendredi en avion. À bientôt! Tom",
      "¡Querida Nina! Estoy en Barcelona con mi hermano. Hace muy buen tiempo. Nuestro hotel es pequeño, pero está cerca de la playa. Por la mañana nadamos y por la tarde paseamos por la ciudad. La comida es buena, pero cara. Volvemos a casa el viernes en avión. ¡Hasta pronto! Tom",
      "Cara Nina! Sono a Barcellona con mio fratello. Il tempo è molto bello. Il nostro albergo è piccolo, ma è vicino alla spiaggia. La mattina nuotiamo e la sera camminiamo in città. Il cibo è buono, ma caro. Torniamo a casa venerdì in aereo. A presto! Tom"),
     [(False, "man", ("Tom is in Barcelona alone", "Tom ist allein in Barcelona", "Tom est seul à Barcelone", "Tom está solo en Barcelona", "Tom è solo a Barcellona")),
      (True, "flower", ("The weather is good", "Das Wetter ist gut", "Il fait beau", "Hace buen tiempo", "Il tempo è bello")),
      (False, "tower", ("The hotel is big", "Das Hotel ist groß", "L'hôtel est grand", "El hotel es grande", "L'albergo è grande")),
      (True, "boat", ("They swim in the morning", "Am Morgen schwimmen sie", "Ils nagent le matin", "Nadan por la mañana", "Nuotano la mattina")),
      (False, "fish", ("The food is cheap", "Das Essen ist billig", "La cuisine n'est pas chère", "La comida es barata", "Il cibo costa poco")),
      (True, "plane", ("They are going home by plane", "Sie kommen mit dem Flugzeug nach Hause", "Ils rentrent en avion", "Vuelven a casa en avión", "Tornano a casa in aereo"))]),
]

#: Второй рассказ: пункт и что должно прозвучать (обозначения — planet_exam.covered).
STORY = (
    (("Where you like to go", "Wohin Sie gern fahren", "Où vous aimez aller", "Adónde le gusta ir", "Dove vi piace andare", "Куда вы любите ездить", "Куди ви любите їздити"),
     ("sea;mountains;city;lake;village;forest;to \\S+", "meer;berge;stadt;see;dorf;wald;nach \\S+", "mer;montagne;ville;lac;village;campagne;foret", "mar;montana;ciudad;lago;pueblo;campo;playa", "mare;montagna;citta;lago;paese;campagna;spiaggia")),
    (("How you travel", "Wie Sie reisen", "Comment vous voyagez", "Cómo viaja", "Come viaggiate", "На чём вы едете", "Чим ви їдете"),
     ("train;plane;bus;car;bike;boat;ship", "zug;flugzeug;bus;auto;fahrrad;schiff;fliege", "train;avion;bus;voiture;velo;bateau", "tren;avion;autobus;coche;bicicleta;barco", "treno;aereo;autobus;macchina;auto;bicicletta;nave")),
    (("Who you travel with", "Mit wem Sie reisen", "Avec qui vous voyagez", "Con quién viaja", "Con chi viaggiate", "С кем вы едете", "З ким ви їдете"),
     ("friend;friends;family;brother;sister;wife;husband;son;daughter;children;parents;alone", "freund;freunden;freundin;familie;bruder;schwester;frau;mann;sohn;tochter;kindern;eltern;allein", "ami;amis;amie;famille;frere;soeur;femme;mari;fils;fille;enfants;parents;seul;seule",
      "amigo;amigos;amiga;familia;hermano;hermana;mujer;marido;hijo;hija;hijos;padres;solo;sola", "amico;amici;amica;famiglia;fratello;sorella;moglie;marito;figlio;figlia;figli;genitori;solo;sola")),
    (("Two things you take with you", "Zwei Dinge, die Sie mitnehmen", "Deux choses que vous prenez", "Dos cosas que lleva", "Due cose che portate", "Две вещи, которые берёте с собой", "Дві речі, які берете з собою"),
     ("2:suitcase bag passport ticket phone map book camera money water clothes", "2:koffer tasche pass reisepass fahrkarte ticket handy telefon karte buch kamera geld wasser", "2:valise sac passeport billet telephone carte livre appareil argent eau vetements",
      "2:maleta bolsa bolso mochila pasaporte billete telefono movil mapa libro camara dinero agua ropa", "2:valigia borsa zaino passaporto biglietto telefono mappa libro macchina soldi acqua vestiti")),
    (("What you do there", "Was Sie dort machen", "Ce que vous faites là-bas", "Qué hace allí", "Che cosa fate lì", "Что вы там делаете", "Що ви там робите"),
     ("swim;walk;visit;see;eat;play;read;photos;photo", "schwimme;schwimmen;besuche;besuchen;gehe;gehen;essen;esse;spielen;lese;fotos", "nage;nageons;marche;marchons;visite;visitons;mange;mangeons;lis;photos", "nado;nadamos;paseo;paseamos;visito;visitamos;como;comemos;leo;fotos",
      "nuoto;nuotiamo;cammino;camminiamo;visito;visitiamo;mangio;mangiamo;leggo;foto")),
)
LETTER = (
    (("Greet your friend", "Begrüßen Sie Ihren Freund", "Saluez votre ami", "Salude a su amigo", "Salutate il vostro amico", "Поздоровайтесь", "Привітайтеся"),
     ("hi;hello;dear", "hallo;liebe;lieber;guten tag", "salut;bonjour;cher;chere", "hola;querido;querida", "ciao;caro;cara;salve")),
    (("Say when you are coming", "Schreiben Sie, wann Sie kommen", "Dites quand vous arrivez", "Diga cuándo llega", "Dite quando arrivate", "Напишите, когда приедете", "Напишіть, коли приїдете"),
     ("today;tomorrow;monday;tuesday;wednesday;thursday;friday;saturday;sunday;at \\S+", "heute;morgen;montag;dienstag;mittwoch;donnerstag;freitag;samstag;sonntag;um \\S+", "aujourd hui;demain;lundi;mardi;mercredi;jeudi;vendredi;samedi;dimanche;heures",
      "hoy;manana;lunes;martes;miercoles;jueves;viernes;sabado;domingo;a las \\S+", "oggi;domani;lunedi;martedi;mercoledi;giovedi;venerdi;sabato;domenica;alle \\S+")),
    (("Say how you are travelling", "Schreiben Sie, wie Sie reisen", "Dites comment vous voyagez", "Diga cómo viaja", "Dite come viaggiate", "Напишите, на чём едете", "Напишіть, чим їдете"),
     ("train;plane;bus;car", "zug;flugzeug;bus;auto;fliege", "train;avion;bus;voiture", "tren;avion;autobus;coche", "treno;aereo;autobus;macchina")),
    (("Ask your friend to meet you", "Bitten Sie Ihren Freund, Sie abzuholen", "Demandez à votre ami de vous attendre", "Pida a su amigo que le espere", "Chiedete all'amico di aspettarvi", "Попросите друга вас встретить", "Попросіть друга вас зустріти"),
     ("meet;wait;pick", "warte;warten;abholen;holst;hol", "attends;attendre;chercher;attendez", "espera;esperame;esperar;recoger;recogerme", "aspetta;aspettami;aspettare;prendermi;prendere")),
    (("Say what you want to see or do", "Schreiben Sie, was Sie machen möchten", "Dites ce que vous voulez faire", "Diga qué quiere hacer", "Dite che cosa volete fare", "Напишите, что хотите увидеть или сделать", "Напишіть, що хочете побачити або зробити"),
     ("want;would like", "mochte;will", "voudrais;veux", "quiero;quisiera;gustaria", "voglio;vorrei")),
    (("Say goodbye", "Verabschieden Sie sich", "Terminez par une formule d'adieu", "Despídase", "Salutate alla fine", "Попрощайтесь", "Попрощайтеся"),
     ("bye;goodbye;best wishes;see you;love;regards", "tschuss;liebe grusse;viele grusse;bis bald;bis dann;bis samstag;auf wiedersehen", "au revoir;a bientot;a samedi;bises;bisous;amities;amicalement", "adios;un abrazo;hasta pronto;hasta luego;hasta el;besos;saludos",
      "a presto;a sabato;un abbraccio;baci;saluti;arrivederci")),
)
#: Образцы: по ним тесты проверяют, что хорошему ответу хватает слов и пунктов.
SAMPLE = {
    "story": ("I like to go to the sea in summer. I travel by train with my family. I take a suitcase, a book and my passport. We swim every day and we eat fish. In the evening we walk in the city.",
              "Im Sommer fahre ich gern ans Meer. Ich reise mit dem Zug und mit meiner Familie. Ich nehme einen Koffer, ein Buch und meinen Pass mit. Wir schwimmen jeden Tag und essen Fisch.",
              "En été, j'aime aller à la mer. Je voyage en train avec ma famille. Je prends une valise, un livre et mon passeport. Nous nageons tous les jours et nous mangeons du poisson.",
              "En verano me gusta ir al mar. Viajo en tren con mi familia. Llevo una maleta, un libro y mi pasaporte. Nadamos todos los días y comemos pescado. Por la tarde paseamos por la ciudad.",
              "In estate mi piace andare al mare. Viaggio in treno con la mia famiglia. Porto una valigia, un libro e il passaporto. Nuotiamo ogni giorno e mangiamo il pesce. La sera camminiamo in città."),
    "letter": ("Hi Paul! I am coming to Berlin on Saturday. I am travelling by train. The train arrives at six in the evening. Can you meet me at the station? I want to see the city and visit a museum. See you soon, Anna",
               "Hallo Paul! Ich komme am Samstag nach Berlin. Ich fahre mit dem Zug. Der Zug kommt um sechs Uhr am Abend. Kannst du am Bahnhof auf mich warten? Ich möchte die Stadt sehen und ein Museum besuchen. Bis bald, Anna",
               "Salut Paul! J'arrive à Berlin samedi. Je voyage en train. Le train arrive à six heures du soir. Est-ce que tu peux m'attendre à la gare? Je voudrais voir la ville et visiter un musée. À bientôt, Anna",
               "¡Hola, Paul! Llego a Berlín el sábado. Viajo en tren. El tren llega a las seis de la tarde. ¿Puedes esperarme en la estación? Quiero ver la ciudad y visitar un museo. Hasta pronto, Anna",
               "Ciao Paul! Arrivo a Berlino sabato. Viaggio in treno. Il treno arriva alle sei di sera. Mi puoi aspettare alla stazione? Voglio vedere la città e visitare un museo con te. A presto, un abbraccio, Anna"),
}

FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "city": ("Destination", "Reiseziel", "Destination", "Destino", "Destinazione"),
    "by": ("Means of transport", "Verkehrsmittel", "Moyen de transport", "Medio de transporte", "Mezzo di trasporto"), "days": ("Number of days", "Zahl der Tage", "Nombre de jours", "Número de días", "Numero di giorni"),
    "ticket": ("Ticket number", "Ticketnummer", "Numéro de billet", "Número de billete", "Numero del biglietto"),
}

#: Задания рассказов и письма на языке интерфейса.
PROMPT = {
    "self": ("Talk about your trip. Use the card.", "Erzählen Sie nach der Karte von Ihrer Reise.", "Parlez de votre voyage d'après la carte.", "Hable de su viaje según la tarjeta.", "Parlate del vostro viaggio secondo la scheda.",
             "Расскажите по карточке о своей поездке.", "Розкажіть за карткою про свою подорож."),
    "story": ("Say how you like to spend your holidays.", "Erzählen Sie, wie Sie gern Urlaub machen.", "Racontez vos vacances préférées.", "Cuente cómo son sus vacaciones favoritas.", "Raccontate le vostre vacanze preferite.",
              "Расскажите, как вы любите отдыхать в отпуске.", "Розкажіть, як ви любите проводити відпустку."),
    "letter": ("You are going to visit a friend. Write to them.", "Sie besuchen einen Freund. Schreiben Sie ihm.", "Vous allez chez un ami. Écrivez-lui.", "Va a visitar a un amigo. Escríbale.", "Andate a trovare un amico. Scrivetegli.",
               "Вы едете к другу в гости. Напишите ему.", "Ви їдете до друга в гості. Напишіть йому."),
}
