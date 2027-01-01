"""Тема экзамена A1 «Здоровье и услуги»: материал на пяти языках. Только данные, правила — planet_exam.py.

Обозначения и устройство — как в planet_food.py: en | de | fr | es | it | ru | uk; {а;б} — равноправные варианты.
"""
from __future__ import annotations

from stamina.planet_family import _rows

#: Слова темы: что говорят врач, почта и мастер.
WORDS = _rows("""
doctor|Open your mouth, please.|{Öffnen Sie bitte den Mund;Machen Sie bitte den Mund auf;Mach bitte den Mund auf}.|{Ouvrez;Ouvre} la bouche, s'il {vous;te} plaît.|{Abra;Abre} la boca, por favor.|{Apra;Apri} la bocca, per favore.|Откройте рот, пожалуйста.|Відкрийте рота, будь ласка.
cup|Drink a lot of water.|{Trinken Sie;Trink} viel Wasser.|{Buvez;Bois} beaucoup d'eau.|{Beba;Bebe;Tome;Toma} mucha agua.|{Beva;Bevi} molta acqua.|Пейте много воды.|Пийте багато води.
paper|Take this tablet after lunch.|{Nehmen Sie;Nimm} diese Tablette nach dem {Mittagessen;Essen}.|{Prenez;Prends} ce {comprimé;cachet} après le déjeuner.|{Tome;Toma} esta {pastilla;tableta} después {de comer;del almuerzo}.|{Prenda;Prendi} questa {compressa;pastiglia} dopo {;il }pranzo.|Примите эту таблетку после обеда.|Прийміть цю таблетку після обіду.
bed|Stay in bed today.|{Bleiben Sie;Bleib} heute im Bett.|{Restez;Reste} au lit aujourd'hui.|{Quédese;Quédate} en la cama hoy.|{Resti;Resta} a letto oggi.|Оставайтесь сегодня в постели.|Залишайтеся сьогодні в ліжку.
bath|Wash your hands.|{Waschen Sie sich die Hände;Waschen Sie Ihre Hände;Wasch dir die Hände}.|{Lavez-vous;Lave-toi} les mains.|{Lávese;Lávate} las manos.|{Si lavi le mani;Lavati le mani}.|Вымойте руки.|Помийте руки.
phone|Call me tomorrow morning.|{Rufen Sie;Ruf} mich morgen früh an.|{Appelez;Appelle}-moi demain matin.|{Llámeme;Llámame} mañana por la mañana.|{Mi chiami;Chiamami} {domani mattina;domattina}.|Позвоните мне завтра утром.|Зателефонуйте мені завтра вранці.
paper|Send this letter to Spain.|{Schicken Sie;Schick} diesen Brief nach Spanien.|{Envoyez;Envoie} cette lettre en Espagne.|{Envíe;Envía;Mande;Manda} esta carta a España.|{Spedisca;Spedisci;Mandi;Manda} questa lettera in Spagna.|Отправьте это письмо в Испанию.|Надішліть цього листа до Іспанії.
bag|Take the parcel to the post office.|{Bringen Sie;Bring} das Paket zur Post.|{Apportez;Apporte;Portez;Porte} le colis à la poste.|{Lleve;Lleva} el paquete a {Correos;la oficina de correos}.|{Porti;Porta} il pacco {alla posta;all'ufficio postale}.|Отнесите посылку на почту.|Віднесіть посилку на пошту.
bath|{Repair the shower, please;Please repair the shower;Fix the shower, please}.|{Reparieren Sie bitte die Dusche;Reparier bitte die Dusche}.|{Réparez la douche, s'il vous plaît;Répare la douche, s'il te plaît}.|{Repare;Repara;Arregle;Arregla} la ducha, por favor.|{Ripari;Ripara;Aggiusti;Aggiusta} la doccia, per favore.|Почините душ, пожалуйста.|Полагодьте душ, будь ласка.
door|{Wait here, please;Please wait here}.|{Warten Sie;Warte} bitte hier.|{Attendez ici, s'il vous plaît;Attends ici, s'il te plaît}.|{Espere;Espera} aquí, por favor.|{Aspetti;Aspetta} qui, per favore.|Подождите здесь, пожалуйста.|Зачекайте тут, будь ласка.
paper|Write your name here.|{Schreiben Sie hier Ihren Namen;Schreiben Sie Ihren Namen hier;Schreib hier deinen Namen}.|{Écrivez votre nom ici;Écris ton nom ici}.|{Escriba su nombre aquí;Escriba aquí su nombre;Escribe tu nombre aquí}.|{Scriva qui il Suo nome;Scriva il Suo nome qui;Scrivi qui il tuo nome}.|Напишите здесь своё имя.|Напишіть тут своє ім'я.
house|Do not go out today.|{Gehen Sie heute nicht raus;Gehen Sie heute nicht hinaus;Gehen Sie heute nicht aus dem Haus;Geh heute nicht raus}.|{Ne sortez pas;Ne sors pas} aujourd'hui.|No {salga;salgas} hoy.|Non {esca;uscire} oggi.|Не выходите сегодня из дома.|Не виходьте сьогодні з дому.
""")

#: Правило темы: «у меня болит», «мне нужно», «вам нельзя», «вы можете».
RULE = _rows("""
woman|{My head hurts;I have a headache}.|{Mein Kopf tut weh;Ich habe Kopfschmerzen;Mir tut der Kopf weh}.|J'ai mal à la tête.|{Me duele la cabeza;Tengo dolor de cabeza}.|{Ho mal di testa;Mi fa male la testa}.|У меня болит голова.|У мене болить голова.
man|{My back hurts;I have backache}.|{Mein Rücken tut weh;Ich habe Rückenschmerzen;Mir tut der Rücken weh}.|J'ai mal au dos.|{Me duele la espalda;Tengo dolor de espalda}.|{Mi fa male la schiena;Ho mal di schiena}.|У меня болит спина.|У мене болить спина.
boy|My son is {ill;sick}.|Mein Sohn ist krank.|Mon fils est malade.|Mi hijo está enfermo.|Mio figlio è {malato;ammalato}.|Мой сын болен.|Мій син хворий.
girl|She has a {temperature;fever}.|Sie hat Fieber.|Elle a de la fièvre.|{;Ella} tiene fiebre.|{;Lei} ha la febbre.|У неё температура.|У неї температура.
doctor|I {have to;must;need to} go to the doctor.|Ich muss zum Arzt{; gehen}.|Je dois aller chez le {médecin;docteur}.|{Tengo que;Debo} ir al médico.|Devo andare dal {medico;dottore}.|Мне нужно к врачу.|Мені треба до лікаря.
cup|You {must not;cannot;can't;should not} drink coffee.|Sie dürfen keinen Kaffee trinken.|Vous ne {devez;pouvez} pas boire de café.|No {debe;puede} {beber;tomar} café.|Non {deve;può} bere {;il }caffè.|Вам нельзя пить кофе.|Вам не можна пити каву.
sun|{I feel better today;Today I feel better;I am better today}.|{Heute geht es mir besser;Mir geht es heute besser;Es geht mir heute besser}.|{Je vais mieux aujourd'hui;Aujourd'hui, je vais mieux;Je me sens mieux aujourd'hui}.|{Hoy estoy mejor;Estoy mejor hoy;Hoy me siento mejor}.|{Oggi sto meglio;Sto meglio oggi;Oggi mi sento meglio}.|Сегодня мне лучше.|Сьогодні мені краще.
shop|The {pharmacy;chemist's} is closed.|Die Apotheke ist {geschlossen;zu}.|La pharmacie est fermée.|La farmacia está cerrada.|La farmacia è chiusa.|Аптека закрыта.|Аптека зачинена.
paper|Where can I buy stamps?|Wo kann ich Briefmarken kaufen?|Où {est-ce que je peux;puis-je;je peux} acheter des timbres?|¿Dónde puedo comprar {sellos;estampillas}?|Dove posso comprare {;i ;dei }francobolli?|Где можно купить марки?|Де можна купити марки?
phone|My phone {is broken;does not work}.|Mein {Telefon;Handy} {ist kaputt;funktioniert nicht}.|Mon téléphone {est cassé;est en panne;ne marche pas;ne fonctionne pas}.|Mi {teléfono;móvil} {está roto;no funciona}.|Il mio {telefono;cellulare} {è rotto;non funziona}.|Мой телефон сломался.|Мій телефон зламався.
doctor|I need a doctor.|Ich brauche einen Arzt.|J'ai besoin d'un {médecin;docteur}.|Necesito un médico.|{Ho bisogno di un medico;Mi serve un medico}.|Мне нужен врач.|Мені потрібен лікар.
man|{Can;Could} you help me?|{Können;Könnten} Sie mir {;bitte }helfen?|{Vous pouvez;Pouvez-vous;Est-ce que vous pouvez;Pourriez-vous} m'aider?|¿{Puede ayudarme;Me puede ayudar;Podría ayudarme}?|{Può aiutarmi;Mi può aiutare;Potrebbe aiutarmi}?|Вы можете мне помочь?|Ви можете мені допомогти?
""")

