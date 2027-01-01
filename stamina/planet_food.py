"""Тема экзамена A1 «Еда и покупки»: материал на пяти языках. Только данные, правила — planet_exam.py.

Обозначения те же, что в planet_family.py: en | de | fr | es | it | ru | uk; {а;б} — равноправные варианты.
Слушание здесь — короткие диалоги и объявления, чтение — реклама и записка, как на экзамене.
"""
from __future__ import annotations

from stamina.planet_family import _rows

#: Слова темы в приказах.
WORDS = _rows("""
bread|Buy {some ;}bread and butter.|{Kauf;Kaufe} Brot und Butter.|Achète du pain et du beurre.|Compra pan y mantequilla.|Compra {;il ;del }pane e {;il ;del }burro.|Купи хлеб и масло.|Купи хліб і масло.
milk|Bring a bottle of milk.|{Bring;Bringe} eine Flasche Milch.|Apporte une bouteille de lait.|Trae una botella de leche.|Porta una bottiglia di latte.|Принеси бутылку молока.|Принеси пляшку молока.
apple|Buy two kilos of apples.|{Kauf;Kaufe} zwei Kilo Äpfel.|Achète deux kilos de pommes.|Compra dos kilos de manzanas.|Compra due chili di mele.|Купи два килограмма яблок.|Купи два кілограми яблук.
table|Put the plates on the table.|{Stell;Stelle} die Teller auf den Tisch.|Mets les assiettes sur la table.|Pon los platos {en;sobre} la mesa.|Metti i piatti {sul tavolo;sulla tavola}.|Поставь тарелки на стол.|Постав тарілки на стіл.
fish|Cook the fish with potatoes.|{Koch;Koche} den Fisch mit Kartoffeln.|{Prépare;Cuisine;Fais cuire} le poisson avec des pommes de terre.|{Cocina;Prepara} el pescado con {patatas;papas}.|{Cucina;Prepara} il pesce con {le ;}patate.|Приготовь рыбу с картошкой.|Приготуй рибу з картоплею.
cheese|{Cut the cheese, please;Please cut the cheese}.|{Schneide bitte den Käse;Schneid bitte den Käse;Schneide den Käse, bitte}.|Coupe le fromage, s'il te plaît.|Corta el queso, por favor.|Taglia il formaggio, per favore.|Нарежь сыр, пожалуйста.|Наріж сир, будь ласка.
cup|Make tea without sugar.|{Mach;Mache;Koch;Koche} Tee ohne Zucker.|{Fais;Prépare} {du;un} thé sans sucre.|{Haz;Prepara} {té;un té} sin azúcar.|{Fai;Prepara} {un tè;il tè;del tè;tè} senza zucchero.|Сделай чай без сахара.|Зроби чай без цукру.
shop|Build a shop {near;next to;by} the house.|{Baue;Bau} {ein Geschäft;einen Laden} {neben dem Haus;beim Haus}.|Construis un magasin {près;à côté} de la maison.|Construye una tienda {cerca;al lado} de la casa.|Costruisci un negozio {vicino alla casa;vicino a casa;accanto alla casa}.|Построй магазин рядом с домом.|Побудуй магазин поруч із будинком.
bag|Take the bag to the kitchen.|{Bring;Bringe} die {Tasche;Tüte} in die Küche.|{Apporte;Porte} le sac {dans;à} la cuisine.|Lleva la bolsa a la cocina.|Porta la borsa in cucina.|Отнеси сумку на кухню.|Віднеси сумку на кухню.
egg|Buy ten eggs at the market.|{Kauf;Kaufe} zehn Eier auf dem Markt.|Achète dix œufs au marché.|Compra diez huevos en el mercado.|Compra dieci uova al mercato.|Купи десять яиц на рынке.|Купи десять яєць на ринку.
soup|{Give the children some soup;Give the children soup;Give the children the soup;Give some soup to the children}.|Gib den Kindern {die ;eine ;}Suppe.|Donne {de la;la} soupe aux enfants.|{Da;Dales} {la ;}sopa a los niños.|{Dai;Da'} la {zuppa;minestra} ai bambini.|Дай детям суп.|Дай дітям суп.
cake|Do not forget the cake.|Vergiss {den Kuchen;die Torte} nicht.|N'oublie pas le gâteau.|No olvides {el pastel;la tarta;la torta}.|Non dimenticare la torta.|Не забудь торт.|Не забудь торт.
""")

#: Правило темы: «нет чего-то», количество, цена, «хочу» и «нужно», «есть» и «имеется».
RULE = _rows("""
bread|{We have no bread;We do not have any bread;We do not have bread}.|Wir haben kein Brot.|{Nous n'avons pas;On n'a pas} de pain.|{;Nosotros} no tenemos pan.|{;Noi} non abbiamo {;il }pane.|У нас нет хлеба.|У нас немає хліба.
apple|I {want;would like} to buy a kilo of apples.|Ich {möchte;will} ein Kilo Äpfel kaufen.|Je {voudrais;veux} acheter un kilo de pommes.|{Quiero;Quisiera;Yo quiero} comprar un kilo de manzanas.|{Voglio;Vorrei;Io voglio} comprare un chilo di mele.|Я хочу купить килограмм яблок.|Я хочу купити кілограм яблук.
coin|How much {is the cheese;does the cheese cost}?|{Was;Wie viel} kostet der Käse?|{Combien coûte le fromage;Le fromage coûte combien;Combien est-ce que le fromage coûte}?|¿Cuánto {cuesta;vale} el queso?|Quanto costa il formaggio?|Сколько стоит сыр?|Скільки коштує сир?
apple|The apples are expensive.|Die Äpfel sind teuer.|Les pommes sont chères.|Las manzanas {son;están} caras.|Le mele sono {care;costose}.|Яблоки дорогие.|Яблука дорогі.
fish|I do not eat fish.|Ich esse keinen Fisch.|Je ne mange pas de poisson.|{;Yo} no como pescado.|{;Io} non mangio {;il }pesce.|Я не ем рыбу.|Я не їм рибу.
cup|He drinks coffee with milk.|Er trinkt Kaffee mit Milch.|Il {boit;prend} {du;un} café {au;avec du} lait.|{;Él} {bebe;toma} café con leche.|{;Lui} beve {;il ;un }caffè con {;il }latte.|Он пьёт кофе с молоком.|Він п'є каву з молоком.
soup|The soup is very hot.|Die Suppe ist sehr heiß.|La soupe est très chaude.|La sopa está muy caliente.|La {zuppa;minestra} è molto calda.|Суп очень горячий.|Суп дуже гарячий.
shop|The shop opens at nine{; o'clock}.|{Das Geschäft;Der Laden} {öffnet um neun;öffnet um neun Uhr;macht um neun auf;macht um neun Uhr auf}.|Le magasin ouvre à neuf heures.|La tienda abre a las nueve.|Il negozio apre alle nove.|Магазин открывается в девять.|Магазин відчиняється о дев'ятій.
cake|{The children;Children} {like;love} {cake;cakes}.|{Die Kinder;Kinder} {mögen Kuchen;essen gern Kuchen;essen gerne Kuchen;mögen Torte;lieben Kuchen}.|Les enfants {aiment;adorent} {les gâteaux;le gâteau}.|A los niños les {gusta el pastel;gustan los pasteles;gusta la tarta;gustan las tartas;gusta la torta}.|Ai bambini {piace la torta;piacciono le torte;piacciono i dolci}.|Дети любят торт.|Діти люблять торт.
egg|{There are six eggs in the fridge;We have six eggs in the fridge}.|{Im Kühlschrank sind sechs Eier;Es sind sechs Eier im Kühlschrank;Es gibt sechs Eier im Kühlschrank;Im Kühlschrank gibt es sechs Eier}.|Il y a six œufs dans le {frigo;réfrigérateur}.|{Hay seis huevos en la nevera;En la nevera hay seis huevos;Hay seis huevos en el frigorífico;Hay seis huevos en el refrigerador}.|{Ci sono sei uova nel frigorifero;Nel frigorifero ci sono sei uova;Ci sono sei uova in frigo;In frigo ci sono sei uova}.|В холодильнике шесть яиц.|У холодильнику шість яєць.
table|{Today we eat at home;We eat at home today;Today we are eating at home;We are eating at home today}.|{Heute essen wir zu Hause;Wir essen heute zu Hause}.|{Aujourd'hui, nous mangeons à la maison;Nous mangeons à la maison aujourd'hui;Aujourd'hui, on mange à la maison}.|{Hoy comemos en casa;Comemos en casa hoy}.|{Oggi mangiamo a casa;Mangiamo a casa oggi}.|Сегодня мы едим дома.|Сьогодні ми їмо вдома.
milk|I {have to;must;need to} buy {some ;}milk.|Ich muss Milch kaufen.|Je dois acheter du lait.|{Tengo que;Debo} comprar leche.|Devo comprare {il ;del ;}latte.|Мне нужно купить молоко.|Мені треба купити молоко.
""")

