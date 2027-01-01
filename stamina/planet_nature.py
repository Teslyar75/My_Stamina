"""Тема экзамена A1 «Природа и погода»: материал на пяти языках. Только данные, правила — planet_exam.py.

Обозначения и устройство — как в planet_food.py: en | de | fr | es | it | ru | uk; {а;б} — равноправные варианты.
"""
from __future__ import annotations

from stamina.planet_family import _rows

#: Слова темы: советы в любую погоду.
WORDS = _rows("""
door|Close the window, it is cold.|{Mach;Machen Sie} das Fenster zu, es ist kalt.|{Ferme;Fermez} la fenêtre, il fait froid.|{Cierra;Cierre} la ventana, hace frío.|{Chiudi;Chiuda} la finestra, fa freddo.|Закрой окно, холодно.|Зачини вікно, холодно.
bag|Take an umbrella, it is raining.|{Nimm;Nehmen Sie} einen {Schirm;Regenschirm}{; mit}, es regnet.|{Prends;Prenez} un parapluie, il pleut.|{Toma;Tome;Lleva;Lleve;Coge;Coja} un paraguas, llueve.|{Prendi;Prenda} l'ombrello, piove.|Возьми зонт, идёт дождь.|Візьми парасольку, йде дощ.
man|Put on a warm coat.|{Zieh einen warmen Mantel an;Ziehen Sie einen warmen Mantel an}.|{Mets;Mettez} un manteau chaud.|{Ponte;Póngase} un abrigo {caliente;de abrigo;cálido}.|{Mettiti;Si metta;Metti} un cappotto {caldo;pesante}.|Надень тёплое пальто.|Одягни тепле пальто.
sun|Look at the stars.|{Schau dir die Sterne an;Schauen Sie sich die Sterne an;Sieh dir die Sterne an;Sehen Sie sich die Sterne an}.|{Regarde;Regardez} les étoiles.|{Mira;Mire} las estrellas.|{Guarda;Guardi} le stelle.|Посмотри на звёзды.|Подивися на зірки.
tree|Water the flowers in the evening.|{Gieß die Blumen am Abend;Gießen Sie die Blumen am Abend;Gieß am Abend die Blumen;Gießen Sie am Abend die Blumen}.|{Arrose;Arrosez} les fleurs le soir.|{Riega;Riegue} las flores por la {tarde;noche}.|{Annaffia;Annaffi;Innaffia;Innaffi} i fiori la sera.|Поливай цветы вечером.|Поливай квіти ввечері.
girl|Give the birds some bread.|{Gib;Geben Sie} den Vögeln {;etwas ;ein bisschen }Brot.|{Donne;Donnez} du pain aux oiseaux.|{Da;Dé} {;un poco de }pan a los pájaros.|{Da';Dai;Dia} {del;un po' di} pane agli uccelli.|Дай птицам хлеба.|Дай птахам хліба.
cup|Drink water, it is hot.|{Trink;Trinken Sie} Wasser, es ist heiß.|{Bois;Buvez} de l'eau, il fait chaud.|{Bebe;Beba;Toma;Tome} agua, hace calor.|{Bevi;Beva} {;dell'}acqua, fa caldo.|Пей воду, жарко.|Пий воду, спекотно.
tree|Walk in the forest on Sunday.|{Geh am Sonntag im Wald spazieren;Gehen Sie am Sonntag im Wald spazieren}.|{Promène-toi;Promenez-vous} dans la forêt {dimanche;le dimanche}.|{Pasea;Pasee} por el bosque el domingo.|{Passeggia;Passeggi;Cammina;Cammini} nel bosco {domenica;la domenica}.|Погуляй в лесу в воскресенье.|Погуляй у лісі в неділю.
boy|Do not touch this cat.|{Fass diese Katze nicht an;Fassen Sie diese Katze nicht an}.|Ne {touche;touchez} pas ce chat.|No {toques;toque} {a ;}este gato.|Non {toccare;tocchi} questo gatto.|Не трогай эту кошку.|Не чіпай цю кішку.
tree|Plant a tree in spring.|{Pflanz;Pflanze;Pflanzen Sie} im Frühling einen Baum.|{Plante;Plantez} un arbre au printemps.|{Planta;Plante} un árbol en primavera.|{Pianta;Pianti} un albero in primavera.|Посади дерево весной.|Посади дерево навесні.
phone|Listen to the sea.|{Hör dir das Meer an;Hören Sie sich das Meer an;Hör dem Meer zu;Hören Sie dem Meer zu;Hör das Meer}.|{Écoute;Écoutez} la mer.|{Escucha;Escuche} el mar.|{Ascolta;Ascolti} il mare.|Послушай море.|Послухай море.
house|Stay at home, it is snowing.|{Bleib;Bleiben Sie} zu Hause, es schneit.|{Reste;Restez} à la maison, il neige.|{Quédate;Quédese} en casa, nieva.|{Resta;Resti} a casa, nevica.|Останься дома, идёт снег.|Залишся вдома, йде сніг.
""")

#: Правило темы: погода, времена года и сравнение.
RULE = _rows("""
bag|It is raining today.|{Heute regnet es;Es regnet heute}.|{Il pleut aujourd'hui;Aujourd'hui, il pleut}.|{Hoy llueve;Llueve hoy;Hoy está lloviendo}.|{Oggi piove;Piove oggi;Oggi sta piovendo}.|Сегодня идёт дождь.|Сьогодні йде дощ.
phone|What is the weather like?|Wie ist das Wetter?|{Quel temps fait-il;Il fait quel temps}?|{¿Qué tiempo hace;¿Cómo está el tiempo}?|{Che tempo fa;Com'è il tempo}?|Какая погода?|Яка погода?
man|{It is cold in winter;In winter it is cold}.|{Im Winter ist es kalt;Es ist im Winter kalt}.|{En hiver, il fait froid;Il fait froid en hiver}.|{En invierno hace frío;Hace frío en invierno}.|{In inverno fa freddo;D'inverno fa freddo;Fa freddo in inverno}.|Зимой холодно.|Узимку холодно.
sun|The sun is shining.|Die Sonne scheint.|{Le soleil brille;Il y a du soleil}.|{Brilla el sol;El sol brilla;Hace sol}.|{Il sole splende;Splende il sole;C'è il sole}.|Светит солнце.|Світить сонце.
sun|Summer is warmer than spring.|Der Sommer ist wärmer als der Frühling.|L'été est plus chaud que le printemps.|El verano es más {cálido;caluroso;caliente} que la primavera.|L'estate è più calda della primavera.|Лето теплее весны.|Літо тепліше за весну.
tree|There are many trees here.|{Hier gibt es viele Bäume;Hier sind viele Bäume;Es gibt hier viele Bäume}.|{Il y a beaucoup d'arbres ici;Ici, il y a beaucoup d'arbres}.|{Aquí hay muchos árboles;Hay muchos árboles aquí}.|{Qui ci sono molti alberi;Ci sono molti alberi qui}.|Здесь много деревьев.|Тут багато дерев.
girl|The cat is sleeping under the tree.|Die Katze schläft unter dem Baum.|Le chat dort sous l'arbre.|El gato {duerme;está durmiendo} {debajo del;bajo el} árbol.|Il gatto {dorme;sta dormendo} sotto l'albero.|Кошка спит под деревом.|Кішка спить під деревом.
sun|The sky is blue today.|{Der Himmel ist heute blau;Heute ist der Himmel blau}.|{Le ciel est bleu aujourd'hui;Aujourd'hui, le ciel est bleu}.|{Hoy el cielo está azul;El cielo está azul hoy}.|{Oggi il cielo è blu;Il cielo è blu oggi;Oggi il cielo è azzurro}.|Сегодня небо голубое.|Сьогодні небо блакитне.
woman|I like spring.|{Ich mag den Frühling;Mir gefällt der Frühling}.|J'aime le printemps.|Me gusta la primavera.|Mi piace la primavera.|Мне нравится весна.|Мені подобається весна.
door|It is snowing in the mountains.|{In den Bergen schneit es;Es schneit in den Bergen}.|{Il neige à la montagne;Il neige dans les montagnes;À la montagne, il neige}.|{Nieva en las montañas;En las montañas nieva;Está nevando en las montañas}.|{Nevica in montagna;In montagna nevica;Sta nevicando in montagna}.|В горах идёт снег.|У горах іде сніг.
boy|The dog is bigger than the cat.|Der Hund ist größer als die Katze.|Le chien est plus {grand;gros} que le chat.|El perro es más grande que el gato.|Il cane è più grande del gatto.|Собака больше кошки.|Собака більша за кішку.
sun|Tomorrow it will be {warm;hot}.|{Morgen wird es warm;Morgen ist es warm;Es wird morgen warm}.|{Demain, il va faire chaud;Demain, il fera chaud;Il va faire chaud demain;Il fera chaud demain}.|{Mañana va a hacer calor;Mañana hará calor;Mañana hace calor}.|{Domani farà caldo;Domani fa caldo;Farà caldo domani}.|Завтра будет тепло.|Завтра буде тепло.
""")