KEYS = ("pain", "since", "fever", "take", "visit", "allergy", "sleep")
NUMBER = "insurance"
THING = {"pain": "woman", "since": "clock", "fever": "sun", "take": "cup", "visit": "doctor", "allergy": "paper", "sleep": "bed", "insurance": "paper"}

LABEL = {
    "pain": ("Pain", "Schmerzen", "Douleur", "Dolor", "Dolore", "Болит", "Болить"),
    "since": ("Since", "Seit", "Depuis", "Desde", "Da", "С какого дня", "З якого дня"),
    "fever": ("Temperature", "Fieber", "Fièvre", "Fiebre", "Febbre", "Температура", "Температура"),
    "take": ("Takes", "Nimmt", "Prend", "Toma", "Prende", "Принимает", "Приймає"),
    "visit": ("Appointment", "Termin", "Rendez-vous", "Cita", "Appuntamento", "Приём у врача", "Прийом у лікаря"),
    "allergy": ("Allergy", "Allergie", "Allergie", "Alergia", "Allergia", "Аллергия", "Алергія"),
    "sleep": ("Sleeps", "Schläft", "Dort", "Duerme", "Dorme", "Спит", "Спить"),
    "insurance": ("Insurance number", "Versicherungsnummer", "Numéro d'assurance", "Número de seguro", "Numero di assicurazione", "Номер страховки", "Номер страховки"),
    "name": ("Name", "Name", "Prénom", "Nombre", "Nome", "Имя", "Ім'я"),
    "symptom": ("What hurts", "Was tut weh", "Où avez-vous mal", "Qué duele", "Che cosa fa male", "Что болит", "Що болить"),
    "allergic": ("Allergic to", "Allergisch gegen", "Allergique à", "Alergia a", "Allergia a", "Аллергия на", "Алергія на"),
    "day": ("Day of visit", "Tag des Termins", "Jour du rendez-vous", "Día de la cita", "Giorno della visita", "День приёма", "День прийому"),
}