KEYS = ("breakfast", "drink", "lunch", "like", "dislike", "shop", "day")
NUMBER = "order"                # номер, который называют по цифрам
THING = {"breakfast": "egg", "drink": "cup", "lunch": "soup", "like": "fish", "dislike": "table", "shop": "shop", "day": "bag", "order": "phone"}

LABEL = {
    "breakfast": ("Breakfast", "Frühstück", "Petit déjeuner", "Desayuno", "Colazione", "Завтрак", "Сніданок"),
    "drink": ("Morning drink", "Getränk am Morgen", "Boisson du matin", "Bebida de la mañana", "Bevanda del mattino", "Утром пьёт", "Уранці п'є"),
    "lunch": ("Lunch", "Mittagessen", "Déjeuner", "Almuerzo", "Pranzo", "Обед", "Обід"),
    "like": ("Likes", "Mag", "Aime", "Le gusta", "Ama", "Любит", "Любить"),
    "dislike": ("Dislikes", "Mag nicht", "N'aime pas", "No le gusta", "Non ama", "Не любит", "Не любить"),
    "shop": ("Shops at", "Kauft ein", "Fait les courses", "Compra en", "Fa la spesa", "Покупает", "Купує"),
    "day": ("Shopping day", "Einkaufstag", "Jour des courses", "Día de compra", "Giorno della spesa", "День покупок", "День покупок"),
    "order": ("Order number", "Bestellnummer", "Numéro de commande", "Número de pedido", "Numero d'ordine", "Номер заказа", "Номер замовлення"),
    "name": ("Name", "Name", "Prénom", "Nombre", "Nome", "Имя", "Ім'я"),
    "product": ("Product", "Ware", "Produit", "Producto", "Prodotto", "Товар", "Товар"),
    "amount": ("Quantity", "Menge", "Quantité", "Cantidad", "Quantità", "Сколько", "Скільки"),
    "when": ("Delivery day", "Liefertag", "Jour de livraison", "Día de entrega", "Giorno di consegna", "День доставки", "День доставки"),
}