KEYS = ("place", "season", "weather", "degrees", "pet", "walk", "sees")
NUMBER = "station"
THING = {"place": "house", "season": "sun", "weather": "bag", "degrees": "sun", "pet": "girl", "walk": "tree", "sees": "tree", "station": "phone"}

LABEL = {
    "place": ("Is", "Ist", "Est", "Está", "È", "Где", "Де"),
    "season": ("Season", "Jahreszeit", "Saison", "Estación", "Stagione", "Время года", "Пора року"),
    "weather": ("Weather", "Wetter", "Temps", "Tiempo", "Tempo", "Погода", "Погода"),
    "degrees": ("Degrees", "Grad", "Degrés", "Grados", "Gradi", "Градусов", "Градусів"),
    "pet": ("Has", "Hat", "A", "Tiene", "Ha", "Есть", "Має"),
    "walk": ("Walks", "Geht spazieren", "Se promène", "Pasea", "Passeggia", "Гуляет", "Гуляє"),
    "sees": ("Sees", "Sieht", "Voit", "Ve", "Vede", "Видит", "Бачить"),
    "station": ("Weather station number", "Nummer der Wetterstation", "Numéro de la station météo", "Número de la estación meteorológica", "Numero della stazione meteo", "Номер метеостанции", "Номер метеостанції"),
    "name": ("Name", "Name", "Prénom", "Nombre", "Nome", "Имя", "Ім'я"),
    "where": ("Place", "Ort", "Lieu", "Lugar", "Luogo", "Место", "Місце"),
    "animal": ("Animal", "Tier", "Animal", "Animal", "Animale", "Животное", "Тварина"),
    "time": ("Best season", "Beste Jahreszeit", "Meilleure saison", "Mejor estación", "Stagione migliore", "Лучшее время года", "Найкраща пора року"),
}

