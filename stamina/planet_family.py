"""Тема экзамена A1 «Человек и семья»: материал на пяти языках. Только данные, правила — planet_exam.py.

Строки: en | de | fr | es | it | ru | uk. {а;б} — равноправные варианты, первый показываем; пустой вариант
значит «можно опустить». Требования, по которым собрана тема, — docs/plans/planet_exam_campaign.md.
"""
from __future__ import annotations

LANGS = ("en", "de", "fr", "es", "it", "ru", "uk")


def _rows(text: str) -> list[dict]:
    """Строка таблицы: что появится на площадке, затем фраза на каждом языке."""
    out = []
    for line in text.strip().splitlines():
        thing, *cells = (c.strip() for c in line.split("|"))
        assert len(cells) == len(LANGS), line
        out.append({"thing": thing, **dict(zip(LANGS, cells))})
    return out


#: Вылет 1. Слова темы в приказах.
WORDS = _rows("""
woman|Help my mother.|Hilf meiner Mutter.|Aide ma mère.|Ayuda a mi madre.|Aiuta mia madre.|Помоги моей маме.|Допоможи моїй мамі.
man|Bring my father home.|Bring meinen Vater nach Hause.|{Ramène;Amène} mon père à la maison.|{Lleva;Trae} a mi padre a casa.|{Porta;Riporta} mio padre a casa.|Привези моего отца домой.|Привези мого батька додому.
boy|Wait for my brother.|Warte auf meinen Bruder.|Attends mon frère.|Espera a mi hermano.|Aspetta mio fratello.|Подожди моего брата.|Почекай на мого брата.
house|Build a house for my sister.|{Baue;Bau} ein Haus für meine Schwester.|Construis une maison pour ma sœur.|Construye una casa para mi hermana.|Costruisci una casa per mia sorella.|Построй дом для моей сестры.|Побудуй будинок для моєї сестри.
granny|{Bring my grandmother a chair;Bring a chair to my grandmother;Bring a chair for my grandmother}.|{Bring meiner Großmutter einen Stuhl;Bring meiner Oma einen Stuhl}.|Apporte une chaise à ma grand-mère.|{Trae;Tráele;Lleva;Llévale} una silla a mi abuela.|Porta una sedia a mia nonna.|Принеси моей бабушке стул.|Принеси моїй бабусі стілець.
grandpa|{Show my grandfather the garden;Show the garden to my grandfather}.|{Zeig meinem Großvater den Garten;Zeig meinem Opa den Garten}.|Montre le jardin à mon grand-père.|{Muestra;Muéstrale;Enseña;Enséñale} el jardín a mi abuelo.|Mostra il giardino a mio nonno.|Покажи моему дедушке сад.|Покажи моєму дідусеві сад.
baby|Make a small bed for the baby.|Mach ein kleines Bett für das Baby.|Fais un petit lit pour le bébé.|Haz una cama pequeña para el bebé.|Fai un {letto piccolo;piccolo letto} per il bambino.|Сделай маленькую кровать для малыша.|Зроби маленьке ліжко для малюка.
girl|Take the children to {school;the school}.|Bring die Kinder {zur Schule;in die Schule}.|{Emmène;Amène} les enfants à l'école.|Lleva a los niños {al colegio;a la escuela}.|{Porta;Accompagna} i bambini a scuola.|Отвези детей в школу.|Відвези дітей до школи.
doctor|{Call the doctor, please;Please call the doctor}.|{Ruf bitte den Arzt;Rufe bitte den Arzt;Ruf bitte den Arzt an}.|Appelle le {médecin;docteur}, s'il te plaît.|Llama al {médico;doctor}, por favor.|Chiama il {medico;dottore}, per favore.|Позови врача, пожалуйста.|Поклич лікаря, будь ласка.
woman|Ask my wife.|{Frag;Frage} meine Frau.|Demande à ma femme.|Pregunta a mi {mujer;esposa}.|{Chiedi;Domanda} a mia moglie.|Спроси мою жену.|Спитай мою дружину.
man|Help my husband.|Hilf meinem Mann.|Aide mon mari.|Ayuda a mi {marido;esposo}.|Aiuta mio marito.|Помоги моему мужу.|Допоможи моєму чоловікові.
boy|Wait for our friends.|Warte auf unsere Freunde.|Attends nos amis.|Espera a nuestros amigos.|Aspetta i nostri amici.|Подожди наших друзей.|Почекай на наших друзів.
""")