#: Карточки: fact — что видит пилот (7 языков), say — что он отвечает (5 языков), need — что должно прозвучать в рассказе.
CARDS = {
    "olena": {
        "who": "woman", "order": "5207", "name": "Olena",
        "fact": {
            "breakfast": ("bread and cheese", "Brot und Käse", "du pain et du fromage", "pan y queso", "pane e formaggio", "хлеб и сыр", "хліб і сир"),
            "drink": ("coffee with milk", "Kaffee mit Milch", "du café au lait", "café con leche", "caffè con latte", "кофе с молоком", "каву з молоком"),
            "lunch": ("soup and salad", "Suppe und Salat", "de la soupe et de la salade", "sopa y ensalada", "zuppa e insalata", "суп и салат", "суп і салат"),
            "like": ("fish", "Fisch", "le poisson", "el pescado", "il pesce", "рыбу", "рибу"),
            "dislike": ("meat", "Fleisch", "la viande", "la carne", "la carne", "мясо", "м'ясо"),
            "shop": ("the market", "auf dem Markt", "au marché", "el mercado", "al mercato", "на рынке", "на ринку"),
            "day": ("Saturday", "Samstag", "samedi", "sábado", "sabato", "суббота", "субота"),
            "product": ("fish", "Fisch", "du poisson", "pescado", "pesce", "рыба", "риба"),
            "amount": ("2 kilos", "2 Kilo", "2 kilos", "2 kilos", "2 chili", "2 килограмма", "2 кілограми"),
            "when": ("Saturday", "Samstag", "samedi", "sábado", "sabato", "суббота", "субота"),
        },
        "say": {
            "breakfast": ("I {eat;have} bread {and;with} cheese{; for breakfast}", "{Ich esse Brot und Käse;Ich esse Brot mit Käse;Ich esse zum Frühstück Brot und Käse;Zum Frühstück esse ich Brot und Käse}",
                          "Je mange du pain et du fromage{; au petit déjeuner}", "{Como;Desayuno} pan {y;con} queso{; en el desayuno}", "Mangio {;il }pane e {;il }formaggio{; a colazione}"),
            "drink": ("I {drink;have} coffee with milk{; in the morning}", "{Ich trinke Kaffee mit Milch;Ich trinke am Morgen Kaffee mit Milch;Am Morgen trinke ich Kaffee mit Milch;Ich trinke morgens Kaffee mit Milch}",
                      "Je {bois;prends} {du;un} café {au;avec du} lait{; le matin}", "{Bebo;Tomo} café con leche{; por la mañana}", "Bevo {;il ;un }{caffè con latte;caffè con il latte;caffellatte}{; la mattina}"),
            "lunch": ("I {eat;have} soup and salad{; for lunch}", "{Ich esse Suppe und Salat;Ich esse mittags Suppe und Salat;Ich esse zum Mittagessen Suppe und Salat;Zum Mittagessen esse ich Suppe und Salat}",
                      "Je mange {de la;une} soupe et {de la;une} salade{; à midi; au déjeuner}", "{Como;Almuerzo} sopa y ensalada{; a mediodía}", "Mangio {;la ;una }{zuppa;minestra} e {;l';un'}insalata{; a pranzo}"),
            "like": ("I like {;to eat ;eating }fish{; very much}", "Ich {esse gern Fisch;esse gerne Fisch;mag Fisch}", "J'aime {;manger }{le;du} poisson", "Me gusta {;comer }{el ;}pescado", "Mi piace {;mangiare }il pesce"),
            "dislike": ("I do not {like;eat} meat", "Ich {mag kein Fleisch;esse kein Fleisch;esse nicht gern Fleisch;esse nicht gerne Fleisch}", "Je {n'aime pas la viande;ne mange pas de viande}",
                        "No {me gusta la carne;como carne}", "Non {mi piace la carne;mangio carne;mangio la carne}"),
            "shop": ("{I buy food;I go shopping;I shop;I buy my food} at the market", "{Ich kaufe auf dem Markt ein;Ich kaufe auf dem Markt;Ich kaufe Lebensmittel auf dem Markt}",
                     "{Je fais les courses;Je fais mes courses;J'achète} au marché", "{Compro;Hago la compra;Compro la comida} en el mercado", "{Faccio la spesa;Compro} al mercato"),
            "day": ("{I go shopping;I shop;I buy food} on Saturday{;s}", "{Ich kaufe am Samstag ein;Ich gehe am Samstag einkaufen;Ich kaufe samstags ein;Am Samstag kaufe ich ein}",
                    "{Je fais les courses;Je fais mes courses} {le samedi;samedi}", "{Compro;Hago la compra;Voy de compras} {los sábados;el sábado}", "{Faccio la spesa;Compro} {il sabato;di sabato;sabato}"),
        },
        "form": {"product": ("fish", "Fisch", "{du poisson;poisson;le poisson}", "{pescado;el pescado}", "{pesce;il pesce}"),
                 "amount": ("{2 kilos;2 kg;2}", "{2 Kilo;2 kg;2}", "{2 kilos;2 kg;2}", "{2 kilos;2 kg;2}", "{2 chili;2 kg;2}"),
                 "when": ("{Saturday;on Saturday}", "{Samstag;am Samstag;Sonnabend}", "{samedi;le samedi}", "{sábado;el sábado}", "{sabato;il sabato}")},
        "need": {"breakfast": ("bread+cheese", "brot+kase", "pain+fromage", "pan+queso", "pane+formaggio"), "drink": ("coffee+milk", "kaffee+milch", "cafe+lait", "cafe+leche", "caffe+latte;caffellatte"),
                 "lunch": ("soup+salad", "suppe+salat", "soupe+salade", "sopa+ensalada", "zuppa+insalata;minestra+insalata"), "like": ("fish", "fisch", "poisson", "pescado", "pesce"),
                 "dislike": ("meat", "fleisch", "viande", "carne", "carne"), "shop": ("market", "markt", "marche", "mercado", "mercato"), "day": ("saturday", "samstag;samstags", "samedi", "sabado;sabados", "sabato")},
    },
    "tom": {
        "who": "man", "order": "8163", "name": "Tom",
        "fact": {
            "breakfast": ("two eggs", "zwei Eier", "deux œufs", "dos huevos", "due uova", "два яйца", "два яйця"),
            "drink": ("tea without sugar", "Tee ohne Zucker", "du thé sans sucre", "té sin azúcar", "tè senza zucchero", "чай без сахара", "чай без цукру"),
            "lunch": ("chicken with rice", "Hähnchen mit Reis", "du poulet avec du riz", "pollo con arroz", "pollo con riso", "курицу с рисом", "курку з рисом"),
            "like": ("cheese", "Käse", "le fromage", "el queso", "il formaggio", "сыр", "сир"),
            "dislike": ("fish", "Fisch", "le poisson", "el pescado", "il pesce", "рыбу", "рибу"),
            "shop": ("the supermarket", "im Supermarkt", "au supermarché", "el supermercado", "al supermercato", "в супермаркете", "у супермаркеті"),
            "day": ("Friday", "Freitag", "vendredi", "viernes", "venerdì", "пятница", "п'ятниця"),
            "product": ("cheese", "Käse", "du fromage", "queso", "formaggio", "сыр", "сир"),
            "amount": ("3 kilos", "3 Kilo", "3 kilos", "3 kilos", "3 chili", "3 килограмма", "3 кілограми"),
            "when": ("Friday", "Freitag", "vendredi", "viernes", "venerdì", "пятница", "п'ятниця"),
        },
        "say": {
            "breakfast": ("I {eat;have} two eggs{; for breakfast}", "{Ich esse zwei Eier;Ich esse zum Frühstück zwei Eier;Zum Frühstück esse ich zwei Eier}", "Je mange deux œufs{; au petit déjeuner}",
                          "{Como;Desayuno} dos huevos{; en el desayuno}", "Mangio due uova{; a colazione}"),
            "drink": ("I {drink;have} tea without sugar{; in the morning}", "{Ich trinke Tee ohne Zucker;Ich trinke am Morgen Tee ohne Zucker;Am Morgen trinke ich Tee ohne Zucker;Ich trinke morgens Tee ohne Zucker}",
                      "Je {bois;prends} {du;un} thé sans sucre{; le matin}", "{Bebo;Tomo} té sin azúcar{; por la mañana}", "Bevo {;il ;un }tè senza zucchero{; la mattina}"),
            "lunch": ("I {eat;have} chicken {with;and} rice{; for lunch}", "{Ich esse Hähnchen mit Reis;Ich esse mittags Hähnchen mit Reis;Ich esse zum Mittagessen Hähnchen mit Reis;Zum Mittagessen esse ich Hähnchen mit Reis;Ich esse Huhn mit Reis}",
                      "Je mange du poulet {avec;et} du riz{; à midi; au déjeuner}", "{Como;Almuerzo} pollo con arroz{; a mediodía}", "Mangio {;il }pollo con {;il }riso{; a pranzo}"),
            "like": ("I like {;to eat ;eating }cheese{; very much}", "Ich {esse gern Käse;esse gerne Käse;mag Käse}", "J'aime {;manger }{le;du} fromage", "Me gusta {;comer }{el ;}queso", "Mi piace {;mangiare }il formaggio"),
            "dislike": ("I do not {like;eat} fish", "Ich {mag keinen Fisch;esse keinen Fisch;esse nicht gern Fisch;esse nicht gerne Fisch}", "Je {n'aime pas le poisson;ne mange pas de poisson}",
                        "No {me gusta el pescado;como pescado}", "Non {mi piace il pesce;mangio pesce;mangio il pesce}"),
            "shop": ("{I buy food;I go shopping;I shop;I buy my food} at the supermarket", "{Ich kaufe im Supermarkt ein;Ich kaufe im Supermarkt;Ich kaufe Lebensmittel im Supermarkt}",
                     "{Je fais les courses;Je fais mes courses;J'achète} au supermarché", "{Compro;Hago la compra;Compro la comida} en el supermercado", "{Faccio la spesa;Compro} al supermercato"),
            "day": ("{I go shopping;I shop;I buy food} on Friday{;s}", "{Ich kaufe am Freitag ein;Ich gehe am Freitag einkaufen;Ich kaufe freitags ein;Am Freitag kaufe ich ein}",
                    "{Je fais les courses;Je fais mes courses} {le vendredi;vendredi}", "{Compro;Hago la compra;Voy de compras} {los viernes;el viernes}", "{Faccio la spesa;Compro} {il venerdì;di venerdì;venerdì}"),
        },
        "form": {"product": ("cheese", "Käse", "{du fromage;fromage;le fromage}", "{queso;el queso}", "{formaggio;il formaggio}"),
                 "amount": ("{3 kilos;3 kg;3}", "{3 Kilo;3 kg;3}", "{3 kilos;3 kg;3}", "{3 kilos;3 kg;3}", "{3 chili;3 kg;3}"),
                 "when": ("{Friday;on Friday}", "{Freitag;am Freitag}", "{vendredi;le vendredi}", "{viernes;el viernes}", "{venerdì;il venerdì}")},
        "need": {"breakfast": ("egg;eggs", "ei;eier", "oeuf;oeufs", "huevo;huevos", "uovo;uova"), "drink": ("tea+sugar", "tee+zucker", "the+sucre", "te+azucar", "te+zucchero"),
                 "lunch": ("chicken+rice", "hahnchen+reis;huhn+reis", "poulet+riz", "pollo+arroz", "pollo+riso"), "like": ("cheese", "kase", "fromage", "queso", "formaggio"),
                 "dislike": ("fish", "fisch", "poisson", "pescado", "pesce"), "shop": ("supermarket", "supermarkt", "supermarche", "supermercado", "supermercato"), "day": ("friday", "freitag;freitags", "vendredi", "viernes", "venerdi")},
    },
}

