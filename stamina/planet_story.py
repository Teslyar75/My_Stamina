"""Сюжет «Пилот звездолёта»: рассказ по темам экзамена и слова поселенцев. Без Tk.

Замысел — docs/plans/planet_story.md: корабль ждёт на орбите, пока терраформер готовит планету, а поселенцы говорят с
пилотом обо всём на изучаемом языке. Кадры комикса и герои — planet_frames.py. Когда проверка темы сдана впервые, её
рассказ сменяется концом. У каждого языка история своя.

Рассказ — en | de | fr | es | it | ru | uk; слова поселенцев (signal, reply) — en | de | fr | es | it, не сложнее темы.
"""
from __future__ import annotations

from stamina import planet_exam as exam
from stamina.planet_frames import CAST

TOTAL = 10                      # глав в истории A1

PROLOGUE = (
    "We are in orbit. The planet below is dead: no air, no water. A human would not live there for a minute. So the terraformer has gone down, and the entity guides it. It grew in the laboratory from your knowledge. What you do not know, it cannot do.",
    "Wir sind im Orbit. Der Planet unter uns ist tot: keine Luft, kein Wasser. Ein Mensch würde dort keine Minute überleben. Deshalb ist der Terraformer gelandet, und die Entität steuert ihn. Sie ist im Labor aus Ihrem Wissen gewachsen. Was Sie nicht wissen, kann sie nicht.",
    "Nous sommes en orbite. La planète, en bas, est morte : ni air, ni eau. Un être humain n'y survivrait pas une minute. C'est donc le terraformeur qui est descendu, guidé par l'entité. Elle a grandi au laboratoire à partir de vos connaissances. Ce que vous ignorez, elle ne peut pas le faire.",
    "Estamos en órbita. El planeta de abajo está muerto: sin aire ni agua. Una persona no viviría allí ni un minuto. Por eso bajó el terraformador, guiado por la entidad. Creció en el laboratorio a partir de sus conocimientos. Lo que usted no sabe, ella no puede hacerlo.",
    "Siamo in orbita. Il pianeta sotto di noi è morto: niente aria, niente acqua. Un essere umano non vivrebbe lì neanche un minuto. Per questo è sceso il terraformer, guidato dall'entità. È cresciuta in laboratorio dalle vostre conoscenze. Quello che voi non sapete, lei non può farlo.",
    "Мы на орбите. Планета внизу мертва: ни воздуха, ни воды. Человек не проживёт там и минуты. Поэтому вниз ушёл терраформер, а ведёт его сущность. Она выросла в лаборатории из ваших знаний. Чего не знаете вы, того не сможет она.",
    "Ми на орбіті. Планета внизу мертва: ні повітря, ні води. Людина не проживе там і хвилини. Тому вниз пішов терраформер, а веде його сутність. Вона виросла в лабораторії з ваших знань. Чого не знаєте ви, того не зможе вона.",
)

