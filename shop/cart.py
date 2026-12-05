"""Session asosidagi savat. Kalit: "<product_id>:<size>" yoki "<product_id>:<size>:<color>"."""

from django.utils.translation import gettext as _

from .models import Product, PromoCode

SESSION_KEY = "cart"
PROMO_KEY = "promo"


class Cart:
    def __init__(self, request):
        self.session = request.session
        self.data = self.session.setdefault(SESSION_KEY, {})

    @staticmethod
    def _key(product_id, size, color=""):
        return f"{product_id}:{size}:{color}" if color else f"{product_id}:{size}"

    def _save(self):
        self.session.modified = True

    def add(self, product, size="", color="", quantity=1):
        key = self._key(product.id, size, color)
        self.data[key] = self.data.get(key, 0) + quantity
        self._save()

    def remove(self, key):
        if key in self.data:
            del self.data[key]
            self._save()

    def set_quantity(self, key, quantity):
        if key not in self.data:
            return
        if quantity <= 0:
            del self.data[key]
        else:
            self.data[key] = min(quantity, 99)
        self._save()

    def clear(self):
        self.session[SESSION_KEY] = {}
        self.session.pop(PROMO_KEY, None)
        self._save()

    # --- promokod ---
    @property
    def promo_code(self):
        return self.session.get(PROMO_KEY, "")

    def set_promo(self, code):
        self.session[PROMO_KEY] = PromoCode.normalize(code)
        self._save()

    def clear_promo(self):
        if PROMO_KEY in self.session:
            del self.session[PROMO_KEY]
            self._save()

    def pricing(self, items=None):
        """Narxlar: oraliq summa, chegirma, to'lanadigan summa va qo'llangan promokod.

        Promokod har safar qayta tekshiriladi (muddat, limit, minimal summa o'zgargan bo'lishi mumkin).
        Yaroqsiz bo'lsa chegirma berilmaydi va `promo_error` da sababi qaytadi.
        """
        items = self.items() if items is None else items
        subtotal = sum(i["subtotal"] for i in items)
        promo, discount, error = None, 0, ""
        code = self.promo_code
        if code:
            found = PromoCode.objects.filter(code=code).first()
            if found is None:
                ok, error = False, _("Promokod topilmadi yoki faol emas.")
            else:
                ok, error = found.applicable(subtotal)
            if ok:
                promo, discount = found, found.discount_for(subtotal)
        return {
            "subtotal": subtotal,
            "discount": discount,
            "total": subtotal - discount,
            "promo": promo,
            "promo_error": error,
        }

    def items(self):
        ids = {int(k.split(":", 1)[0]) for k in self.data}
        products = Product.objects.in_bulk(ids)
        result = []
        for key, qty in self.data.items():
            pid, size, *rest = key.split(":", 2)
            color = rest[0] if rest else ""
            product = products.get(int(pid))
            if product is None or not product.is_active:
                continue
            result.append(
                {
                    "key": key,
                    "product": product,
                    "size": size,
                    "color": color,
                    "quantity": qty,
                    "subtotal": product.price * qty,
                }
            )
        return result

    def __len__(self):
        return sum(self.data.values())

    @property
    def total(self):
        return sum(i["subtotal"] for i in self.items())
