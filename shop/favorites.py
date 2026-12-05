"""Sevimlilar: akkauntsiz, brauzer sessiyasida saqlanadi (mahsulot id ro'yxati)."""

SESSION_KEY = "favorites"
MAX_ITEMS = 200


class Favorites:
    def __init__(self, request):
        self.session = request.session
        raw = self.session.get(SESSION_KEY, [])
        # Sessiyadagi ma'lumotga ishonmaymiz: faqat butun sonlar, takrorsiz
        self._ids = []
        for value in raw if isinstance(raw, list) else []:
            if isinstance(value, int) and value not in self._ids:
                self._ids.append(value)

    def ids(self):
        """Eng oxirgi qo'shilgani birinchi."""
        return list(reversed(self._ids))

    def __contains__(self, product_id):
        return product_id in self._ids

    def __len__(self):
        return len(self._ids)

    def toggle(self, product_id):
        """Qo'shilsa True, olib tashlansa False qaytaradi."""
        if product_id in self._ids:
            self._ids.remove(product_id)
            active = False
        else:
            self._ids.append(product_id)
            self._ids = self._ids[-MAX_ITEMS:]
            active = True
        self.session[SESSION_KEY] = list(self._ids)
        self.session.modified = True
        return active