QUESTIONS = {
    "breakfast": ("What do you {eat;have} for breakfast?", "Was {essen Sie;isst du} zum Frühstück?", "{Qu'est-ce que vous mangez;Que mangez-vous;Vous mangez quoi;Qu'est-ce que tu manges} au petit déjeuner?",
                  "¿Qué {desayuna;desayuna usted;desayunas;come en el desayuno;comes en el desayuno}?", "{Che cosa;Cosa;Che} {mangia;mangi} a colazione?"),
    "drink": ("What do you drink in the morning?", "Was {trinken Sie;trinkst du} {am Morgen;morgens}?", "{Qu'est-ce que vous buvez;Que buvez-vous;Vous buvez quoi;Qu'est-ce que tu bois} le matin?",
              "¿Qué {bebe;bebe usted;bebes;toma;tomas} por la mañana?", "{Che cosa;Cosa;Che} {beve;bevi} {la mattina;al mattino;di mattina}?"),
    "lunch": ("What do you {eat;have} for lunch?", "Was {essen Sie;isst du} {zum Mittagessen;zu Mittag;mittags}?", "{Qu'est-ce que vous mangez;Que mangez-vous;Vous mangez quoi;Qu'est-ce que tu manges} {à midi;au déjeuner}?",
              "¿Qué {come a mediodía;come al mediodía;comes a mediodía;almuerza;almuerzas;come en el almuerzo}?", "{Che cosa;Cosa;Che} {mangia;mangi} a pranzo?"),
    "like": ("What {do you like to eat;do you like eating;food do you like}?", "Was {essen Sie;isst du} {gern;gerne}?", "{Qu'est-ce que vous aimez manger;Vous aimez manger quoi;Qu'aimez-vous manger;Qu'est-ce que tu aimes manger}?",
             "¿Qué {le gusta;te gusta} comer?", "{Che cosa;Cosa;Che} {Le piace;ti piace} mangiare?"),
    "dislike": ("What {do you not like;don't you like;food do you not like;food don't you like;do you not like to eat;don't you like to eat}?", "Was {essen Sie nicht gern;essen Sie nicht gerne;mögen Sie nicht;isst du nicht gern;magst du nicht}?",
                "{Qu'est-ce que vous n'aimez pas;Qu'est-ce que tu n'aimes pas}{; manger}?", "¿Qué no {le;te} gusta{; comer}?", "{Che cosa;Cosa;Che} non {Le piace;ti piace}{; mangiare}?"),
    "shop": ("Where do you {buy food;go shopping;shop;buy your food}?", "Wo {kaufen Sie ein;kaufst du ein;kaufen Sie Lebensmittel}?", "{Où faites-vous les courses;Où est-ce que vous faites les courses;Vous faites les courses où;Où faites-vous vos courses;Où est-ce que tu fais les courses}?",
             "¿Dónde {compra;compras;compra usted;hace la compra;haces la compra;compra la comida;compras la comida}?", "Dove {fa;fai} la spesa?"),
    "day": ("When do you {go shopping;shop;buy food}?", "Wann {kaufen Sie ein;kaufst du ein;gehen Sie einkaufen;gehst du einkaufen}?", "{Quand faites-vous les courses;Quand est-ce que vous faites les courses;Vous faites les courses quand;Quand est-ce que tu fais les courses}?",
            "¿Cuándo {hace la compra;haces la compra;compra;compras;va de compras}?", "Quando {fa;fai} la spesa?"),
    "order": ("What is your order number?", "Wie ist Ihre Bestellnummer?", "Quel est votre numéro de commande?", "¿Cuál es su número de pedido?", "Qual è il Suo numero d'ordine?"),
    "price": ("How much {are the eggs;do the eggs cost}?", "{Was;Wie viel} kosten die Eier?", "{Combien coûtent les œufs;Les œufs coûtent combien;Combien est-ce que les œufs coûtent}?", "¿Cuánto {cuestan;valen} los huevos?", "Quanto costano le uova?"),
    "pay": ("Can I pay {by card;with a card;by credit card;with my card}?", "Kann ich mit {;der }Karte {zahlen;bezahlen}?", "{Je peux;Est-ce que je peux;Puis-je} payer par carte?", "¿{Puedo;Se puede} pagar con tarjeta?",
            "{Posso;Si può} pagare con {la carta;carta;carta di credito}?"),
    "open": ("{When;What time} does the shop open?", "{Wann;Um wie viel Uhr} {öffnet das Geschäft;macht das Geschäft auf;öffnet der Laden;macht der Laden auf}?",
             "{À quelle heure ouvre le magasin;Le magasin ouvre à quelle heure;Quand ouvre le magasin;À quelle heure est-ce que le magasin ouvre}?", "¿{A qué hora;Cuándo} abre la tienda?", "{A che ora;Quando} apre il negozio?"),
    "where": ("Where is the bread?", "Wo {ist das Brot;finde ich das Brot;finde ich Brot}?", "Où {est;se trouve} le pain?", "¿Dónde está el pan?", "Dov'è il pane?"),
}
ASK = {
    "breakfast": ("Ask what the person eats for breakfast.", "Fragen Sie nach dem Frühstück.", "Demandez ce qu'il mange au petit déjeuner.", "Pregunte qué desayuna.", "Chiedete che cosa mangia a colazione.",
                  "Спросите, что собеседник ест на завтрак.", "Спитайте, що співрозмовник їсть на сніданок."),
    "like": ("Ask what the person likes to eat.", "Fragen Sie, was er gern isst.", "Demandez ce qu'il aime manger.", "Pregunte qué le gusta comer.", "Chiedete che cosa gli piace mangiare.",
             "Спросите, что он любит есть.", "Спитайте, що він любить їсти."),
    "day": ("Ask when the person goes shopping.", "Fragen Sie, wann er einkauft.", "Demandez quand il fait les courses.", "Pregunte cuándo hace la compra.", "Chiedete quando fa la spesa.",
            "Спросите, когда он ходит за покупками.", "Спитайте, коли він ходить по покупки."),
    "price": ("Ask the price of the eggs.", "Fragen Sie nach dem Preis der Eier.", "Demandez le prix des œufs.", "Pregunte el precio de los huevos.", "Chiedete il prezzo delle uova.",
              "Спросите, сколько стоят яйца.", "Спитайте, скільки коштують яйця."),
    "pay": ("Ask if you can pay by card.", "Fragen Sie nach Kartenzahlung.", "Demandez si vous pouvez payer par carte.", "Pregunte si puede pagar con tarjeta.", "Chiedete se potete pagare con la carta.",
            "Спросите, можно ли платить картой.", "Спитайте, чи можна платити карткою."),
    "open": ("Ask when the shop opens.", "Fragen Sie, wann das Geschäft öffnet.", "Demandez à quelle heure le magasin ouvre.", "Pregunte a qué hora abre la tienda.", "Chiedete a che ora apre il negozio.",
             "Спросите, когда открывается магазин.", "Спитайте, коли відчиняється магазин."),
    "where": ("Ask where the bread is.", "Fragen Sie, wo das Brot ist.", "Demandez où est le pain.", "Pregunte dónde está el pan.", "Chiedete dov'è il pane.", "Спросите, где хлеб.", "Спитайте, де хліб."),
}
ASK_THING = {"breakfast": "egg", "like": "cheese", "day": "bag", "price": "coin", "pay": "coin", "open": "shop", "where": "bread"}

