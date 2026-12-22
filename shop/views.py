from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .cart import Cart, place_order
from .channels import CHANNELS
from .forms import (CheckoutForm, MpesaForm, ProfileForm, QuoteForm, RegisterForm, TradePostForm,
                    TradeReplyForm, save_registration)
from .models import (PACK_SIZES, SACK_SIZES, County, DeliveryZone, Order, OutOfStock, Profile, Rice, TradePost,
                     VolumeTier)


def to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def profile_of(user):
    return Profile.objects.filter(user=user).first() if user.is_authenticated else None


def contact_initial(user):
    profile = profile_of(user)
    if not profile:
        return {}
    return {"buyer_type": profile.buyer_type, "organisation": profile.organisation,
            "phone": profile.phone, "county": profile.county_id, "email": user.email}


def on_sale():
    return Rice.objects.filter(is_active=True)


def open_posts():
    return TradePost.objects.filter(is_hidden=False, is_open=True).select_related(
        "rice", "county", "author__profile")


def home(request):
    return render(request, "shop/home.html", {
        "rices": on_sale()[:6], "count": on_sale().count(), "channels": CHANNELS,
        "tiers": VolumeTier.objects.all(), "zones": DeliveryZone.objects.prefetch_related("counties"),
        "posts": open_posts()[:4]})


def shop(request):
    rices = on_sale()
    q = request.GET.get("q", "").strip()
    category = request.GET.get("type", "")
    sort = request.GET.get("sort", "")
    if q:
        rices = rices.filter(Q(name__icontains=q) | Q(also_known_as__icontains=q)
                             | Q(summary__icontains=q) | Q(best_for__icontains=q))
    if category in Rice.Category.values:
        rices = rices.filter(category=category)
    order = {"price": "price_per_kg", "-price": "-price_per_kg", "name": "name"}.get(sort)
    if order:
        rices = rices.order_by(order, "name")
    return render(request, "shop/shop.html", {
        "rices": rices, "q": q, "category": category, "sort": sort, "categories": Rice.Category.choices})


def rice(request, slug):
    item = get_object_or_404(on_sale(), slug=slug)
    return render(request, "shop/rice.html", {
        "rice": item, "tiers": VolumeTier.objects.all(),
        "related": on_sale().filter(category=item.category).exclude(pk=item.pk)[:3]})


def varieties(request):
    return render(request, "shop/varieties.html", {"rices": on_sale()})


def channel(request, slug):
    if slug not in CHANNELS:
        raise Http404
    info = CHANNELS[slug]
    return render(request, "shop/channel.html", {
        "channel": info, "slug": slug, "channels": CHANNELS, "tiers": VolumeTier.objects.all(),
        "rices": on_sale().filter(slug__in=info["slugs"])})


def order_sheet(request):
    rices = list(on_sale())
    cart = Cart(request)
    if request.method == "POST":
        added = 0
        for r in rices:
            for pack in SACK_SIZES:
                n = to_int(request.POST.get(f"q-{r.pk}-{pack}"))
                if n > 0:
                    cart.add(r.pk, pack, n)
                    added += 1
        if added:
            messages.success(request, "Added to your cart.")
            return redirect("cart")
        messages.error(request, "Enter the number of sacks for at least one rice.")
    rows = [{"rice": r, "packs": [{"kg": k, "price": k * r.price_per_kg} for k in SACK_SIZES]} for r in rices]
    return render(request, "shop/order_sheet.html", {
        "rows": rows, "sizes": SACK_SIZES, "tiers": VolumeTier.objects.all()})


def cart_view(request):
    return render(request, "shop/cart.html")


@require_POST
def cart_add(request):
    item = get_object_or_404(on_sale(), pk=to_int(request.POST.get("rice")))
    pack, quantity = to_int(request.POST.get("pack")), to_int(request.POST.get("quantity"))
    if quantity < 1 or pack not in PACK_SIZES:
        messages.error(request, "Choose a pack size and a quantity of 1 or more.")
        return redirect(item)
    Cart(request).add(item.pk, pack, quantity)
    messages.success(request, f"Added {quantity} × {item.name} {pack} kg to your cart.")
    return redirect("cart")


@require_POST
def cart_update(request):
    cart = Cart(request)
    remove = request.POST.get("remove")
    for line in list(cart.lines):
        if remove == line.key:
            cart.set(line.rice.pk, line.pack, 0)
        elif line.key in request.POST:
            cart.set(line.rice.pk, line.pack, to_int(request.POST[line.key], line.quantity))
    if "checkout" in request.POST:
        return redirect("checkout")
    return redirect("cart")


def checkout(request):
    cart = Cart(request)
    if not cart.lines:
        messages.info(request, "Your cart is empty.")
        return redirect("shop")
    if cart.shortages:
        return redirect("cart")
    form = CheckoutForm(request.POST or None, initial=contact_initial(request.user))
    if request.method == "POST" and form.is_valid():
        order = form.save(commit=False)
        order.user = request.user if request.user.is_authenticated else None
        try:
            place_order(cart, order)
        except OutOfStock as e:
            messages.error(request, f"Someone just bought the last of the {e.rice.name}. Please adjust your cart.")
            return redirect("cart")
        remember_order(request, order)
        return redirect(order)
    fees = {c.pk: {"fee": c.zone.fee_for(cart.kg), "days": c.zone.days}
            for c in County.objects.select_related("zone")}
    return render(request, "shop/checkout.html", {"form": form, "fees": fees})


def remember_order(request, order):
    seen = request.session.get("orders", [])
    request.session["orders"] = [*seen, order.reference][-30:]