#: Карточки: fact — что видит пилот, say — что он отвечает, form — бланк, need — что должно прозвучать в рассказе.
CARDS = {
    "elena": {
        "who": "woman", "insurance": "6074", "name": "Elena",
        "fact": {
            "pain": ("head", "Kopf", "la tête", "la cabeza", "la testa", "голова", "голова"),
            "since": ("yesterday", "gestern", "hier", "ayer", "ieri", "со вчерашнего дня", "з учорашнього дня"),
            "fever": ("38",) * 7,
            "take": ("tea with lemon", "Tee mit Zitrone", "du thé au citron", "té con limón", "tè al limone", "чай с лимоном", "чай із лимоном"),
            "visit": ("Tuesday, 10:00", "Dienstag, 10 Uhr", "mardi, 10 h", "martes, 10:00", "martedì, 10:00", "вторник, 10:00", "вівторок, 10:00"),
            "allergy": ("nuts", "Nüsse", "les noix", "las nueces", "le noci", "орехи", "горіхи"),
            "sleep": ("badly", "schlecht", "mal", "mal", "male", "плохо", "погано"),
            "symptom": ("head", "Kopf", "la tête", "la cabeza", "la testa", "голова", "голова"),
            "allergic": ("nuts", "Nüsse", "les noix", "las nueces", "le noci", "орехи", "горіхи"),
            "day": ("Tuesday", "Dienstag", "mardi", "martes", "martedì", "вторник", "вівторок"),
        },
        "say": {
            "pain": ("{I have a headache;My head hurts}", "{Ich habe Kopfschmerzen;Mein Kopf tut weh;Mir tut der Kopf weh}", "J'ai mal à la tête", "{Me duele la cabeza;Tengo dolor de cabeza}", "{Ho mal di testa;Mi fa male la testa}"),
            "since": ("{It started yesterday;Since yesterday;I have had it since yesterday}", "{Ich habe seit gestern Schmerzen;Ich habe Schmerzen seit gestern;Seit gestern;Ich habe das seit gestern}", "{J'ai mal depuis hier;Depuis hier}", "{Me duele desde ayer;Desde ayer}",
                      "{Mi fa male da ieri;Da ieri;Ho male da ieri}"),
            "fever": ("{My temperature is;I have a temperature of;Yes, my temperature is} {38;thirty eight}", "{;Ja, }ich habe {38;achtunddreißig;acht und dreißig} Grad{ Fieber;}", "{;Oui, }j'ai {38;trente-huit}{ de fièvre; degrés; degrés de fièvre;}", "{;Sí, }tengo {38;treinta y ocho}{ de fiebre; grados; grados de fiebre;}",
                      "{;Sì, }ho {la febbre a 38;la febbre a trentotto;38 di febbre;trentotto di febbre}"),
            "take": ("I {drink;take;have} tea with lemon", "Ich {trinke;nehme} Tee mit Zitrone", "Je {prends;bois} du thé {au;avec du} citron", "{Tomo;Bebo} té con limón", "{Prendo;Bevo} {;un ;il ;del }tè {al;con il;con} limone"),
            "visit": ("{I have an appointment;My appointment is;It is} on Tuesday at ten{; o'clock}", "{Ich habe am Dienstag um zehn Uhr einen Termin;Ich habe am Dienstag um zehn einen Termin;Mein Termin ist am Dienstag um zehn Uhr;Mein Termin ist am Dienstag um zehn;Am Dienstag um zehn Uhr;Am Dienstag um zehn}",
                      "{J'ai rendez-vous;J'ai un rendez-vous;Mon rendez-vous est;J'ai rendez-vous le} mardi à dix heures", "{Tengo cita;Tengo una cita;Mi cita es} el martes a las diez", "{Ho un appuntamento;Ho appuntamento;Il mio appuntamento è} martedì alle dieci"),
            "allergy": ("{;Yes, }I am allergic to nuts", "{;Ja, }ich {bin allergisch gegen;habe eine Allergie gegen} Nüsse", "{;Oui, }je suis allergique aux noix", "{;Sí, }soy {alérgica;alérgico} a {las;} nueces", "{;Sì, }sono {allergica;allergico} alle noci"),
            "sleep": ("I sleep {badly;very badly}", "Ich schlafe schlecht", "Je dors mal", "Duermo mal", "Dormo male"),
        },
        "form": {"symptom": ("{head;my head;the head;headache}", "{Kopf;der Kopf;Kopfschmerzen;mein Kopf}", "{la tête;tête;à la tête}", "{la cabeza;cabeza}", "{la testa;testa}"),
                 "allergic": ("nuts", "Nüsse", "{les noix;noix;aux noix}", "{las nueces;nueces}", "{le noci;noci;alle noci}"),
                 "day": ("{Tuesday;on Tuesday}", "{Dienstag;am Dienstag}", "{mardi;le mardi}", "{martes;el martes}", "{martedì;il martedì}")},
        "need": {"pain": ("headache;head", "kopfschmerzen;kopf", "tete", "cabeza", "testa"), "since": ("yesterday", "gestern", "hier", "ayer", "ieri"), "fever": ("38;thirty eight", "38;achtunddreissig", "38;trente huit", "38;treinta y ocho", "38;trentotto"),
                 "take": ("tea+lemon", "tee+zitrone", "the+citron", "te+limon", "te+limone"), "visit": ("tuesday", "dienstag", "mardi", "martes", "martedi"), "allergy": ("nuts", "nusse", "noix", "nueces", "noci"),
                 "sleep": ("sleep", "schlafe", "dors", "duermo", "dormo")},
    },
    "david": {
        "who": "man", "insurance": "9385", "name": "David",
        "fact": {
            "pain": ("tooth", "Zahn", "les dents", "las muelas", "i denti", "зуб", "зуб"),
            "since": ("Monday", "Montag", "lundi", "el lunes", "lunedì", "с понедельника", "з понеділка"),
            "fever": ("no", "nein", "non", "no", "no", "нет", "немає"),
            "take": ("two tablets", "zwei Tabletten", "deux comprimés", "dos pastillas", "due compresse", "две таблетки", "дві таблетки"),
            "visit": ("Thursday, 3:00", "Donnerstag, 3 Uhr", "jeudi, 3 h", "jueves, 3:00", "giovedì, 3:00", "четверг, 3 часа", "четвер, 3 година"),
            "allergy": ("milk", "Milch", "le lait", "la leche", "il latte", "молоко", "молоко"),
            "sleep": ("well", "gut", "bien", "bien", "bene", "хорошо", "добре"),
            "symptom": ("tooth", "Zahn", "les dents", "las muelas", "i denti", "зуб", "зуб"),
            "allergic": ("milk", "Milch", "le lait", "la leche", "il latte", "молоко", "молоко"),
            "day": ("Thursday", "Donnerstag", "jeudi", "jueves", "giovedì", "четверг", "четвер"),
        },
        "say": {
            "pain": ("{I have toothache;I have a toothache;My tooth hurts}", "{Ich habe Zahnschmerzen;Mein Zahn tut weh;Mir tut der Zahn weh}", "J'ai mal aux dents", "{Me duelen las muelas;Me duele una muela;Tengo dolor de muelas;Me duele un diente}", "{Ho mal di denti;Mi fanno male i denti;Mi fa male un dente}"),
            "since": ("{It started on Monday;Since Monday;I have had it since Monday}", "{Ich habe seit Montag Schmerzen;Ich habe Schmerzen seit Montag;Seit Montag;Ich habe das seit Montag}", "{J'ai mal depuis lundi;Depuis lundi}", "{Me duele;Me duelen;} desde el lunes",
                      "{Mi fa male da lunedì;Da lunedì;Ho male da lunedì;Mi fanno male da lunedì}"),
            "fever": ("{No, ;}I {do not have a temperature;have no temperature;do not have a fever}", "{Nein, ;}ich habe kein Fieber", "{Non, ;}je n'ai pas de fièvre", "{No, ;}no tengo fiebre", "{No, ;}non ho {la ;}febbre"),
            "take": ("I take two tablets{; a day; every day}", "Ich nehme zwei Tabletten{; am Tag; pro Tag}", "Je prends deux {comprimés;cachets}{; par jour}", "Tomo dos {pastillas;tabletas}{; al día}", "Prendo due {compresse;pastiglie}{; al giorno}"),
            "visit": ("{I have an appointment;My appointment is;It is} on Thursday at three{; o'clock}", "{Ich habe am Donnerstag um drei Uhr einen Termin;Ich habe am Donnerstag um drei einen Termin;Mein Termin ist am Donnerstag um drei Uhr;Mein Termin ist am Donnerstag um drei;Am Donnerstag um drei Uhr;Am Donnerstag um drei}",
                      "{J'ai rendez-vous;J'ai un rendez-vous;Mon rendez-vous est;J'ai rendez-vous le} jeudi à trois heures", "{Tengo cita;Tengo una cita;Mi cita es} el jueves a las tres", "{Ho un appuntamento;Ho appuntamento;Il mio appuntamento è} giovedì alle tre"),
            "allergy": ("{;Yes, }I am allergic to milk", "{;Ja, }ich {bin allergisch gegen;habe eine Allergie gegen} Milch", "{;Oui, }je suis allergique au lait", "{;Sí, }soy {alérgico;alérgica} a la leche", "{;Sì, }sono {allergico;allergica} al latte"),
            "sleep": ("I sleep {well;very well}", "Ich schlafe {gut;sehr gut}", "Je dors {bien;très bien}", "Duermo {bien;muy bien}", "Dormo {bene;molto bene}"),
        },
        "form": {"symptom": ("{tooth;my tooth;teeth;toothache}", "{Zahn;der Zahn;Zahnschmerzen;mein Zahn}", "{les dents;dents;aux dents}", "{las muelas;muelas;una muela}", "{i denti;denti}"),
                 "allergic": ("milk", "Milch", "{le lait;lait;au lait}", "{la leche;leche}", "{il latte;latte;al latte}"),
                 "day": ("{Thursday;on Thursday}", "{Donnerstag;am Donnerstag}", "{jeudi;le jeudi}", "{jueves;el jueves}", "{giovedì;il giovedì}")},
        "need": {"pain": ("toothache;tooth;teeth", "zahnschmerzen;zahn", "dents", "muelas;muela;diente", "denti;dente"), "since": ("monday", "montag", "lundi", "lunes", "lunedi"), "fever": ("temperature;fever", "fieber", "fievre", "fiebre", "febbre"),
                 "take": ("tablets;tablet", "tabletten", "comprimes;cachets", "pastillas;tabletas", "compresse;pastiglie"), "visit": ("thursday", "donnerstag", "jeudi", "jueves", "giovedi"), "allergy": ("milk", "milch", "lait", "leche", "latte"),
                 "sleep": ("sleep", "schlafe", "dors", "duermo", "dormo")},
    },
}