#: Сценки: (что появится, реплика собеседника, что сделать, что сказать).
SCENES = {
    "shop": [
        ("apple", ("Good morning. What would you like?", "Guten Tag. Was möchten Sie?", "Bonjour. Vous désirez?", "Buenos días. ¿Qué desea?", "Buongiorno. Che cosa desidera?"),
         ("Say hello and ask for a kilo of apples.", "Grüßen Sie und bitten Sie um ein Kilo Äpfel.", "Saluez et demandez un kilo de pommes.", "Salude y pida un kilo de manzanas.", "Salutate e chiedete un chilo di mele.",
          "Поздоровайтесь и попросите килограмм яблок.", "Привітайтеся й попросіть кілограм яблук."),
         ("{Hello;Good morning;Hi}. {A kilo of apples;I would like a kilo of apples;Can I have a kilo of apples}, please.", "{Guten Tag;Guten Morgen;Hallo}. {Ein Kilo Äpfel, bitte;Ich möchte bitte ein Kilo Äpfel;Ich hätte gern ein Kilo Äpfel;Ich möchte ein Kilo Äpfel}.",
          "Bonjour. {Je voudrais un kilo de pommes;Un kilo de pommes}, s'il vous plaît.", "{Buenos días;Hola}. {Un kilo de manzanas;Quiero un kilo de manzanas;Quisiera un kilo de manzanas}, por favor.",
          "{Buongiorno;Salve}. {Un chilo di mele;Vorrei un chilo di mele}, per favore.")),
        ("egg", ("Anything else?", "Noch etwas?", "Et avec ceci?", "¿Algo más?", "Altro?"),
         ("Say yes and ask for six eggs.", "Sagen Sie ja und bitten Sie um sechs Eier.", "Dites oui et demandez six œufs.", "Diga que sí y pida seis huevos.", "Dite di sì e chiedete sei uova.",
          "Скажите «да» и попросите шесть яиц.", "Скажіть «так» і попросіть шість яєць."),
         ("Yes, {six eggs;I would like six eggs}, please.", "Ja, {sechs Eier, bitte;ich möchte bitte sechs Eier;ich möchte sechs Eier;bitte sechs Eier}.", "Oui, {six œufs;je voudrais six œufs}, s'il vous plaît.",
          "Sí, {seis huevos;quiero seis huevos;quisiera seis huevos}, por favor.", "Sì, {sei uova;vorrei sei uova}, per favore.")),
        ("cheese", ("The cheese is very good today.", "Der Käse ist heute sehr gut.", "Le fromage est très bon aujourd'hui.", "El queso está muy bueno hoy.", "Il formaggio è molto buono oggi."),
         ("Ask how much it costs.", "Fragen Sie nach dem Preis.", "Demandez combien il coûte.", "Pregunte cuánto cuesta.", "Chiedete quanto costa.", "Спросите, сколько он стоит.", "Спитайте, скільки він коштує."),
         ("How much {is it;is the cheese;does it cost;does the cheese cost}?", "{Was;Wie viel} kostet {er;der Käse;das}?", "{Combien coûte-t-il;Il coûte combien;C'est combien;Combien coûte le fromage;Combien ça coûte;Ça coûte combien}?",
          "¿Cuánto {cuesta;vale}{; el queso}?", "Quanto costa{; il formaggio}?")),
        ("coin", ("Twenty euros a kilo.", "Zwanzig Euro das Kilo.", "Vingt euros le kilo.", "Veinte euros el kilo.", "Venti euro al chilo."),
         ("Say it is too expensive.", "Sagen Sie, dass es zu teuer ist.", "Dites que c'est trop cher.", "Diga que es demasiado caro.", "Dite che è troppo caro.", "Скажите, что это слишком дорого.", "Скажіть, що це задорого."),
         ("{That;It;This} is too expensive.", "{Das;Er} ist {zu teuer;mir zu teuer;zu teuer für mich}.", "{C'est;Il est} trop cher.", "{Es;Está} {demasiado;muy} caro.", "{È;Questo è} troppo caro.")),
        ("bag", ("Would you like a bag?", "Möchten Sie eine Tüte?", "Vous voulez un sac?", "¿Quiere una bolsa?", "Vuole un sacchetto?"),
         ("Say no, thank you. You have a bag.", "Lehnen Sie höflich ab: Sie haben eine Tasche.", "Refusez poliment : vous avez un sac.", "Diga que no, gracias: tiene una bolsa.", "Rifiutate con cortesia: avete una borsa.",
          "Вежливо откажитесь: у вас есть сумка.", "Ввічливо відмовтеся: у вас є сумка."),
         ("No, {thank you;thanks}. {I have a bag;I have got a bag}.", "Nein, danke. Ich habe eine {Tasche;Tüte}.", "Non, merci. J'ai un sac.", "No, gracias. {Tengo;Ya tengo} una bolsa.", "No, grazie. Ho {una borsa;un sacchetto}.")),
        ("coin", ("That is seven euros. Cash or card?", "Das macht sieben Euro. Bar oder mit Karte?", "Ça fait sept euros. En espèces ou par carte?", "Son siete euros. ¿En efectivo o con tarjeta?", "Sono sette euro. In contanti o con la carta?"),
         ("Say you are paying by card.", "Sagen Sie, dass Sie mit Karte zahlen.", "Dites que vous payez par carte.", "Diga que paga con tarjeta.", "Dite che pagate con la carta.", "Скажите, что платите картой.", "Скажіть, що платите карткою."),
         ("{By card, please;Card, please;With a card, please;I pay by card;I am paying by card;I would like to pay by card}.", "{Mit Karte, bitte;Ich zahle mit Karte;Ich bezahle mit Karte;Ich möchte mit Karte zahlen;Ich möchte mit Karte bezahlen}.",
          "{Par carte, s'il vous plaît;Je paie par carte;Je paye par carte;Je voudrais payer par carte}.", "{Con tarjeta, por favor;Pago con tarjeta;Quiero pagar con tarjeta}.",
          "{Con la carta, per favore;Pago con la carta;Pago con carta;Vorrei pagare con la carta;Con carta, per favore}.")),
    ],
    "cafe": [
        ("table", ("Good evening. How many people?", "Guten Abend. Wie viele Personen?", "Bonsoir. Vous êtes combien?", "Buenas noches. ¿Cuántas personas son?", "Buonasera. In quanti siete?"),
         ("Say good evening and ask for a table for two.", "Grüßen Sie und bitten Sie um einen Tisch für zwei.", "Saluez et demandez une table pour deux.", "Salude y pida una mesa para dos.", "Salutate e chiedete un tavolo per due.",
          "Поздоровайтесь и попросите стол на двоих.", "Привітайтеся й попросіть стіл на двох."),
         ("{Good evening;Hello;Hi}. {A table for two;I would like a table for two;Can we have a table for two}, please.",
          "{Guten Abend;Hallo;Guten Tag}. {Einen Tisch für zwei, bitte;Einen Tisch für zwei Personen, bitte;Ich möchte bitte einen Tisch für zwei;Wir möchten bitte einen Tisch für zwei}.",
          "{Bonsoir;Bonjour}. {Une table pour deux;Je voudrais une table pour deux;Une table pour deux personnes}, s'il vous plaît.", "{Buenas noches;Hola;Buenas tardes}. {Una mesa para dos;Quiero una mesa para dos;Quisiera una mesa para dos}, por favor.",
          "{Buonasera;Salve;Buongiorno}. {Un tavolo per due;Vorrei un tavolo per due}, per favore.")),
        ("water", ("What would you like to drink?", "Was möchten Sie trinken?", "Qu'est-ce que vous voulez boire?", "¿Qué quiere beber?", "Che cosa vuole da bere?"),
         ("Ask for a bottle of water.", "Bestellen Sie eine Flasche Wasser.", "Demandez une bouteille d'eau.", "Pida una botella de agua.", "Chiedete una bottiglia d'acqua.", "Попросите бутылку воды.", "Попросіть пляшку води."),
         ("{A bottle of water;I would like a bottle of water;Can I have a bottle of water}, please.", "{Eine Flasche Wasser, bitte;Ich möchte bitte eine Flasche Wasser;Ich möchte eine Flasche Wasser;Ich hätte gern eine Flasche Wasser}.",
          "{Une bouteille d'eau;Je voudrais une bouteille d'eau}, s'il vous plaît.", "{Una botella de agua;Quiero una botella de agua;Quisiera una botella de agua}, por favor.", "{Una bottiglia d'acqua;Vorrei una bottiglia d'acqua}, per favore.")),
        ("fish", ("And what would you like to eat?", "Und was möchten Sie essen?", "Et qu'est-ce que vous voulez manger?", "¿Y qué quiere comer?", "E che cosa vuole da mangiare?"),
         ("Order fish with potatoes.", "Bestellen Sie Fisch mit Kartoffeln.", "Commandez du poisson avec des pommes de terre.", "Pida pescado con patatas.", "Ordinate pesce con patate.", "Закажите рыбу с картошкой.", "Замовте рибу з картоплею."),
         ("{Fish with potatoes, please;I would like fish with potatoes;I would like the fish with potatoes;The fish with potatoes, please;I would like fish with potatoes, please}.",
          "{Fisch mit Kartoffeln, bitte;Ich möchte Fisch mit Kartoffeln;Ich möchte bitte Fisch mit Kartoffeln;Den Fisch mit Kartoffeln, bitte;Ich möchte den Fisch mit Kartoffeln;Ich hätte gern Fisch mit Kartoffeln}.",
          "{Je voudrais du poisson avec des pommes de terre;Du poisson avec des pommes de terre;Le poisson avec des pommes de terre;Je voudrais le poisson avec des pommes de terre}{;, s'il vous plaît}.",
          "{Pescado con patatas;Quiero pescado con patatas;Quisiera pescado con patatas;El pescado con patatas;Pescado con papas}{;, por favor}.", "{Vorrei il pesce con le patate;Il pesce con le patate;Pesce con patate;Vorrei pesce con patate}{;, per favore}.")),
        ("soup", ("Is everything all right?", "Ist alles in Ordnung?", "Tout va bien?", "¿Está todo bien?", "Va tutto bene?"),
         ("Say the soup is cold.", "Sagen Sie, dass die Suppe kalt ist.", "Dites que la soupe est froide.", "Diga que la sopa está fría.", "Dite che la zuppa è fredda.", "Скажите, что суп холодный.", "Скажіть, що суп холодний."),
         ("{No, the;Excuse me, the;The} soup is cold.", "{Nein, die;Entschuldigung, die;Die} Suppe ist kalt.", "{Non, la;Excusez-moi, la;La} soupe est froide.", "{No, la;Perdón, la;La} sopa está fría.", "{No, la;Scusi, la;La} {zuppa;minestra} è fredda.")),
        ("paper", ("I am sorry. Would you like some cake?", "Das tut mir leid. Möchten Sie Kuchen?", "Je suis désolé. Vous voulez un gâteau?", "Lo siento. ¿Quiere un pastel?", "Mi dispiace. Vuole una torta?"),
         ("Say no, thank you, and ask for the bill.", "Lehnen Sie ab und bitten Sie um die Rechnung.", "Refusez poliment et demandez l'addition.", "Diga que no, gracias, y pida la cuenta.", "Rifiutate con cortesia e chiedete il conto.",
          "Вежливо откажитесь и попросите счёт.", "Ввічливо відмовтеся й попросіть рахунок."),
         ("No, {thank you;thanks}. {The bill;Can I have the bill;The check}, please.", "Nein, danke. {Die Rechnung, bitte;Ich möchte bitte zahlen;Zahlen, bitte;Ich möchte zahlen}.", "Non, merci. L'addition, s'il vous plaît.", "No, gracias. La cuenta, por favor.", "No, grazie. Il conto, per favore.")),
        ("cake", ("Here is the bill. Good night!", "Hier ist die Rechnung. Schönen Abend!", "Voici l'addition. Bonne soirée!", "Aquí tiene la cuenta. ¡Buenas noches!", "Ecco il conto. Buona serata!"),
         ("Thank him and say the food is very good.", "Bedanken Sie sich und loben Sie das Essen.", "Remerciez et dites que c'est très bon.", "Dé las gracias y diga que la comida es muy buena.", "Ringraziate e dite che il cibo è molto buono.",
          "Поблагодарите и скажите, что еда очень вкусная.", "Подякуйте й скажіть, що їжа дуже смачна."),
         ("{Thank you;Thanks}. The food is very {good;tasty}.", "{Danke;Vielen Dank}. Das Essen ist sehr {gut;lecker}.", "Merci. {C'est très bon;La cuisine est très bonne;Le repas est très bon}.", "Gracias. La comida {es;está} muy {buena;rica}.",
          "Grazie. {Il cibo è molto buono;È molto buono;È tutto molto buono}.")),
    ],
}