#: Вылет 2. Правило темы: «мой», «у меня есть», «быть», отрицание, «хочет».
RULE = _rows("""
woman|This is my mother.|Das ist meine Mutter.|C'est ma mère.|{Esta;Ella} es mi madre.|{Questa;Lei} è mia madre.|Это моя мама.|Це моя мама.
doctor|My father is a doctor.|Mein Vater ist Arzt.|Mon père est {médecin;docteur}.|Mi padre es {médico;doctor}.|Mio padre {è medico;è un medico;fa il medico}.|Мой отец — врач.|Мій батько — лікар.
boy|I have two brothers.|Ich habe zwei Brüder.|J'ai deux frères.|{;Yo} tengo dos hermanos.|{;Io} ho due fratelli.|У меня два брата.|У мене два брати.
girl|She has {a;one} daughter.|Sie hat eine Tochter.|Elle a une fille.|{;Ella} tiene una hija.|{;Lei} ha una figlia.|У неё одна дочь.|У неї одна донька.
baby|Their son is three{ years old;}.|Ihr Sohn ist drei{ Jahre alt;}.|Leur fils a trois ans.|Su hijo tiene tres años.|{Il loro;Loro} figlio ha tre anni.|Их сыну три года.|Їхньому синові три роки.
man|He is not married.|Er ist nicht verheiratet.|Il n'est pas marié.|{;Él} no está casado.|{;Lui} non è sposato.|Он не женат.|Він не одружений.
woman|I do not have {any ;}children.|Ich habe keine Kinder.|Je n'ai pas d'enfants.|{;Yo} no tengo hijos.|{;Io} non ho {figli;bambini}.|У меня нет детей.|У мене немає дітей.
house|Our family is big.|Unsere Familie ist groß.|Notre famille est grande.|Nuestra familia es grande.|La nostra famiglia è {grande;numerosa}.|Наша семья большая.|Наша родина велика.
granny|My grandmother lives with us.|Meine {Großmutter;Oma} {wohnt;lebt} bei uns.|Ma grand-mère {habite;vit} avec nous.|Mi abuela vive con nosotros.|{Mia;La mia} nonna {vive;abita} con noi.|Моя бабушка живёт с нами.|Моя бабуся живе з нами.
girl|{Her name is;She is called} Anna.|{Sie heißt;Ihr Name ist} Anna.|{Elle s'appelle;Son nom est} Anna.|{Se llama;Ella se llama;Su nombre es} Anna.|{Si chiama;Lei si chiama;Il suo nome è} Anna.|Её зовут Анна.|Її звати Анна.
man|{We are;We come} from Ukraine.|Wir {kommen;sind} aus der Ukraine.|Nous {venons;sommes} d'Ukraine.|{;Nosotros} somos de Ucrania.|{;Noi} veniamo dall'Ucraina.|Мы из Украины.|Ми з України.
teacher|My sister wants to {be;become} a teacher.|Meine Schwester {will;möchte} Lehrerin werden.|Ma sœur veut {être;devenir} {professeure;professeur;enseignante}.|Mi hermana quiere ser {profesora;maestra}.|Mia sorella vuole {fare l'insegnante;diventare insegnante;essere insegnante}.|Моя сестра хочет стать учительницей.|Моя сестра хоче стати вчителькою.
""")

#: Вылет 3. Карточки: по ним пилот отвечает на вопросы, как на экзамене по ролевой карточке.
CARDS = {
    "anna": {
        "who": "woman", "name": "Anna", "age": 28, "phone": "4729",
        "age_words": ("twenty eight", "achtundzwanzig", "vingt-huit", "veintiocho", "ventotto"),
        "from": ("Ukraine", "der Ukraine", "d'Ukraine", "Ucrania", "dall'Ucraina", "Украина", "Україна"),
        "city": ("Madrid", "Madrid", "Madrid", "Madrid", "Madrid", "Мадрид", "Мадрид"),
        "job": ("a teacher", "Lehrerin", "{professeure;professeur;enseignante}", "{profesora;maestra}", "insegnante", "учительница", "вчителька"),
        "family": ("{Yes, ;}I have {a;one} brother and {a;one} sister", "{Ja, ;}ich habe einen Bruder und eine Schwester",
                   "{Oui, ;}j'ai un frère et une sœur", "{Sí, ;}tengo un hermano y una hermana", "{Sì, ;}ho un fratello e una sorella",
                   "брат и сестра", "брат і сестра"),
        "like": ("I like {reading;to read}", "Ich lese {gern;gerne}", "J'aime {lire;la lecture}", "Me gusta leer", "Mi piace leggere",
                 "читать", "читати"),
        "kin": 0,
    },
    "martin": {
        "who": "man", "name": "Martin", "age": 35, "phone": "6381",
        "age_words": ("thirty five", "fünfunddreißig", "trente-cinq", "treinta y cinco", "trentacinque"),
        "from": ("Poland", "Polen", "de Pologne", "Polonia", "dalla Polonia", "Польша", "Польща"),
        "city": ("Berlin", "Berlin", "Berlin", "Berlín", "Berlino", "Берлин", "Берлін"),
        "job": ("a doctor", "Arzt", "{médecin;docteur}", "{médico;doctor}", "{medico;dottore}", "врач", "лікар"),
        "family": ("{Yes, ;}I have two children", "{Ja, ;}ich habe zwei Kinder", "{Oui, ;}j'ai deux enfants",
                   "{Sí, ;}tengo dos {hijos;niños}", "{Sì, ;}ho due {figli;bambini}", "двое детей", "двоє дітей"),
        "like": ("I like {cooking;to cook}", "Ich koche {gern;gerne}", "J'aime {cuisiner;faire la cuisine}", "Me gusta cocinar",
                 "Mi piace cucinare", "готовить", "готувати"),
        "kin": 1,
    },
}

