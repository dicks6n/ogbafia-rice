import secrets

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models, transaction
from django.db.models import F
from django.urls import reverse

PACK_SIZES = (1, 2, 5, 10, 25, 50)
SACK_SIZES = (25, 50)

phone_validator = RegexValidator(
    r"^\+?[0-9][0-9 \-]{7,17}$", "Enter a phone number, for example 0712 345 678.")


class BuyerType(models.TextChoices):
    SCHOOL = "school", "School or college"
    TRADER = "trader", "Trader or wholesaler"
    SHOP = "shop", "Shop or mini-mart"
    KIOSK = "kiosk", "Kiosk or duka"
    SUPERMARKET = "supermarket", "Supermarket"
    EXPORTER = "exporter", "Exporter or overseas buyer"
    HOTEL = "hotel", "Hotel, restaurant or caterer"
    INSTITUTION = "institution", "Hospital, NGO or other institution"
    SUPPLIER = "supplier", "Farmer, miller or co-operative"
    HOUSEHOLD = "household", "Household"


class Rice(models.Model):
    class Category(models.TextChoices):
        AROMATIC = "aromatic", "Aromatic"
        IRRIGATED = "irrigated", "Irrigated lowland"
        UPLAND = "upland", "Upland, rain-fed"

    class Grain(models.TextChoices):
        LONG = "long", "Long and slender"
        MEDIUM = "medium", "Medium"
        BROKEN = "broken", "Broken"

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    also_known_as = models.CharField(max_length=120, blank=True)
    sack_top = models.CharField(max_length=14, help_text="Small line on the sack picture")
    sack_main = models.CharField(max_length=14, help_text="Large line on the sack picture")
    category = models.CharField(max_length=12, choices=Category)
    grain = models.CharField(max_length=8, choices=Grain, blank=True)
    whole_grain = models.BooleanField(default=False)
    summary = models.CharField(max_length=220)
    description = models.TextField()
    best_for = models.CharField(max_length=200, blank=True)
    release_year = models.CharField(max_length=20, blank=True)
    maturity = models.CharField("days to maturity", max_length=60, blank=True)
    field_yield = models.CharField("field yield", max_length=60, blank=True)
    source_name = models.CharField(max_length=160, blank=True)
    source_url = models.URLField(blank=True, max_length=300)
    price_per_kg = models.PositiveIntegerField("price per kg (KSh)", validators=[MinValueValidator(1)])
    stock_kg = models.PositiveIntegerField("stock (kg)", default=0)
    is_active = models.BooleanField("on sale", default=True)
    position = models.PositiveSmallIntegerField(default=100)

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "rice"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("rice", args=[self.slug])

    @property
    def sack_font_size(self):
        return min(104, int(330 / max(len(self.sack_main), 1)))

    @property
    def packs(self):
        return [{"kg": kg, "price": kg * self.price_per_kg, "available": self.stock_kg >= kg}
                for kg in PACK_SIZES]


class VolumeTier(models.Model):
    """Discount on the whole order, by its total weight."""
    min_kg = models.PositiveIntegerField("from (kg)", unique=True)
    percent_off = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["min_kg"]

    def __str__(self):
        return f"{self.min_kg} kg and over: {self.percent_off}% off"


class DeliveryZone(models.Model):
    name = models.CharField(max_length=60)
    base_fee = models.PositiveIntegerField("base fee (KSh)")
    fee_per_kg = models.PositiveIntegerField("fee per kg (KSh)")
    days = models.CharField("delivery time", max_length=40)

    class Meta:
        ordering = ["base_fee"]

    def __str__(self):
        return self.name

    def fee_for(self, kg):
        return self.base_fee + self.fee_per_kg * kg