#: Карточки: fact — что видит пилот, say — что он отвечает, form — бланк, need — что должно прозвучать в рассказе.
CARDS = {
    "emma": {
        "who": "woman", "station": "5284", "name": "Emma",
        "fact": {
            "place": ("by the sea", "am Meer", "à la mer", "en el mar", "al mare", "на море", "на морі"),
            "season": ("summer", "Sommer", "l'été", "verano", "estate", "лето", "літо"),
            "weather": ("sun", "Sonne", "du soleil", "sol", "sole", "солнце", "сонце"),
            "degrees": ("28",) * 7,
            "pet": ("a dog", "einen Hund", "un chien", "un perro", "un cane", "собака", "собаку"),
            "walk": ("in the morning", "am Morgen", "le matin", "por la mañana", "la mattina", "утром", "уранці"),
            "sees": ("birds", "Vögel", "des oiseaux", "pájaros", "uccelli", "птиц", "птахів"),
            "where": ("sea", "Meer", "la mer", "el mar", "il mare", "море", "море"),
            "animal": ("dog", "Hund", "un chien", "un perro", "un cane", "собака", "собака"),
            "time": ("summer", "Sommer", "l'été", "verano", "estate", "лето", "літо"),
        },
        "say": {
            "place": ("I am {by;at} the sea", "Ich bin am Meer", "Je suis {à la mer;au bord de la mer}", "Estoy en {el mar;la playa}", "Sono al mare"),
            "season": ("{It is summer;It is summer now;Now it is summer}", "{Es ist Sommer;Jetzt ist Sommer;Es ist jetzt Sommer}", "{C'est l'été;On est en été;Nous sommes en été}", "{Es verano;Ahora es verano;Estamos en verano}", "{È estate;Adesso è estate;Siamo in estate}"),
            "weather": ("{It is sunny;The sun is shining}", "{Die Sonne scheint;Es ist sonnig}", "{Il y a du soleil;Il fait beau;Le soleil brille}", "{Hace sol;El sol brilla;Brilla el sol}", "{C'è il sole;Il sole splende;Splende il sole}"),
            "degrees": ("It is {28;twenty-eight} degrees", "{Es sind;Es ist} {28;achtundzwanzig;acht und zwanzig} Grad", "{Il fait;Il y a} {28;vingt-huit} degrés", "{Hace;Hay;Estamos a} {28;veintiocho} grados", "Ci sono {28;ventotto} gradi"),
            "pet": ("{;Yes, }I have a dog", "{;Ja, }ich habe einen Hund", "{;Oui, }j'ai un chien", "{;Sí, }tengo un perro", "{;Sì, }ho un cane"),
            "walk": ("I {walk;go for a walk} in the morning", "{Ich gehe am Morgen spazieren;Am Morgen gehe ich spazieren;Ich gehe morgens spazieren}", "Je me promène le matin", "{Paseo;Camino} por la mañana", "{Passeggio la mattina;Cammino la mattina;La mattina passeggio}"),
            "sees": ("I {can see;see} {;many }birds", "Ich sehe {;viele }Vögel", "Je vois {des oiseaux;beaucoup d'oiseaux}", "Veo {;muchos }pájaros", "Vedo {;degli ;molti }uccelli"),
        },
        "form": {"where": ("{sea;the sea;by the sea}", "{Meer;das Meer;am Meer}", "{la mer;mer;à la mer}", "{el mar;mar;en el mar}", "{il mare;mare;al mare}"),
                 "animal": ("{dog;a dog}", "{Hund;ein Hund;einen Hund;der Hund}", "{un chien;chien;le chien}", "{un perro;perro;el perro}", "{un cane;cane;il cane}"),
                 "time": ("{summer;the summer}", "{Sommer;der Sommer}", "{l'été;été}", "{verano;el verano}", "{estate;l'estate}")},
        "need": {"place": ("sea", "meer", "mer", "mar;playa", "mare"), "season": ("summer", "sommer", "ete", "verano", "estate"), "weather": ("sun;sunny", "sonne;sonnig", "soleil;beau", "sol", "sole"), "degrees": ("28;twenty eight", "28;achtundzwanzig", "28;vingt huit", "28;veintiocho", "28;ventotto"),
                 "pet": ("dog", "hund", "chien", "perro", "cane"), "walk": ("morning", "morgen;morgens", "matin", "manana", "mattina"), "sees": ("birds", "vogel", "oiseaux", "pajaros", "uccelli")},
    },
    "hugo": {
        "who": "man", "station": "9147", "name": "Hugo",
        "fact": {
            "place": ("in the mountains", "in den Bergen", "à la montagne", "en la montaña", "in montagna", "в горах", "у горах"),
            "season": ("winter", "Winter", "l'hiver", "invierno", "inverno", "зима", "зима"),
            "weather": ("snow", "Schnee", "de la neige", "nieve", "neve", "снег", "сніг"),
            "degrees": ("2",) * 7,
            "pet": ("a cat", "eine Katze", "un chat", "un gato", "un gatto", "кошка", "кішку"),
            "walk": ("on Sunday", "am Sonntag", "le dimanche", "el domingo", "la domenica", "в воскресенье", "у неділю"),
            "sees": ("horses", "Pferde", "des chevaux", "caballos", "cavalli", "лошадей", "коней"),
            "where": ("mountains", "Berge", "la montagne", "la montaña", "la montagna", "горы", "гори"),
            "animal": ("cat", "Katze", "un chat", "un gato", "un gatto", "кошка", "кішка"),
            "time": ("winter", "Winter", "l'hiver", "invierno", "inverno", "зима", "зима"),
        },
        "say": {
            "place": ("I am in the mountains", "Ich bin in den Bergen", "Je suis {à la montagne;dans les montagnes}", "Estoy en {la montaña;las montañas}", "Sono in montagna"),
            "season": ("{It is winter;It is winter now;Now it is winter}", "{Es ist Winter;Jetzt ist Winter;Es ist jetzt Winter}", "{C'est l'hiver;On est en hiver;Nous sommes en hiver}", "{Es invierno;Ahora es invierno;Estamos en invierno}", "{È inverno;Adesso è inverno;Siamo in inverno}"),
            "weather": ("{It is snowing;There is snow}", "{Es schneit;Es gibt Schnee}", "{Il neige;Il y a de la neige}", "{Nieva;Está nevando;Hay nieve}", "{Nevica;Sta nevicando;C'è la neve}"),
            "degrees": ("It is {2;two} degrees", "{Es sind;Es ist} {2;zwei} Grad", "{Il fait;Il y a} {2;deux} degrés", "{Hace;Hay;Estamos a} {2;dos} grados", "Ci sono {2;due} gradi"),
            "pet": ("{;Yes, }I have a cat", "{;Ja, }ich habe eine Katze", "{;Oui, }j'ai un chat", "{;Sí, }tengo un gato", "{;Sì, }ho un gatto"),
            "walk": ("I {walk;go for a walk} on Sunday{;s}", "{Ich gehe am Sonntag spazieren;Am Sonntag gehe ich spazieren;Ich gehe sonntags spazieren}", "Je me promène le dimanche", "{Paseo;Camino} {el domingo;los domingos}", "{Passeggio la domenica;Cammino la domenica;La domenica passeggio}"),
            "sees": ("I {can see;see} {;two ;many }horses", "Ich sehe {;viele }Pferde", "Je vois {des chevaux;beaucoup de chevaux}", "Veo {;muchos }caballos", "Vedo {;dei ;molti }cavalli"),
        },
        "form": {"where": ("{mountains;the mountains;in the mountains}", "{Berge;die Berge;in den Bergen}", "{la montagne;montagne;à la montagne}", "{la montaña;montaña;en la montaña}", "{la montagna;montagna;in montagna}"),
                 "animal": ("{cat;a cat}", "{Katze;eine Katze;die Katze}", "{un chat;chat;le chat}", "{un gato;gato;el gato}", "{un gatto;gatto;il gatto}"),
                 "time": ("{winter;the winter}", "{Winter;der Winter}", "{l'hiver;hiver}", "{invierno;el invierno}", "{inverno;l'inverno}")},
        "need": {"place": ("mountains", "bergen;berge", "montagne;montagnes", "montana;montanas", "montagna"), "season": ("winter", "winter", "hiver", "invierno", "inverno"), "weather": ("snow;snowing", "schneit;schnee", "neige", "nieva;nevando;nieve", "nevica;neve;nevicando"), "degrees": ("2;two", "2;zwei", "2;deux", "2;dos", "2;due"),
                 "pet": ("cat", "katze", "chat", "gato", "gatto"), "walk": ("sunday;sundays", "sonntag;sonntags", "dimanche", "domingo;domingos", "domenica"), "sees": ("horses", "pferde", "chevaux", "caballos", "cavalli")},
    },
}

QUESTIONS = {
    "place": ("Where are you{; now}?", "Wo {sind Sie;bist du}{; jetzt}?", "{Où êtes-vous;Vous êtes où;Tu es où;Où es-tu}?", "¿Dónde {está;estás}{; ahora}?", "{Dov'è;Dove sei;Lei dov'è}{; adesso}?"),
    "season": ("What season is it?", "Welche Jahreszeit ist es?", "C'est quelle saison?", "¿Qué estación es?", "Che stagione è?"),
    "weather": ("What is the weather like{; there}?", "Wie ist das Wetter{; dort}?", "{Quel temps fait-il;Il fait quel temps}{; là-bas}?", "{¿Qué tiempo hace;¿Cómo está el tiempo}{; allí}?", "{Che tempo fa;Com'è il tempo}{; lì}?"),
    "degrees": ("How many degrees is it?", "Wie viel Grad {sind es;ist es}?", "{Il fait combien de degrés;Combien de degrés fait-il;Combien de degrés est-ce qu'il fait}?", "¿Cuántos grados {hace;hay}?", "Quanti gradi ci sono?"),
    "pet": ("Do you have {a pet;pets;an animal;any pets}?", "{Haben Sie;Hast du} {ein Haustier;Haustiere;ein Tier}?", "{Vous avez;Avez-vous;Tu as;Est-ce que vous avez} {un animal;des animaux}?", "¿{Tiene;Tienes} {algún animal;un animal;animales;mascota;mascotas}?", "{Ha;Hai} {un animale;animali;un animale domestico}?"),
    "walk": ("When do you go for a walk?", "Wann {gehen Sie;gehst du} spazieren?", "{Quand vous promenez-vous;Vous vous promenez quand;Tu te promènes quand;Quand est-ce que vous vous promenez}?", "¿Cuándo {pasea;paseas}?", "Quando {passeggia;passeggi}?"),
    "sees": ("What can you see?", "Was sehen Sie?", "Qu'est-ce que vous voyez?", "¿Qué ve usted?", "Che cosa vede?"),
    "station": ("What is the weather station number?", "Wie ist die Nummer der Wetterstation?", "Quel est le numéro de la station météo?", "¿Cuál es el número de la estación?", "Qual è il numero della stazione meteo?"),
    "tomorrow": ("What will the weather be like tomorrow?", "{Wie wird das Wetter morgen;Wie wird morgen das Wetter;Wie ist das Wetter morgen}?", "{Quel temps va-t-il faire demain;Quel temps fera-t-il demain;Il va faire quel temps demain;Il fait quel temps demain}?", "¿Qué tiempo {va a hacer;hará;hace} mañana?", "{Che tempo farà domani;Che tempo fa domani;Come sarà il tempo domani}?"),
    "favourite": ("{What is your favourite season;Which season do you like;What season do you like}?", "{Was ist Ihre Lieblingsjahreszeit;Welche Jahreszeit mögen Sie;Was ist deine Lieblingsjahreszeit;Welche Jahreszeit magst du}?", "{Quelle est votre saison préférée;Quelle est ta saison préférée;Quelle saison aimez-vous;Vous aimez quelle saison}?", "{¿Cuál es su estación favorita;¿Cuál es tu estación favorita;¿Qué estación le gusta;¿Qué estación te gusta}?",
                  "{Qual è la Sua stagione preferita;Qual è la tua stagione preferita;Che stagione Le piace;Che stagione ti piace}?"),
}
ASK = {
    "place": ("Ask where he is.", "Fragen Sie, wo er ist.", "Demandez où il est.", "Pregunte dónde está.", "Chiedete dov'è.", "Спросите, где он сейчас.", "Спитайте, де він зараз."),
    "weather": ("Ask about the weather.", "Fragen Sie nach dem Wetter.", "Demandez quel temps il fait.", "Pregunte qué tiempo hace.", "Chiedete che tempo fa.", "Спросите, какая погода.", "Спитайте, яка погода."),
    "degrees": ("Ask how many degrees it is.", "Fragen Sie nach der Temperatur: wie viel Grad?", "Demandez combien de degrés il fait.", "Pregunte cuántos grados hace.", "Chiedete quanti gradi ci sono.", "Спросите, сколько градусов.", "Спитайте, скільки градусів."),
    "pet": ("Ask about pets.", "Fragen Sie nach Haustieren.", "Demandez s'il a un animal.", "Pregunte si tiene un animal.", "Chiedete se ha un animale.", "Спросите, есть ли у него животное.", "Спитайте, чи має він тварину."),
    "walk": ("Ask when he goes for a walk.", "Fragen Sie, wann er spazieren geht.", "Demandez quand il se promène.", "Pregunte cuándo pasea.", "Chiedete quando passeggia.", "Спросите, когда он гуляет.", "Спитайте, коли він гуляє."),
    "tomorrow": ("Ask about the weather tomorrow.", "Fragen Sie nach dem Wetter morgen.", "Demandez le temps de demain.", "Pregunte por el tiempo de mañana.", "Chiedete del tempo di domani.", "Спросите, какая погода будет завтра.", "Спитайте, яка погода буде завтра."),
    "favourite": ("Ask about the favourite season.", "Fragen Sie nach der liebsten Jahreszeit.", "Demandez quelle saison il préfère.", "Pregunte por su estación favorita.", "Chiedete la stagione preferita.", "Спросите о любимом времени года.", "Спитайте про улюблену пору року."),
}
ASK_THING = {"place": "house", "weather": "bag", "degrees": "sun", "pet": "girl", "walk": "tree", "tomorrow": "phone", "favourite": "sun"}