#: Как отвечают: {x} подставит правило.
SAY = {
    "name": ("{My name is;I am} <name>", "{Ich heiße;Mein Name ist;Ich bin} <name>", "{Je m'appelle;Mon nom est;Je suis} <name>",
             "{Me llamo;Mi nombre es;Soy} <name>", "{Mi chiamo;Il mio nome è;Sono} <name>"),
    "age": ("I am <age>{ years old;}", "Ich bin <age>{ Jahre alt;}", "J'ai <age> ans", "Tengo <age>{ años;}", "Ho <age> anni"),
    "from": ("{I am from;I come from} <from>", "Ich {komme;bin} aus <from>", "Je viens <from>", "{Soy;Vengo} de <from>", "Vengo <from>"),
    "city": ("I live in <city>", "Ich {wohne;lebe} in <city>", "{J'habite;Je vis} à <city>", "{;Yo} vivo en <city>", "{Abito;Vivo} a <city>"),
    "job": ("I am <job>", "Ich bin <job>{; von Beruf}", "Je suis <job>", "Soy <job>", "{Sono;Faccio} {;un ;un';l'}<job>"),
    "family": ("<family>",) * 5,
    "like": ("<like>",) * 5,
    "phone": ("{My phone number is ;My number is ;It is ;}<phone>", "{Meine Telefonnummer ist ;Meine Nummer ist ;}<phone>",
              "{Mon numéro de téléphone est le ;Mon numéro est le ;C'est le ;}<phone>", "{Mi número de teléfono es el ;Mi número es el ;Es el ;}<phone>",
              "{Il mio numero di telefono è ;Il mio numero è ;È ;}<phone>"),
}

