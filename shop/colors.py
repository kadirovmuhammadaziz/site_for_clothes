"""Rang nomlari: sahifada ranglı nuqta va ruscha nom uchun (ixtiyoriy yordamchi)."""

# o'zbekcha nom (kichik harf) -> (hex, ruscha nom)
KNOWN = {
    "qora": ("#1a1a1a", "Чёрный"),
    "oq": ("#ffffff", "Белый"),
    "kulrang": ("#9a9a9a", "Серый"),
    "ko'k": ("#2f5d9e", "Синий"),
    "havorang": ("#8ec5e8", "Голубой"),
    "qizil": ("#c0392b", "Красный"),
    "pushti": ("#f1a9c0", "Розовый"),
    "yashil": ("#3f7d4e", "Зелёный"),
    "sariq": ("#f0c93a", "Жёлтый"),
    "to'q sariq": ("#e8862a", "Оранжевый"),
    "jigarrang": ("#7a4a2a", "Коричневый"),
    "bej": ("#d8c3a5", "Бежевый"),
    "binafsha": ("#7d5aa6", "Фиолетовый"),
    "xaki": ("#8a8a52", "Хаки"),
    "krem": ("#f3ead2", "Кремовый"),
    "bordo": ("#6d1a2a", "Бордовый"),
}


def describe(name, lang="uz"):
    """{'name': saqlanadigan nom, 'label': ko'rinadigan nom, 'hex': nuqta rangi yoki ''}"""
    hex_, ru = KNOWN.get(name.strip().lower(), ("", ""))
    return {"name": name, "label": ru if (lang == "ru" and ru) else name, "hex": hex_}