_BYE = ("{Thank you;Thank you very much;Thanks}. {Goodbye;Bye}.", "{Danke;Vielen Dank;Danke schön}. {Auf Wiedersehen;Tschüss}.", "Merci{; beaucoup}. Au revoir.", "{Gracias;Muchas gracias}. {Adiós;Hasta luego}.",
        "Grazie{; mille}. {Arrivederci;ArrivederLa}.")
#: Сценки: (что появится, реплика собеседника, что сделать, что сказать).
SCENES = {
    "walk": [
        ("sun", ("Good morning! The sun is shining today. Shall we go for a walk?", "Guten Morgen! Heute scheint die Sonne. Gehen wir spazieren?", "Bonjour! Il y a du soleil aujourd'hui. On va se promener?", "¡Buenos días! Hoy hace sol. ¿Vamos a pasear?", "Buongiorno! Oggi c'è il sole. Andiamo a passeggiare?"),
         ("Say good morning and agree: with pleasure.", "Grüßen Sie und sagen Sie: gern.", "Dites bonjour et acceptez : avec plaisir.", "Salude y acepte: con mucho gusto.", "Salutate e accettate: volentieri.", "Поздоровайтесь и согласитесь: с удовольствием.", "Привітайтеся й погодьтеся: із задоволенням."),
         ("{Good morning;Hello}. {With pleasure;Yes, with pleasure;Gladly}.", "{Guten Morgen;Hallo}. {Gern;Gerne;Ja, gern;Ja, gerne}.", "Bonjour. {Avec plaisir;Oui, avec plaisir}.", "{Buenos días;Hola}. {Con mucho gusto;Sí, con mucho gusto;Con gusto}.", "{Buongiorno;Ciao}. {Volentieri;Sì, volentieri}.")),
        ("tree", ("Where do you want to go: to the forest or to the lake?", "Wohin möchten Sie gehen: in den Wald oder an den See?", "Où voulez-vous aller : dans la forêt ou au lac?", "¿Adónde quiere ir: al bosque o al lago?", "Dove vuole andare: nel bosco o al lago?"),
         ("Say: to the lake. You want to see the birds.", "Sagen Sie: an den See. Sie möchten die Vögel sehen.", "Dites : au lac. Vous voulez voir les oiseaux.", "Diga: al lago. Quiere ver los pájaros.", "Dite: al lago. Volete vedere gli uccelli.", "Скажите: к озеру. Вы хотите увидеть птиц.", "Скажіть: до озера. Ви хочете побачити птахів."),
         ("To the lake. I {want;would like} to see the birds.", "An den See. Ich {möchte;will} die Vögel sehen.", "Au lac. Je {voudrais;veux} voir les oiseaux.", "Al lago. {Quiero;Quisiera} ver los pájaros.", "Al lago. {Vorrei;Voglio} vedere gli uccelli.")),
        ("bag", ("Good idea. But there are clouds over the mountains.", "Gute Idee. Aber über den Bergen sind Wolken.", "Bonne idée. Mais il y a des nuages sur les montagnes.", "Buena idea. Pero hay nubes sobre las montañas.", "Buona idea. Ma ci sono nuvole sulle montagne."),
         ("Say you have an umbrella.", "Sagen Sie, dass Sie einen Schirm haben.", "Dites que vous avez un parapluie.", "Diga que tiene un paraguas.", "Dite che avete un ombrello.", "Скажите, что у вас есть зонт.", "Скажіть, що у вас є парасолька."),
         ("I have {an;my} umbrella.", "Ich habe {einen;meinen} {Schirm;Regenschirm}.", "J'ai {un;mon} parapluie.", "Tengo {un;mi} paraguas.", "Ho {un ;l';il mio }ombrello.")),
        ("girl", ("Very good. Can I bring my dog?", "Sehr gut. Kann ich meinen Hund mitnehmen?", "Très bien. Je peux prendre mon chien?", "Muy bien. ¿Puedo llevar a mi perro?", "Molto bene. Posso portare il mio cane?"),
         ("Say of course and ask the dog's name.", "Sagen Sie „natürlich“ und fragen Sie, wie der Hund heißt.", "Dites « bien sûr » et demandez comment s'appelle le chien.", "Diga «claro» y pregunte cómo se llama el perro.", "Dite «certo» e chiedete come si chiama il cane.", "Скажите «конечно» и спросите, как зовут собаку.", "Скажіть «звісно» і спитайте, як звати собаку."),
         ("Of course. What is {the dog's;its;his;your dog's} name?", "Natürlich. Wie heißt {der Hund;er;Ihr Hund}?", "Bien sûr. {Comment s'appelle le chien;Comment s'appelle votre chien;Comment il s'appelle;Il s'appelle comment}?", "{Claro;Por supuesto}. ¿Cómo se llama{; el perro; su perro}?", "Certo. Come si chiama{; il cane; il Suo cane}?")),
        ("clock", ("Rex. He likes water very much. When do we go?", "Rex. Er mag Wasser sehr. Wann gehen wir?", "Rex. Il aime beaucoup l'eau. On y va quand?", "Rex. Le gusta mucho el agua. ¿Cuándo vamos?", "Rex. Gli piace molto l'acqua. Quando andiamo?"),
         ("Suggest: at ten o'clock.", "Schlagen Sie vor: um zehn Uhr.", "Proposez : à dix heures.", "Proponga: a las diez.", "Proponete: alle dieci.", "Предложите: в десять часов.", "Запропонуйте: о десятій годині."),
         ("At ten{; o'clock}{;, please}.", "Um zehn{; Uhr}{;, bitte}.", "À dix heures{;, s'il vous plaît}.", "A las diez{;, por favor}.", "Alle dieci{;, per favore}.")),
        ("tree", ("At ten, then. See you soon!", "Also um zehn. Bis bald!", "À dix heures, alors. À bientôt!", "A las diez, entonces. ¡Hasta pronto!", "Alle dieci, allora. A presto!"),
         ("Thank her and say: see you soon.", "Bedanken Sie sich und sagen Sie: bis bald.", "Remerciez et dites : à bientôt.", "Dé las gracias y diga: hasta pronto.", "Ringraziate e dite: a presto.", "Поблагодарите и скажите: до скорого.", "Подякуйте й скажіть: до зустрічі."),
         ("{Thank you;Thanks}. See you soon.", "{Danke;Vielen Dank}. {Bis bald;Bis dann}.", "Merci. À bientôt.", "{Gracias;Muchas gracias}. Hasta {pronto;luego}.", "Grazie. A presto.")),
    ],
    "excursion": [
        ("phone", ("Nature tours, good afternoon. How can I help you?", "Naturreisen, guten Tag. Was kann ich für Sie tun?", "Voyages nature, bonjour. Je peux vous aider?", "Excursiones, buenas tardes. ¿En qué puedo ayudarle?", "Escursioni, buongiorno. Come posso aiutarLa?"),
         ("Say hello. You want to go to the mountains.", "Grüßen Sie: Sie möchten in die Berge fahren.", "Saluez : vous voulez aller à la montagne.", "Salude: quiere ir a la montaña.", "Salutate: volete andare in montagna.", "Поздоровайтесь: вы хотите поехать в горы.", "Привітайтеся: ви хочете поїхати в гори."),
         ("{Hello;Good afternoon;Hi}. I {want;would like} to go to the mountains.", "{Guten Tag;Hallo}. Ich {möchte;will} in die Berge {fahren;gehen}.", "Bonjour. Je {voudrais;veux} aller à la montagne.", "{Buenas tardes;Hola;Buenos días}. {Quiero;Quisiera} ir a {la montaña;las montañas}.", "{Buongiorno;Salve}. {Vorrei;Voglio} andare in montagna.")),
        ("sun", ("We have a tour on Saturday. The weather will be good.", "Wir haben am Samstag eine Tour. Das Wetter wird gut.", "Nous avons une excursion samedi. Il va faire beau.", "Tenemos una excursión el sábado. Va a hacer buen tiempo.", "Abbiamo un'escursione sabato. Il tempo sarà bello."),
         ("Ask how long the tour is.", "Fragen Sie, wie lange die Tour dauert.", "Demandez combien de temps dure l'excursion.", "Pregunte cuánto dura la excursión.", "Chiedete quanto dura l'escursione.", "Спросите, сколько длится поездка.", "Спитайте, скільки триває поїздка."),
         ("How long {is the tour;is it;does it take;does the tour take}?", "Wie lange dauert {die Tour;sie;das}?", "{Combien de temps dure l'excursion;L'excursion dure combien de temps;Ça dure combien de temps}?", "¿Cuánto dura{; la excursión}?", "Quanto dura{; l'escursione}?")),
        ("clock", ("Six hours. We start at eight in the morning.", "Sechs Stunden. Wir beginnen um acht Uhr morgens.", "Six heures. Nous partons à huit heures du matin.", "Seis horas. Salimos a las ocho de la mañana.", "Sei ore. Partiamo alle otto di mattina."),
         ("Ask what you must take with you.", "Fragen Sie, was Sie mitnehmen müssen.", "Demandez ce que vous devez prendre.", "Pregunte qué tiene que llevar.", "Chiedete che cosa dovete portare.", "Спросите, что нужно взять с собой.", "Спитайте, що треба взяти з собою."),
         ("What {must I;do I have to;should I;do I need to} take{; with me}?", "Was {muss;soll} ich mitnehmen?", "{Qu'est-ce que je dois prendre;Je dois prendre quoi;Que dois-je prendre;Qu'est-ce qu'il faut prendre}?", "¿Qué {tengo que;debo} llevar?", "{Che cosa;Cosa;Che} devo {portare;prendere}?")),
        ("bag", ("Water, warm clothes and good shoes. It is cold in the mountains.", "Wasser, warme Kleidung und gute Schuhe. In den Bergen ist es kalt.", "De l'eau, des vêtements chauds et de bonnes chaussures. Il fait froid à la montagne.", "Agua, ropa de abrigo y buenos zapatos. En la montaña hace frío.", "Acqua, vestiti caldi e buone scarpe. In montagna fa freddo."),
         ("Ask the price.", "Fragen Sie nach dem Preis.", "Demandez le prix.", "Pregunte el precio.", "Chiedete il prezzo.", "Спросите, сколько это стоит.", "Спитайте, скільки це коштує."),
         ("How much {is it;does it cost;is the tour;does the tour cost}?", "{Was;Wie viel} kostet {das;die Tour;sie}?", "{C'est combien;Ça coûte combien;Combien ça coûte;Combien coûte l'excursion}?", "¿Cuánto {cuesta;vale;es}{; la excursión}?", "Quanto costa{; l'escursione}?")),
        ("coin", ("Thirty euros, lunch is included.", "Dreißig Euro mit Mittagessen.", "Trente euros, déjeuner compris.", "Treinta euros, con la comida incluida.", "Trenta euro, pranzo compreso."),
         ("Say: good, two places for Saturday, please.", "Sagen Sie: gut, zwei Plätze für Samstag, bitte.", "Dites : bien, deux places pour samedi, s'il vous plaît.", "Diga: bien, dos plazas para el sábado, por favor.", "Dite: bene, due posti per sabato, per favore.", "Скажите: хорошо, два места на субботу, пожалуйста.", "Скажіть: добре, два місця на суботу, будь ласка."),
         ("{Good;All right;OK}. Two places for Saturday, please.", "{Gut;In Ordnung;Okay}. Zwei Plätze für Samstag, bitte.", "{Bien;Très bien;D'accord}. Deux places pour samedi, s'il vous plaît.", "{Bien;Muy bien;Vale;De acuerdo}. Dos plazas para el sábado, por favor.", "{Bene;Va bene;D'accordo}. Due posti per sabato, per favore.")),
        ("tree", ("Done. Have a nice trip!", "Erledigt. Gute Reise!", "C'est fait. Bon voyage!", "Hecho. ¡Buen viaje!", "Fatto. Buon viaggio!"),
         ("Thank them and say goodbye.", "Bedanken und verabschieden Sie sich.", "Remerciez et dites au revoir.", "Dé las gracias y despídase.", "Ringraziate e salutate.", "Поблагодарите и попрощайтесь.", "Подякуйте й попрощайтеся."), _BYE),
    ],
}