#: Вопрос экзаменатора. Для задания «спросите» годится и обращение на «ты».
QUESTIONS = {
    "name": ("{What is your name;Who are you}?", "{Wie heißen Sie;Wie ist Ihr Name;Wie heißt du}?", "{Comment vous appelez-vous;Vous vous appelez comment;Quel est votre nom;Comment tu t'appelles}?",
             "¿{Cómo se llama;Cómo se llama usted;Cómo te llamas;Cuál es su nombre}?", "{Come si chiama;Come ti chiami;Qual è il Suo nome}?"),
    "age": ("How old are you?", "{Wie alt sind Sie;Wie alt bist du}?", "{Quel âge avez-vous;Vous avez quel âge;Quel âge as-tu}?",
            "¿Cuántos años {tiene;tiene usted;tienes}?", "Quanti anni {ha;hai}?"),
    "from": ("Where {are you from;do you come from}?", "Woher {kommen Sie;kommst du;sind Sie}?", "{D'où venez-vous;Vous venez d'où;D'où êtes-vous;Tu viens d'où}?",
             "¿De dónde {es;es usted;eres}?", "{Di dov'è;Da dove viene;Di dove sei;Da dove vieni}?"),
    "city": ("Where do you live?", "Wo {wohnen Sie;leben Sie;wohnst du}?", "{Où habitez-vous;Vous habitez où;Où vivez-vous;Tu habites où}?",
             "¿Dónde {vive;vive usted;vives}?", "Dove {abita;vive;abiti;vivi}?"),
    "job": ("{What do you do;What is your job}?", "{Was sind Sie von Beruf;Was machen Sie beruflich;Was bist du von Beruf}?",
            "{Quelle est votre profession;Qu'est-ce que vous faites dans la vie;Quel est votre métier;Quel est votre travail}?",
            "¿{En qué trabaja;A qué se dedica;Cuál es su profesión;En qué trabajas}?", "{Che lavoro fa;Che lavoro fai;Qual è la Sua professione}?"),
    "family0": ("Do you have {any ;}brothers {or;and} sisters?", "{Haben Sie;Hast du} Geschwister?", "{Avez-vous;Vous avez;Est-ce que vous avez;Tu as} des frères et sœurs?",
                "¿{Tiene;Tiene usted;Tienes} hermanos?", "{Ha;Hai} {fratelli o sorelle;fratelli e sorelle;fratelli}?"),
    "family1": ("Do you have {any ;}children?", "{Haben Sie;Hast du} Kinder?", "{Avez-vous;Vous avez;Est-ce que vous avez;Tu as} des enfants?",
                "¿{Tiene;Tiene usted;Tienes} hijos?", "{Ha;Hai} {figli;bambini}?"),
    "like": ("What do you like {doing;to do}{; in your free time}?", "Was {machen Sie;machst du} {gern;gerne}{; in der Freizeit;in Ihrer Freizeit}?",
             "{Qu'est-ce que vous aimez faire;Vous aimez faire quoi;Qu'aimez-vous faire;Qu'est-ce que tu aimes faire}?",
             "¿Qué {le gusta;te gusta} hacer{; en su tiempo libre}?", "{Che cosa;Cosa;Che} {Le piace;ti piace} fare{; nel tempo libero}?"),
    "phone": ("What is your {phone number;telephone number;number}?", "{Wie ist Ihre Telefonnummer;Was ist Ihre Telefonnummer;Wie ist deine Telefonnummer}?",
              "{Quel est votre numéro de téléphone;Quel est ton numéro de téléphone}?", "¿Cuál es {su;tu} número de teléfono?",
              "Qual è il {Suo;tuo} numero{ di telefono;}?"),
    "spell": ("Can you spell your name?", "Können Sie Ihren Namen buchstabieren?", "Pouvez-vous épeler votre nom?",
              "¿Puede deletrear su nombre?", "Può dire il Suo nome lettera per lettera?"),
}

#: «Узнайте…» на языке интерфейса.
ASK = {
    "name": ("Ask for the person's name.", "Fragen Sie nach dem Namen.", "Demandez son nom.", "Pregunte cómo se llama.", "Chiedete come si chiama.",
             "Спросите, как зовут собеседника.", "Спитайте, як звати співрозмовника."),
    "age": ("Ask how old the person is.", "Fragen Sie nach dem Alter.", "Demandez son âge.", "Pregunte cuántos años tiene.", "Chiedete quanti anni ha.",
            "Спросите, сколько ему лет.", "Спитайте, скільки йому років."),
    "from": ("Ask where the person is from.", "Fragen Sie nach der Herkunft.", "Demandez d'où il vient.", "Pregunte de dónde es.", "Chiedete da dove viene.",
             "Спросите, откуда он.", "Спитайте, звідки він."),
    "city": ("Ask where the person lives.", "Fragen Sie nach dem Wohnort.", "Demandez où il habite.", "Pregunte dónde vive.", "Chiedete dove abita.",
             "Спросите, где он живёт.", "Спитайте, де він живе."),
    "job": ("Ask what the person's job is.", "Fragen Sie nach dem Beruf.", "Demandez sa profession.", "Pregunte en qué trabaja.", "Chiedete che lavoro fa.",
            "Спросите, кем он работает.", "Спитайте, ким він працює."),
    "family0": ("Ask about brothers and sisters.", "Fragen Sie nach Geschwistern.", "Demandez s'il a des frères et sœurs.", "Pregunte si tiene hermanos.",
                "Chiedete se ha fratelli o sorelle.", "Спросите, есть ли у него братья и сёстры.", "Спитайте, чи є в нього брати й сестри."),
    "family1": ("Ask about children.", "Fragen Sie nach Kindern.", "Demandez s'il a des enfants.", "Pregunte si tiene hijos.", "Chiedete se ha figli.",
                "Спросите, есть ли у него дети.", "Спитайте, чи є в нього діти."),
    "like": ("Ask what the person likes doing.", "Fragen Sie, was er gern macht.", "Demandez ce qu'il aime faire.", "Pregunte qué le gusta hacer.",
             "Chiedete che cosa gli piace fare.", "Спросите, что он любит делать.", "Спитайте, що він любить робити."),
    "phone": ("Ask for the phone number.", "Fragen Sie nach der Telefonnummer.", "Demandez son numéro de téléphone.", "Pregunte su número de teléfono.",
              "Chiedete il numero di telefono.", "Спросите номер телефона.", "Спитайте номер телефону."),
}

