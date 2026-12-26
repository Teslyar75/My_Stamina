"""Тренажёры скорочтения: что тренируем, задания из книги пилота и подсчёт результата.

Файл общий: My_Stamina `stamina/speedread/drill_core.py` и Star Typing Web `backend/app/drill_core.py`
совпадают байт в байт. Только стандартная библиотека; экраны (Tk и React) лишь показывают задания.

Из чего исходим. Обзор Rayner и др. (2016): скорость держится на узнавании слов и понимании, движения
глаз занимают не больше 10 % времени, а быстрее без потери смысла получается беглый просмотр. Поэтому
главные группы — чтение на время с проверкой понимания, узнавание слов, поиск и просмотр. Таблицы и
«поле зрения» оставлены разминкой: доказательств, что они сами ускоряют чтение, нет.

Все подписи — русские ключи i18n.
"""
from __future__ import annotations

import random
import re

GROUPS = (
    ("read", "ЧТЕНИЕ НА СКОРОСТЬ", "Читаете отрывок своей книги и отвечаете на вопросы. Здесь растёт настоящая скорость."),
    ("word", "УЗНАВАНИЕ СЛОВ", "Чем быстрее узнаётся слово, тем быстрее идёт чтение."),
    ("scan", "ПОИСК И ПРОСМОТР", "Быстро найти нужное и схватить суть, не читая всё подряд."),
    ("warm", "РАЗМИНКА ВНИМАНИЯ", "Настраивает взгляд перед чтением. Сама по себе скорость чтения не повышает."),
)

#: code, группа, вид экрана, минуты, название, кратко, зачем, как
DRILLS = (
    ("E-WPM", "read", "read", 2, "Контрольный замер", "Ваша скорость сейчас, с проверкой понимания",
     "Показывает честную скорость: слова в минуту, умноженные на понимание. С этим числом сравнивайте рост.",
     "Читайте отрывок в обычном темпе. Дочитали — нажмите Enter и ответьте на вопросы."),
    ("E-RR", "read", "read", 4, "Тройной разгон", "Один отрывок трижды, каждый раз быстрее",
     "Повторное чтение на время — самый изученный способ читать беглее: знакомые слова узнаются сразу.",
     "Прочитайте отрывок три раза, каждый раз быстрее. После третьего ответьте на вопросы."),
    ("E-PCR", "read", "read", 2, "Указка", "Подсветка ведёт по строке чуть быстрее привычного",
     "Ровный темп отучает зависать на словах и без нужды возвращаться назад.",
     "Ведите взгляд за подсветкой. ↑ ↓ меняют темп. Поняли текст — в следующий раз темп вырастет сам."),
    ("E-TAC", "word", "ladder", 2, "Вспышка", "Фраза мелькнёт — выберите, что это было",
     "Учит схватывать несколько слов одним взглядом, а не читать по одному.",
     "Смотрите в центр. Фраза мелькнёт и исчезнет, выберите её из четырёх похожих. Верно — фразы длиннее, ошибка — короче."),
    ("E-LEX", "word", "trial", 1, "Слово или нет", "Настоящее слово или подделка",
     "Доводит узнавание слов до автоматизма: меньше сил на буквы, больше на смысл.",
     "Решайте как можно быстрее: ← это слово, → такого слова нет. Подделка отличается парой букв."),
    ("E-GAP", "word", "trial", 2, "Слово по смыслу", "Какое слово пропущено в предложении",
     "Опытный читатель угадывает следующее слово по смыслу и поэтому читает быстрее.",
     "В предложении из вашей книги пропущено слово. Выберите подходящее из четырёх, клавиши 1–4."),
    ("E-SKM", "scan", "read", 2, "Беглый просмотр", "Схватить суть за треть обычного времени",
     "Не всё нужно читать подряд. Умение просмотреть текст и понять, о чём он, экономит больше всего времени.",
     "Отрывок откроется ненадолго, прочитать его целиком нельзя. Ловите первые слова предложений и главные слова, затем ответьте на вопросы."),
    ("E-FND", "scan", "find", 2, "Поиск слов", "Найти нужное слово в сплошном тексте",
     "Так ищут в тексте имя, дату или термин: взгляд скользит по строкам и цепляется за нужное.",
     "Сверху — слово, которое есть в тексте. Найдите его и щёлкните. Ошибка добавляет две секунды."),
    ("E-PYR", "warm", "ladder", 2, "Пирамида", "Буквы слева и справа одним взглядом",
     "Измеряет, как далеко от центра вы ещё различаете буквы, не двигая глазами.",
     "Смотрите на крестик. По бокам мелькнут буквы, выберите верную пару. Верно — буквы дальше друг от друга."),
    ("E-EYE", "warm", "trial", 1, "Прыжки по строке", "Сравнить слова на краях строки",
     "Тренирует точный прыжок взгляда от края до края — так глаз переходит на новую строку.",
     "Сравните слово слева со словом справа: ← одинаковые, → разные. Различие — в одной букве."),
    ("E-SHL", "warm", "grid", 2, "Таблица Шульте", "Числа или буквы по порядку",
     "Разминка внимания: учит видеть всю таблицу сразу.",
     "Смотрите в центр и щёлкайте по порядку. Ошибка добавляет две секунды."),
    ("E-GRB", "warm", "grid", 3, "Таблица Горбова", "Два счёта сразу: белые вверх, красные вниз",
     "Разминка переключения внимания между двумя задачами.",
     "Чередуйте: белое 1, красное самое большое, белое 2, следующее красное — и так до конца."),
)
KIND = {d[0]: d[2] for d in DRILLS}