#: Слушание: (что появится, что звучит, вопрос, три ответа — верный первым; ответ-строка одинаков на всех языках).
LISTEN = [
    ("coin", ("How much are the apples? — Three euros a kilo. But today only two euros.", "Was kosten die Äpfel? — Drei Euro das Kilo. Aber heute nur zwei Euro.", "Combien coûtent les pommes? — Trois euros le kilo. Mais aujourd'hui, seulement deux euros.",
              "¿Cuánto cuestan las manzanas? — Tres euros el kilo. Pero hoy, solo dos euros.", "Quanto costano le mele? — Tre euro al chilo. Ma oggi solo due euro."),
     ("How much are the apples today?", "Was kosten die Äpfel heute?", "Combien coûtent les pommes aujourd'hui ?", "¿Cuánto cuestan hoy las manzanas?", "Quanto costano le mele oggi?", "Сколько стоят яблоки сегодня?", "Скільки коштують яблука сьогодні?"),
     ("2 €", "3 €", "5 €")),
    ("shop", ("Dear customers! The shop closes today at eight in the evening.", "Liebe Kunden! Das Geschäft schließt heute um acht Uhr abends.", "Chers clients! Le magasin ferme aujourd'hui à huit heures du soir.",
              "Estimados clientes: la tienda cierra hoy a las ocho de la tarde.", "Gentili clienti! Il negozio chiude oggi alle otto di sera."),
     ("When does the shop close today?", "Wann schließt das Geschäft heute?", "Quand ferme le magasin aujourd'hui ?", "¿Cuándo cierra hoy la tienda?", "Quando chiude oggi il negozio?", "Когда сегодня закрывается магазин?", "Коли сьогодні зачиняється магазин?"),
     ("20:00", "18:00", "21:00")),
    ("cup", ("A coffee, please. — With milk? — No, with sugar.", "Einen Kaffee, bitte. — Mit Milch? — Nein, mit Zucker.", "Un café, s'il vous plaît. — Avec du lait? — Non, avec du sucre.", "Un café, por favor. — ¿Con leche? — No, con azúcar.",
             "Un caffè, per favore. — Con il latte? — No, con lo zucchero."),
     ("What does the customer want?", "Was möchte der Kunde?", "Que veut le client ?", "¿Qué quiere el cliente?", "Che cosa vuole il cliente?", "Чего хочет клиент?", "Чого хоче клієнт?"),
     (("coffee with sugar", "Kaffee mit Zucker", "un café avec du sucre", "café con azúcar", "caffè con lo zucchero", "кофе с сахаром", "каву з цукром"),
      ("coffee with milk", "Kaffee mit Milch", "un café au lait", "café con leche", "caffè con il latte", "кофе с молоком", "каву з молоком"),
      ("tea with sugar", "Tee mit Zucker", "un thé avec du sucre", "té con azúcar", "tè con lo zucchero", "чай с сахаром", "чай із цукром"))),
    ("fish", ("Dear customers! Fresh fish today: one kilo for only nine euros. We do not have any meat today.", "Liebe Kunden! Heute frischer Fisch: ein Kilo für nur neun Euro. Fleisch haben wir heute nicht.",
              "Chers clients! Aujourd'hui, du poisson frais : un kilo pour seulement neuf euros. Nous n'avons pas de viande aujourd'hui.", "Estimados clientes: hoy, pescado fresco, un kilo por solo nueve euros. Hoy no tenemos carne.",
              "Gentili clienti! Oggi pesce fresco: un chilo a soli nove euro. Oggi non abbiamo carne."),
     ("What can you buy today?", "Was kann man heute kaufen?", "Que peut-on acheter aujourd'hui ?", "¿Qué se puede comprar hoy?", "Che cosa si può comprare oggi?", "Что можно купить сегодня?", "Що можна купити сьогодні?"),
     (("fish", "Fisch", "du poisson", "pescado", "pesce", "рыбу", "рибу"), ("meat", "Fleisch", "de la viande", "carne", "carne", "мясо", "м'ясо"), ("cheese", "Käse", "du fromage", "queso", "formaggio", "сыр", "сир"))),
    ("milk", ("We have bread and cheese, but we have no milk. Buy milk, please!", "Wir haben Brot und Käse, aber wir haben keine Milch. Kauf bitte Milch!", "Nous avons du pain et du fromage, mais nous n'avons pas de lait. Achète du lait, s'il te plaît!",
              "Tenemos pan y queso, pero no tenemos leche. ¡Compra leche, por favor!", "Abbiamo pane e formaggio, ma non abbiamo latte. Compra il latte, per favore!"),
     ("What do they need?", "Was brauchen sie?", "Qu'est-ce qu'il leur faut ?", "¿Qué necesitan?", "Di che cosa hanno bisogno?", "Что нужно купить?", "Що треба купити?"),
     (("milk", "Milch", "du lait", "leche", "latte", "молоко", "молоко"), ("bread", "Brot", "du pain", "pan", "pane", "хлеб", "хліб"), ("cheese", "Käse", "du fromage", "queso", "formaggio", "сыр", "сир"))),
    ("egg", ("Excuse me, where are the eggs? — Next to the bread, on the left.", "Entschuldigung, wo sind die Eier? — Neben dem Brot, links.", "Excusez-moi, où sont les œufs? — À côté du pain, à gauche.",
             "Perdón, ¿dónde están los huevos? — Al lado del pan, a la izquierda.", "Scusi, dove sono le uova? — Accanto al pane, a sinistra."),
     ("Where are the eggs?", "Wo sind die Eier?", "Où sont les œufs ?", "¿Dónde están los huevos?", "Dove sono le uova?", "Где яйца?", "Де яйця?"),
     (("on the left, next to the bread", "links, neben dem Brot", "à gauche, à côté du pain", "a la izquierda, al lado del pan", "a sinistra, accanto al pane", "слева, рядом с хлебом", "ліворуч, поруч із хлібом"),
      ("on the right, next to the bread", "rechts, neben dem Brot", "à droite, à côté du pain", "a la derecha, al lado del pan", "a destra, accanto al pane", "справа, рядом с хлебом", "праворуч, поруч із хлібом"),
      ("on the left, next to the milk", "links, neben der Milch", "à gauche, à côté du lait", "a la izquierda, al lado de la leche", "a sinistra, accanto al latte", "слева, рядом с молоком", "ліворуч, поруч із молоком"))),
]