#: Вылет 4. Сценки: (что появится, реплика собеседника, что сделать, что сказать).
_BYE = ("{Thank you;Thank you very much;Thanks}. {Goodbye;Bye}.", "{Danke;Vielen Dank;Danke schön}. {Auf Wiedersehen;Tschüss}.", "Merci{; beaucoup}. Au revoir.",
        "{Gracias;Muchas gracias}. {Adiós;Hasta luego}.", "Grazie{; mille}. {Arrivederci;ArrivederLa}.")
_BYE_DO = ("Thank him and say goodbye.", "Bedanken und verabschieden Sie sich.", "Remerciez et dites au revoir.", "Dé las gracias y despídase.",
           "Ringraziate e salutate.", "Поблагодарите и попрощайтесь.", "Подякуйте й попрощайтеся.")
SCENES = {
    "meeting": [
        ("woman", ("Hello! Who are you?", "Guten Tag! Wer sind Sie?", "Bonjour! Qui êtes-vous?", "¡Buenos días! ¿Quién es usted?", "Buongiorno! Chi è Lei?"),
         ("Say hello and give your name: Anna.", "Grüßen Sie und nennen Sie Ihren Namen: Anna.", "Saluez et donnez votre nom : Anna.", "Salude y diga su nombre: Anna.",
          "Salutate e dite il vostro nome: Anna.", "Поздоровайтесь и назовите имя: Анна (Anna).", "Привітайтеся й назвіть ім'я: Анна (Anna)."),
         ("{Hello;Hi;Good morning;Good afternoon}. {My name is;I am} Anna.", "{Guten Tag;Guten Morgen;Hallo}. {Ich heiße;Mein Name ist;Ich bin} Anna.",
          "Bonjour. {Je m'appelle;Je suis;Mon nom est} Anna.", "{Buenos días;Hola;Buenas tardes}. {Me llamo;Soy;Mi nombre es} Anna.",
          "{Buongiorno;Salve;Ciao}. {Mi chiamo;Sono;Il mio nome è} Anna.")),
        ("man", ("I am Martin. Welcome!", "Ich bin Martin. Willkommen!", "Je suis Martin. Bienvenue!", "Soy Martin. ¡Bienvenida!", "Sono Martin. Benvenuta!"),
         ("Say you are pleased to meet him.", "Sagen Sie, dass es Sie freut.", "Dites que vous êtes enchantée.", "Diga que está encantada.", "Dite che è un piacere.",
          "Скажите, что вам приятно познакомиться.", "Скажіть, що вам приємно познайомитися."),
         ("{Nice;Pleased;Glad} to meet you.", "{Freut mich;Es freut mich;Angenehm;Sehr erfreut}.", "{Enchantée;Enchanté;Ravie de vous rencontrer;Ravi de vous rencontrer}.",
          "{Encantada;Encantado;Mucho gusto}.", "{Piacere;Piacere di conoscerLa;Molto lieta;Molto lieto}.")),
        ("man", ("And who is this?", "Und wer ist das?", "Et qui est-ce?", "¿Y quién es él?", "E lui chi è?"),
         ("Introduce your husband Paul.", "Stellen Sie Ihren Mann Paul vor.", "Présentez votre mari Paul.", "Presente a su marido Paul.", "Presentate vostro marito Paul.",
          "Представьте мужа: Пауль (Paul).", "Представте чоловіка: Пауль (Paul)."),
         ("This is my husband{;. His name is} Paul.", "Das ist mein Mann{;. Er heißt} Paul.", "{C'est;Voici} mon mari{;. Il s'appelle} Paul.",
          "{Este es;Es;Él es} mi {marido;esposo}{;. Se llama} Paul.", "{Questo è;Lui è;È} mio marito{;. Si chiama} Paul.")),
        ("phone", ("Your phone number, please. Quickly, quickly!", "Ihre Telefonnummer, bitte. Schnell, schnell!", "Votre numéro de téléphone, s'il vous plaît. Vite, vite!",
                   "Su número de teléfono, por favor. ¡Rápido, rápido!", "Il Suo numero di telefono, per favore. Presto, presto!"),
         ("Ask him to speak more slowly.", "Bitten Sie, langsamer zu sprechen.", "Demandez de parler plus lentement.", "Pida que hable más despacio.", "Chiedete di parlare più lentamente.",
          "Попросите говорить медленнее.", "Попросіть говорити повільніше."),
         ("{Can;Could} you speak {more slowly;slower}, please?", "{Können;Könnten} Sie bitte {langsamer;langsam} sprechen?",
          "{Pouvez-vous;Vous pouvez;Est-ce que vous pouvez;Pourriez-vous} parler {plus lentement;lentement}, s'il vous plaît?",
          "¿{Puede;Podría;Puede usted} hablar más {despacio;lento}, por favor?", "{Può;Potrebbe} parlare più {lentamente;piano}, per favore?")),
        ("house", ("Would you like something?", "Möchten Sie etwas?", "Vous désirez quelque chose?", "¿Desea algo?", "Desidera qualcosa?"),
         ("Ask politely for a glass of water.", "Bitten Sie um ein Glas Wasser.", "Demandez poliment un verre d'eau.", "Pida con cortesía un vaso de agua.",
          "Chiedete con cortesia un bicchiere d'acqua.", "Вежливо попросите стакан воды.", "Ввічливо попросіть склянку води."),
         ("{A glass of water;I would like a glass of water;Can I have a glass of water;Could I have a glass of water}, please.",
          "{Ein Glas Wasser, bitte;Ich möchte bitte ein Glas Wasser;Ich hätte gern ein Glas Wasser;Kann ich bitte ein Glas Wasser haben}.",
          "{Un verre d'eau;Je voudrais un verre d'eau;Est-ce que je peux avoir un verre d'eau}, s'il vous plaît.",
          "{Un vaso de agua;Quiero un vaso de agua;Quisiera un vaso de agua;Me da un vaso de agua}, por favor.",
          "{Un bicchiere d'acqua;Vorrei un bicchiere d'acqua;Posso avere un bicchiere d'acqua}, per favore.")),
        ("tree", ("Here you are. See you tomorrow!", "Bitte schön. Bis morgen!", "Voilà. À demain!", "Aquí tiene. ¡Hasta mañana!", "Ecco. A domani!"), _BYE_DO, _BYE),
    ],
    "office": [
        ("house", ("Good morning. Can I help you?", "Guten Morgen. Kann ich Ihnen helfen?", "Bonjour. Je peux vous aider?", "Buenos días. ¿Puedo ayudarle?", "Buongiorno. Posso aiutarLa?"),
         ("Say hello and ask for a form.", "Grüßen Sie und bitten Sie um ein Formular.", "Saluez et demandez un formulaire.", "Salude y pida un formulario.", "Salutate e chiedete un modulo.",
          "Поздоровайтесь и попросите анкету.", "Привітайтеся й попросіть анкету."),
         ("{Hello;Good morning;Good afternoon;Hi}. {I need a form;A form;I would like a form;Can I have a form}, please.",
          "{Guten Morgen;Guten Tag;Hallo}. {Ich brauche bitte ein Formular;Ein Formular, bitte;Ich möchte bitte ein Formular;Kann ich bitte ein Formular haben}.",
          "Bonjour. {Je voudrais un formulaire;Un formulaire;J'ai besoin d'un formulaire}, s'il vous plaît.",
          "{Buenos días;Hola;Buenas tardes}. {Necesito un formulario;Un formulario;Quiero un formulario;Quisiera un formulario}, por favor.",
          "{Buongiorno;Salve}. {Vorrei un modulo;Un modulo;Ho bisogno di un modulo}, per favore.")),
        ("girl", ("Do you have children?", "Haben Sie Kinder?", "Vous avez des enfants?", "¿Tiene hijos?", "Ha figli?"),
         ("Say you have a son and a daughter.", "Sagen Sie: ein Sohn und eine Tochter.", "Dites : un fils et une fille.", "Diga: un hijo y una hija.", "Dite: un figlio e una figlia.",
          "Скажите, что у вас сын и дочь.", "Скажіть, що у вас син і донька."),
         ("{Yes, ;}I have {a;one} son and {a;one} daughter.", "{Ja, ;}ich habe einen Sohn und eine Tochter.", "{Oui, ;}j'ai un fils et une fille.",
          "{Sí, ;}tengo un hijo y una hija.", "{Sì, ;}ho un figlio e una figlia.")),
        ("boy", ("How old are they?", "Wie alt sind sie?", "Quel âge ont-ils?", "¿Cuántos años tienen?", "Quanti anni hanno?"),
         ("Your son is six, your daughter is four.", "Der Sohn ist sechs, die Tochter vier.", "Votre fils a six ans, votre fille quatre.", "Su hijo tiene seis años y su hija cuatro.",
          "Vostro figlio ha sei anni, vostra figlia quattro.", "Сыну шесть лет, дочери четыре.", "Синові шість років, доньці чотири."),
         ("My son is six{; years old} and my daughter is four{; years old}.", "Mein Sohn ist sechs{; Jahre alt} und meine Tochter {ist ;}vier{; Jahre alt}.",
          "Mon fils a six ans et ma fille {a ;}quatre ans.", "Mi hijo tiene seis{ años;} y mi hija {tiene ;}cuatro{; años}.",
          "Mio figlio ha sei anni e mia figlia {ha quattro anni;ne ha quattro;quattro}.")),
        ("man", ("And where is your husband?", "Und wo ist Ihr Mann?", "Et où est votre mari?", "¿Y dónde está su marido?", "E dov'è Suo marito?"),
         ("He is at work.", "Er ist bei der Arbeit.", "Il est au travail.", "Está en el trabajo.", "È al lavoro.", "Муж на работе.", "Чоловік на роботі."),
         ("{My husband;He} is at work.", "{Mein Mann;Er} ist {bei der;auf der;in der} Arbeit.", "{Mon mari;Il} est au travail.",
          "{Mi marido ;Mi esposo ;Él ;}está {en el trabajo;trabajando}.", "{Mio marito ;Lui ;}è al lavoro.")),
        ("paper", ("Please sign here and there.", "Unterschreiben Sie bitte hier und dort.", "Signez ici et là, s'il vous plaît.", "Firme aquí y allí, por favor.", "Firmi qui e lì, per favore."),
         ("You did not understand. Ask him to repeat.", "Sie haben nicht verstanden. Bitten Sie um Wiederholung.", "Vous n'avez pas compris. Demandez de répéter.",
          "No ha entendido. Pida que lo repita.", "Non avete capito. Chiedete di ripetere.", "Вы не поняли. Попросите повторить.", "Ви не зрозуміли. Попросіть повторити."),
         ("{Can;Could} you repeat{ that;; it}, please?", "{Können Sie das bitte wiederholen;Können Sie bitte wiederholen;Könnten Sie das bitte wiederholen;Wie bitte}?",
          "{Pouvez-vous;Vous pouvez;Est-ce que vous pouvez;Pourriez-vous} répéter, s'il vous plaît?", "¿{Puede;Podría;Puede usted} repetir{;lo}, por favor?",
          "{Può;Potrebbe} ripetere, per favore?")),
        ("tree", ("Thank you. That is all.", "Danke. Das ist alles.", "Merci. C'est tout.", "Gracias. Es todo.", "Grazie. È tutto."), _BYE_DO, _BYE),
    ],
}