QUESTIONS = {
    "pain": ("{What hurts;Where does it hurt;What is the matter;What is wrong}?", "{Was tut Ihnen weh;Was fehlt Ihnen;Wo tut es weh;Was tut dir weh}?", "{Où avez-vous mal;Vous avez mal où;Où est-ce que vous avez mal;Tu as mal où}?", "¿{Qué;Dónde} {le;te} duele?",
             "{Che cosa Le fa male;Dove Le fa male;Che cosa ti fa male;Dove ti fa male}?"),
    "since": ("{When did it start;Since when}?", "Seit wann {haben Sie Schmerzen;haben Sie das;hast du Schmerzen}?", "Depuis quand {avez-vous mal;est-ce que vous avez mal;as-tu mal}?", "¿Desde cuándo {le;te} duele?", "Da quando {Le;ti} fa male?"),
    "fever": ("{Do you have;Have you got} a {temperature;fever}?", "{Haben Sie;Hast du} Fieber?", "{Vous avez;Avez-vous;Est-ce que vous avez;Tu as} de la fièvre?", "¿{Tiene;Tienes} fiebre?", "{Ha;Hai} la febbre?"),
    "take": ("What do you take?", "Was nehmen Sie?", "Qu'est-ce que vous prenez?", "¿Qué toma?", "Che cosa prende?"),
    "visit": ("When {is your appointment;do you have an appointment}?", "Wann {haben Sie einen Termin;ist Ihr Termin;hast du einen Termin}?", "{Quand avez-vous rendez-vous;Vous avez rendez-vous quand;Quand est votre rendez-vous;Tu as rendez-vous quand}?", "¿Cuándo {tiene cita;es su cita;tienes cita}?",
              "Quando {ha l'appuntamento;è il Suo appuntamento;hai l'appuntamento}?"),
    "allergy": ("Do you have any allergies?", "Haben Sie Allergien?", "Vous avez des allergies?", "¿Tiene alguna alergia?", "Ha qualche allergia?"),
    "sleep": ("How do you sleep?", "Wie schlafen Sie?", "Comment dormez-vous?", "¿Cómo duerme?", "Come dorme?"),
    "insurance": ("What is your insurance number?", "Wie ist Ihre Versicherungsnummer?", "Quel est votre numéro d'assurance?", "¿Cuál es su número de seguro?", "Qual è il Suo numero di assicurazione?"),
    "pharmacy": ("Where is {the;the nearest;a} {pharmacy;chemist's}?", "Wo ist {die Apotheke;eine Apotheke;die nächste Apotheke;hier eine Apotheke}?", "{Où est la pharmacie;Où est-ce qu'il y a une pharmacie;Où y a-t-il une pharmacie;Où se trouve la pharmacie}?", "¿Dónde {está la farmacia;hay una farmacia}?",
                 "{Dov'è la farmacia;Dov'è una farmacia;Dove c'è una farmacia}?"),
    "post": ("{When;What time} does the post office open?", "{Wann;Um wie viel Uhr} {öffnet die Post;macht die Post auf}?", "{À quelle heure ouvre la poste;La poste ouvre à quelle heure;Quand ouvre la poste;À quelle heure est-ce que la poste ouvre}?", "¿{A qué hora;Cuándo} abre {Correos;la oficina de correos}?",
             "{A che ora;Quando} apre {la posta;l'ufficio postale}?"),
    "stamp": ("How much {is a stamp;does a stamp cost}?", "{Was;Wie viel} kostet eine Briefmarke?", "{Combien coûte un timbre;Un timbre coûte combien;C'est combien, un timbre}?", "¿Cuánto {cuesta;vale} {un sello;una estampilla}?", "Quanto costa un francobollo?"),
    "repair": ("When can you come?", "Wann {können;könnten} Sie kommen?", "{Quand pouvez-vous venir;Vous pouvez venir quand;Quand est-ce que vous pouvez venir}?", "¿Cuándo puede venir?", "Quando può venire?"),
}
ASK = {
    "pain": ("Ask what hurts.", "Fragen Sie, was wehtut.", "Demandez où il a mal.", "Pregunte qué le duele.", "Chiedete che cosa gli fa male.", "Спросите, что у собеседника болит.", "Спитайте, що у співрозмовника болить."),
    "fever": ("Ask about the temperature.", "Fragen Sie nach Fieber.", "Demandez s'il a de la fièvre.", "Pregunte si tiene fiebre.", "Chiedete se ha la febbre.", "Спросите, есть ли температура.", "Спитайте, чи є температура."),
    "visit": ("Ask when the appointment is.", "Fragen Sie nach dem Termin.", "Demandez quand est son rendez-vous.", "Pregunte cuándo tiene cita.", "Chiedete quando ha l'appuntamento.", "Спросите, когда у него приём у врача.", "Спитайте, коли в нього прийом у лікаря."),
    "pharmacy": ("Ask where the pharmacy is.", "Fragen Sie nach der Apotheke.", "Demandez où est la pharmacie.", "Pregunte dónde está la farmacia.", "Chiedete dov'è la farmacia.", "Спросите, где аптека.", "Спитайте, де аптека."),
    "post": ("Ask when the post office opens.", "Fragen Sie, wann die Post öffnet.", "Demandez à quelle heure la poste ouvre.", "Pregunte a qué hora abre la oficina de correos.", "Chiedete a che ora apre l'ufficio postale.", "Спросите, когда открывается почта.", "Спитайте, коли відчиняється пошта."),
    "stamp": ("Ask the price of a stamp.", "Fragen Sie nach dem Preis einer Briefmarke.", "Demandez le prix d'un timbre.", "Pregunte el precio de un sello.", "Chiedete il prezzo di un francobollo.", "Спросите, сколько стоит марка.", "Спитайте, скільки коштує марка."),
    "repair": ("The shower is broken. Ask when he can come.", "Die Dusche ist kaputt. Fragen Sie, wann er kommen kann.", "La douche est en panne. Demandez quand il peut venir.", "La ducha está rota. Pregunte cuándo puede venir.", "La doccia è rotta. Chiedete quando può venire.",
               "Сломался душ. Спросите мастера, когда он может прийти.", "Зламався душ. Спитайте майстра, коли він може прийти."),
}
ASK_THING = {"pain": "woman", "fever": "sun", "visit": "doctor", "pharmacy": "shop", "post": "paper", "stamp": "coin", "repair": "bath"}

_BYE = ("{Thank you;Thank you very much;Thanks}. {Goodbye;Bye}.", "{Danke;Vielen Dank;Danke schön}. {Auf Wiedersehen;Tschüss}.", "Merci{; beaucoup}. Au revoir.", "{Gracias;Muchas gracias}. {Adiós;Hasta luego}.",
        "Grazie{; mille}. {Arrivederci;ArrivederLa}.")