#: Чтение: текст и шесть утверждений (верно ли, что появится, утверждение).
READ = [
    (("MARKET SHOP. We are open from Monday to Saturday, from 8 to 20. On Sunday we are closed. This week: apples, 2 euros a kilo; cheese, 9 euros a kilo. We have fresh fish only on Friday. You can pay by card.",
      "MARKTLADEN. Wir haben von Montag bis Samstag von 8 bis 20 Uhr geöffnet. Am Sonntag ist geschlossen. Diese Woche: Äpfel, 2 Euro das Kilo; Käse, 9 Euro das Kilo. Frischen Fisch gibt es nur am Freitag. Sie können mit Karte zahlen.",
      "MAGASIN DU MARCHÉ. Nous sommes ouverts du lundi au samedi, de 8 h à 20 h. Le dimanche, c'est fermé. Cette semaine : pommes, 2 euros le kilo ; fromage, 9 euros le kilo. Il y a du poisson frais seulement le vendredi. Vous pouvez payer par carte.",
      "TIENDA DEL MERCADO. Abrimos de lunes a sábado, de 8 a 20 horas. El domingo está cerrado. Esta semana: manzanas, 2 euros el kilo; queso, 9 euros el kilo. Hay pescado fresco solo el viernes. Puede pagar con tarjeta.",
      "NEGOZIO DEL MERCATO. Siamo aperti dal lunedì al sabato, dalle 8 alle 20. La domenica è chiuso. Questa settimana: mele, 2 euro al chilo; formaggio, 9 euro al chilo. C'è pesce fresco solo il venerdì. Si può pagare con la carta."),
     [(False, "shop", ("The shop is open on Sunday", "Das Geschäft ist am Sonntag geöffnet", "Le magasin est ouvert le dimanche", "La tienda está abierta el domingo", "Il negozio è aperto la domenica")),
      (True, "apple", ("A kilo of apples costs two euros", "Ein Kilo Äpfel kostet zwei Euro", "Un kilo de pommes coûte deux euros", "Un kilo de manzanas cuesta dos euros", "Un chilo di mele costa due euro")),
      (True, "fish", ("You can buy fish on Friday", "Am Freitag kann man Fisch kaufen", "On peut acheter du poisson le vendredi", "El viernes se puede comprar pescado", "Il venerdì si può comprare il pesce")),
      (False, "coin", ("You cannot pay by card", "Man kann nicht mit Karte zahlen", "On ne peut pas payer par carte", "No se puede pagar con tarjeta", "Non si può pagare con la carta")),
      (True, "cheese", ("The cheese costs nine euros a kilo", "Der Käse kostet neun Euro das Kilo", "Le fromage coûte neuf euros le kilo", "El queso cuesta nueve euros el kilo", "Il formaggio costa nove euro al chilo")),
      (False, "shop", ("The shop opens at ten", "Das Geschäft öffnet um zehn Uhr", "Le magasin ouvre à dix heures", "La tienda abre a las diez", "Il negozio apre alle dieci"))]),
    (("Hi Paul! Six friends are coming to dinner today. I am cooking soup and chicken. We have potatoes, but we have no bread and no juice. Please buy bread and two bottles of juice. Do not buy a cake: Maria is bringing it. See you at seven! Anna",
      "Hallo Paul! Heute kommen sechs Freunde zum Abendessen. Ich koche Suppe und Hähnchen. Wir haben Kartoffeln, aber wir haben kein Brot und keinen Saft. Kauf bitte Brot und zwei Flaschen Saft. Kauf keinen Kuchen: Maria bringt ihn mit. Bis sieben Uhr! Anna",
      "Salut Paul! Aujourd'hui, six amis viennent dîner. Je prépare une soupe et un poulet. Nous avons des pommes de terre, mais nous n'avons pas de pain et pas de jus. Achète du pain et deux bouteilles de jus, s'il te plaît. N'achète pas de gâteau : Maria l'apporte. À sept heures! Anna",
      "¡Hola, Paul! Hoy vienen seis amigos a cenar. Yo cocino sopa y pollo. Tenemos patatas, pero no tenemos pan ni zumo. Compra pan y dos botellas de zumo, por favor. No compres un pastel: lo trae María. ¡Hasta las siete! Anna",
      "Ciao Paul! Oggi vengono sei amici a cena. Io cucino la zuppa e il pollo. Abbiamo le patate, ma non abbiamo pane e succo. Compra il pane e due bottiglie di succo, per favore. Non comprare la torta: la porta Maria. Alle sette! Anna"),
     [(True, "man", ("Six friends are coming today", "Heute kommen sechs Freunde", "Six amis viennent aujourd'hui", "Hoy vienen seis amigos", "Oggi vengono sei amici")),
      (False, "fish", ("Anna is cooking fish", "Anna kocht Fisch", "Anna prépare du poisson", "Anna cocina pescado", "Anna cucina il pesce")),
      (False, "table", ("They have no potatoes", "Sie haben keine Kartoffeln", "Ils n'ont pas de pommes de terre", "No tienen patatas", "Non hanno patate")),
      (True, "bread", ("Paul must buy bread", "Paul muss Brot kaufen", "Paul doit acheter du pain", "Paul tiene que comprar pan", "Paul deve comprare il pane")),
      (False, "cake", ("Paul must buy a cake", "Paul muss einen Kuchen kaufen", "Paul doit acheter un gâteau", "Paul tiene que comprar un pastel", "Paul deve comprare una torta")),
      (True, "woman", ("Maria is bringing the cake", "Maria bringt den Kuchen mit", "Maria apporte le gâteau", "María trae el pastel", "Maria porta la torta"))]),
]