def visible_order(request, reference):
    """An order can be opened by its owner, or by a visitor who placed or tracked it."""
    order = get_object_or_404(Order.objects.select_related("county__zone"), reference=reference)
    owner = request.user.is_authenticated and order.user_id == request.user.pk
    if not (owner or reference in request.session.get("orders", [])):
        raise Http404
    return order


def order_view(request, reference):
    order = visible_order(request, reference)
    form = MpesaForm(request.POST or None)
    can_submit_code = (order.payment_method == Order.Payment.MPESA and not order.mpesa_code
                       and not order.paid and not order.cancelled)
    if request.method == "POST" and can_submit_code and form.is_valid():
        order.mpesa_code = form.cleaned_data["code"]
        order.save(update_fields=["mpesa_code"])
        messages.success(request, "Thank you. We'll check the payment and confirm your order.")
        return redirect(order)
    return render(request, "shop/order.html", {
        "order": order, "form": form, "can_submit_code": can_submit_code,
        "till": settings.MPESA_TILL, "bank": settings.BANK_DETAILS})


def digits(phone):
    return "".join(c for c in phone if c.isdigit())[-9:]


def track(request):
    if request.method == "POST":
        order = Order.objects.filter(reference=request.POST.get("reference", "").strip().upper()).first()
        phone = digits(request.POST.get("phone", ""))
        if order and len(phone) >= 8 and digits(order.phone) == phone:
            remember_order(request, order)
            return redirect(order)
        messages.error(request, "No order matches that number and phone. Check both and try again.")
    return render(request, "shop/track.html")


def quote(request):
    initial = contact_initial(request.user)
    initial.pop("county", None)
    for key in ("buyer_type", "quantity_kg"):
        if request.GET.get(key):
            initial[key] = request.GET[key]
    if request.GET.get("rice"):
        initial["rice"] = on_sale().filter(slug=request.GET["rice"]).first()
    form = QuoteForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        enquiry = form.save(commit=False)
        enquiry.user = request.user if request.user.is_authenticated else None
        enquiry.save()
        return redirect("quote_sent")
    return render(request, "shop/quote.html", {"form": form})


def quote_sent(request):
    return render(request, "shop/quote_sent.html")


def board(request):
    posts = open_posts()
    kind = request.GET.get("kind", "")
    if kind in TradePost.Kind.values:
        posts = posts.filter(kind=kind)
    return render(request, "shop/board.html", {"posts": posts[:100], "kind": kind})


@login_required
def board_new(request):
    if not profile_of(request.user):
        messages.info(request, "Add your business details first, so people know who they're dealing with.")
        return redirect(f"{reverse('profile')}?next={reverse('board_new')}")
    form = TradePostForm(request.POST or None, initial={"county": profile_of(request.user).county_id})
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        messages.success(request, "Your post is on the board.")
        return redirect(post)
    return render(request, "shop/form.html", {"form": form, "title": "Post on the trade board",
                                              "submit": "Publish post"})


def trade_post(request, pk):
    post = get_object_or_404(TradePost.objects.filter(is_hidden=False).select_related(
        "rice", "county", "author__profile"), pk=pk)
    mine = request.user == post.author
    form = TradeReplyForm(request.POST or None)
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect(f"{reverse('login')}?next={post.get_absolute_url()}")
        if mine and "close" in request.POST:
            post.is_open = False
            post.save(update_fields=["is_open"])
            messages.success(request, "Post closed.")
            return redirect("account")
        if not mine and post.is_open:
            if not profile_of(request.user):
                messages.info(request, "Add your business details, then send your reply.")
                return redirect(f"{reverse('profile')}?next={post.get_absolute_url()}")
            if form.is_valid():
                reply = form.save(commit=False)
                reply.post, reply.author = post, request.user
                reply.save()
                messages.success(request, "Reply sent. You can now see each other's phone number.")
                return redirect(post)
    replies = post.replies.select_related("author__profile")
    if not mine:
        replies = replies.filter(author=request.user) if request.user.is_authenticated else replies.none()
    return render(request, "shop/trade_post.html", {"post": post, "mine": mine, "form": form,
                                                    "replies": replies})


def register(request):
    if request.user.is_authenticated:
        return redirect("account")
    user_form = RegisterForm(request.POST or None)
    profile_form = ProfileForm(request.POST or None, initial={"buyer_type": request.GET.get("type")})
    if request.method == "POST" and all([user_form.is_valid(), profile_form.is_valid()]):
        login(request, save_registration(user_form, profile_form))
        return redirect(safe_next(request) or "account")
    return render(request, "shop/register.html", {"user_form": user_form, "profile_form": profile_form})


def safe_next(request):
    url = request.GET.get("next", "")
    ok = url_has_allowed_host_and_scheme(url, {request.get_host()}, require_https=request.is_secure())
    return url if ok else None


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=profile_of(request.user))
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        saved.user = request.user
        saved.save()
        messages.success(request, "Details saved.")
        return redirect(safe_next(request) or "account")
    return render(request, "shop/form.html", {"form": form, "title": "Your details", "submit": "Save details"})


@login_required
def account(request):
    return render(request, "shop/account.html", {
        "profile": profile_of(request.user), "orders": request.user.orders.all()[:50],
        "posts": request.user.posts.select_related("rice")[:50]})


@login_required
@require_POST
def reorder(request, reference):
    order = get_object_or_404(Order, reference=reference, user=request.user)
    cart = Cart(request)
    active = set(on_sale().values_list("pk", flat=True))
    for item in order.items.all():
        if item.rice_id in active:
            cart.add(item.rice_id, item.pack_kg, item.quantity)
        else:
            messages.info(request, f"{item.name} is no longer on sale, so we left it out.")
    return redirect("cart")