#: Слушание: (что появится, что звучит, вопрос, три ответа — верный первым).
LISTEN = [
    ("bag", ("Good morning! The weather for today: it is raining in the north, but the sun is shining in the south.", "Guten Morgen! Das Wetter heute: Im Norden regnet es, aber im Süden scheint die Sonne.", "Bonjour! La météo d'aujourd'hui : il pleut dans le nord, mais il y a du soleil dans le sud.",
             "¡Buenos días! El tiempo de hoy: llueve en el norte, pero en el sur hace sol.", "Buongiorno! Il tempo di oggi: piove al nord, ma al sud c'è il sole."),
     ("Where is the sun shining?", "Wo scheint die Sonne?", "Où y a-t-il du soleil ?", "¿Dónde hace sol?", "Dove c'è il sole?", "Где светит солнце?", "Де світить сонце?"),
     (("in the south", "im Süden", "dans le sud", "en el sur", "al sud", "на юге", "на півдні"), ("in the north", "im Norden", "dans le nord", "en el norte", "al nord", "на севере", "на півночі"), ("everywhere", "überall", "partout", "en todas partes", "dappertutto", "везде", "всюди"))),
    ("sun", ("It is ten degrees now. In the afternoon it will be fifteen, and tomorrow twenty.", "Jetzt sind es zehn Grad. Am Nachmittag werden es fünfzehn und morgen zwanzig.", "Il fait dix degrés maintenant. Cet après-midi, il va faire quinze degrés, et demain vingt.",
             "Ahora hace diez grados. Por la tarde va a hacer quince, y mañana veinte.", "Adesso ci sono dieci gradi. Nel pomeriggio ce ne saranno quindici, e domani venti."),
     ("How many degrees will it be tomorrow?", "Wie viel Grad sind es morgen?", "Combien de degrés demain ?", "¿Cuántos grados va a hacer mañana?", "Quanti gradi ci saranno domani?", "Сколько градусов будет завтра?", "Скільки градусів буде завтра?"),
     ("20", "15", "10")),
    ("girl", ("Do you have a cat, Ann? — No, my mother does not like cats. We have a small dog.", "Hast du eine Katze, Ann? — Nein, meine Mutter mag keine Katzen. Wir haben einen kleinen Hund.", "Tu as un chat, Ann? — Non, ma mère n'aime pas les chats. Nous avons un petit chien.",
              "¿Tienes un gato, Ann? — No, a mi madre no le gustan los gatos. Tenemos un perro pequeño.", "Hai un gatto, Ann? — No, a mia madre non piacciono i gatti. Abbiamo un cane piccolo."),
     ("What animal does Ann have?", "Welches Tier hat Ann?", "Quel animal a Ann ?", "¿Qué animal tiene Ann?", "Che animale ha Ann?", "Какое животное у Энн?", "Яка тварина в Енн?"),
     (("a dog", "einen Hund", "un chien", "un perro", "un cane", "собака", "собака"), ("a cat", "eine Katze", "un chat", "un gato", "un gatto", "кошка", "кішка"), ("a bird", "einen Vogel", "un oiseau", "un pájaro", "un uccello", "птица", "птах"))),
    ("tree", ("Shall we go to the sea in July? — In July it is too hot. Let us go in September.", "Fahren wir im Juli ans Meer? — Im Juli ist es zu heiß. Fahren wir im September.", "On va à la mer en juillet? — En juillet, il fait trop chaud. Allons-y en septembre.",
              "¿Vamos al mar en julio? — En julio hace demasiado calor. Vamos en septiembre.", "Andiamo al mare a luglio? — A luglio fa troppo caldo. Andiamo a settembre."),
     ("When are they going to the sea?", "Wann fahren sie ans Meer?", "Quand vont-ils à la mer ?", "¿Cuándo van al mar?", "Quando vanno al mare?", "Когда они едут на море?", "Коли вони їдуть на море?"),
     (("in September", "im September", "en septembre", "en septiembre", "a settembre", "в сентябре", "у вересні"), ("in July", "im Juli", "en juillet", "en julio", "a luglio", "в июле", "у липні"), ("in winter", "im Winter", "en hiver", "en invierno", "in inverno", "зимой", "узимку"))),
    ("door", ("Attention, please! The road to the mountains is closed today: there is too much snow. Please take the train.", "Achtung! Die Straße in die Berge ist heute geschlossen: Es liegt zu viel Schnee. Bitte nehmen Sie den Zug.", "Attention! La route de la montagne est fermée aujourd'hui : il y a trop de neige. Prenez le train, s'il vous plaît.",
              "¡Atención! La carretera de la montaña está cerrada hoy: hay demasiada nieve. Tome el tren, por favor.", "Attenzione! La strada per la montagna è chiusa oggi: c'è troppa neve. Prenda il treno, per favore."),
     ("Why is the road closed?", "Warum ist die Straße geschlossen?", "Pourquoi la route est-elle fermée ?", "¿Por qué está cerrada la carretera?", "Perché la strada è chiusa?", "Почему закрыта дорога?", "Чому закрита дорога?"),
     (("snow", "Schnee", "la neige", "nieve", "la neve", "снег", "сніг"), ("rain", "Regen", "la pluie", "lluvia", "la pioggia", "дождь", "дощ"), ("wind", "Wind", "le vent", "viento", "il vento", "ветер", "вітер"))),
    ("tree", ("What flowers do you like, Susan? — I like white flowers. My daughter likes yellow ones.", "Welche Blumen mögen Sie, Susan? — Ich mag weiße Blumen. Meine Tochter mag gelbe.", "Quelles fleurs aimez-vous, Susan? — J'aime les fleurs blanches. Ma fille aime les jaunes.",
              "¿Qué flores le gustan, Susan? — Me gustan las flores blancas. A mi hija le gustan las amarillas.", "Che fiori Le piacciono, Susan? — Mi piacciono i fiori bianchi. A mia figlia piacciono quelli gialli."),
     ("What flowers does Susan like?", "Welche Blumen mag Susan?", "Quelles fleurs aime Susan ?", "¿Qué flores le gustan a Susan?", "Che fiori piacciono a Susan?", "Какие цветы любит Сьюзен?", "Які квіти любить Сьюзен?"),
     (("white", "weiße", "blanches", "blancas", "bianchi", "белые", "білі"), ("yellow", "gelbe", "jaunes", "amarillas", "gialli", "жёлтые", "жовті"), ("red", "rote", "rouges", "rojas", "rossi", "красные", "червоні"))),
]

