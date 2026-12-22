"""Session cart and the single place where order prices are worked out."""
from dataclasses import dataclass

from django.db import transaction
from django.db.models import F

from .models import PACK_SIZES, OrderItem, OutOfStock, Rice, VolumeTier

MAX_PACKS = 2000


@dataclass
class Line:
    rice: Rice
    pack: int
    quantity: int

    @property
    def key(self):
        return f"{self.rice.pk}:{self.pack}"

    @property
    def kg(self):
        return self.pack * self.quantity

    @property
    def unit_price(self):
        return self.pack * self.rice.price_per_kg

    @property
    def total(self):
        return self.unit_price * self.quantity


class Cart:
    def __init__(self, request):
        self.session = request.session
        self._data = dict(self.session.get("cart", {}))
        self._lines = None

    def _save(self):
        self.session["cart"] = self._data
        self._lines = None

    def set(self, rice_id, pack, quantity):
        if pack not in PACK_SIZES:
            return
        key = f"{rice_id}:{pack}"
        quantity = min(quantity, MAX_PACKS)
        if quantity > 0:
            self._data[key] = quantity
        else:
            self._data.pop(key, None)
        self._save()

    def add(self, rice_id, pack, quantity):
        self.set(rice_id, pack, self._data.get(f"{rice_id}:{pack}", 0) + max(quantity, 0))

    def clear(self):
        self._data = {}
        self._save()

    @property
    def lines(self):
        if self._lines is None:
            split = [(*map(int, k.split(":")), q) for k, q in self._data.items()]
            rices = Rice.objects.filter(is_active=True).in_bulk({r for r, _, _ in split})
            self._lines = [Line(rices[r], p, q) for r, p, q in split if r in rices]
            self._lines.sort(key=lambda l: (l.rice.position, l.rice.name, l.pack))
        return self._lines

    @property
    def count(self):
        return sum(self._data.values())

    @property
    def kg(self):
        return sum(l.kg for l in self.lines)

    @property
    def subtotal(self):
        return sum(l.total for l in self.lines)

    @property
    def tier(self):
        return VolumeTier.objects.filter(min_kg__lte=self.kg).last()

    @property
    def next_tier(self):
        return VolumeTier.objects.filter(min_kg__gt=self.kg).first()

    @property
    def kg_to_next_tier(self):
        return self.next_tier.min_kg - self.kg if self.next_tier else 0

    @property
    def discount(self):
        return self.subtotal * self.tier.percent_off // 100 if self.tier else 0

    @property
    def goods_total(self):
        return self.subtotal - self.discount

    @property
    def shortages(self):
        """Varieties where all packs together weigh more than the stock."""
        need = {}
        for line in self.lines:
            need[line.rice] = need.get(line.rice, 0) + line.kg
        return [r for r, kg in need.items() if kg > r.stock_kg]


@transaction.atomic
def place_order(cart, order):
    """Save an unsaved Order from the cart. Prices come from the database, and
    stock is taken with a conditional update so two buyers can't get the same sack."""
    for line in cart.lines:
        taken = Rice.objects.filter(pk=line.rice.pk, stock_kg__gte=line.kg).update(
            stock_kg=F("stock_kg") - line.kg)
        if not taken:
            raise OutOfStock(line.rice)
    order.total_kg = cart.kg
    order.subtotal = cart.subtotal
    order.discount = cart.discount
    order.delivery_fee = order.county.zone.fee_for(cart.kg)
    order.total = order.subtotal - order.discount + order.delivery_fee
    order.save()
    OrderItem.objects.bulk_create(
        OrderItem(order=order, rice=l.rice, name=l.rice.name, pack_kg=l.pack,
                  quantity=l.quantity, unit_price=l.unit_price) for l in cart.lines)
    order.events.create(status=order.status)
    cart.clear()
    return order