# Вступление перед первым кадром: рисунок — кадр комикса (с нуля) стадия планеты или пейзаж — и рассказ.
INTRO = (
    ("frame", 0, (
        "The far future. People have found a planet where they want to build a new home. The first settlers leave on a starship, and the way is long.",
        "Ferne Zukunft. Die Menschen haben einen Planeten gefunden, auf dem sie ein neues Zuhause bauen wollen. Die ersten Siedler brechen mit einem Raumschiff auf, und der Weg ist weit.",
        "Un futur lointain. Les hommes ont trouvé une planète où ils veulent bâtir une nouvelle maison. Les premiers colons partent à bord d'un vaisseau, et la route est longue.",
        "Un futuro lejano. La gente ha encontrado un planeta donde quiere construir un nuevo hogar. Los primeros colonos parten en una nave estelar, y el camino es largo.",
        "Un futuro lontano. Gli uomini hanno trovato un pianeta dove vogliono costruire una nuova casa. I primi coloni partono su un'astronave, e la strada è lunga.",
        "Далёкое будущее. Люди нашли планету, на которой хотят построить новый дом. Первые поселенцы отправляются туда на звездолёте, и путь им предстоит долгий.",
        "Далеке майбутнє. Люди знайшли планету, на якій хочуть збудувати новий дім. Перші поселенці вирушають туди на зорельоті, і шлях їм випав довгий.",
    )),
    ("frame", 1, (
        "You are the captain of this ship. On board are Orion, the mind of the ship, and eight settlers. They trust you to bring them home.",
        "Sie sind der Kapitän dieses Schiffs. An Bord sind Orion, der Verstand des Schiffs, und acht Siedler. Sie vertrauen darauf, dass Sie sie nach Hause bringen.",
        "Vous êtes le capitaine de ce vaisseau. À bord se trouvent Orion, l'esprit du vaisseau, et huit colons. Ils comptent sur vous pour les mener jusqu'à leur maison.",
        "Usted capitanea esta nave. A bordo están Orion, la mente de la nave, y ocho colonos. Confían en que los lleve a casa.",
        "Siete voi il capitano di questa nave. A bordo ci sono Orion, la mente della nave, e otto coloni. Si fidano di voi: li porterete a casa.",
        "Вы — капитан этого корабля. На борту Орион, бортовой разум, и восемь поселенцев. Они верят, что вы довезёте их до дома.",
        "Ви — капітан цього корабля. На борту Оріон, бортовий розум, і вісім поселенців. Вони вірять, що ви довезете їх додому.",
    )),
    ("planet", 1, (
        "But the planet is dead: no air, no water. A human would not live there for a minute. The ship will wait in orbit until the planet comes to life.",
        "Doch der Planet ist tot: keine Luft, kein Wasser. Ein Mensch würde dort keine Minute überleben. Das Schiff wartet im Orbit, bis der Planet zum Leben erwacht.",
        "Mais la planète est morte : ni air, ni eau. Un être humain n'y survivrait pas une minute. Le vaisseau attendra en orbite que la planète reprenne vie.",
        "Pero el planeta está muerto: sin aire ni agua. Una persona no viviría allí ni un minuto. La nave esperará en órbita hasta que el planeta cobre vida.",
        "Ma il pianeta è morto: niente aria, niente acqua. Un essere umano non vivrebbe lì neanche un minuto. La nave aspetterà in orbita finché il pianeta non prenderà vita.",
        "Но планета мертва: ни воздуха, ни воды. Человек не проживёт там и минуты. Корабль будет ждать на орбите, пока планета не оживёт.",
        "Але планета мертва: ні повітря, ні води. Людина не проживе там і хвилини. Корабель чекатиме на орбіті, доки планета не оживе.",
    )),
    ("frame", 2, (
        "On the way the settlers remember the Earth. Walter misses his apple trees, Billy misses his dog, and Betty misses the sound of the sea.",
        "Unterwegs erinnern sich die Siedler an die Erde. Walter vermisst seine Apfelbäume, Billy seinen Hund und Betty das Rauschen des Meeres.",
        "En route, les colons se souviennent de la Terre. Walter regrette ses pommiers, Billy son chien, et Betty le bruit de la mer.",
        "Durante el viaje, los colonos recuerdan la Tierra. Walter echa de menos sus manzanos, Billy a su perro y Betty el sonido del mar.",
        "In viaggio i coloni ricordano la Terra. A Walter mancano i suoi meli, a Billy il suo cane, a Betty il rumore del mare.",
        "В пути поселенцы вспоминают Землю. Уолтер скучает по своим яблоням, Билли — по собаке, а Бетти — по шуму моря.",
        "У дорозі поселенці згадують Землю. Волтер сумує за своїми яблунями, Біллі — за собакою, а Бетті — за шумом моря.",
    )),
    ("surface", 1, (
        "They have one dream: some day there will be rivers, trees and flowers here too, just like on the Earth.",
        "Sie haben einen Traum: Eines Tages wird es auch hier Flüsse, Bäume und Blumen geben, genau wie auf der Erde.",
        "Ils ont un rêve : un jour, ici aussi, il y aura des rivières, des arbres et des fleurs, comme sur la Terre.",
        "Tienen un sueño: que algún día aquí también haya ríos, árboles y flores, como en la Tierra.",
        "Hanno un sogno: che un giorno anche qui ci siano fiumi, alberi e fiori, come sulla Terra.",
        "У них одна мечта: когда-нибудь и здесь будут реки, деревья и цветы, совсем как на Земле.",
        "У них одна мрія: колись і тут будуть річки, дерева та квіти, зовсім як на Землі.",
    )),
    ("frame", 22, (
        "For now all this exists only in the ship's laboratory. There the settlers model the conditions of the Earth on a small scale: air, water, soil, the first garden. What works there can be repeated on the whole planet.",
        "Noch gibt es das alles nur im Labor des Schiffs. Dort bilden die Siedler die Bedingungen der Erde im Kleinen nach: Luft, Wasser, Boden, den ersten Garten. Was dort gelingt, lässt sich auf dem ganzen Planeten wiederholen.",
        "Pour l'instant, tout cela n'existe qu'au laboratoire du vaisseau. Les colons y recréent en petit les conditions de la Terre : l'air, l'eau, le sol, le premier jardin. Ce qui réussit là-bas pourra être répété sur toute la planète.",
        "Por ahora todo esto existe solo en el laboratorio de la nave. Allí los colonos recrean a pequeña escala las condiciones de la Tierra: aire, agua, suelo, el primer jardín. Lo que funcione allí se podrá repetir en todo el planeta.",
        "Per ora tutto questo esiste solo nel laboratorio della nave. Lì i coloni ricreano in piccolo le condizioni della Terra: aria, acqua, suolo, il primo giardino. Ciò che riesce lì si potrà ripetere su tutto il pianeta.",
        "Пока всё это есть только в лаборатории корабля. Там поселенцы моделируют земные условия в малом масштабе: воздух, воду, почву, первый сад. Что получится там, можно будет повторить на всей планете.",
        "Поки що все це є лише в лабораторії корабля. Там поселенці моделюють земні умови в малому масштабі: повітря, воду, ґрунт, перший сад. Що вийде там, можна буде повторити на всій планеті.",
    )),
    ("frame", 18, (
        "To do this, a terraformer goes down instead of people. The entity guides it. It grew in the same laboratory from your knowledge: what you do not know, it cannot do.",
        "Dafür landet statt der Menschen ein Terraformer. Ihn steuert die Entität. Sie ist im selben Labor aus Ihrem Wissen gewachsen: Was Sie nicht wissen, kann sie nicht.",
        "Pour cela, c'est un terraformeur qui descend à la place des hommes. L'entité le guide. Elle a grandi dans le même laboratoire, à partir de vos connaissances : ce que vous ignorez, elle ne peut pas le faire.",
        "Para ello, en lugar de las personas baja un terraformador. Lo guía la entidad. Creció en el mismo laboratorio a partir de sus conocimientos: lo que usted no sabe, ella no puede hacerlo.",
        "Per questo, al posto degli uomini scende un terraformer. Lo guida l'entità. È cresciuta nello stesso laboratorio dalle vostre conoscenze: quello che voi non sapete, lei non può farlo.",
        "Для этого вместо людей вниз уходит терраформер. Ведёт его сущность. Она выросла в той же лаборатории из ваших знаний: чего не знаете вы, того не сможет она.",
        "Для цього замість людей униз іде терраформер. Веде його сутність. Вона виросла в тій самій лабораторії з ваших знань: чого не знаєте ви, того не зможе вона.",
    )),
    ("planet", 5, (
        "The settlers will talk to you about everything, but only in the language you are learning. Every conversation that goes well is fuel for the terraformer. Talk to them all, and the planet will live.",
        "Die Siedler werden mit Ihnen über alles sprechen, aber nur in der Sprache, die Sie lernen. Jedes gelungene Gespräch ist Treibstoff für den Terraformer. Sprechen Sie mit allen, und der Planet wird leben.",
        "Les colons vous parleront de tout, mais seulement dans la langue que vous apprenez. Chaque conversation réussie est du carburant pour le terraformeur. Parlez avec tous, et la planète vivra.",
        "Los colonos hablarán con usted de todo, pero solo en el idioma que aprende. Cada conversación lograda es combustible para el terraformador. Hable con todos y el planeta vivirá.",
        "I coloni parleranno con voi di tutto, ma solo nella lingua che imparate. Ogni conversazione riuscita è carburante per il terraformer. Parlate con tutti, e il pianeta vivrà.",
        "Поселенцы будут говорить с вами обо всём, но только на языке, который вы учите. Каждый удачный разговор — топливо для терраформера. Поговорите со всеми, и планета оживёт.",
        "Поселенці говоритимуть із вами про все, але лише мовою, яку ви вивчаєте. Кожна вдала розмова — пальне для терраформера. Поговоріть з усіма, і планета оживе.",
    )),
)


def name(who: str, ui: str) -> str:
    return CAST[who][0][1 if ui == "ru" else 2 if ui == "uk" else 0]


def about(who: str, ui: str) -> str:
    return CAST[who][1][exam.fam.LANGS.index(ui)]