#: Вылет 5. Второй рассказ: семья по карточке. Пункт: (на языке интерфейса, что должно прозвучать на каждом языке).
#: В образце «а+б» — оба слова, «;» — любое.
FAMILY_STORY = (
    (("Mother: a teacher", "Mutter: Lehrerin", "La mère : professeure", "La madre: profesora", "La madre: insegnante", "Мама — учительница", "Мама — вчителька"),
     ("mother+teacher", "mutter+lehrerin", "mere+professeur;mere+enseignante", "madre+profesora;madre+maestra", "madre+insegnante;mamma+insegnante")),
    (("Father: a doctor", "Vater: Arzt", "Le père : médecin", "El padre: médico", "Il padre: medico", "Отец — врач", "Батько — лікар"),
     ("father+doctor", "vater+arzt", "pere+medecin;pere+docteur", "padre+medico;padre+doctor", "padre+medico;padre+dottore;papa+medico")),
    (("Brother: 10 years old", "Bruder: 10 Jahre alt", "Le frère : 10 ans", "El hermano: 10 años", "Il fratello: 10 anni", "Брату 10 лет", "Братові 10 років"),
     ("brother+10;brother+ten", "bruder+10;bruder+zehn", "frere+10;frere+dix", "hermano+10;hermano+diez", "fratello+10;fratello+dieci")),
    (("Grandmother lives with you", "Die Großmutter wohnt bei Ihnen", "La grand-mère habite avec vous", "La abuela vive con ustedes", "La nonna vive con voi",
      "Бабушка живёт с вами", "Бабуся живе з вами"),
     ("grandmother+lives;grandma+lives;grandmother+live", "grossmutter+wohnt;oma+wohnt;grossmutter+lebt;oma+lebt", "grand mere+habite;grand mere+vit",
      "abuela+vive", "nonna+vive;nonna+abita")),
    (("What you like to do together", "Was Sie zusammen gern machen", "Ce que vous aimez faire ensemble", "Qué les gusta hacer juntos", "Che cosa vi piace fare insieme",
      "Что вы любите делать вместе", "Що ви любите робити разом"),
     ("like;love;enjoy", "gern;gerne;lieben;mogen", "aimons;aime;adorons", "gusta;encanta", "piace;amiamo")),
)

