"""Session asosidagi savat. Kalit: "<product_id>:<size>" yoki "<product_id>:<size>:<color>"."""

from .models import Product

SESSION_KEY = "cart"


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
        self._save()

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
