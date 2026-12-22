from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from shop.models import County, Order, Profile, QuoteRequest, Rice, TradePost


class ShopTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0, stdout=open("/dev/null", "w"))

    def setUp(self):
        self.rice = Rice.objects.get(slug="komboka")
        Rice.objects.filter(pk=self.rice.pk).update(price_per_kg=130, stock_kg=1000)

    def add(self, pack=50, quantity=2):
        return self.client.post("/cart/add/", {"rice": self.rice.pk, "pack": pack, "quantity": quantity})

    def details(self, **extra):
        return {"buyer_type": "school", "organisation": "Test School", "contact_name": "Ann",
                "phone": "0712 345 678", "county": County.objects.get(name="Embu").pk,
                "address": "Embu town", "payment_method": "mpesa", **extra}

    def stock(self):
        return Rice.objects.get(pk=self.rice.pk).stock_kg

    def user(self, name, kind="trader"):
        u = User.objects.create_user(name, password="x")
        Profile.objects.create(user=u, buyer_type=kind, phone="0722000111", organisation=name)
        return u

    def test_every_public_page_opens(self):
        paths = ["/", "/rice/", "/rice/?q=pilau&type=aromatic&sort=price", "/varieties/", "/order-sheet/",
                 "/cart/", "/track/", "/quote/", "/quote/?rice=komboka&buyer_type=school&quantity_kg=900",
                 "/quote/sent/", "/board/", "/register/", "/login/"]
        paths += [r.get_absolute_url() for r in Rice.objects.all()]
        paths += [f"/for/{s}/" for s in ("schools", "traders", "shops", "kiosks", "supermarkets", "exports")]
        for p in paths:
            self.assertEqual(self.client.get(p).status_code, 200, p)
        self.assertEqual(self.client.get("/for/nobody/").status_code, 404)

    def test_47_counties(self):
        self.assertEqual(County.objects.count(), 47)

    def test_seeding_again_keeps_office_prices(self):
        Rice.objects.filter(pk=self.rice.pk).update(price_per_kg=999, stock_kg=7)
        call_command("seed", stdout=open("/dev/null", "w"))
        self.rice.refresh_from_db()
        self.assertEqual((self.rice.price_per_kg, self.rice.stock_kg), (999, 7))

    def test_order_totals_stock_and_cancel(self):
        self.add()  # 100 kg at 130 = 13,000, less 3%
        r = self.client.post("/checkout/", self.details())
        order = Order.objects.get()
        self.assertRedirects(r, order.get_absolute_url())
        self.assertEqual((order.subtotal, order.discount, order.delivery_fee, order.total),
                         (13000, 390, 350, 12960))
        self.assertEqual(self.stock(), 900)
        order.set_status("cancelled")
        order.set_status("cancelled")
        self.assertEqual(self.stock(), 1000)
        order.set_status("confirmed")
        self.assertEqual(self.stock(), 900)

    def test_cannot_oversell_across_pack_sizes(self):
        self.add(50, 15)
        self.add(25, 15)
        self.assertRedirects(self.client.post("/checkout/", self.details()), "/cart/")
        self.assertEqual((Order.objects.count(), self.stock()), (0, 1000))

    def test_bad_cart_input(self):
        self.add(pack=7)
        self.add(quantity=-4)
        self.add(quantity="abc")
        self.assertNotIn("cart", {k: v for k, v in self.client.session.items() if v})

    def test_lpo_needs_number(self):
        self.add()
        self.client.post("/checkout/", self.details(payment_method="lpo"))
        self.assertFalse(Order.objects.exists())
        self.client.post("/checkout/", self.details(payment_method="lpo", lpo_number="77"))
        self.assertTrue(Order.objects.exists())

    def test_order_is_private_but_trackable(self):
        self.add()
        self.client.post("/checkout/", self.details())
        order = Order.objects.get()
        self.client.cookies.clear()
        self.assertEqual(self.client.get(order.get_absolute_url()).status_code, 404)
        self.client.post("/track/", {"reference": order.reference, "phone": "0700000000"})
        self.assertEqual(self.client.get(order.get_absolute_url()).status_code, 404)
        r = self.client.post("/track/", {"reference": order.reference.lower(), "phone": "+254712345678"})
        self.assertRedirects(r, order.get_absolute_url())
        self.client.post(order.get_absolute_url(), {"code": "qwe1234rty"})
        order.refresh_from_db()
        self.assertEqual((order.mpesa_code, order.paid), ("QWE1234RTY", False))

    def test_order_sheet_and_cart_update(self):
        r = self.client.post("/order-sheet/", {f"q-{self.rice.pk}-50": "3", f"q-{self.rice.pk}-25": ""})
        self.assertRedirects(r, "/cart/")
        self.assertEqual(self.client.session["cart"], {f"{self.rice.pk}:50": 3})
        self.client.post("/cart/update/", {"remove": f"{self.rice.pk}:50"})
        self.assertEqual(self.client.session["cart"], {})

    def test_quote(self):
        self.client.post("/quote/", {"buyer_type": "exporter", "organisation": "X", "contact_name": "Y",
                                     "phone": "0712345678", "quantity_kg": 20000, "destination": "Dubai"})
        self.assertEqual(QuoteRequest.objects.get().quantity_kg, 20000)

    def test_register_and_reorder(self):
        r = self.client.post("/register/", {
            "username": "duka", "password1": "Rice-pass-77", "password2": "Rice-pass-77",
            "buyer_type": "kiosk", "phone": "0712345678", "county": ""})
        self.assertRedirects(r, "/account/")
        self.add()
        self.client.post("/checkout/", self.details())
        self.client.post(f"/orders/{Order.objects.get().reference}/again/")
        self.assertEqual(self.client.session["cart"], {f"{self.rice.pk}:50": 2})

    def test_board_shares_phones_only_after_reply(self):
        seller, buyer, other = self.user("seller"), self.user("buyer", "school"), self.user("other")
        self.client.force_login(seller)
        self.client.post("/board/new/", {"kind": "offer", "quantity_kg": 500, "details": "Clean",
                                         "county": County.objects.first().pk})
        post = TradePost.objects.get()
        url = post.get_absolute_url()
        self.client.force_login(buyer)
        self.assertNotContains(self.client.get(url), "0722000111")
        self.client.post(url, {"message": "Interested"})
        self.assertContains(self.client.get(url), "0722000111")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(url), "Interested")
        self.client.post(url, {"close": "1"})
        post.refresh_from_db()
        self.assertTrue(post.is_open)

    def test_office(self):
        self.add()
        self.client.post("/checkout/", self.details())
        order = Order.objects.get()
        self.client.force_login(User.objects.create_superuser("boss", password="x"))
        for m in ("order", "rice", "quoterequest", "tradepost", "county", "deliveryzone", "volumetier", "profile"):
            self.assertEqual(self.client.get(f"/office/shop/{m}/").status_code, 200, m)
        self.assertEqual(self.client.get(f"/office/shop/order/{order.pk}/change/").status_code, 200)
        self.client.post("/office/shop/order/", {"action": "mark_delivered", "_selected_action": order.pk})
        order.refresh_from_db()
        self.assertEqual(order.status, "delivered")