CHAPTERS: dict[str, dict[str, tuple[str, ...]]] = {
    "family": {
        "title": (
            "The Passengers",
            "Die Passagiere",
            "Les passagers",
            "Los pasajeros",
            "I passeggeri",
            "Пассажиры",
            "Пасажири"),
        "start": (
            "The ship waits in orbit while the terraformer works below. The settlers speak only the language you are learning. They introduce themselves and talk about their families. Learn to answer them.",
            "Das Schiff wartet im Orbit, während unten der Terraformer arbeitet. Die Siedler sprechen nur die Sprache, die Sie lernen. Sie stellen sich vor und erzählen von ihren Familien. Lernen Sie, ihnen zu antworten.",
            "Le vaisseau attend en orbite pendant que le terraformeur travaille en bas. Les colons ne parlent que la langue que vous apprenez. Ils se présentent et parlent de leurs familles. Apprenez à leur répondre.",
            "La nave espera en órbita mientras el terraformador trabaja abajo. Los colonos solo hablan el idioma que usted aprende. Se presentan y hablan de sus familias. Aprenda a responderles.",
            "La nave aspetta in orbita mentre il terraformer lavora laggiù. I coloni parlano solo la lingua che state imparando. Si presentano e parlano delle loro famiglie. Imparate a rispondere.",
            "Корабль ждёт на орбите, пока внизу работает терраформер. Поселенцы говорят только на языке, который вы учите. Они знакомятся и рассказывают о родных. Научитесь им отвечать.",
            "Корабель чекає на орбіті, поки внизу працює терраформер. Поселенці говорять лише мовою, яку ви вивчаєте. Вони знайомляться й розповідають про рідних. Навчіться їм відповідати."),
        "signal": (
            "Hello, captain! My name is Margaret. I am a teacher. This is Ann, and this is Billy. And who are you?",
            "Hallo, Kapitän! Ich heiße Margaret. Ich bin Lehrerin. Das ist Ann, und das ist Billy. Und wer sind Sie?",
            "Bonjour, capitaine! Je m'appelle Margaret. Je suis professeure. Voici Ann, et voici Billy. Et vous, qui êtes-vous?",
            "¡Hola, capitán! Me llamo Margaret. Soy profesora. Esta es Ann y este es Billy. ¿Y quién es usted?",
            "Buongiorno, capitano! Mi chiamo Margaret. Sono insegnante. Questa è Ann e questo è Billy. E Lei chi è?"),
        "done": (
            "You have met, and they have accepted you as one of their own. Margaret sends greetings to your family. Below, the terraformer has dug the first canal: the water is flowing.",
            "Sie haben sich kennengelernt, und man hat Sie aufgenommen. Margaret grüßt Ihre Familie. Unten hat der Terraformer den ersten Kanal gegraben: Das Wasser fließt.",
            "Vous avez fait connaissance, et ils vous ont adopté. Margaret salue votre famille. En bas, le terraformeur a creusé le premier canal : l'eau coule.",
            "Ya se conocen, y le han acogido como a uno más. Margaret manda saludos a su familia. Abajo, el terraformador ha cavado el primer canal: el agua corre.",
            "Vi siete conosciuti e vi hanno accolto come uno di loro. Margaret saluta la vostra famiglia. Laggiù il terraformer ha scavato il primo canale: l'acqua scorre.",
            "Вы познакомились, и вас приняли как своего. Маргарет передаёт привет вашей семье. Внизу терраформер прорыл первый канал: вода пошла.",
            "Ви познайомилися, і вас прийняли як свого. Маргарет передає вітання вашій родині. Унизу терраформер прорив перший канал: вода пішла."),
        "reply": (
            "Thank you, captain! Now we know your name. The children say hello!",
            "Danke, Kapitän! Jetzt kennen wir Ihren Namen. Die Kinder sagen Hallo!",
            "Merci, capitaine! Maintenant, nous connaissons votre nom. Les enfants vous disent bonjour!",
            "¡Gracias, capitán! Ahora sabemos su nombre. ¡Los niños le dicen hola!",
            "Grazie, capitano! Adesso sappiamo il Suo nome. I bambini La salutano!"),
        "planet": ("Water flows along the first canal", "Im ersten Kanal fließt Wasser", "L'eau coule dans le premier canal", "El agua corre por el primer canal", "L'acqua scorre nel primo canale", "По первому каналу идёт вода", "Першим каналом іде вода"),
    },
    "food": {
        "title": ("Supplies", "Vorräte", "Les provisions", "Las provisiones", "Le provviste", "Запасы", "Запаси"),
        "start": (
            "The passengers have counted the supplies. There is not much food for a long stay in orbit, and Margaret asks what will grow on the planet. Find out what they need.",
            "Die Passagiere haben die Vorräte gezählt. Für eine lange Zeit im Orbit ist es nicht viel, und Margaret fragt, was auf dem Planeten wachsen wird. Finden Sie heraus, was ihnen fehlt.",
            "Les passagers ont compté les provisions. C'est peu pour une longue attente, et Margaret demande ce qui poussera sur la planète. Découvrez ce qui leur manque.",
            "Los pasajeros han contado las provisiones. No es mucho para una larga espera, y Margaret pregunta qué crecerá en el planeta. Averigüe qué les falta.",
            "I passeggeri hanno contato le provviste. Non è molto per una lunga attesa, e Margaret chiede che cosa crescerà sul pianeta. Scoprite che cosa manca.",
            "Пассажиры пересчитали припасы. Ждать ещё долго, еды немного, и Маргарет спрашивает, что будет расти на планете. Выясните, чего им не хватает.",
            "Пасажири перерахували припаси. Чекати ще довго, їжі небагато, і Маргарет питає, що ростиме на планеті. З'ясуйте, чого їм бракує."),
        "signal": (
            "We have bread and rice, but we have no fruit. The children want apples. What can we eat on the planet?",
            "Wir haben Brot und Reis, aber wir haben kein Obst. Die Kinder möchten Äpfel. Was können wir auf dem Planeten essen?",
            "Nous avons du pain et du riz, mais nous n'avons pas de fruits. Les enfants veulent des pommes. Qu'est-ce que nous pouvons manger sur la planète?",
            "Tenemos pan y arroz, pero no tenemos fruta. Los niños quieren manzanas. ¿Qué podemos comer en el planeta?",
            "Abbiamo pane e riso, ma non abbiamo frutta. I bambini vogliono le mele. Che cosa possiamo mangiare sul pianeta?"),
        "done": (
            "The list is complete: now everyone knows which seeds to save. On the planet, the water stays in the canals, and the first grass has come up by the shore.",
            "Die Liste ist komplett: Jetzt wissen alle, welche Samen sie aufheben müssen. Auf dem Planeten bleibt das Wasser in den Kanälen, und am Ufer wächst das erste Gras.",
            "La liste est complète : chacun sait maintenant quelles graines garder. Sur la planète, l'eau reste dans les canaux et la première herbe pousse au bord.",
            "La lista está completa: ya todos saben qué semillas guardar. En el planeta el agua se mantiene en los canales y en la orilla ha salido la primera hierba.",
            "L'elenco è completo: ora tutti sanno quali semi conservare. Sul pianeta l'acqua resta nei canali e sulla riva è spuntata la prima erba.",
            "Список готов: теперь все знают, какие семена беречь. На планете вода держится в каналах, а у берега пробилась первая трава.",
            "Список готовий: тепер усі знають, яке насіння берегти. На планеті вода тримається в каналах, а біля берега пробилася перша трава."),
        "reply": (
            "Very good! We are bringing seeds: apples, tomatoes and potatoes. Thank you, captain!",
            "Sehr gut! Wir bringen Samen mit: Äpfel, Tomaten und Kartoffeln. Danke, Kapitän!",
            "Très bien! Nous apportons des graines : des pommes, des tomates et des pommes de terre. Merci, capitaine!",
            "¡Muy bien! Traemos semillas: manzanas, tomates y patatas. ¡Gracias, capitán!",
            "Molto bene! Portiamo i semi: mele, pomodori e patate. Grazie, capitano!"),
        "planet": ("The first grass is growing by the water", "Am Wasser wächst das erste Gras", "La première herbe pousse près de l'eau", "Junto al agua crece la primera hierba", "Vicino all'acqua cresce la prima erba", "У воды растёт первая трава", "Біля води росте перша трава"),
    },
    "home": {
        "title": ("The Place", "Der Ort", "Le lieu", "El lugar", "Il luogo", "Место", "Місце"),
        "start": (
            "The terraformer is preparing a place for the village. The settlers tell you what houses they would like to live in and ask you to choose a good place.",
            "Der Terraformer bereitet den Platz für das Dorf vor. Die Siedler erzählen, in welchen Häusern sie gern wohnen würden, und bitten Sie, einen guten Ort zu wählen.",
            "Le terraformeur prépare le terrain du village. Les colons racontent dans quelles maisons ils aimeraient vivre et vous demandent de choisir un bon endroit.",
            "El terraformador prepara el lugar del pueblo. Los colonos cuentan en qué casas les gustaría vivir y le piden que elija un buen sitio.",
            "Il terraformer prepara il posto per il villaggio. I coloni raccontano in quali case vorrebbero abitare e vi chiedono di scegliere un buon posto.",
            "Терраформер готовит место под посёлок. Поселенцы рассказывают, в каких домах хотели бы жить, и просят вас выбрать хорошее место.",
            "Терраформер готує місце під селище. Поселенці розповідають, у яких будинках хотіли б жити, і просять вас вибрати гарне місце."),
        "signal": (
            "We want to live near the water. I would like a small house with a big window. Is there a quiet place for us?",
            "Wir möchten am Wasser wohnen. Ich möchte ein kleines Haus mit einem großen Fenster. Gibt es einen ruhigen Ort für uns?",
            "Nous voulons habiter près de l'eau. Je voudrais une petite maison avec une grande fenêtre. Est-ce qu'il y a un endroit calme pour nous?",
            "Queremos vivir cerca del agua. Quiero una casa pequeña con una ventana grande. ¿Hay un lugar tranquilo para nosotros?",
            "Vogliamo abitare vicino all'acqua. Vorrei una piccola casa con una grande finestra. C'è un posto tranquillo per noi?"),
        "done": (
            "The place is chosen: by the water, away from the wind. It is still empty. The terraformer is planting a forest around it.",
            "Der Ort ist gewählt: am Wasser, geschützt vor dem Wind. Noch ist er leer. Der Terraformer pflanzt einen Wald darum herum.",
            "Le lieu est choisi : près de l'eau, à l'abri du vent. Il est encore vide. Le terraformeur plante une forêt tout autour.",
            "El lugar está elegido: junto al agua, lejos del viento. Todavía está vacío. El terraformador planta un bosque alrededor.",
            "Il luogo è scelto: vicino all'acqua, al riparo dal vento. È ancora vuoto. Il terraformer pianta un bosco tutt'intorno.",
            "Место выбрано: у воды, в стороне от ветра. Пока оно пустое. Терраформер сажает вокруг него лес.",
            "Місце вибрано: біля води, осторонь від вітру. Поки воно порожнє. Терраформер садить навколо нього ліс."),
        "reply": (
            "A forest and a lake? That is beautiful! We are very happy.",
            "Ein Wald und ein See? Das ist schön! Wir sind sehr glücklich.",
            "Une forêt et un lac? C'est très beau! Nous sommes très heureux.",
            "¿Un bosque y un lago? ¡Qué bonito! Estamos muy contentos.",
            "Un bosco e un lago? Che bello! Siamo molto felici."),
        "planet": ("A forest is rising around the chosen place", "Um den gewählten Ort wächst ein Wald", "Une forêt pousse autour du lieu choisi", "Un bosque crece alrededor del lugar elegido", "Un bosco cresce intorno al luogo scelto", "Вокруг выбранного места поднимается лес", "Навколо вибраного місця піднімається ліс"),
    },
    "travel": {
        "title": ("The Course", "Der Kurs", "Le cap", "El rumbo", "La rotta", "Курс", "Курс"),
        "start": (
            "The long journey is over, but the settlers already dream of new ones: to the sea, to the mountains, around the whole planet. They ask you how to get there and how long it takes.",
            "Die lange Reise ist vorbei, aber die Siedler träumen schon von neuen: ans Meer, in die Berge, um den ganzen Planeten. Sie fragen Sie, wie man dorthin kommt und wie lange es dauert.",
            "Le long voyage est terminé, mais les colons rêvent déjà d'autres voyages : à la mer, à la montagne, autour de la planète. Ils vous demandent comment y aller et combien de temps cela prend.",
            "El largo viaje ha terminado, pero los colonos ya sueñan con otros: al mar, a las montañas, por todo el planeta. Le preguntan cómo se llega y cuánto se tarda.",
            "Il lungo viaggio è finito, ma i coloni ne sognano già altri: al mare, in montagna, intorno a tutto il pianeta. Vi chiedono come arrivarci e quanto tempo ci vuole.",
            "Долгий путь позади, но поселенцы уже мечтают о новых поездках: к морю, в горы, вокруг всей планеты. Они спрашивают у вас, как туда добраться и сколько это займёт.",
            "Довга дорога позаду, але поселенці вже мріють про нові подорожі: до моря, у гори, навколо всієї планети. Вони питають у вас, як туди дістатися і скільки це триватиме."),
        "signal": (
            "We want to travel on the new planet. Where can we go: to the sea or to the mountains? Is it far?",
            "Wir möchten auf dem neuen Planeten reisen. Wohin können wir fahren: ans Meer oder in die Berge? Ist es weit?",
            "Nous voulons voyager sur la nouvelle planète. Où pouvons-nous aller : à la mer ou à la montagne? C'est loin?",
            "Queremos viajar por el nuevo planeta. ¿Adónde podemos ir: al mar o a las montañas? ¿Está lejos?",
            "Vogliamo viaggiare sul nuovo pianeta. Dove possiamo andare: al mare o in montagna? È lontano?"),
        "done": (
            "The first route is ready: everyone knows how to get to the sea. And there is a sea: below, the riverbed has reached it.",
            "Die erste Route steht: Alle wissen, wie man ans Meer kommt. Und das Meer gibt es schon: Unten hat das Flussbett es erreicht.",
            "Le premier itinéraire est prêt : chacun sait comment aller à la mer. Et la mer existe : en bas, la rivière l'a atteinte.",
            "La primera ruta está lista: todos saben cómo llegar al mar. Y el mar ya existe: abajo, el río ha llegado hasta él.",
            "Il primo itinerario è pronto: tutti sanno come arrivare al mare. E il mare c'è già: laggiù il fiume lo ha raggiunto.",
            "Первый маршрут готов: все знают, как добраться до моря. И море уже есть: внизу русло дошло до него.",
            "Перший маршрут готовий: усі знають, як дістатися до моря. І море вже є: унизу русло дійшло до нього."),
        "reply": (
            "We go to the sea first! Ann and Billy want to swim. Thank you, captain!",
            "Zuerst fahren wir ans Meer! Ann und Billy möchten schwimmen. Danke, Kapitän!",
            "D'abord, nous allons à la mer! Ann et Billy veulent nager. Merci, capitaine!",
            "¡Primero vamos al mar! Ann y Billy quieren nadar. ¡Gracias, capitán!",
            "Prima andiamo al mare! Ann e Billy vogliono nuotare. Grazie, capitano!"),
        "planet": ("The river has reached the sea", "Der Fluss hat das Meer erreicht", "La rivière a atteint la mer", "El río ha llegado al mar", "Il fiume ha raggiunto il mare", "Река дошла до моря", "Річка дійшла до моря"),
    },
    "service": {
        "title": (
            "Calm Orbit",
            "Ruhiger Orbit",
            "Orbite calme",
            "Órbita tranquila",
            "Orbita tranquilla",
            "Спокойная орбита",
            "Спокійна орбіта"),
        "start": (
            "Days in orbit are not always calm. Somebody falls ill, something breaks, somebody waits for a letter. Betty treats, Jack repairs, and they both need your help.",
            "Die Tage im Orbit sind nicht immer ruhig. Jemand wird krank, etwas geht kaputt, jemand wartet auf einen Brief. Betty behandelt, Jack repariert, und beide brauchen Ihre Hilfe.",
            "Les jours en orbite ne sont pas toujours calmes. Quelqu'un tombe malade, quelque chose se casse, quelqu'un attend une lettre. Betty soigne, Jack répare, et tous deux ont besoin de vous.",
            "Los días en órbita no siempre son tranquilos. Alguien se pone enfermo, algo se rompe, alguien espera una carta. Betty cura, Jack arregla, y los dos necesitan su ayuda.",
            "I giorni in orbita non sono sempre tranquilli. Qualcuno si ammala, qualcosa si rompe, qualcuno aspetta una lettera. Betty cura, Jack ripara, ed entrambi hanno bisogno di voi.",
            "Дни на орбите не всегда спокойны. Кто-то заболел, что-то сломалось, кто-то ждёт письма. Бетти лечит, Джек чинит, и обоим нужна ваша помощь.",
            "Дні на орбіті не завжди спокійні. Хтось захворів, щось зламалося, хтось чекає на листа. Бетті лікує, Джек лагодить, і обом потрібна ваша допомога."),
        "signal": (
            "Captain, Billy is ill. He has a temperature and his head hurts. What can we do?",
            "Kapitän, Billy ist krank. Er hat Fieber, und sein Kopf tut weh. Was können wir tun?",
            "Capitaine, Billy est malade. Il a de la fièvre et il a mal à la tête. Qu'est-ce que nous pouvons faire?",
            "Capitán, Billy está enfermo. Tiene fiebre y le duele la cabeza. ¿Qué podemos hacer?",
            "Capitano, Billy è malato. Ha la febbre e gli fa male la testa. Che cosa possiamo fare?"),
        "done": (
            "Billy is well again, the shower works, and the letters have been sent. Below, the air is becoming clean: soon people will be able to breathe there.",
            "Billy ist wieder gesund, die Dusche funktioniert, und die Briefe sind abgeschickt. Unten wird die Luft sauber: Bald können Menschen dort atmen.",
            "Billy est guéri, la douche marche et les lettres sont parties. En bas, l'air devient pur : bientôt, on pourra y respirer.",
            "Billy ya está bien, la ducha funciona y las cartas están enviadas. Abajo el aire se vuelve limpio: pronto se podrá respirar allí.",
            "Billy è guarito, la doccia funziona e le lettere sono partite. Laggiù l'aria diventa pulita: presto si potrà respirare.",
            "Билли здоров, душ работает, письма отправлены. Внизу воздух становится чистым: скоро там можно будет дышать.",
            "Біллі здоровий, душ працює, листи надіслано. Унизу повітря стає чистим: скоро там можна буде дихати."),
        "reply": (
            "Billy is fine today! He is eating soup and he wants to play. Thank you, captain!",
            "Billy geht es heute gut! Er isst Suppe und möchte spielen. Danke, Kapitän!",
            "Billy va bien aujourd'hui! Il mange de la soupe et il veut jouer. Merci, capitaine!",
            "¡Billy está bien hoy! Come sopa y quiere jugar. ¡Gracias, capitán!",
            "Billy sta bene oggi! Mangia la zuppa e vuole giocare. Grazie, capitano!"),
        "planet": (
            "The air is becoming clean",
            "Die Luft wird sauber",
            "L'air devient pur",
            "El aire se vuelve limpio",
            "L'aria diventa pulita",
            "Воздух становится чистым",
            "Повітря стає чистим"),
    },
    "study": {
        "title": (
            "School among the Stars",
            "Schule zwischen den Sternen",
            "L'école parmi les étoiles",
            "La escuela entre las estrellas",
            "La scuola tra le stelle",
            "Школа среди звёзд",
            "Школа серед зірок"),
        "start": (
            "There is a school on the ship too. Margaret teaches, Ann already knows the answer, Billy counts new words like stars. Take a seat: today you are in the class as well.",
            "Auch auf dem Schiff gibt es eine Schule. Margaret unterrichtet, Ann weiß schon die Antwort, Billy zählt neue Wörter wie Sterne. Nehmen Sie Platz: Heute sind auch Sie in der Klasse.",
            "Sur le vaisseau aussi, il y a une école. Margaret enseigne, Ann connaît déjà la réponse, Billy compte les mots nouveaux comme des étoiles. Prenez place : aujourd'hui, vous êtes aussi en classe.",
            "En la nave también hay una escuela. Margaret enseña, Ann ya sabe la respuesta, Billy cuenta palabras nuevas como estrellas. Siéntese: hoy usted también está en clase.",
            "Anche sulla nave c'è una scuola. Margaret insegna, Ann sa già la risposta, Billy conta le parole nuove come stelle. Accomodatevi: oggi in classe ci siete anche voi.",
            "На корабле тоже есть школа. Маргарет ведёт урок, Энн уже знает ответ, Билли считает новые слова, как звёзды. Садитесь: сегодня в классе и вы.",
            "На кораблі теж є школа. Маргарет веде урок, Енн уже знає відповідь, Біллі рахує нові слова, як зірки. Сідайте: сьогодні в класі й ви."),
        "signal": (
            "Good morning, captain! Our lesson starts now. We are learning new words. Do you want to learn with us?",
            "Guten Morgen, Kapitän! Unser Unterricht beginnt jetzt. Wir lernen neue Wörter. Möchten Sie mit uns lernen?",
            "Bonjour, capitaine! Notre cours commence maintenant. Nous apprenons des mots nouveaux. Vous voulez apprendre avec nous?",
            "¡Buenos días, capitán! Nuestra clase empieza ahora. Aprendemos palabras nuevas. ¿Quiere aprender con nosotros?",
            "Buongiorno, capitano! La nostra lezione comincia adesso. Impariamo parole nuove. Vuole imparare con noi?"),
        "done": (
            "The class has passed its test, and so have you. Below, the terraformer has learned too: on the planet the first forest is growing.",
            "Die Klasse hat den Test bestanden, und Sie auch. Unten hat auch der Terraformer gelernt: Auf dem Planeten wächst der erste Wald.",
            "La classe a réussi son test, et vous aussi. En bas, le terraformeur a appris lui aussi : sur la planète, la première forêt pousse.",
            "La clase ha aprobado el examen, y usted también. Abajo, el terraformador también ha aprendido: en el planeta crece el primer bosque.",
            "La classe ha superato il test, e anche voi. Laggiù anche il terraformatore ha imparato: sul pianeta cresce la prima foresta.",
            "Класс сдал свой тест, и вы тоже. Внизу терраформер тоже многому научился: на планете растёт первый лес.",
            "Клас склав свій тест, і ви теж. Унизу терраформер теж багато чого навчився: на планеті росте перший ліс."),
        "reply": (
            "You are a very good student, captain! Billy knows a hundred words now. He wants to learn more!",
            "Sie sind ein sehr guter Schüler, Kapitän! Billy kennt jetzt hundert Wörter. Er möchte mehr lernen!",
            "Vous êtes un très bon élève, capitaine! Billy connaît maintenant cent mots. Il veut apprendre encore!",
            "¡Es un alumno muy bueno, capitán! Billy ya sabe cien palabras. ¡Quiere aprender más!",
            "Lei è un alunno molto bravo, capitano! Billy adesso sa cento parole. Vuole imparare ancora!"),
        "planet": (
            "The first forest is growing",
            "Der erste Wald wächst",
            "La première forêt pousse",
            "Crece el primer bosque",
            "Cresce la prima foresta",
            "Растёт первый лес",
            "Росте перший ліс"),
    },
    "leisure": {
        "title": (
            "Ann's Birthday",
            "Anns Geburtstag",
            "L'anniversaire d'Ann",
            "El cumpleaños de Ann",
            "Il compleanno di Ann",
            "День рождения Энн",
            "День народження Енн"),
        "start": (
            "There is a party on the ship. Ann is having a birthday, Tommy is playing the guitar, and Billy and Walter are playing chess. Everybody is asking: where is the captain?",
            "Auf dem Schiff wird gefeiert. Ann hat Geburtstag, Tommy spielt Gitarre, Billy und Walter spielen Schach. Alle fragen: Wo ist der Kapitän?",
            "C'est la fête sur le vaisseau. C'est l'anniversaire d'Ann, Tommy joue de la guitare, Billy et Walter jouent aux échecs. Tout le monde demande : où est le capitaine ?",
            "Hay fiesta en la nave. Es el cumpleaños de Ann, Tommy toca la guitarra, Billy y Walter juegan al ajedrez. Todos preguntan: ¿dónde está el capitán?",
            "Sulla nave c'è una festa. È il compleanno di Ann, Tommy suona la chitarra, Billy e Walter giocano a scacchi. Tutti chiedono: dov'è il capitano?",
            "На корабле праздник. У Энн день рождения, Томми играет на гитаре, Билли и Уолтер сидят за шахматами. Все спрашивают: где капитан?",
            "На кораблі свято. В Енн день народження, Томмі грає на гітарі, Біллі й Волтер сидять за шахами. Усі питають: де капітан?"),
        "signal": (
            "Captain, the music is playing and the cake is on the table! Do you like dancing? Come to us!",
            "Kapitän, die Musik spielt, und der Kuchen steht auf dem Tisch! Tanzen Sie gern? Kommen Sie zu uns!",
            "Capitaine, il y a de la musique et le gâteau est sur la table! Vous aimez danser? Venez avec nous!",
            "¡Capitán, hay música y la tarta está en la mesa! ¿Le gusta bailar? ¡Venga con nosotros!",
            "Capitano, c'è la musica e la torta è sul tavolo! Le piace ballare? Venga con noi!"),
        "done": (
            "The party was long, and nobody was sad. Below, the planet has put on its best clothes too: flowers are opening on the hills.",
            "Das Fest war lang, und niemand war traurig. Unten hat sich auch der Planet schön gemacht: Auf den Hügeln blühen Blumen.",
            "La fête a été longue, et personne n'était triste. En bas, la planète s'est faite belle elle aussi : des fleurs s'ouvrent sur les collines.",
            "La fiesta fue larga y nadie estuvo triste. Abajo, el planeta también se ha puesto guapo: en las colinas se abren las flores.",
            "La festa è stata lunga e nessuno era triste. Laggiù anche il pianeta si è fatto bello: sulle colline sbocciano i fiori.",
            "Праздник был долгим, и никто не грустил. Внизу планета тоже принарядилась: на холмах распускаются цветы.",
            "Свято було довгим, і ніхто не сумував. Унизу планета теж причепурилася: на пагорбах розквітають квіти."),
        "reply": (
            "You dance very well, captain! Ann says it was her best birthday.",
            "Sie tanzen sehr gut, Kapitän! Ann sagt, es war ihr schönster Geburtstag.",
            "Vous dansez très bien, capitaine! Ann dit que c'était son plus bel anniversaire.",
            "¡Baila muy bien, capitán! Ann dice que fue su mejor cumpleaños.",
            "Lei balla molto bene, capitano! Ann dice che è stato il suo compleanno più bello."),
        "planet": (
            "Flowers are opening on the hills",
            "Auf den Hügeln blühen Blumen",
            "Des fleurs s'ouvrent sur les collines",
            "En las colinas se abren las flores",
            "Sulle colline sbocciano i fiori",
            "На холмах распускаются цветы",
            "На пагорбах розквітають квіти"),
    },
    "nature": {
        "title": (
            "Weather Report",
            "Der Wetterbericht",
            "Le bulletin météo",
            "El parte del tiempo",
            "Il bollettino del tempo",
            "Прогноз погоды",
            "Прогноз погоди"),
        "start": (
            "Once there was no weather below at all. Now Orion reads the forecast every morning: wind, clouds, and today, perhaps, the first rain. Everybody is standing at the big window.",
            "Früher gab es unten gar kein Wetter. Jetzt liest Orion jeden Morgen den Bericht vor: Wind, Wolken und heute vielleicht der erste Regen. Alle stehen am großen Fenster.",
            "Avant, en bas, il n'y avait pas de météo du tout. Maintenant, Orion lit les prévisions chaque matin : du vent, des nuages et, aujourd'hui, peut-être la première pluie. Tout le monde est au grand hublot.",
            "Antes abajo no había ningún tiempo. Ahora Orion lee el parte cada mañana: viento, nubes y hoy, quizás, la primera lluvia. Todos están junto a la ventana grande.",
            "Prima laggiù il tempo non c'era proprio. Adesso Orion legge le previsioni ogni mattina: vento, nuvole e oggi, forse, la prima pioggia. Tutti sono alla grande finestra.",
            "Раньше внизу не было никакой погоды. Теперь Орион каждое утро читает прогноз: ветер, облака, а сегодня, может быть, первый дождь. Все стоят у большого иллюминатора.",
            "Раніше внизу не було ніякої погоди. Тепер Оріон щоранку читає прогноз: вітер, хмари, а сьогодні, можливо, перший дощ. Усі стоять біля великого ілюмінатора."),
        "signal": (
            "Captain, look! There are clouds over the mountains. What will the weather be like tomorrow?",
            "Kapitän, sehen Sie! Über den Bergen sind Wolken. Wie wird das Wetter morgen?",
            "Capitaine, regardez! Il y a des nuages sur les montagnes. Quel temps va-t-il faire demain?",
            "¡Capitán, mire! Hay nubes sobre las montañas. ¿Qué tiempo va a hacer mañana?",
            "Capitano, guardi! Ci sono nuvole sulle montagne. Che tempo farà domani?"),
        "done": (
            "The forecast was right: it is raining. It is the first real rain on the planet, and after it there are birds over the lake.",
            "Der Bericht hatte recht: Es regnet. Es ist der erste richtige Regen auf dem Planeten, und danach fliegen Vögel über dem See.",
            "La météo avait raison : il pleut. C'est la première vraie pluie sur la planète, et après elle des oiseaux volent au-dessus du lac.",
            "El parte tenía razón: llueve. Es la primera lluvia de verdad en el planeta, y después hay pájaros sobre el lago.",
            "Le previsioni avevano ragione: piove. È la prima vera pioggia sul pianeta, e dopo ci sono uccelli sopra il lago.",
            "Прогноз не обманул: идёт дождь. Это первый настоящий дождь на планете, а после него над озером летают птицы.",
            "Прогноз не підвів: іде дощ. Це перший справжній дощ на планеті, а після нього над озером літають птахи."),
        "reply": (
            "It is raining, captain! Billy is laughing at the window. Tomorrow it will be sunny!",
            "Es regnet, Kapitän! Billy lacht am Fenster. Morgen scheint die Sonne!",
            "Il pleut, capitaine! Billy rit à la fenêtre. Demain, il y aura du soleil!",
            "¡Llueve, capitán! Billy se ríe en la ventana. ¡Mañana hará sol!",
            "Piove, capitano! Billy ride alla finestra. Domani ci sarà il sole!"),
        "planet": (
            "The first birds are flying over the lake",
            "Über dem See fliegen die ersten Vögel",
            "Les premiers oiseaux volent au-dessus du lac",
            "Sobre el lago vuelan los primeros pájaros",
            "Sul lago volano i primi uccelli",
            "Над озером летают первые птицы",
            "Над озером літають перші птахи"),
    },
    "work": {
        "title": (
            "Everyone Has a Job",
            "Jeder hat eine Aufgabe",
            "Chacun son travail",
            "Cada uno con su trabajo",
            "A ciascuno il suo lavoro",
            "Каждому дело",
            "Кожному своя справа"),
        "start": (
            "Soon the settlers will have a lot of work. Jack is writing a list: who will build, who will teach, who will cook. There is one free line in it, and your name will be there.",
            "Bald haben die Siedler viel Arbeit. Jack schreibt eine Liste: wer baut, wer unterrichtet, wer kocht. Eine Zeile ist noch frei, dort steht bald Ihr Name.",
            "Bientôt, les colons auront beaucoup de travail. Jack écrit une liste : qui va construire, qui va enseigner, qui va cuisiner. Il reste une ligne libre : ce sera la vôtre.",
            "Pronto los colonos tendrán mucho trabajo. Jack escribe una lista: quién construye, quién enseña, quién cocina. Queda una línea libre, y ahí estará su nombre.",
            "Presto i coloni avranno molto lavoro. Jack scrive una lista: chi costruisce, chi insegna, chi cucina. C'è ancora una riga libera, e lì ci sarà il vostro nome.",
            "Скоро у поселенцев будет много работы. Джек пишет список: кто будет строить, кто учить, кто готовить. В нём осталась одна свободная строка, для вашего имени.",
            "Скоро в поселенців буде багато роботи. Джек пише список: хто будуватиме, хто навчатиме, хто готуватиме. У ньому лишився один вільний рядок, для вашого імені."),
        "signal": (
            "Captain, we are making a list for the new town. What do you do? When can you start?",
            "Kapitän, wir machen eine Liste für die neue Stadt. Was sind Sie von Beruf? Wann können Sie anfangen?",
            "Capitaine, nous faisons une liste pour la nouvelle ville. Quelle est votre profession? Quand pouvez-vous commencer?",
            "Capitán, hacemos una lista para la nueva ciudad. ¿A qué se dedica? ¿Cuándo puede empezar?",
            "Capitano, facciamo una lista per la nuova città. Che lavoro fa? Quando può cominciare?"),
        "done": (
            "The list is ready: everyone has a job they like. Below, the terraformer has nearly finished its own work: the valley is green from one side to the other.",
            "Die Liste ist fertig: Jeder hat eine Arbeit, die ihm gefällt. Unten ist auch der Terraformer fast fertig: Das Tal ist von einer Seite zur anderen grün.",
            "La liste est prête : chacun a un travail qu'il aime. En bas, le terraformeur a presque fini le sien : la vallée est verte d'un bout à l'autre.",
            "La lista está lista: cada uno tiene un trabajo que le gusta. Abajo, el terraformador casi ha terminado el suyo: el valle está verde de un lado a otro.",
            "La lista è pronta: ognuno ha un lavoro che gli piace. Laggiù anche il terraformatore ha quasi finito il suo: la valle è verde da una parte all'altra.",
            "Список готов: у каждого дело по душе. Внизу и терраформер почти закончил своё: долина зелена от края до края.",
            "Список готовий: у кожного справа до душі. Унизу й терраформер майже закінчив свою: долина зелена від краю до краю."),
        "reply": (
            "Your name is the first on the list, captain! Now everybody has a job.",
            "Ihr Name steht ganz oben auf der Liste, Kapitän! Jetzt hat jeder eine Arbeit.",
            "Votre nom est le premier sur la liste, capitaine! Maintenant, chacun a un travail.",
            "¡Su nombre es el primero de la lista, capitán! Ahora todos tienen trabajo.",
            "Il Suo nome è il primo della lista, capitano! Adesso tutti hanno un lavoro."),
        "planet": (
            "The valley is green from side to side",
            "Das Tal ist ganz grün",
            "La vallée est toute verte",
            "Todo el valle está verde",
            "Tutta la valle è verde",
            "Долина зелена от края до края",
            "Долина зелена від краю до краю"),
    },
}