LETTERS = {"ru": "АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЭЮЯ", "uk": "АБВГДЕЄЖЗИІЇКЛМНОПРСТУФХЦЧШЮЯ"}
VOWELS = "аеёиоуыэюяіїєaeiouyäöüàâéèêëîïôùûáíóúìò"
CONS = {"cyr": "бвгджзклмнпрстфхцчшщ", "lat": "bcdfghjklmnpqrstvwxz"}
SIZES = {"E-WPM": 180, "E-RR": 120, "E-PCR": 160, "E-SKM": 230, "E-FND": 170}
ROUNDS = {"E-TAC": 20, "E-PYR": 18, "E-LEX": 30, "E-GAP": 12, "E-EYE": 24, "E-FND": 8}
#: ступени «Вспышки»: слов в фразе, показ в мс
FLASH = ((1, 300), (1, 200), (2, 350), (2, 250), (3, 400), (3, 300), (4, 450), (4, 350), (5, 500), (5, 400))
#: ступени «Пирамиды»: ширина в знаках; показ короче, чем глаз успевает перескочить
WIDTHS = (8, 12, 16, 20, 24, 28, 32, 36, 40)
PEEK_MS = 170

#: запас, когда книги ещё нет
TEXTS = {
    "ru": "Старый маяк стоял на краю скалы уже больше ста лет. Каждый вечер смотритель поднимался по узкой лестнице и зажигал большой фонарь. Днём он чинил лодку, читал газеты и разговаривал с чайками. Корабли проходили мимо редко, но каждый капитан знал этот свет. Однажды осенью начался сильный шторм, и ветер выбил стекло наверху. Смотритель закрыл фонарь своим плащом и простоял так до самого утра. На рассвете он увидел у берега рыбацкую лодку и четырёх усталых людей. Они сказали, что плыли на свет и ни разу не потеряли его из виду. Смотритель напоил их горячим чаем и дал сухую одежду. Через неделю рыбаки вернулись с новым стеклом и помогли его поставить. С тех пор они привозили ему свежую рыбу каждую пятницу. Зимой дорога к маяку исчезала под снегом, и гостей почти не бывало. Тогда старик садился у печки и записывал погоду в толстую тетрадь. Он отмечал силу ветра, цвет облаков и высоту волны. Весной в тетрадь заглянул молодой учёный и попросил разрешения её переписать. Оказалось, что таких точных наблюдений нет больше нигде на побережье. Учёный прожил на маяке целый месяц и научился предсказывать бурю по крику птиц. Когда он уехал, смотритель впервые почувствовал, что дом стал слишком тихим. Вскоре пришло письмо с приглашением выступить перед студентами в городе. Старик долго отказывался, но потом почистил сапоги и сел на поезд. В зале было полно народу, и сначала голос его дрожал. Он рассказал о шторме, о рыбаках и о тетради с погодой. Студенты слушали молча, а потом долго хлопали. Домой он вернулся с новой тетрадью и твёрдым решением продолжать записи.",
    "uk": "Старий маяк стояв на краю скелі вже понад сто років. Щовечора доглядач піднімався вузькими сходами й запалював великий ліхтар. Удень він лагодив човен, читав газети й розмовляв із чайками. Кораблі проходили повз нечасто, але кожен капітан знав це світло. Однієї осені почався сильний шторм, і вітер вибив скло нагорі. Доглядач закрив ліхтар своїм плащем і простояв так до самого ранку. На світанку він побачив біля берега рибальський човен і чотирьох втомлених людей. Вони сказали, що пливли на світло й жодного разу не загубили його. Доглядач напоїв їх гарячим чаєм і дав сухий одяг. Через тиждень рибалки повернулися з новим склом і допомогли його поставити. Відтоді вони привозили йому свіжу рибу щоп'ятниці. Узимку дорога до маяка зникала під снігом, і гостей майже не бувало. Тоді старий сідав біля печі й записував погоду в товстий зошит. Він позначав силу вітру, колір хмар і висоту хвилі. Навесні в зошит зазирнув молодий учений і попросив дозволу його переписати. Виявилося, що таких точних спостережень немає більше ніде на узбережжі. Учений прожив на маяку цілий місяць і навчився передбачати бурю за криком птахів. Коли він поїхав, доглядач уперше відчув, що дім став надто тихим. Незабаром надійшов лист із запрошенням виступити перед студентами в місті. Старий довго відмовлявся, але потім почистив чоботи й сів на потяг. У залі було повно людей, і спочатку його голос тремтів. Він розповів про шторм, про рибалок і про зошит із погодою. Студенти слухали мовчки, а потім довго плескали. Додому він повернувся з новим зошитом і твердим рішенням продовжувати записи.",
    "en": "The old lighthouse had stood on the edge of the cliff for more than a hundred years. Every evening the keeper climbed the narrow stairs and lit the great lamp. During the day he repaired his boat, read newspapers and talked to the gulls. Ships passed only rarely, but every captain knew that light. One autumn a violent storm began and the wind broke the glass at the top. The keeper covered the lamp with his own coat and stood there until morning. At dawn he saw a fishing boat near the shore and four tired men. They said they had followed the light and had never lost sight of it. The keeper gave them hot tea and dry clothes. A week later the fishermen returned with new glass and helped him to fit it. From then on they brought him fresh fish every Friday. In winter the road to the lighthouse vanished under the snow and visitors were rare. Then the old man sat by the stove and wrote the weather in a thick notebook. He noted the strength of the wind, the colour of the clouds and the height of the waves. In spring a young scientist opened the notebook and asked permission to copy it. It turned out that nobody else on the coast had kept such careful records. The scientist stayed for a whole month and learned to predict storms from the cries of birds. When he left, the keeper felt for the first time that the house was too quiet. Soon a letter came inviting him to speak to students in the city. The old man refused for a long time, but then he cleaned his boots and took the train. The hall was crowded, and at first his voice trembled. He told them about the storm, the fishermen and the notebook. The students listened in silence and then clapped for a long time. He came home with a new notebook and a firm decision to continue his records.",
    "de": "Der alte Leuchtturm stand schon seit mehr als hundert Jahren am Rand der Klippe. Jeden Abend stieg der Wärter die schmale Treppe hinauf und zündete die große Lampe an. Am Tag reparierte er sein Boot, las Zeitungen und sprach mit den Möwen. Schiffe fuhren nur selten vorbei, aber jeder Kapitän kannte dieses Licht. In einem Herbst begann ein heftiger Sturm, und der Wind zerbrach oben das Glas. Der Wärter deckte die Lampe mit seinem Mantel ab und blieb bis zum Morgen stehen. Bei Sonnenaufgang sah er ein Fischerboot am Ufer und vier müde Männer. Sie sagten, sie seien dem Licht gefolgt und hätten es nie verloren. Der Wärter gab ihnen heißen Tee und trockene Kleidung. Eine Woche später kamen die Fischer mit neuem Glas zurück und halfen beim Einbau. Seitdem brachten sie ihm jeden Freitag frischen Fisch. Im Winter verschwand der Weg zum Leuchtturm unter dem Schnee, und Gäste kamen kaum. Dann saß der alte Mann am Ofen und schrieb das Wetter in ein dickes Heft. Er notierte die Stärke des Windes, die Farbe der Wolken und die Höhe der Wellen. Im Frühling öffnete ein junger Forscher das Heft und bat darum, es abschreiben zu dürfen. Es zeigte sich, dass niemand sonst an der Küste so genaue Notizen besaß. Der Forscher blieb einen ganzen Monat und lernte, Stürme am Ruf der Vögel zu erkennen. Als er abreiste, spürte der Wärter zum ersten Mal, dass das Haus zu still war. Bald kam ein Brief mit der Einladung, vor Studenten in der Stadt zu sprechen. Der alte Mann lehnte lange ab, doch dann putzte er seine Stiefel und nahm den Zug. Der Saal war voll, und zuerst zitterte seine Stimme. Er erzählte vom Sturm, von den Fischern und vom Heft mit dem Wetter. Die Studenten hörten schweigend zu und klatschten danach lange. Er kehrte mit einem neuen Heft und dem festen Entschluss zurück, weiter zu schreiben.",
    "es": "El viejo faro llevaba más de cien años al borde del acantilado. Cada tarde el farero subía la estrecha escalera y encendía la gran lámpara. Durante el día reparaba su barca, leía periódicos y hablaba con las gaviotas. Los barcos pasaban pocas veces, pero todos los capitanes conocían aquella luz. Un otoño empezó una fuerte tormenta y el viento rompió el cristal de arriba. El farero cubrió la lámpara con su abrigo y se quedó allí hasta la mañana. Al amanecer vio una barca de pesca cerca de la orilla y cuatro hombres cansados. Dijeron que habían seguido la luz y que nunca la habían perdido de vista. El farero les dio té caliente y ropa seca. Una semana después los pescadores volvieron con un cristal nuevo y ayudaron a colocarlo. Desde entonces le llevaban pescado fresco todos los viernes. En invierno el camino del faro desaparecía bajo la nieve y casi no había visitas. Entonces el viejo se sentaba junto a la estufa y anotaba el tiempo en un cuaderno grueso. Apuntaba la fuerza del viento, el color de las nubes y la altura de las olas. En primavera un joven científico abrió el cuaderno y pidió permiso para copiarlo. Resultó que nadie más en la costa guardaba notas tan precisas. El científico se quedó un mes entero y aprendió a prever tormentas por el grito de las aves. Cuando se marchó, el farero sintió por primera vez que la casa estaba demasiado callada. Pronto llegó una carta que lo invitaba a hablar ante estudiantes en la ciudad. El viejo se negó mucho tiempo, pero luego limpió sus botas y tomó el tren. La sala estaba llena y al principio le temblaba la voz. Contó la tormenta, la historia de los pescadores y la del cuaderno. Los estudiantes escucharon en silencio y después aplaudieron largo rato. Volvió a casa con un cuaderno nuevo y la firme decisión de seguir escribiendo.",
    "fr": "Le vieux phare se dressait au bord de la falaise depuis plus de cent ans. Chaque soir le gardien montait l'escalier étroit et allumait la grande lampe. Pendant la journée il réparait sa barque, lisait des journaux et parlait aux mouettes. Les navires passaient rarement, mais chaque capitaine connaissait cette lumière. Un automne, une violente tempête commença et le vent brisa la vitre du sommet. Le gardien couvrit la lampe avec son manteau et resta debout jusqu'au matin. À l'aube il aperçut près du rivage un bateau de pêche et quatre hommes fatigués. Ils racontèrent qu'ils avaient suivi la lumière sans jamais la perdre de vue. Le gardien leur donna du thé chaud et des vêtements secs. Une semaine plus tard les pêcheurs revinrent avec une vitre neuve et l'aidèrent à la poser. Depuis ce jour ils lui apportaient du poisson frais chaque vendredi. En hiver le chemin du phare disparaissait sous la neige et les visiteurs étaient rares. Alors le vieil homme s'asseyait près du poêle et notait le temps dans un gros cahier. Il inscrivait la force du vent, la couleur des nuages et la hauteur des vagues. Au printemps un jeune savant ouvrit le cahier et demanda la permission de le recopier. Personne d'autre sur la côte ne possédait des notes aussi précises. Le savant resta un mois entier et apprit à prévoir les tempêtes au cri des oiseaux. Quand il partit, le gardien sentit pour la première fois que la maison était trop silencieuse. Bientôt une lettre arriva pour l'inviter à parler devant des étudiants en ville. Le vieil homme refusa longtemps, puis il nettoya ses bottes et prit le train. La salle était pleine et sa voix trembla d'abord. Il raconta la tempête, les pêcheurs et le cahier. Les étudiants écoutèrent en silence, puis applaudirent longuement. Il rentra chez lui avec un cahier neuf et la ferme décision de continuer.",
    "it": "Il vecchio faro stava sul bordo della scogliera da più di cento anni. Ogni sera il guardiano saliva la stretta scala e accendeva la grande lampada. Di giorno riparava la barca, leggeva i giornali e parlava con i gabbiani. Le navi passavano di rado, ma ogni capitano conosceva quella luce. Un autunno cominciò una forte tempesta e il vento ruppe il vetro in cima. Il guardiano coprì la lampada con il suo mantello e rimase lì fino al mattino. All'alba vide vicino alla riva una barca da pesca e quattro uomini stanchi. Dissero che avevano seguito la luce senza mai perderla di vista. Il guardiano diede loro tè caldo e vestiti asciutti. Una settimana dopo i pescatori tornarono con un vetro nuovo e lo aiutarono a montarlo. Da allora gli portavano pesce fresco ogni venerdì. In inverno la strada del faro spariva sotto la neve e gli ospiti erano rari. Allora il vecchio sedeva accanto alla stufa e scriveva il tempo in un grosso quaderno. Annotava la forza del vento, il colore delle nuvole e l'altezza delle onde. In primavera un giovane scienziato aprì il quaderno e chiese il permesso di copiarlo. Nessun altro sulla costa conservava appunti così precisi. Lo scienziato rimase un mese intero e imparò a prevedere le tempeste dal grido degli uccelli. Quando partì, il guardiano sentì per la prima volta che la casa era troppo silenziosa. Presto arrivò una lettera che lo invitava a parlare agli studenti in città. Il vecchio rifiutò a lungo, poi pulì gli stivali e prese il treno. La sala era piena e all'inizio la voce gli tremava. Raccontò la tempesta, i pescatori e il quaderno. Gli studenti ascoltarono in silenzio e poi applaudirono a lungo. Tornò a casa con un quaderno nuovo e la ferma decisione di continuare a scrivere.",
}

_WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
_END = re.compile(r"([.!?…][\"'»”’)\]]*)\s+")


# ------------------------------------------------------------------ материал
def core(token: str) -> str:
    m = _WORD.search(token)
    return m.group(0).lower() if m else ""


def sentences(text: str) -> list[str]:
    out = []
    for para in re.split(r"\n\s*\n", text.replace("\r", "").replace("_", "")):      # _курсив_ у Gutenberg
        para = " ".join(para.split())
        out += [s.strip() for s in _END.sub(r"\1\n", para).split("\n") if 4 <= len(s.split()) <= 45 and "[" not in s]
    if len(out) < 20:             # подготовленный текст без точек: режем на равные куски
        words = text.split()
        if len(words) >= 400:
            out = [" ".join(words[i:i + 12]) for i in range(0, len(words) - 11, 12)]
    return out


class Material:
    """Предложения и слова книги. place — слово, на котором остановилось чтение: отрывки берём рядом."""

    def __init__(self, text: str, lang: str, rng: random.Random, place: int = 0) -> None:
        self.rng = rng
        words = (text or "").split()
        lo = max(0, min(place, len(words)) - 20_000)
        if len(words) > 40_000:
            lo = min(lo, len(words) - 40_000)
            text = " ".join(words[lo:lo + 40_000]) if "\n" not in text else _cut(text, lo, 40_000)
        self.sents = sentences(text or "")
        self.own = len(self.sents) >= 20
        if not self.own:
            text = TEXTS.get(lang, TEXTS["en"])
            self.sents = sentences(text)
        self.near = 0
        if self.own and place > lo:
            seen = 0
            for i, s in enumerate(self.sents):
                seen += len(s.split())
                if seen >= place - lo:
                    self.near = i
                    break
        count: dict[str, int] = {}
        for s in self.sents:
            for i, tok in enumerate(s.split()):
                w = core(tok)
                # первое слово и слова с большой буквы могут быть именами
                if w and i and tok.lstrip("\"'«“‘(")[:1].islower() and w.isalpha():
                    count[w] = count.get(w, 0) + 1
        self.vocab = {core(t) for s in self.sents for t in s.split()}
        often = [w for w, n in count.items() if n > 1 and 4 <= len(w) <= 10]
        self.pool = often if len(often) >= 150 else [w for w in count if 4 <= len(w) <= 10]
        self.cyr = sum(1 for w in self.pool if re.match(r"[а-яёіїєґ]", w)) * 2 > len(self.pool)

    def passage(self, size: int) -> tuple[str, list[str], list[str]]:
        """(отрывок, его предложения, предложения вне отрывка)."""
        total = [len(s.split()) for s in self.sents]
        last, tail = 0, 0
        for i in range(len(total) - 1, -1, -1):
            tail += total[i]
            if tail >= size:
                last = i
                break
        lo, hi = (max(0, self.near - 250), min(last, self.near + 60)) if self.own else (0, last)
        start = self.rng.randint(min(lo, hi), max(lo, hi))
        end, n = start, 0
        while end < len(self.sents) and n < size:
            n += total[end]
            end += 1
        if not self.own and end - start > len(self.sents) - 6:
            end = len(self.sents) - 6            # запасной текст короткий: оставить фразы для вопросов
        inside = self.sents[start:end]
        have = set(inside)
        return " ".join(inside), inside, [s for s in self.sents if s not in have]

    # -- слова -------------------------------------------------------------------
    def swap(self, word: str, n: int = 1) -> str:
        """Заменить n букв: гласную на гласную, согласную на согласную."""
        abc = CONS["cyr" if self.cyr else "lat"]
        vow = "аеиоуыя" if self.cyr else "aeiou"
        chars = list(word)
        for i in self.rng.sample(range(len(chars)), min(n, len(chars))):
            group = vow if chars[i].lower() in VOWELS else abc
            chars[i] = self.rng.choice([c for c in group if c != chars[i].lower()])
        return "".join(chars)

    def fake(self, word: str) -> str:
        for _ in range(30):
            w = self.swap(word, 2)
            if w not in self.vocab:
                return w
        return word[::-1]

    def like(self, word: str, n: int, skip: set[str]) -> list[str]:
        """Слова, похожие по длине и окончанию, — правдоподобные неверные ответы."""
        pool = [w for w in self.pool if w != word and w not in skip]
        self.rng.shuffle(pool)
        pool.sort(key=lambda w: abs(len(w) - len(word)) + (0 if w[-1] == word[-1] else 2))
        return pool[:n]