#: Второй рассказ: пункт и что должно прозвучать (обозначения — planet_exam.covered).
STORY = (
    (("Who is coming: friends or family", "Wer kommt: Freunde oder Familie", "Qui vient : des amis ou la famille", "Quién viene: amigos o familia", "Chi viene: amici o famiglia", "Кто придёт: друзья или семья", "Хто прийде: друзі чи родина"),
     ("friend;friends;family;brother;sister;parents;mother", "freund;freunde;freundin;familie;bruder;schwester;eltern;mutter", "ami;amis;amie;famille;frere;soeur;parents;mere", "amigo;amigos;amiga;familia;hermano;hermana;padres;madre", "amico;amici;amica;famiglia;fratello;sorella;genitori;madre")),
    (("Two things you buy", "Zwei Dinge, die Sie kaufen", "Deux choses que vous achetez", "Dos cosas que compra", "Due cose che comprate", "Два продукта, которые вы купите", "Два продукти, які ви купите"),
     ("2:bread cheese fish meat chicken milk eggs apples potatoes tomatoes salad fruit vegetables butter rice cake wine juice water", "2:brot kase fisch fleisch hahnchen milch eier apfel kartoffeln tomaten salat obst gemuse butter reis kuchen wein saft wasser",
      "2:pain fromage poisson viande poulet lait oeufs pommes tomates salade fruits legumes beurre riz gateau vin jus eau", "2:pan queso pescado carne pollo leche huevos manzanas patatas papas tomates ensalada fruta verduras mantequilla arroz pastel vino zumo agua",
      "2:pane formaggio pesce carne pollo latte uova mele patate pomodori insalata frutta verdura burro riso torta vino succo acqua")),
    (("Where you buy them", "Wo Sie einkaufen", "Où vous les achetez", "Dónde los compra", "Dove le comprate", "Где вы покупаете", "Де ви купуєте"),
     ("shop;market;supermarket;store", "geschaft;laden;markt;supermarkt", "magasin;marche;supermarche;boulangerie", "tienda;mercado;supermercado", "negozio;mercato;supermercato")),
    (("How much it costs", "Was es kostet", "Combien ça coûte", "Cuánto cuesta", "Quanto costa", "Сколько это стоит", "Скільки це коштує"), ("euro;euros;cost;costs;dollars;pounds", "euro;kostet;kosten", "euro;euros;coute;coutent", "euro;euros;cuesta;cuestan", "euro;costa;costano")),
    (("What you drink", "Was Sie trinken", "Ce que vous buvez", "Qué beben", "Che cosa bevete", "Что вы будете пить", "Що ви питимете"), ("drink", "trinke;trinken", "bois;buvons;boire;boit", "bebo;bebemos;beber;tomamos", "bevo;beviamo;bere")),
)
LETTER = (
    (("Greet your friend", "Begrüßen Sie Ihren Freund", "Saluez votre ami", "Salude a su amigo", "Salutate il vostro amico", "Поздоровайтесь", "Привітайтеся"),
     ("hi;hello;dear", "hallo;liebe;lieber;guten tag", "salut;bonjour;cher;chere", "hola;querido;querida", "ciao;caro;cara;salve")),
    (("Invite your friend to dinner", "Laden Sie Ihren Freund zum Essen ein", "Invitez votre ami à dîner", "Invite a su amigo a cenar", "Invitate il vostro amico a cena", "Пригласите друга на ужин", "Запросіть друга на вечерю"),
     ("dinner;lunch;come;invite", "abendessen;essen;einladen;lade;komm;kommst", "diner;dejeuner;invite;viens;venir", "cenar;cena;comer;invito;ven;venir", "cena;pranzo;invito;vieni;venire")),
    (("Say the day or the time", "Nennen Sie Tag oder Uhrzeit", "Dites le jour ou l'heure", "Diga el día o la hora", "Dite il giorno o l'ora", "Назовите день или время", "Назвіть день або час"),
     ("today;tomorrow;monday;tuesday;wednesday;thursday;friday;saturday;sunday;at \\S+", "heute;morgen;montag;dienstag;mittwoch;donnerstag;freitag;samstag;sonntag;um \\S+", "aujourd hui;demain;lundi;mardi;mercredi;jeudi;vendredi;samedi;dimanche;heures",
      "hoy;manana;lunes;martes;miercoles;jueves;viernes;sabado;domingo;a las \\S+", "oggi;domani;lunedi;martedi;mercoledi;giovedi;venerdi;sabato;domenica;alle \\S+")),
    (("Say what you are cooking", "Schreiben Sie, was Sie kochen", "Dites ce que vous préparez", "Diga qué va a cocinar", "Dite che cosa cucinate", "Напишите, что вы готовите", "Напишіть, що ви готуєте"),
     ("cook;cooking;make;making;soup;fish;chicken;meat;pizza;pasta", "koche;kochen;mache;suppe;fisch;hahnchen;fleisch;pizza", "prepare;cuisine;fais;soupe;poisson;poulet;viande;pizza", "cocino;cocinar;preparo;hago;sopa;pescado;pollo;carne;pizza", "cucino;cucinare;preparo;faccio;zuppa;pesce;pollo;carne;pizza;pasta")),
    (("Ask what your friend likes to eat or drink", "Fragen Sie, was Ihr Freund gern isst oder trinkt", "Demandez ce qu'il aime manger ou boire", "Pregunte qué le gusta comer o beber", "Chiedete che cosa gli piace mangiare o bere",
      "Спросите, что он любит есть или пить", "Спитайте, що він любить їсти або пити"),
     ("?+you", "?+du;?+sie;?+dir", "?+tu;?+vous", "?+te;?+tu;?+quieres;?+comes;?+bebes;?+le", "?+ti;?+vuoi;?+mangi;?+bevi;?+le")),
    (("Say goodbye", "Verabschieden Sie sich", "Terminez par une formule d'adieu", "Despídase", "Salutate alla fine", "Попрощайтесь", "Попрощайтеся"),
     ("bye;goodbye;best wishes;see you;love;regards", "tschuss;liebe grusse;viele grusse;bis bald;bis dann;bis morgen;auf wiedersehen", "au revoir;a bientot;a demain;bises;bisous;amities;amicalement", "adios;un abrazo;hasta pronto;hasta luego;hasta manana;besos;saludos",
      "a presto;a domani;un abbraccio;baci;saluti;arrivederci")),
)
#: Образцы: по ним тесты проверяют, что хорошему ответу хватает слов и пунктов.
SAMPLE = {
    "story": ("On Saturday my friends come to my house. I go to the market and I buy fish, potatoes and bread. The fish costs nine euros. We eat together and we drink water and juice.",
              "Am Samstag kommen meine Freunde. Ich gehe auf den Markt und kaufe Fisch, Kartoffeln und Brot. Der Fisch kostet neun Euro. Wir essen zusammen und wir trinken Wasser und Saft.",
              "Samedi, mes amis viennent chez moi. Je vais au marché et j'achète du poisson, de la salade et du pain. Le poisson coûte neuf euros. Nous mangeons ensemble et nous buvons de l'eau.",
              "El sábado vienen mis amigos a mi casa. Voy al mercado y compro pescado, patatas y pan. El pescado cuesta nueve euros. Comemos juntos y bebemos agua y zumo de manzana.",
              "Sabato vengono i miei amici a casa mia. Vado al mercato e compro il pesce, le patate e il pane. Il pesce costa nove euro. Mangiamo insieme e beviamo acqua e succo."),
    "letter": ("Hi Paul! Come to dinner on Saturday at seven, please. My brother and my sister are coming too. I am cooking chicken with rice and a big salad. What do you like to drink? See you, Anna",
               "Hallo Paul! Komm bitte am Samstag um sieben zum Abendessen. Mein Bruder und meine Schwester kommen auch. Ich koche Hähnchen mit Reis und mache einen großen Salat. Was trinkst du gern? Bis bald, Anna",
               "Salut Paul! Viens dîner samedi à sept heures, s'il te plaît. Mon frère et ma sœur viennent aussi. Je prépare un poulet avec du riz et une grande salade. Qu'est-ce que tu aimes boire? À bientôt, Anna",
               "¡Hola, Paul! Ven a cenar el sábado a las siete, por favor. Mi hermano y mi hermana vienen también. Cocino pollo con arroz y una ensalada grande. ¿Qué te gusta beber? Hasta pronto, Anna",
               "Ciao Paul! Vieni a cena sabato alle sette, per favore. Vengono anche mio fratello e mia sorella. Cucino il pollo con il riso e una grande insalata. Che cosa ti piace bere? A presto, Anna"),
}

FORM = {
    "name": ("First name", "Vorname", "Prénom", "Nombre", "Nome"), "product": ("Product", "Artikel", "Produit", "Producto", "Prodotto"),
    "amount": ("Quantity", "Menge", "Quantité", "Cantidad", "Quantità"), "when": ("Delivery day", "Liefertag", "Jour de livraison", "Día de entrega", "Giorno di consegna"),
    "order": ("Order number", "Bestellnummer", "Numéro de commande", "Número de pedido", "Numero d'ordine"),
}

#: Задания рассказов и письма на языке интерфейса.
PROMPT = {
    "self": ("Say what you eat and where you shop. Use the card.", "Erzählen Sie nach der Karte: Essen und Einkaufen.", "Dites ce que vous mangez et où vous achetez, d'après la carte.", "Cuente qué come y dónde compra, según la tarjeta.",
             "Raccontate che cosa mangiate e dove comprate, secondo la scheda.", "Расскажите по карточке, что вы едите и где покупаете.", "Розкажіть за карткою, що ви їсте і де купуєте."),
    "story": ("You are having guests for dinner. Talk about it.", "Sie haben Gäste zum Abendessen. Erzählen Sie.", "Vous avez des invités à dîner. Racontez.", "Tiene invitados a cenar. Cuéntelo.", "Avete ospiti a cena. Raccontate.",
              "У вас гости на ужин. Расскажите о покупках и столе.", "У вас гості на вечерю. Розкажіть про покупки і стіл."),
    "letter": ("Write to a friend: invite them to dinner.", "Schreiben Sie einem Freund: Einladung zum Essen.", "Écrivez à un ami : invitez-le à dîner.", "Escriba a un amigo e invítelo a cenar.", "Scrivete a un amico e invitatelo a cena.",
               "Напишите другу: пригласите его на ужин.", "Напишіть другові: запросіть його на вечерю."),
}