#: Конец истории: пробный экзамен из всех тем (сам экзамен — в ядре GO).
FINAL: dict[str, tuple[str, ...]] = {
    "title": (
        "We Are Home",
        "Wir sind zu Hause",
        "Nous sommes chez nous",
        "Estamos en casa",
        "Siamo a casa",
        "Мы дома",
        "Ми вдома"),
    "start": (
        "The planet below is green and blue. One last exam, and the ship can land. It has four parts: listening, reading, writing and speaking, and there is something from every topic in it.",
        "Der Planet unten ist grün und blau. Noch eine letzte Prüfung, dann kann das Schiff landen. Sie hat vier Teile: Hören, Lesen, Schreiben und Sprechen, und aus jedem Thema ist etwas dabei.",
        "En bas, la planète est verte et bleue. Encore un dernier examen, et le vaisseau pourra se poser. Il a quatre parties : écouter, lire, écrire et parler, avec un peu de chaque thème.",
        "Abajo el planeta está verde y azul. Un último examen y la nave podrá aterrizar. Tiene cuatro partes: escuchar, leer, escribir y hablar, y hay algo de cada tema.",
        "Il pianeta laggiù è verde e blu. Un ultimo esame, e la nave potrà atterrare. Ha quattro parti: ascoltare, leggere, scrivere e parlare, e c'è qualcosa di ogni tema.",
        "Планета внизу зелёная и синяя. Остался последний экзамен, и корабль сможет сесть. В нём четыре части: слушание, чтение, письмо и разговор, и есть понемногу из каждой темы.",
        "Планета внизу зелена й синя. Лишився останній іспит, і корабель зможе сісти. У ньому чотири частини: слухання, читання, письмо й розмова, і є потроху з кожної теми."),
    "signal": (
        "Captain, this is the last exam. You know everything already. Are you ready?",
        "Kapitän, das ist die letzte Prüfung. Sie wissen schon alles. Sind Sie bereit?",
        "Capitaine, c'est le dernier examen. Vous savez déjà tout. Vous êtes prêt?",
        "Capitán, este es el último examen. Ya lo sabe todo. ¿Está listo?",
        "Capitano, questo è l'ultimo esame. Lei sa già tutto. È pronto?"),
    "done": (
        "The ship has landed. The children run on real grass, and the air smells of rain. You spoke the language of this world, and it came alive. Welcome home, captain.",
        "Das Schiff ist gelandet. Die Kinder laufen über echtes Gras, und die Luft riecht nach Regen. Sie haben die Sprache dieser Welt gesprochen, und sie ist lebendig geworden. Willkommen zu Hause, Kapitän.",
        "Le vaisseau s'est posé. Les enfants courent dans la vraie herbe et l'air sent la pluie. Vous avez parlé la langue de ce monde, et il a pris vie. Bienvenue chez vous, capitaine.",
        "La nave ha aterrizado. Los niños corren por hierba de verdad y el aire huele a lluvia. Usted habló la lengua de este mundo, y el mundo cobró vida. Bienvenido a casa, capitán.",
        "La nave è atterrata. I bambini corrono sull'erba vera e l'aria profuma di pioggia. Avete parlato la lingua di questo mondo, ed è diventato vivo. Bentornato a casa, capitano.",
        "Корабль сел. Дети бегут по настоящей траве, воздух пахнет дождём. Вы говорили на языке этого мира, и он ожил. Добро пожаловать домой, капитан.",
        "Корабель сів. Діти біжать по справжній траві, повітря пахне дощем. Ви говорили мовою цього світу, і він ожив. Ласкаво просимо додому, капітане."),
    "reply": (
        "We are home, captain! Thank you. This is our new world.",
        "Wir sind zu Hause, Kapitän! Danke. Das ist unsere neue Welt.",
        "Nous sommes chez nous, capitaine! Merci. C'est notre nouveau monde.",
        "¡Estamos en casa, capitán! Gracias. Este es nuestro nuevo mundo.",
        "Siamo a casa, capitano! Grazie. Questo è il nostro nuovo mondo."),
    "planet": (
        "The planet is alive",
        "Der Planet lebt",
        "La planète est vivante",
        "El planeta está vivo",
        "Il pianeta è vivo",
        "Планета живая",
        "Планета жива"),
}


def passed(state: dict, lang: str) -> list[str]:
    """Закрытые главы: проверка темы сдана хотя бы раз."""
    return [t for t in exam.THEMES if exam.sheet(state, lang, t)["stage"] > 0]


def page(state: dict, lang: str, theme: str, ui: str) -> dict[str, str]:
    """Слова страницы: название, рассказ и слова поселенцев; у закрытой главы — её конец."""
    ch, at, here = CHAPTERS[theme], exam.fam.LANGS.index(ui), exam.TARGET.index(lang)
    done = theme in passed(state, lang)
    return {"title": ch["title"][at], "text": ch["done" if done else "start"][at], "signal": ch["reply" if done else "signal"][here], "planet": ch["planet"][at] if done else ""}


def prologue(ui: str) -> str:
    return PROLOGUE[exam.fam.LANGS.index(ui)]


def threads(state: dict) -> int:
    """Закрытые темы на всех языках: у сущности по нити за каждую."""
    return sum(len(passed(state, lang)) for lang in exam.TARGET)


assert list(CHAPTERS) == list(exam.THEMES)[:len(CHAPTERS)]