def _cut(text: str, start: int, size: int) -> str:
    """Кусок текста по номерам слов с сохранением абзацев."""
    spans = [m.start() for m in re.finditer(r"\S+", text)]
    end = spans[start + size] if start + size < len(spans) else len(text)
    return text[spans[start]:end]


# ------------------------------------------------------------------- вопросы
def _pick(rng, right: str, wrong: list[str]) -> tuple[list[str], int]:
    options = [right, *wrong]
    rng.shuffle(options)
    return options, options.index(right)


def _short(sentence: str, n: int = 16) -> str:
    w = sentence.split()
    return sentence if len(w) <= n else " ".join(w[:n]) + "…"


def _cloze(m: Material, sentence: str, skip: set[str] = frozenset()) -> dict | None:
    """Предложение с пропуском и четыре варианта."""
    toks = sentence.split()
    where = [i for i, t in enumerate(toks) if i >= 2 and len(core(t)) >= 4 and core(t) in m.pool
             and core(t) not in skip]
    if not where:
        return None
    i = m.rng.choice(where)
    word = core(toks[i])
    wrong = m.like(word, 3, {core(t) for t in toks})
    if len(wrong) < 3:
        return None
    toks[i] = re.sub(re.escape(word), "_____", toks[i], count=1, flags=re.I)
    options, answer = _pick(m.rng, word, wrong)
    return {"text": " ".join(toks), "options": options, "answer": answer}