#: Сценки: (что появится, реплика собеседника, что сделать, что сказать).
SCENES = {
    "surgery": [
        ("doctor", ("Good morning. What is the matter?", "Guten Morgen. Was fehlt Ihnen?", "Bonjour. Qu'est-ce qui ne va pas?", "Buenos días. ¿Qué le pasa?", "Buongiorno. Che cosa c'è che non va?"),
         ("Say good morning and say your throat hurts.", "Grüßen Sie und sagen Sie: Ihr Hals tut weh.", "Saluez et dites que vous avez mal à la gorge.", "Salude y diga que le duele la garganta.", "Salutate e dite che vi fa male la gola.",
          "Поздоровайтесь и скажите, что болит горло.", "Привітайтеся й скажіть, що болить горло."),
         ("{Good morning;Hello}. {My throat hurts;I have a sore throat}.", "{Guten Morgen;Guten Tag;Hallo}. {Mein Hals tut weh;Ich habe Halsschmerzen;Mir tut der Hals weh}.", "Bonjour. J'ai mal à la gorge.", "{Buenos días;Hola}. {Me duele la garganta;Tengo dolor de garganta}.",
          "{Buongiorno;Salve}. {Ho mal di gola;Mi fa male la gola}.")),
        ("sun", ("Do you have a temperature?", "Haben Sie Fieber?", "Vous avez de la fièvre?", "¿Tiene fiebre?", "Ha la febbre?"),
         ("Say yes, you have a temperature.", "Sagen Sie ja, Sie haben Fieber.", "Dites oui, vous avez de la fièvre.", "Diga que sí, tiene fiebre.", "Dite di sì, avete la febbre.", "Скажите «да», температура есть.", "Скажіть «так», температура є."),
         ("Yes, I {have;have got} a {temperature;fever}.", "Ja, ich habe Fieber.", "Oui, j'ai de la fièvre.", "Sí, tengo fiebre.", "Sì, ho la febbre.")),
        ("paper", ("Your throat is very red. Take these tablets, please.", "Ihr Hals ist sehr rot. Nehmen Sie bitte diese Tabletten.", "Votre gorge est très rouge. Prenez ces comprimés, s'il vous plaît.", "Tiene la garganta muy roja. Tome estas pastillas, por favor.", "La gola è molto rossa. Prenda queste compresse, per favore."),
         ("Ask how many tablets a day.", "Fragen Sie: Wie viele am Tag?", "Demandez combien de comprimés par jour.", "Pregunte cuántas pastillas al día.", "Chiedete quante compresse al giorno.", "Спросите, сколько таблеток в день.", "Спитайте, скільки таблеток на день."),
         ("How many{ tablets;}{; do I take} a day?", "Wie viele{ Tabletten;}{; nehme ich} {am;pro} Tag?", "Combien{ de comprimés;} par jour?", "¿Cuántas{ pastillas;}{; tomo} al día?", "Quante{ compresse;}{; ne prendo} al giorno?")),
        ("cup", ("Three a day, after meals. Do you have any allergies?", "Drei am Tag, nach dem Essen. Haben Sie Allergien?", "Trois par jour, après les repas. Vous avez des allergies?", "Tres al día, después de las comidas. ¿Tiene alguna alergia?", "Tre al giorno, dopo i pasti. Ha qualche allergia?"),
         ("Say no, you have no allergies.", "Verneinen Sie: keine Allergien.", "Dites non : vous n'avez pas d'allergies.", "Diga que no tiene alergias.", "Dite di no: non avete allergie.", "Скажите «нет»: аллергии у вас нет.", "Скажіть «ні»: алергії у вас немає."),
         ("No, I {do not have any;do not have;have no} allergies.", "Nein, ich habe keine {Allergien;Allergie}.", "Non, je n'ai pas d'{allergies;allergie}.", "No, no tengo {alergias;ninguna alergia;alergia}.", "No, non ho {allergie;nessuna allergia}.")),
        ("bed", ("Good. You must stay in bed.", "Gut. Sie müssen im Bett bleiben.", "Bien. Vous devez rester au lit.", "Bien. Tiene que quedarse en la cama.", "Bene. Deve restare a letto."),
         ("Ask if you can work.", "Fragen Sie, ob Sie arbeiten dürfen.", "Demandez si vous pouvez travailler.", "Pregunte si puede trabajar.", "Chiedete se potete lavorare.", "Спросите, можно ли вам работать.", "Спитайте, чи можна вам працювати."),
         ("Can I {work;go to work}?", "{Kann;Darf} ich arbeiten{; gehen}?", "{Je peux;Est-ce que je peux;Puis-je} {travailler;aller au travail}?", "¿Puedo {trabajar;ir a trabajar;ir al trabajo}?", "Posso {lavorare;andare al lavoro}?")),
        ("tree", ("No, not before Friday. Get well soon!", "Nein, nicht vor Freitag. Gute Besserung!", "Non, pas avant vendredi. Bon rétablissement!", "No, no antes del viernes. ¡Que se mejore!", "No, non prima di venerdì. Buona guarigione!"),
         ("Thank the doctor and say goodbye.", "Bedanken und verabschieden Sie sich.", "Remerciez et dites au revoir.", "Dé las gracias y despídase.", "Ringraziate e salutate.", "Поблагодарите врача и попрощайтесь.", "Подякуйте лікарю й попрощайтеся."), _BYE),
    ],
    "post": [
        ("bag", ("Good afternoon. Can I help you?", "Guten Tag. Kann ich Ihnen helfen?", "Bonjour. Je peux vous aider?", "Buenas tardes. ¿Puedo ayudarle?", "Buongiorno. Posso aiutarLa?"),
         ("Say hello. You want to send a parcel to Ukraine.", "Grüßen Sie: ein Paket in die Ukraine schicken.", "Saluez : vous voulez envoyer un colis en Ukraine.", "Salude: quiere enviar un paquete a Ucrania.", "Salutate: volete spedire un pacco in Ucraina.",
          "Поздоровайтесь: вы хотите отправить посылку в Украину.", "Привітайтеся: ви хочете надіслати посилку в Україну."),
         ("{Hello;Good afternoon;Hi}. I {want;would like} to send {a;this} parcel to Ukraine.", "{Guten Tag;Hallo}. Ich möchte {ein;dieses} Paket in die Ukraine {schicken;senden}.", "Bonjour. Je {voudrais;veux} envoyer {un;ce} colis en Ukraine.", "{Buenas tardes;Hola;Buenos días}. {Quiero;Quisiera} {enviar;mandar} {un;este} paquete a Ucrania.",
          "{Buongiorno;Salve}. {Vorrei;Voglio} {spedire;mandare} {un;questo} pacco in Ucraina.")),
        ("paper", ("What is in the parcel?", "Was ist in dem Paket?", "Qu'est-ce qu'il y a dans le colis?", "¿Qué hay en el paquete?", "Che cosa c'è nel pacco?"),
         ("Say: two books and a letter.", "Sagen Sie: zwei Bücher und ein Brief.", "Dites : deux livres et une lettre.", "Diga: dos libros y una carta.", "Dite: due libri e una lettera.", "Скажите: две книги и письмо.", "Скажіть: дві книжки й лист."),
         ("{;There are }two books and a letter.", "{;Da sind }zwei Bücher und ein Brief.", "{;Il y a }deux livres et une lettre.", "{;Hay }dos libros y una carta.", "{;Ci sono }due libri e una lettera.")),
        ("coin", ("Two kilos. That is fourteen euros.", "Zwei Kilo. Das macht vierzehn Euro.", "Deux kilos. Ça fait quatorze euros.", "Dos kilos. Son catorce euros.", "Due chili. Sono quattordici euro."),
         ("Ask how long it takes.", "Fragen Sie, wie lange es dauert.", "Demandez combien de temps cela prend.", "Pregunte cuánto tarda.", "Chiedete quanto tempo ci vuole.", "Спросите, сколько дней это займёт.", "Спитайте, скільки днів це триватиме."),
         ("How {long;many days} does it take?", "{Wie lange;Wie viele Tage} dauert {es;das}?", "{Ça prend combien de temps;Combien de temps faut-il;Il faut combien de temps;Combien de temps est-ce que ça prend;Il faut combien de jours}?", "¿{Cuánto tarda;Cuánto tiempo tarda;Cuántos días tarda}?", "{Quanto tempo ci vuole;Quanto ci vuole;Quanti giorni ci vogliono}?")),
        ("paper", ("About a week. Anything else?", "Etwa eine Woche. Noch etwas?", "Environ une semaine. Autre chose?", "Una semana más o menos. ¿Algo más?", "Circa una settimana. Altro?"),
         ("Say yes and ask for five stamps.", "Sagen Sie ja und bitten Sie um fünf Briefmarken.", "Dites oui et demandez cinq timbres.", "Diga que sí y pida cinco sellos.", "Dite di sì e chiedete cinque francobolli.", "Скажите «да» и попросите пять марок.", "Скажіть «так» і попросіть п'ять марок."),
         ("Yes, {five stamps;I would like five stamps}, please.", "Ja, {fünf Briefmarken, bitte;ich möchte bitte fünf Briefmarken;ich möchte fünf Briefmarken;bitte fünf Briefmarken}.", "Oui, {cinq timbres;je voudrais cinq timbres}, s'il vous plaît.", "Sí, {cinco sellos;quiero cinco sellos;quisiera cinco sellos;cinco estampillas}, por favor.",
          "Sì, {cinque francobolli;vorrei cinque francobolli}, per favore.")),
        ("paper", ("Here you are. Please write your address here.", "Bitte schön. Schreiben Sie bitte hier Ihre Adresse.", "Voilà. Écrivez votre adresse ici, s'il vous plaît.", "Aquí tiene. Escriba aquí su dirección, por favor.", "Ecco. Scriva qui il Suo indirizzo, per favore."),
         ("You have no pen. Ask for one.", "Sie haben keinen Stift. Fragen Sie danach.", "Vous n'avez pas de stylo. Demandez-en un.", "No tiene bolígrafo. Pida uno.", "Non avete una penna. Chiedetene una.", "У вас нет ручки. Спросите, есть ли она.", "У вас немає ручки. Спитайте, чи вона є."),
         ("{Do you have a pen;Have you got a pen;Can I have a pen}{;, please}?", "Haben Sie {;bitte }einen {Stift;Kugelschreiber;Kuli}?", "{Vous avez;Avez-vous;Est-ce que vous avez} un stylo{;, s'il vous plaît}?", "¿{Tiene;Me da} un {bolígrafo;boli}{;, por favor}?", "{Ha;Avete;Mi dà} una penna{;, per favore}?")),
        ("coin", ("Of course. Twenty euros, please.", "Natürlich. Zwanzig Euro, bitte.", "Bien sûr. Vingt euros, s'il vous plaît.", "Claro. Veinte euros, por favor.", "Certo. Venti euro, per favore."),
         ("Give the money and say goodbye.", "Geben Sie das Geld und verabschieden Sie sich.", "Donnez l'argent et dites au revoir.", "Dé el dinero y despídase.", "Date i soldi e salutate.", "Отдайте деньги и попрощайтесь.", "Віддайте гроші й попрощайтеся."),
         ("{Here you are;Here are twenty euros;Here is the money}. {Goodbye;Bye}.", "{Bitte schön;Bitte;Hier, bitte;Hier sind zwanzig Euro}. {Auf Wiedersehen;Tschüss}.", "{Voilà;Voici vingt euros;Voilà vingt euros}. Au revoir.", "{Aquí tiene;Aquí tiene veinte euros;Tenga}. {Adiós;Hasta luego}.",
          "{Ecco;Ecco a Lei;Ecco venti euro;Prego}. {Arrivederci;ArrivederLa}.")),
    ],
}

