"""O'lchamlar jadvali (sm). Umumiy kiyim o'lchamlari; do'kon o'z brendiga mos qilib shu yerda o'zgartiradi.

Har qator: o'lcham -> (ko'krak, bel, son) oralig'i, santimetrda.
"""

SIZE_CHART = {
    "XS": ("82–88", "68–74", "88–94"),
    "S": ("88–94", "74–80", "94–100"),
    "M": ("94–102", "80–88", "100–106"),
    "L": ("102–110", "88–96", "106–112"),
    "XL": ("110–118", "96–106", "112–118"),
    "XXL": ("118–126", "106–116", "118–124"),
}


def size_rows(sizes):
    """Mahsulotning o'lchamlariga mos qatorlar (jadvalda yo'q o'lchamlar o'tkazib yuboriladi)."""
    rows = []
    for size in sizes:
        values = SIZE_CHART.get(size.strip().upper())
        if values:
            rows.append({"size": size, "chest": values[0], "waist": values[1], "hips": values[2]})
    return rows