#: Вылет 6. Анкета: подписи полей на изучаемом языке, как на бланке.
FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "age": ("Age", "Alter", "Âge", "Edad", "Età"),
    "from": ("Country", "Land", "Pays", "País", "Paese"), "city": ("City", "Wohnort", "Ville", "Ciudad", "Città"),
    "job": ("Occupation", "Beruf", "Profession", "Profesión", "Professione"), "phone": ("Phone", "Telefon", "Téléphone", "Teléfono", "Telefono"),
}
COUNTRY = {"anna": ("Ukraine", "{Ukraine;die Ukraine}", "{Ukraine;l'Ukraine}", "Ucrania", "Ucraina"), "martin": ("Poland", "Polen", "{Pologne;la Pologne}", "Polonia", "Polonia")}

#: Письмо другу: пункты задания и что должно быть в тексте.
LETTER = (
    (("Greet your friend", "Begrüßen Sie Ihren Freund", "Saluez votre ami", "Salude a su amigo", "Salutate il vostro amico", "Поздоровайтесь", "Привітайтеся"),
     ("hi;hello;dear", "hallo;liebe;lieber;guten tag", "salut;bonjour;cher;chere", "hola;querido;querida", "ciao;caro;cara;salve")),
    (("Write about two people in your family", "Schreiben Sie über zwei Personen Ihrer Familie", "Parlez de deux personnes de votre famille", "Escriba sobre dos personas de su familia",
      "Scrivete di due persone della vostra famiglia", "Напишите о двух членах семьи", "Напишіть про двох членів родини"),
     ("2:mother father brother sister son daughter husband wife grandmother grandfather children parents", "2:mutter vater bruder schwester sohn tochter mann frau grossmutter grossvater oma opa kinder eltern",
      "2:mere pere frere soeur fils fille mari femme enfants parents", "2:madre padre hermano hermana hijo hija marido mujer esposo esposa abuela abuelo hijos padres",
      "2:madre padre fratello sorella figlio figlia marito moglie nonna nonno figli genitori")),
    (("Say how old someone is or what their job is", "Schreiben Sie, wie alt jemand ist oder was er von Beruf ist", "Dites l'âge ou la profession de quelqu'un", "Diga la edad o la profesión de alguien",
      "Dite l'età o la professione di qualcuno", "Укажите чей-то возраст или профессию", "Зазначте чийсь вік або професію"),
     ("years old;doctor;teacher;student;engineer;works;is \\d+", "jahre;arzt;arztin;lehrer;lehrerin;student;studentin;arbeitet;ingenieur", "ans;medecin;professeur;professeure;etudiant;etudiante;travaille;ingenieur",
      "anos;medico;medica;profesor;profesora;estudiante;trabaja;ingeniero", "anni;medico;insegnante;studente;studentessa;lavora;ingegnere")),
    (("Ask about your friend's family", "Fragen Sie nach der Familie Ihres Freundes", "Posez une question sur sa famille", "Pregunte por su familia", "Fate una domanda sulla sua famiglia",
      "Спросите о его семье", "Спитайте про його родину"),
     ("?+you;?+your", "?+du;?+deine;?+dein;?+sie;?+ihre;?+dir;?+euch", "?+tu;?+ta;?+tes;?+ton;?+toi;?+vous;?+votre", "?+tu;?+tus;?+tienes;?+esta;?+tiene;?+su", "?+tua;?+tuo;?+tuoi;?+hai;?+sta;?+sua;?+ha;?+stai")),
    (("Say goodbye", "Verabschieden Sie sich", "Terminez par une formule d'adieu", "Despídase", "Salutate alla fine", "Попрощайтесь", "Попрощайтеся"),
     ("bye;goodbye;best wishes;see you;love;regards;write soon", "tschuss;liebe grusse;viele grusse;bis bald;auf wiedersehen;schone grusse", "au revoir;a bientot;bises;bisous;amities;amicalement;salut",
      "adios;un abrazo;hasta pronto;hasta luego;besos;saludos", "ciao;a presto;un abbraccio;baci;saluti;arrivederci")),
)