#: Слушание: (что появится, что звучит, вопрос, три ответа — верный первым).
LISTEN = [
    ("doctor", ("Hello, this is the doctor's office. The doctor is ill on Monday. Please come on Wednesday at nine.", "Guten Tag, hier ist die Arztpraxis. Am Montag ist der Arzt krank. Bitte kommen Sie am Mittwoch um neun Uhr.", "Bonjour, ici le cabinet médical. Lundi, le médecin est malade. Venez mercredi à neuf heures, s'il vous plaît.",
                "Buenos días, es la consulta del médico. El lunes el médico está enfermo. Venga el miércoles a las nueve, por favor.", "Buongiorno, è lo studio medico. Lunedì il medico è malato. Venga mercoledì alle nove, per favore."),
     ("When is the appointment now?", "Wann ist jetzt der Termin?", "Quand est le rendez-vous maintenant ?", "¿Cuándo es ahora la cita?", "Quando è adesso l'appuntamento?", "Когда теперь приём?", "Коли тепер прийом?"),
     (("Wednesday, 9:00", "Mittwoch, 9 Uhr", "mercredi, 9 h", "miércoles, 9:00", "mercoledì, 9:00", "среда, 9:00", "середа, 9:00"), ("Monday, 9:00", "Montag, 9 Uhr", "lundi, 9 h", "lunes, 9:00", "lunedì, 9:00", "понедельник, 9:00", "понеділок, 9:00"),
      ("Wednesday, 10:00", "Mittwoch, 10 Uhr", "mercredi, 10 h", "miércoles, 10:00", "mercoledì, 10:00", "среда, 10:00", "середа, 10:00"))),
    ("paper", ("Take one tablet in the morning and one in the evening. Not at lunchtime.", "Nehmen Sie eine Tablette am Morgen und eine am Abend. Nicht am Mittag.", "Prenez un comprimé le matin et un le soir. Pas à midi.", "Tome una pastilla por la mañana y otra por la noche. A mediodía, no.", "Prenda una compressa la mattina e una la sera. Non a pranzo."),
     ("When do you take the tablets?", "Wann nimmt man die Tabletten?", "Quand prend-on les comprimés ?", "¿Cuándo se toman las pastillas?", "Quando si prendono le compresse?", "Когда принимать таблетки?", "Коли приймати таблетки?"),
     (("morning and evening", "morgens und abends", "le matin et le soir", "por la mañana y por la noche", "la mattina e la sera", "утром и вечером", "вранці та ввечері"), ("only in the morning", "nur morgens", "seulement le matin", "solo por la mañana", "solo la mattina", "только утром", "лише вранці"),
      ("morning, noon and evening", "morgens, mittags und abends", "le matin, à midi et le soir", "por la mañana, a mediodía y por la noche", "la mattina, a pranzo e la sera", "утром, днём и вечером", "вранці, вдень і ввечері"))),
    ("man", ("Does your head hurt? — No, my head is fine. My back hurts. I work too much.", "Tut Ihnen der Kopf weh? — Nein, der Kopf ist in Ordnung. Mein Rücken tut weh. Ich arbeite zu viel.", "Vous avez mal à la tête? — Non, la tête, ça va. J'ai mal au dos. Je travaille trop.",
             "¿Le duele la cabeza? — No, la cabeza está bien. Me duele la espalda. Trabajo demasiado.", "Le fa male la testa? — No, la testa sta bene. Mi fa male la schiena. Lavoro troppo."),
     ("What hurts?", "Was tut weh?", "Où a-t-il mal ?", "¿Qué le duele?", "Che cosa gli fa male?", "Что у него болит?", "Що в нього болить?"),
     (("his back", "der Rücken", "le dos", "la espalda", "la schiena", "спина", "спина"), ("his head", "der Kopf", "la tête", "la cabeza", "la testa", "голова", "голова"), ("his hand", "die Hand", "la main", "la mano", "la mano", "рука", "рука"))),
    ("shop", ("Dear customers! On Saturday our pharmacy is open until two in the afternoon. On Sunday we are closed.", "Liebe Kunden! Am Samstag ist unsere Apotheke bis zwei Uhr nachmittags geöffnet. Am Sonntag ist geschlossen.", "Chers clients! Samedi, notre pharmacie est ouverte jusqu'à deux heures de l'après-midi. Dimanche, elle est fermée.",
              "Estimados clientes: el sábado nuestra farmacia está abierta hasta las dos de la tarde. El domingo está cerrada.", "Gentili clienti! Sabato la nostra farmacia è aperta fino alle due del pomeriggio. Domenica è chiusa."),
     ("Until when is the pharmacy open on Saturday?", "Bis wann ist die Apotheke am Samstag geöffnet?", "Jusqu'à quelle heure la pharmacie est-elle ouverte samedi ?", "¿Hasta qué hora abre la farmacia el sábado?", "Fino a che ora è aperta la farmacia sabato?", "До какого часа аптека работает в субботу?", "До котрої години аптека працює в суботу?"),
     ("14:00", "12:00", "20:00")),
    ("bath", ("Our shower does not work. Can you come today? — Not today. Tomorrow at four.", "Unsere Dusche funktioniert nicht. Können Sie heute kommen? — Heute nicht. Morgen um vier.", "Notre douche ne marche pas. Vous pouvez venir aujourd'hui? — Pas aujourd'hui. Demain à quatre heures.",
              "Nuestra ducha no funciona. ¿Puede venir hoy? — Hoy no. Mañana a las cuatro.", "La nostra doccia non funziona. Può venire oggi? — Oggi no. Domani alle quattro."),
     ("When is he coming?", "Wann kommt er?", "Quand vient-il ?", "¿Cuándo viene?", "Quando viene?", "Когда придёт мастер?", "Коли прийде майстер?"),
     (("tomorrow at four", "morgen um vier", "demain à quatre heures", "mañana a las cuatro", "domani alle quattro", "завтра в четыре", "завтра о четвертій"), ("today at four", "heute um vier", "aujourd'hui à quatre heures", "hoy a las cuatro", "oggi alle quattro", "сегодня в четыре", "сьогодні о четвертій"),
      ("tomorrow at five", "morgen um fünf", "demain à cinq heures", "mañana a las cinco", "domani alle cinque", "завтра в пять", "завтра о п'ятій"))),
    ("coin", ("How much is the letter to France? — Two euros. And the parcel? — Nine euros.", "Was kostet der Brief nach Frankreich? — Zwei Euro. Und das Paket? — Neun Euro.", "Combien coûte la lettre pour la France? — Deux euros. Et le colis? — Neuf euros.", "¿Cuánto cuesta la carta a Francia? — Dos euros. ¿Y el paquete? — Nueve euros.",
              "Quanto costa la lettera per la Francia? — Due euro. E il pacco? — Nove euro."),
     ("How much is the parcel?", "Was kostet das Paket?", "Combien coûte le colis ?", "¿Cuánto cuesta el paquete?", "Quanto costa il pacco?", "Сколько стоит посылка?", "Скільки коштує посилка?"),
     ("9 €", "2 €", "19 €")),
]