class County(models.Model):
    name = models.CharField(max_length=40, unique=True)
    zone = models.ForeignKey(DeliveryZone, on_delete=models.PROTECT, related_name="counties")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "counties"

    def __str__(self):
        return self.name


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    buyer_type = models.CharField(max_length=12, choices=BuyerType)
    organisation = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=20, validators=[phone_validator])
    county = models.ForeignKey(County, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.organisation or self.user.get_username()


def new_reference():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "R" + "".join(secrets.choice(alphabet) for _ in range(8))


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED = "placed", "Placed"
        CONFIRMED = "confirmed", "Confirmed"
        PACKED = "packed", "Packed"
        IN_TRANSIT = "in_transit", "On the way"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    class Payment(models.TextChoices):
        MPESA = "mpesa", "M-Pesa"
        CASH = "cash", "Cash on delivery"
        BANK = "bank", "Bank transfer"
        LPO = "lpo", "Purchase order (LPO)"

    reference = models.CharField(max_length=12, unique=True, default=new_reference, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="orders")
    created = models.DateTimeField(auto_now_add=True)
    buyer_type = models.CharField(max_length=12, choices=BuyerType)
    organisation = models.CharField("business or school name", max_length=120, blank=True)
    contact_name = models.CharField("your name", max_length=80)
    phone = models.CharField(max_length=20, validators=[phone_validator])
    email = models.EmailField(blank=True)
    county = models.ForeignKey(County, on_delete=models.PROTECT)
    address = models.CharField("town and delivery point", max_length=200)
    notes = models.TextField(blank=True, max_length=600)
    payment_method = models.CharField(max_length=8, choices=Payment)
    lpo_number = models.CharField("LPO number", max_length=40, blank=True)
    mpesa_code = models.CharField("M-Pesa code", max_length=12, blank=True)
    paid = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status, default=Status.PLACED)
    total_kg = models.PositiveIntegerField()
    subtotal = models.PositiveIntegerField()
    discount = models.PositiveIntegerField(default=0)
    delivery_fee = models.PositiveIntegerField()
    total = models.PositiveIntegerField()

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return self.reference

    def get_absolute_url(self):
        return reverse("order", args=[self.reference])

    @property
    def cancelled(self):
        return self.status == self.Status.CANCELLED

    def set_status(self, status):
        """Change status, log it, and return stock to the shelf on cancellation."""
        with transaction.atomic():
            current = Order.objects.select_for_update().get(pk=self.pk).status
            self.status = status
            if current == status:
                return
            for item in self.items.exclude(rice=None):
                if status == self.Status.CANCELLED:
                    Rice.objects.filter(pk=item.rice_id).update(stock_kg=F("stock_kg") + item.kg)
                elif current == self.Status.CANCELLED:
                    taken = Rice.objects.filter(pk=item.rice_id, stock_kg__gte=item.kg).update(
                        stock_kg=F("stock_kg") - item.kg)
                    if not taken:
                        raise OutOfStock(item.rice)
            Order.objects.filter(pk=self.pk).update(status=status)
            self.events.create(status=status)

    @property
    def steps(self):
        done = {e.status: e.created for e in self.events.all()}
        flow = [s for s in self.Status if s != self.Status.CANCELLED]
        at = flow.index(self.status) if self.status in flow else -1
        return [{"label": s.label, "when": done.get(s.value) if i <= at else None, "done": i <= at}
                for i, s in enumerate(flow)]


class OutOfStock(Exception):
    def __init__(self, rice):
        self.rice = rice
        super().__init__(f"Not enough {rice} in stock")


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    rice = models.ForeignKey(Rice, null=True, on_delete=models.SET_NULL)
    name = models.CharField(max_length=80)
    pack_kg = models.PositiveSmallIntegerField()
    quantity = models.PositiveIntegerField()
    unit_price = models.PositiveIntegerField("price per pack (KSh)")

    def __str__(self):
        return f"{self.quantity} × {self.name} {self.pack_kg} kg"

    @property
    def kg(self):
        return self.pack_kg * self.quantity

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class OrderEvent(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=12, choices=Order.Status)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created"]


class QuoteRequest(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        QUOTED = "quoted", "Quoted"
        WON = "won", "Won"
        CLOSED = "closed", "Closed"

    created = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    buyer_type = models.CharField("you are a", max_length=12, choices=BuyerType)
    organisation = models.CharField(max_length=120)
    contact_name = models.CharField("your name", max_length=80)
    phone = models.CharField(max_length=20, validators=[phone_validator])
    email = models.EmailField(blank=True)
    rice = models.ForeignKey(Rice, null=True, blank=True, on_delete=models.SET_NULL,
                             verbose_name="which rice")
    quantity_kg = models.PositiveIntegerField("quantity (kg)", validators=[MinValueValidator(50)])
    destination = models.CharField("deliver to", max_length=120,
                                   help_text="County, or port and country for export")
    schedule = models.CharField("how often", max_length=80, blank=True,
                                help_text="For example: once, monthly, or each school term")
    details = models.TextField(blank=True, max_length=1500)
    status = models.CharField(max_length=8, choices=Status, default=Status.NEW)
    office_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"{self.organisation}: {self.quantity_kg} kg"


class TradePost(models.Model):
    class Kind(models.TextChoices):
        WANTED = "wanted", "Wanted"
        OFFER = "offer", "For sale"

    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    created = models.DateTimeField(auto_now_add=True)
    kind = models.CharField("I want to", max_length=8, choices=Kind)
    rice = models.ForeignKey(Rice, null=True, blank=True, on_delete=models.SET_NULL)
    quantity_kg = models.PositiveIntegerField("quantity (kg)", validators=[MinValueValidator(1)])
    price_per_kg = models.PositiveIntegerField("price per kg (KSh)", null=True, blank=True)
    county = models.ForeignKey(County, on_delete=models.PROTECT)
    details = models.TextField(max_length=800)
    is_open = models.BooleanField("open", default=True)
    is_hidden = models.BooleanField("hidden by office", default=False)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"{self.get_kind_display()}: {self.quantity_kg} kg {self.rice or 'any rice'}"

    def get_absolute_url(self):
        return reverse("trade_post", args=[self.pk])


class TradeReply(models.Model):
    post = models.ForeignKey(TradePost, on_delete=models.CASCADE, related_name="replies")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)
    message = models.TextField(max_length=800)

    class Meta:
        ordering = ["created"]
        verbose_name_plural = "trade replies"