#: Чтение: текст и шесть утверждений (верно ли, что появится, утверждение).
READ = [
    (("GREEN LAKE NATURE PARK. The park is open every day from 7 to 21, in winter until 17. Adults pay 6 euros, children under 12 pay nothing. You can swim in the lake in July and August. Dogs must stay on the lead. Please do not give food to the animals. The cafe by the lake is closed on Monday.",
      "NATURPARK GRÜNER SEE. Der Park ist täglich von 7 bis 21 Uhr geöffnet, im Winter bis 17 Uhr. Erwachsene zahlen 6 Euro, Kinder unter 12 Jahren zahlen nichts. Im Juli und August kann man im See schwimmen. Hunde müssen an der Leine bleiben. Bitte geben Sie den Tieren kein Essen. Das Café am See ist am Montag geschlossen.",
      "PARC NATUREL DU LAC VERT. Le parc est ouvert tous les jours de 7 h à 21 h, en hiver jusqu'à 17 h. Les adultes paient 6 euros, les enfants de moins de 12 ans ne paient rien. En juillet et en août, on peut nager dans le lac. Les chiens doivent rester en laisse. Ne donnez pas à manger aux animaux. Le café du lac est fermé le lundi.",
      "PARQUE NATURAL LAGO VERDE. El parque está abierto todos los días de 7 a 21, en invierno hasta las 17. Los adultos pagan 6 euros, los niños menores de 12 años no pagan. En julio y agosto se puede nadar en el lago. Los perros deben ir con correa. No dé comida a los animales. El café del lago está cerrado los lunes.",
      "PARCO NATURALE LAGO VERDE. Il parco è aperto tutti i giorni dalle 7 alle 21, in inverno fino alle 17. Gli adulti pagano 6 euro, i bambini sotto i 12 anni non pagano. A luglio e ad agosto si può nuotare nel lago. I cani devono stare al guinzaglio. Non date cibo agli animali. Il bar sul lago è chiuso il lunedì."),
     [(True, "girl", ("A ten-year-old child pays nothing", "Ein Kind von zehn Jahren zahlt nichts", "Un enfant de dix ans ne paie rien", "Un niño de diez años no paga", "Un bambino di dieci anni non paga")),
      (False, "clock", ("In winter the park is open until 21", "Im Winter ist der Park bis 21 Uhr geöffnet", "En hiver, le parc est ouvert jusqu'à 21 heures", "En invierno el parque abre hasta las 21", "In inverno il parco è aperto fino alle 21")),
      (True, "sun", ("You can swim there in August", "Im August kann man dort schwimmen", "On peut y nager en août", "En agosto se puede nadar allí", "Ad agosto si può nuotare")),
      (False, "man", ("You cannot come with a dog", "Man darf nicht mit Hund kommen", "On ne peut pas venir avec un chien", "No se puede venir con perro", "Non si può venire con un cane")),
      (True, "tree", ("You must not feed the animals", "Man darf die Tiere nicht füttern", "Il ne faut pas nourrir les animaux", "No hay que dar de comer a los animales", "Non bisogna dare da mangiare agli animali")),
      (False, "cup", ("The cafe is open on Monday", "Am Montag ist das Café geöffnet", "Le café est ouvert le lundi", "El café está abierto los lunes", "Il bar è aperto il lunedì"))]),
    (("Dear Susan, we are in the mountains with the children. The weather is good, but it is cold at night. Yesterday we saw two horses near the house. Tommy was very happy! In the morning we walk in the forest, in the evening we read by the fire. On Thursday it snowed a little. We are coming home on Sunday. What is the weather like at home? Betty",
      "Liebe Susan, wir sind mit den Kindern in den Bergen. Das Wetter ist gut, aber nachts ist es kalt. Gestern haben wir zwei Pferde neben dem Haus gesehen. Tommy war sehr glücklich! Am Morgen gehen wir im Wald spazieren, am Abend lesen wir am Feuer. Am Donnerstag hat es ein bisschen geschneit. Am Sonntag kommen wir nach Hause. Wie ist das Wetter zu Hause? Betty",
      "Chère Susan, nous sommes à la montagne avec les enfants. Il fait beau, mais il fait froid la nuit. Hier, nous avons vu deux chevaux près de la maison. Tommy était très content! Le matin, nous marchons dans la forêt ; le soir, nous lisons près du feu. Jeudi, il a neigé un peu. Nous rentrons dimanche. Quel temps fait-il à la maison? Betty",
      "Querida Susan: Estamos en la montaña con los niños. Hace buen tiempo, pero por la noche hace frío. Ayer vimos dos caballos cerca de la casa. ¡Tommy estaba muy contento! Por la mañana paseamos por el bosque, por la noche leemos junto al fuego. El jueves nevó un poco. Volvemos a casa el domingo. ¿Qué tiempo hace en casa? Betty",
      "Cara Susan, siamo in montagna con i bambini. Il tempo è bello, ma di notte fa freddo. Ieri abbiamo visto due cavalli vicino alla casa. Tommy era molto contento! La mattina camminiamo nel bosco, la sera leggiamo vicino al fuoco. Giovedì ha nevicato un po'. Torniamo a casa domenica. Che tempo fa a casa? Betty"),
     [(True, "house", ("Betty is in the mountains", "Betty ist in den Bergen", "Betty est à la montagne", "Betty está en la montaña", "Betty è in montagna")),
      (False, "sun", ("It is warm at night", "Nachts ist es warm", "Il fait chaud la nuit", "Por la noche hace calor", "Di notte fa caldo")),
      (True, "boy", ("Tommy liked the horses", "Tommy haben die Pferde gefallen", "Tommy a aimé les chevaux", "A Tommy le gustaron los caballos", "A Tommy sono piaciuti i cavalli")),
      (False, "tree", ("They walk in the forest in the evening", "Sie gehen am Abend im Wald spazieren", "Ils marchent dans la forêt le soir", "Pasean por el bosque por la noche", "Camminano nel bosco la sera")),
      (True, "door", ("It snowed on Thursday", "Am Donnerstag hat es geschneit", "Il a neigé jeudi", "El jueves nevó", "Giovedì ha nevicato")),
      (False, "clock", ("They are coming home on Saturday", "Sie kommen am Samstag nach Hause", "Ils rentrent samedi", "Vuelven a casa el sábado", "Tornano a casa sabato"))]),
]