#: Чтение: текст и шесть утверждений (верно ли, что появится, утверждение).
READ = [
    (("DR WEBER, FAMILY DOCTOR. We are open from Monday to Friday from 8 to 12, and on Tuesday and Thursday also from 15 to 18. On Saturday and Sunday we are closed. Please call before your visit and bring your insurance card. In August the doctor is on holiday.",
      "DR. WEBER, HAUSARZT. Wir haben von Montag bis Freitag von 8 bis 12 Uhr geöffnet, am Dienstag und Donnerstag auch von 15 bis 18 Uhr. Am Samstag und Sonntag ist geschlossen. Bitte rufen Sie vorher an und bringen Sie Ihre Versicherungskarte mit. Im August hat der Arzt Urlaub.",
      "DOCTEUR WEBER, MÉDECIN DE FAMILLE. Le cabinet est ouvert du lundi au vendredi de 8 h à 12 h, et aussi le mardi et le jeudi de 15 h à 18 h. Le samedi et le dimanche, c'est fermé. Téléphonez avant de venir et apportez votre carte d'assurance. En août, le médecin est en vacances.",
      "DOCTOR WEBER, MÉDICO DE FAMILIA. Abrimos de lunes a viernes de 8 a 12, y los martes y jueves también de 15 a 18. Los sábados y domingos está cerrado. Llame antes de venir y traiga su tarjeta del seguro. En agosto el médico está de vacaciones.",
      "DOTTOR WEBER, MEDICO DI FAMIGLIA. Siamo aperti dal lunedì al venerdì dalle 8 alle 12, il martedì e il giovedì anche dalle 15 alle 18. Il sabato e la domenica è chiuso. Telefoni prima di venire e porti la tessera sanitaria. In agosto il medico è in vacanza."),
     [(True, "clock", ("You can come on Tuesday at 16", "Man kann am Dienstag um 16 Uhr kommen", "On peut venir mardi à 16 heures", "Se puede venir el martes a las 16", "Si può venire martedì alle 16")),
      (False, "door", ("It is open on Saturday", "Am Samstag ist geöffnet", "C'est ouvert le samedi", "Está abierto el sábado", "È aperto il sabato")),
      (True, "phone", ("You must call first", "Man muss zuerst anrufen", "Il faut d'abord téléphoner", "Primero hay que llamar", "Prima bisogna telefonare")),
      (False, "paper", ("You do not need your insurance card", "Man braucht keine Versicherungskarte", "On n'a pas besoin de la carte d'assurance", "No hace falta la tarjeta del seguro", "La tessera sanitaria non serve")),
      (True, "sun", ("In August the doctor is on holiday", "Im August hat der Arzt Urlaub", "En août, le médecin est en vacances", "En agosto el médico está de vacaciones", "In agosto il medico è in vacanza")),
      (False, "doctor", ("It is closed on Monday", "Am Montag ist geschlossen", "C'est fermé le lundi", "Está cerrado el lunes", "È chiuso il lunedì"))]),
    (("Hi Sam! I cannot come today, I am ill. I have a temperature and my throat hurts. I am in bed and I drink a lot of tea. Tomorrow at nine I am going to the doctor. Can you buy bread, milk and lemons for me? I have tablets at home. Thank you! Julia",
      "Hallo Sam! Ich kann heute nicht kommen, ich bin krank. Ich habe Fieber und mein Hals tut weh. Ich liege im Bett und trinke viel Tee. Morgen um neun gehe ich zum Arzt. Kannst du für mich Brot, Milch und Zitronen kaufen? Tabletten habe ich zu Hause. Danke! Julia",
      "Salut Sam! Je ne peux pas venir aujourd'hui, je suis malade. J'ai de la fièvre et j'ai mal à la gorge. Je suis au lit et je bois beaucoup de thé. Demain à neuf heures, je vais chez le médecin. Tu peux acheter du pain, du lait et des citrons pour moi? J'ai des comprimés à la maison. Merci! Julia",
      "¡Hola, Sam! Hoy no puedo ir, estoy enferma. Tengo fiebre y me duele la garganta. Estoy en la cama y bebo mucho té. Mañana a las nueve voy al médico. ¿Puedes comprarme pan, leche y limones? Tengo pastillas en casa. ¡Gracias! Julia",
      "Ciao Sam! Oggi non posso venire, sono malata. Ho la febbre e mi fa male la gola. Sono a letto e bevo molto tè. Domani alle nove vado dal medico. Mi puoi comprare pane, latte e limoni? Le compresse le ho a casa. Grazie! Julia"),
     [(True, "woman", ("Julia is ill", "Julia ist krank", "Julia est malade", "Julia está enferma", "Julia è malata")),
      (False, "woman", ("Her back hurts", "Ihr Rücken tut weh", "Elle a mal au dos", "Le duele la espalda", "Le fa male la schiena")),
      (True, "cup", ("She drinks a lot of tea", "Sie trinkt viel Tee", "Elle boit beaucoup de thé", "Bebe mucho té", "Beve molto tè")),
      (False, "doctor", ("She is going to the doctor today", "Sie geht heute zum Arzt", "Elle va chez le médecin aujourd'hui", "Hoy va al médico", "Oggi va dal medico")),
      (True, "bag", ("Sam must buy lemons", "Sam soll Zitronen kaufen", "Sam doit acheter des citrons", "Sam tiene que comprar limones", "Sam deve comprare i limoni")),
      (False, "paper", ("Julia has no tablets", "Julia hat keine Tabletten", "Julia n'a pas de comprimés", "Julia no tiene pastillas", "Julia non ha compresse"))]),
]