def make_quiz(m: Material, inside: list[str], outside: list[str], phrases: int = 4, gaps: int = 2,
              topic: bool = False) -> list[dict]:
    """Вопросы по отрывку. tr=True — варианты ответа надо перевести на язык интерфейса."""
    rng, out = m.rng, []
    if topic:
        mine_words = {core(t) for s in inside for t in s.split()}

        def keys(sents, skip=frozenset()):
            words = {core(t) for s in sents for t in s.split()} - skip
            best = sorted((w for w in words if w in m.pool and len(w) >= 5), key=lambda w: (-len(w), w))[:14]
            return " · ".join(rng.sample(best, min(4, len(best))))
        size = max(3, len(inside))
        others = []
        for _ in range(12):
            if len(outside) < 4 or len(others) == 3:
                break
            i = rng.randrange(max(1, len(outside) - size))
            k = keys(outside[i:i + size], mine_words)
            if k and k not in others:
                others.append(k)
        mine = keys(inside)
        if mine and len(others) == 3:
            options, answer = _pick(rng, mine, others)
            out.append({"q": "Какие слова из этого отрывка?", "text": "", "options": options, "answer": answer, "tr": False})
    yes = rng.sample(inside, min(len(inside), (phrases + 1) // 2))
    near = outside if len(outside) <= 80 else rng.sample(outside, 80)
    no = rng.sample(near, min(len(near), phrases - len(yes)))
    rows = [(s, 0) for s in yes] + [(s, 1) for s in no]
    rng.shuffle(rows)
    out += [{"q": "Была ли в отрывке эта фраза?", "text": _short(s), "options": ["ДА, БЫЛА", "НЕТ, НЕ БЫЛА"], "answer": a, "tr": True}
            for s, a in rows]
    rest = [s for s in inside if s not in yes] or list(inside)
    rng.shuffle(rest)
    for s in rest:
        if gaps <= 0:
            break
        g = _cloze(m, s)
        if g:
            gaps -= 1
            out.append({"q": "Какое слово здесь стояло?", **g, "tr": False})
    return out


# ------------------------------------------------------------------- задания
def _phrase(m: Material, n: int) -> str:
    """n слов подряд без знаков препинания внутри, не длиннее 36 знаков."""
    for _ in range(200):
        toks = m.rng.choice(m.sents).split()
        if len(toks) <= n:
            continue
        i = m.rng.randrange(len(toks) - n)
        part = toks[i:i + n]
        words = [core(t) for t in part]
        if all(words) and all(t.isalpha() for t in part[:-1]) and len(" ".join(words)) <= 36 \
                and max(map(len, words)) >= 4:
            return " ".join(words)
    return " ".join(m.rng.choice(m.pool) for _ in range(n))


def _flash_item(m: Material, n: int) -> dict:
    text = _phrase(m, n)
    words = text.split()
    wrong: list[str] = []
    for i in m.rng.sample(range(n), n) * 3:
        for w in m.like(words[i], 12, set(words)):
            v = " ".join([*words[:i], w, *words[i + 1:]])
            if v not in wrong:
                wrong.append(v)
                break
        if len(wrong) == 3:
            break
        if n == 1:
            wrong = m.like(words[0], 3, set())
            break
    while len(wrong) < 3:
        wrong.append(" ".join(m.swap(w) for w in words))
    options, answer = _pick(m.rng, text, wrong)
    return {"text": text, "options": options, "answer": answer}


def _sides_item(rng: random.Random, abc: str) -> dict:
    letters = rng.sample(abc, 4)
    seen = {"".join(letters)}
    wrong = []
    while len(wrong) < 3:
        v = list(letters)
        v[rng.randrange(4)] = rng.choice(abc)
        key = "".join(v)
        if key not in seen:
            seen.add(key)
            wrong.append(f"{key[:2]}   {key[2:]}")
    a, b = "".join(letters[:2]), "".join(letters[2:])
    options, answer = _pick(rng, f"{a}   {b}", wrong)
    return {"left": a, "right": b, "options": options, "answer": answer}


def make(code: str, text: str = "", lang: str = "ru", *, wpm: float = 0, place: int = 0, seed: int | None = None) -> dict:
    """Задание целиком. Экран показывает его и возвращает цифры в finish()."""
    rng = random.Random(seed)
    kind = KIND[code]
    if kind == "grid":
        raise ValueError(code)
    base = max(100.0, min(900.0, float(wpm or 200)))
    m = Material(text, lang, rng, place)
    out: dict = {"code": code, "kind": kind, "own": m.own}
    if kind == "read":
        body, inside, outside = m.passage(SIZES[code])
        n = len(body.split())
        out.update(text=body, words=n, passes=3 if code == "E-RR" else 1, limit=0, pace=0)
        if code == "E-SKM":
            out["limit"] = round(n / (base * 3) * 60)
            out["quiz"] = make_quiz(m, inside, outside, phrases=4, gaps=0, topic=True)
        else:
            out["quiz"] = make_quiz(m, inside, outside)
        if code == "E-PCR":
            out["pace"] = round(base / 5) * 5
    elif kind == "find":
        body, _in, _out = m.passage(SIZES[code])
        toks = body.split()
        uniq = [w for w in dict.fromkeys(core(t) for t in toks) if len(w) >= 5 and w.isalpha()]
        out.update(tokens=toks, cores=[core(t) for t in toks],
                   targets=rng.sample(uniq, min(len(uniq), ROUNDS[code])))
    elif code == "E-TAC":
        out.update(rounds=ROUNDS[code], layout="center", levels=[
            {"ms": ms, "size": n, "score": n * 1000 - ms, "items": [_flash_item(m, n) for _ in range(8)]}
            for n, ms in FLASH])
    elif code == "E-PYR":
        abc = LETTERS.get(lang, "ABCDEFGHKLMNOPRSTUVXYZ")
        out.update(rounds=ROUNDS[code], layout="sides", levels=[
            {"ms": PEEK_MS, "size": w, "score": w, "items": [_sides_item(rng, abc) for _ in range(8)]} for w in WIDTHS])
    else:
        n, items = ROUNDS[code], []
        if code == "E-GAP":
            used: set[str] = set()
            good = [s for s in m.sents if 5 <= len(s.split()) <= 18]
            rng.shuffle(good)
            for s in good:
                g = _cloze(m, s, used)
                if g:
                    used.add(g["options"][g["answer"]])
                    items.append(g)
                if len(items) == n:
                    break
        else:
            words = [w for w in m.pool if len(w) >= 5] or m.pool
            words = rng.sample(words, n) if len(words) >= n else [rng.choice(words) for _ in range(n)]
            flags = [i % 2 for i in range(n)]
            rng.shuffle(flags)
            for w, f in zip(words, flags):
                if code == "E-LEX":
                    items.append({"text": m.fake(w) if f else w, "answer": f})
                else:
                    items.append({"left": w, "right": m.swap(w) if f else w, "answer": f})
            out["options"] = ["СЛОВО", "НЕ СЛОВО"] if code == "E-LEX" else ["ОДИНАКОВЫЕ", "РАЗНЫЕ"]
        out.update(items=items, layout="sides" if code == "E-EYE" else "text")
    return out


class Ladder:
    """Подбор трудности: два верных подряд — ступень выше, ошибка — ниже. best — лучшая взятая ступень."""

    def __init__(self, top: int, start: int = 0) -> None:
        self.top, self.level, self.streak, self.best = top, max(0, min(start, top - 1)), 0, -1

    def answer(self, ok: bool) -> None:
        if not ok:
            self.streak, self.level = 0, max(0, self.level - 1)
            return
        self.streak += 1
        if self.streak == 2:
            self.best, self.streak = max(self.best, self.level), 0
            self.level = min(self.top - 1, self.level + 1)


# ----------------------------------------------------------------- результат
def _stars(v: float, steps: tuple[float, float, float], lower: bool = False) -> int:
    for n, s in zip((3, 2, 1), steps):
        if v <= s if lower else v >= s:
            return n
    return 0


def finish(code: str, s: dict) -> dict:
    """Цифры экрана → {result, lower, stars, lines:[[подпись, значение]], advice, wpm?, pace?}.

    read: words, secs (по проходам), right, total, pace; trial: right, total, secs;
    ladder: level (−1 — ни одной ступени); find: found, errors, secs."""
    kind, lower = KIND[code], False
    lines: list[list[str]] = []
    out: dict = {}
    if kind == "read":
        total = int(s.get("total") or 0)
        comp = int(s.get("right") or 0) / total if total else 0.0
        secs = [max(1.0, float(x)) for x in s.get("secs") or [60]]
        speeds = [round(int(s.get("words") or 0) / x * 60) for x in secs]
        pct = f"{comp * 100:.0f}%"
        if code == "E-WPM":
            result = round(speeds[0] * comp)
            stars = _stars(result, (240, 170, 110)) if comp >= 0.5 else 0
            lines = [["Скорость, сл/мин", str(speeds[0])], ["Понимание", pct], ["С учётом понимания, сл/мин", str(result)]]
            advice = "Понимание просело: читайте чуть медленнее, скорость без смысла не считается." if comp < 0.6 else \
                "Это ваша точка отсчёта. Потренируйтесь неделю и повторите замер."
            out["wpm"] = speeds[0]
        elif code == "E-RR":
            result, gain = speeds[-1], speeds[-1] / max(1, speeds[0]) - 1
            stars = _stars(gain, (0.35, 0.2, 0.08))
            stars = stars if comp >= 0.5 else min(1, stars)
            lines = [["По проходам, сл/мин", " → ".join(map(str, speeds))], ["Прирост", f"{gain * 100:+.0f}%"],
                     ["Понимание", pct]]
            advice = "Понимание просело: читайте чуть медленнее, скорость без смысла не считается." if comp < 0.5 else \
                "Хорошо. Начните новый отрывок с темпа второго прохода." if gain >= 0.08 else \
                "Разница мала: на втором и третьем проходе ведите взгляд заметно быстрее."
        elif code == "E-PCR":
            pace = float(s.get("pace") or speeds[0])
            result, stars = round(pace * comp), _stars(comp, (0.8, 0.65, 0.5))
            out["pace"] = round(pace * (1.07 if comp >= 0.8 else 1 if comp >= 0.6 else 0.9) / 5) * 5
            lines = [["Темп, сл/мин", f"{pace:.0f}"], ["Понимание", pct], ["Следующий темп, сл/мин", str(out["pace"])]]
            advice = "Темп по силам — в следующий раз он вырастет." if comp >= 0.8 else \
                "Темп на пределе: повторите на нём же." if comp >= 0.6 else "Слишком быстро: следующий темп ниже."
        else:
            result, stars = round(comp * 100), _stars(comp, (0.8, 0.6, 0.4))
            lines = [["Суть схвачена", pct], ["Время просмотра, с", f"{secs[0]:.0f}"]]
            advice = "Суть поймана за треть обычного времени." if comp >= 0.6 else \
                "Не читайте подряд: только начало предложений, имена и длинные слова."
    elif kind == "ladder":
        level = int(s.get("level", -1))
        if code == "E-TAC":
            n, ms = FLASH[level] if level >= 0 else (0, 0)
            result, stars = n * 1000 - ms, _stars(level, (7, 4, 1))
            lines = [["Слов одним взглядом", str(n)], ["Показ, мс", str(ms or "—")]]
            advice = "Старайтесь видеть фразу целиком, а не по словам."
        else:
            result = WIDTHS[level] if level >= 0 else 0
            stars = _stars(result, (28, 20, 12))
            lines = [["Ширина взгляда, знаков", str(result)]]
            advice = "Держите взгляд на крестике: если он прыгает к буквам, результат падает."
    elif kind == "trial":
        right, total = int(s.get("right") or 0), max(1, int(s.get("total") or 1))
        secs = max(1.0, float(s.get("secs") or 1))
        wrong = total - right
        # угаданное вычитаем: при двух вариантах наугад выходит половина верных
        result = max(0, round((right - wrong / (3 if code == "E-GAP" else 1)) / secs * 60))
        stars = _stars(result, {"E-LEX": (45, 32, 18), "E-GAP": (12, 8, 4)}.get(code, (36, 25, 14)))
        lines = [["Верно", f"{right}/{total}"], ["Среднее время ответа, с", f"{secs / total:.1f}"],
                 ["Верных в минуту", str(result)]]
        advice = "Много ошибок: сначала точность, скорость придёт." if right / total < 0.8 else \
            "Точность высокая — теперь отвечайте быстрее."
    else:
        found, errors = max(1, int(s.get("found") or 1)), int(s.get("errors") or 0)
        result, lower = round((float(s.get("secs") or 0) + errors * 2) / found, 1), True
        stars = _stars(result, (4, 7, 12), True)
        lines = [["Секунд на слово", str(result)], ["Ошибки", str(errors)]]
        advice = "Не читайте строки: держите в голове вид слова и скользите взглядом сверху вниз."
    return {"code": code, "result": result, "lower": lower, "stars": stars, "lines": lines, "advice": advice, **out}


def today(last: dict[str, float]) -> list[str]:
    """Тренировка дня: по одному из трёх главных групп — то, чем дольше всего не занимались."""
    out = []
    for group in ("read", "word", "scan"):
        codes = [d[0] for d in DRILLS if d[1] == group]
        out.append(min(codes, key=lambda c: (last.get(c, 0), codes.index(c))))
    return out


def strings() -> list[str]:
    """Все подписи этого файла — для проверки переводов."""
    src = [x for g in GROUPS for x in g[1:]] + [x for d in DRILLS for x in d[4:]]
    src += ["Какие слова из этого отрывка?", "Была ли в отрывке эта фраза?", "Какое слово здесь стояло?", "ДА, БЫЛА", "НЕТ, НЕ БЫЛА",
            "СЛОВО", "НЕ СЛОВО", "ОДИНАКОВЫЕ", "РАЗНЫЕ"]
    for code in KIND:
        if KIND[code] == "grid":
            continue
        for right in (1, 7, 10):
            for secs in ([10, 9, 8], [20, 10, 5]):
                r = finish(code, {"words": 100, "secs": secs if KIND[code] == "read" else 10, "right": right,
                                  "total": 10, "level": 1})
                src += [x[0] for x in r["lines"]] + [r["advice"]]
    return list(dict.fromkeys(src))