#: Второй рассказ: пункт и что должно прозвучать (обозначения — planet_exam.covered).
STORY = (
    (("Your favourite season", "Ihre liebste Jahreszeit", "Votre saison préférée", "Su estación favorita", "La vostra stagione preferita", "Ваше любимое время года", "Ваша улюблена пора року"),
     ("spring;summer;autumn;winter", "fruhling;sommer;herbst;winter", "printemps;ete;automne;hiver", "primavera;verano;otono;invierno", "primavera;estate;autunno;inverno")),
    (("What the weather is like then", "Wie das Wetter dann ist", "Quel temps il fait alors", "Qué tiempo hace entonces", "Che tempo fa allora", "Какая тогда погода", "Яка тоді погода"),
     ("warm;hot;cold;sun;sunny;rain;rains;snow;snows;weather", "warm;heiss;kalt;sonne;regnet;schneit;wetter;regen;schnee", "chaud;froid;soleil;pleut;neige;beau", "calor;frio;sol;llueve;nieva;tiempo", "caldo;freddo;sole;piove;nevica;tempo")),
    (("What you do outdoors", "Was Sie draußen machen", "Ce que vous faites dehors", "Qué hace al aire libre", "Che cosa fate all'aperto", "Что вы делаете на улице", "Що ви робите надворі"),
     ("walk;go;swim;run;play;ride", "gehe;schwimme;laufe;spiele;fahre;wandere", "marche;promene;vais;nage;cours;joue", "paseo;camino;voy;nado;corro;juego", "passeggio;cammino;vado;nuoto;corro;gioco")),
    (("What nature there is near you", "Welche Natur es bei Ihnen gibt", "Quelle nature il y a près de chez vous", "Qué naturaleza hay cerca", "Che natura c'è vicino a voi", "Какая природа рядом с вами", "Яка природа поруч із вами"),
     ("park;forest;river;lake;sea;mountains;garden;trees;wood", "park;wald;fluss;see;meer;berge;garten;baume", "parc;foret;riviere;lac;mer;montagnes;jardin;arbres", "parque;bosque;rio;lago;mar;montanas;jardin;arboles", "parco;bosco;fiume;lago;mare;montagne;giardino;alberi")),
    (("An animal you like", "Ein Tier, das Sie mögen", "Un animal que vous aimez", "Un animal que le gusta", "Un animale che vi piace", "Животное, которое вам нравится", "Тварина, яка вам подобається"),
     ("dog;dogs;cat;cats;bird;birds;horse;horses;animal;animals", "hund;hunde;katze;katzen;vogel;pferd;pferde;tier;tiere", "chien;chiens;chat;chats;oiseau;oiseaux;cheval;chevaux;animal;animaux", "perro;perros;gato;gatos;pajaro;pajaros;caballo;caballos;animal;animales", "cane;cani;gatto;gatti;uccello;uccelli;cavallo;cavalli;animale;animali")),
)
LETTER = (
    (("Greet your friend", "Begrüßen Sie Ihre Freundin", "Saluez votre amie", "Salude a su amiga", "Salutate l'amica", "Поздоровайтесь с подругой", "Привітайтеся з подругою"),
     ("hi;hello;dear", "hallo;liebe", "salut;chere;bonjour", "hola;querida", "ciao;cara")),
    (("Say where you are", "Schreiben Sie, wo Sie sind", "Dites où vous êtes", "Diga dónde está", "Dite dove siete", "Напишите, где вы", "Напишіть, де ви"),
     ("sea;mountains;lake;forest;village;island", "meer;bergen;see;wald;dorf;insel", "mer;montagne;lac;foret;village;ile", "mar;montana;lago;bosque;pueblo;isla;playa", "mare;montagna;lago;bosco;paese;isola")),
    (("Say what the weather is like", "Schreiben Sie, wie das Wetter ist", "Dites quel temps il fait", "Diga qué tiempo hace", "Dite che tempo fa", "Напишите, какая погода", "Напишіть, яка погода"),
     ("warm;hot;cold;sunny;sun;raining;rain;snow;weather", "warm;heiss;kalt;sonne;regnet;schneit;wetter", "chaud;froid;soleil;pleut;neige;beau", "calor;frio;sol;llueve;nieva;tiempo", "caldo;freddo;sole;piove;nevica;tempo")),
    (("Say what you do every day", "Schreiben Sie, was Sie jeden Tag machen", "Dites ce que vous faites chaque jour", "Diga qué hace cada día", "Dite che cosa fate ogni giorno", "Напишите, что делаете каждый день", "Напишіть, що робите щодня"),
     ("walk;swim;go;read;eat;play", "gehe;gehen;schwimme;schwimmen;lese;esse;spiele", "marche;nage;vais;lis;mange;promene", "paseo;nado;voy;leo;como;camino", "passeggio;nuoto;vado;leggo;mangio;cammino")),
    (("Ask about the weather at home", "Fragen Sie nach dem Wetter zu Hause", "Demandez le temps à la maison", "Pregunte por el tiempo en casa", "Chiedete che tempo fa a casa", "Спросите о погоде дома", "Спитайте про погоду вдома"),
     ("?+weather", "?+wetter", "?+temps", "?+tiempo", "?+tempo")),
    (("Say goodbye", "Verabschieden Sie sich", "Dites au revoir", "Despídase", "Salutate alla fine", "Попрощайтесь", "Попрощайтеся"),
     ("bye;goodbye;see you;best wishes;love", "tschuss;grusse;bis bald;wiedersehen", "a bientot;au revoir;amities;bises", "adios;saludos;hasta;abrazo", "a presto;saluti;arrivederci;abbraccio")),
)
#: Образцы: по ним тесты проверяют, что хорошему ответу хватает слов и пунктов.
SAMPLE = {
    "story": ("My favourite season is autumn. It is not hot, and it often rains. On Sunday I walk in the forest with my family. Near my house there is a river and a big park. I like birds and dogs.",
              "Meine Lieblingsjahreszeit ist der Herbst. Es ist nicht heiß, und es regnet oft. Am Sonntag gehe ich mit meiner Familie im Wald spazieren. Bei uns gibt es einen Fluss und einen Park. Ich mag Hunde.",
              "Ma saison préférée est l'automne. Il ne fait pas chaud et il pleut souvent. Dimanche, je marche dans la forêt avec ma famille. Près de ma maison, il y a une rivière et un parc. J'aime les chiens.",
              "Mi estación favorita es el otoño. No hace calor y llueve a menudo. El domingo paseo por el bosque con mi familia. Cerca de mi casa hay un río y un parque grande. Me gustan los perros.",
              "La mia stagione preferita è l'autunno. Non fa caldo e piove spesso. La domenica passeggio nel bosco con la mia famiglia. Vicino a casa mia c'è un fiume e un parco grande. Mi piacciono i cani."),
    "letter": ("Dear Susan, I am by the sea with my family. The weather is very good: it is hot and sunny. Every day I swim and walk on the beach. What is the weather like at home? See you soon, Emma",
               "Liebe Susan, ich bin mit meiner Familie am Meer. Das Wetter ist sehr gut: Es ist heiß, und die Sonne scheint. Jeden Tag schwimme ich und gehe spazieren. Wie ist das Wetter zu Hause? Liebe Grüße und bis bald, Emma",
               "Chère Susan, je suis à la mer avec ma famille. Il fait très beau : il fait chaud et il y a du soleil. Chaque jour, je nage et je marche sur la plage. Quel temps fait-il à la maison? À bientôt, Emma",
               "Querida Susan: Estoy en el mar con mi familia. Hace muy buen tiempo: hace calor y hay mucho sol. Cada día nado y paseo por la playa. ¿Qué tiempo hace en casa? Un abrazo y hasta pronto, Emma",
               "Cara Susan, sono al mare con la mia famiglia. Il tempo è molto bello: fa caldo e c'è il sole. Ogni giorno nuoto e passeggio sulla spiaggia. Che tempo fa a casa? Un abbraccio e a presto, Emma"),
}

FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "where": ("Where are you?", "Wo sind Sie?", "Où êtes-vous?", "¿Dónde está?", "Dov'è?"),
    "animal": ("Your animal", "Ihr Tier", "Votre animal", "Su animal", "Il Suo animale"), "time": ("Season", "Jahreszeit", "Saison", "Estación del año", "Stagione"),
    "station": ("Weather station number", "Nummer der Wetterstation", "Numéro de la station météo", "Número de la estación", "Numero della stazione meteo"),
}

#: Задания рассказов и письма на языке интерфейса.
PROMPT = {
    "self": ("You call from your holiday. Talk about it, using the card.", "Sie rufen aus dem Urlaub an. Erzählen Sie nach der Karte.", "Vous appelez de vos vacances. Racontez d'après la carte.", "Llama desde sus vacaciones. Cuente según la tarjeta.", "Chiamate dalle vacanze. Raccontate secondo la scheda.",
             "Вы звоните из отпуска. Расскажите по карточке.", "Ви телефонуєте з відпустки. Розкажіть за карткою."),
    "story": ("Talk about nature and your favourite season.", "Erzählen Sie von der Natur und Ihrer liebsten Jahreszeit.", "Parlez de la nature et de votre saison préférée.", "Hable de la naturaleza y de su estación favorita.", "Parlate della natura e della vostra stagione preferita.",
              "Расскажите о природе и любимом времени года.", "Розкажіть про природу й улюблену пору року."),
    "letter": ("You are on holiday. Write a card to your friend Susan.", "Sie sind im Urlaub. Schreiben Sie Ihrer Freundin Susan eine Karte.", "Vous êtes en vacances. Écrivez une carte à votre amie Susan.", "Está de vacaciones. Escriba una postal a su amiga Susan.", "Siete in vacanza. Scrivete una cartolina all'amica Susan.",
               "Вы в отпуске. Напишите открытку подруге Сьюзен.", "Ви у відпустці. Напишіть листівку подрузі Сьюзен."),
}