#: Второй рассказ: пункт и что должно прозвучать (обозначения — planet_exam.covered).
STORY = (
    (("What you eat and drink to stay healthy", "Was Sie essen und trinken", "Ce que vous mangez et buvez", "Qué come y bebe", "Che cosa mangiate e bevete", "Что вы едите и пьёте", "Що ви їсте та п'єте"),
     ("eat;drink", "esse;trinke", "mange;bois", "como;bebo;tomo", "mangio;bevo")),
    (("What sport you do or how you move", "Welchen Sport Sie machen", "Quel sport vous faites", "Qué deporte hace", "Che sport fate", "Каким спортом занимаетесь или сколько ходите", "Яким спортом займаєтеся або скільки ходите"),
     ("sport;walk;run;swim;football;bike;tennis;yoga", "sport;laufe;schwimme;spazieren;gehe;fussball;fahrrad;tennis;yoga", "sport;marche;cours;nage;football;velo;tennis;yoga", "deporte;camino;corro;nado;futbol;bicicleta;tenis;yoga;paseo", "sport;cammino;corro;nuoto;calcio;bicicletta;tennis;yoga")),
    (("How long you sleep", "Wie lange Sie schlafen", "Combien de temps vous dormez", "Cuánto duerme", "Quanto dormite", "Сколько вы спите", "Скільки ви спите"), ("sleep", "schlafe", "dors", "duermo", "dormo")),
    (("What you do not do", "Was Sie nicht machen", "Ce que vous ne faites pas", "Qué no hace", "Che cosa non fate", "Чего вы не делаете", "Чого ви не робите"), ("not;never;don t", "nicht;kein;keinen;keine;nie", "ne;n", "no;nunca", "non;mai")),
    (("What you do when you are ill", "Was Sie machen, wenn Sie krank sind", "Ce que vous faites quand vous êtes malade", "Qué hace cuando está enfermo", "Che cosa fate quando siete malati", "Что вы делаете, когда болеете", "Що ви робите, коли хворієте"),
     ("ill;sick;doctor", "krank;arzt", "malade;medecin", "enfermo;enferma;medico", "malato;malata;medico")),
)
LETTER = (
    (("Greet your teacher", "Begrüßen Sie Ihre Lehrerin", "Saluez votre professeure", "Salude a su profesora", "Salutate la vostra insegnante", "Поздоровайтесь с учительницей", "Привітайтеся з учителькою"),
     ("hi;hello;dear;good morning", "hallo;liebe;guten tag;guten morgen", "bonjour;chere;salut", "hola;querida;buenos dias;estimada", "ciao;cara;buongiorno;salve")),
    (("Say you cannot come", "Schreiben Sie, dass Sie nicht kommen können", "Dites que vous ne pouvez pas venir", "Diga que no puede ir", "Dite che non potete venire", "Напишите, что не можете прийти", "Напишіть, що не можете прийти"),
     ("cannot;can t;can not;not coming", "nicht+kommen;nicht+komme", "peux pas;viens pas", "no puedo;no voy", "non posso;non vengo")),
    (("Say why: what hurts", "Schreiben Sie, warum: was wehtut", "Dites pourquoi : où vous avez mal", "Diga por qué: qué le duele", "Dite perché: che cosa vi fa male", "Объясните почему: что болит", "Поясніть чому: що болить"),
     ("ill;sick;hurts;headache;temperature;fever;toothache", "krank;weh;fieber;kopfschmerzen;zahnschmerzen;halsschmerzen", "malade;mal;fievre", "enfermo;enferma;duele;fiebre;dolor", "malato;malata;male;febbre")),
    (("Say when you are coming back", "Schreiben Sie, wann Sie wiederkommen", "Dites quand vous revenez", "Diga cuándo vuelve", "Dite quando tornate", "Напишите, когда вернётесь", "Напишіть, коли повернетеся"),
     ("tomorrow;monday;tuesday;wednesday;thursday;friday;week", "morgen;montag;dienstag;mittwoch;donnerstag;freitag;woche", "demain;lundi;mardi;mercredi;jeudi;vendredi;semaine", "manana;lunes;martes;miercoles;jueves;viernes;semana", "domani;lunedi;martedi;mercoledi;giovedi;venerdi;settimana")),
    (("Ask about the homework", "Fragen Sie nach den Hausaufgaben", "Demandez les devoirs", "Pregunte por los deberes", "Chiedete dei compiti", "Спросите о домашнем задании", "Спитайте про домашнє завдання"),
     ("?+homework;?+exercise;?+exercises;?+do", "?+hausaufgaben;?+hausaufgabe;?+machen;?+ubung", "?+devoirs;?+exercice;?+exercices;?+faire", "?+deberes;?+tarea;?+ejercicios;?+hacer", "?+compiti;?+esercizi;?+esercizio;?+fare")),
    (("Thank her and say goodbye", "Bedanken und verabschieden Sie sich", "Remerciez et dites au revoir", "Dé las gracias y despídase", "Ringraziate e salutate", "Поблагодарите и попрощайтесь", "Подякуйте й попрощайтеся"),
     ("thank;thanks;bye;goodbye;best wishes", "danke;grusse;wiedersehen;bis bald", "merci;au revoir;a bientot", "gracias;adios;saludos;hasta", "grazie;arrivederci;saluti;a presto")),
)
#: Образцы: по ним тесты проверяют, что хорошему ответу хватает слов и пунктов.
SAMPLE = {
    "story": ("I eat a lot of fruit and I drink water. Every morning I walk in the park. I sleep eight hours. I do not drink much coffee. When I am ill, I stay in bed and call the doctor.",
              "Ich esse viel Obst und trinke Wasser. Jeden Morgen gehe ich im Park spazieren. Ich schlafe acht Stunden. Ich trinke nicht viel Kaffee. Wenn ich krank bin, bleibe ich im Bett und rufe den Arzt an.",
              "Je mange beaucoup de fruits et je bois de l'eau. Chaque matin, je marche dans le parc. Je dors huit heures. Je ne bois pas beaucoup de café. Quand je suis malade, je reste au lit.",
              "Como mucha fruta y bebo agua. Cada mañana camino por el parque. Duermo ocho horas. No tomo mucho café. Cuando estoy enfermo, me quedo en la cama y llamo al médico.",
              "Mangio molta frutta e bevo acqua. Ogni mattina cammino nel parco. Dormo otto ore. Non bevo molto caffè. Quando sono malato, resto a letto e chiamo il medico di famiglia."),
    "letter": ("Dear Margaret, I cannot come to the lesson today. I am ill: I have a temperature and my head hurts. I am coming back on Monday. What homework do I have to do? Thank you very much. Best wishes, Anna",
               "Liebe Margaret, ich kann heute nicht zum Unterricht kommen. Ich bin krank: Ich habe Fieber und mein Kopf tut weh. Am Montag komme ich wieder. Welche Hausaufgaben muss ich machen? Vielen Dank und liebe Grüße, Anna",
               "Chère Margaret, je ne peux pas venir au cours aujourd'hui. Je suis malade : j'ai de la fièvre et j'ai mal à la tête. Je reviens lundi. Quels devoirs est-ce que je dois faire? Merci beaucoup et à bientôt, Anna",
               "Hola, Margaret: Hoy no puedo ir a clase. Estoy enferma: tengo fiebre y me duele la cabeza. Vuelvo el lunes por la mañana. ¿Qué deberes tengo que hacer en casa? Muchas gracias y saludos, Anna",
               "Cara Margaret, oggi non posso venire a lezione. Sono malata: ho la febbre e mi fa male la testa. Torno lunedì mattina. Quali compiti devo fare a casa? Grazie mille e a presto, Anna"),
}

FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "symptom": ("What hurts?", "Was tut weh?", "Où avez-vous mal?", "¿Qué le duele?", "Che cosa Le fa male?"),
    "allergic": ("Allergies", "Allergien", "Allergies", "Alergias", "Allergie"), "day": ("Day of visit", "Tag des Termins", "Jour du rendez-vous", "Día de la cita", "Giorno della visita"),
    "insurance": ("Insurance number", "Versicherungsnummer", "Numéro d'assurance", "Número de seguro", "Numero di assicurazione"),
}

#: Задания рассказов и письма на языке интерфейса.
PROMPT = {
    "self": ("You are at the doctor's. Say how you feel, using the card.", "Sie sind beim Arzt. Erzählen Sie nach der Karte, was Ihnen fehlt.", "Vous êtes chez le médecin. Parlez de votre santé d'après la carte.", "Está en el médico. Explique qué le pasa según la tarjeta.", "Siete dal medico. Spiegate come state secondo la scheda.",
             "Вы у врача. Расскажите по карточке, что с вами.", "Ви в лікаря. Розкажіть за карткою, що з вами."),
    "story": ("Say what you do for your health.", "Erzählen Sie, was Sie für Ihre Gesundheit tun.", "Dites ce que vous faites pour votre santé.", "Cuente qué hace por su salud.", "Raccontate che cosa fate per la vostra salute.",
              "Расскажите, что вы делаете для здоровья.", "Розкажіть, що ви робите для здоров'я."),
    "letter": ("You are ill. Write to your teacher Margaret.", "Sie sind krank. Schreiben Sie Ihrer Lehrerin Margaret.", "Vous êtes malade. Écrivez à votre professeure Margaret.", "Está enfermo. Escriba a su profesora Margaret.", "Siete malati. Scrivete all'insegnante Margaret.",
               "Вы заболели. Напишите учительнице Маргарет.", "Ви захворіли. Напишіть учительці Маргарет."),
}
