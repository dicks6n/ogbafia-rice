# Ogbafia Rice

A Django shop for Kenyan rice, with bulk ordering, quotes and a trade board that links
farmers, millers, traders, schools, shops, kiosks, supermarkets and exporters.

## Run it

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python manage.py migrate
    .venv/bin/python manage.py seed
    .venv/bin/python manage.py createsuperuser
    .venv/bin/python manage.py runserver

Shop: http://127.0.0.1:8000/ . Office (orders, stock, prices, quotes): http://127.0.0.1:8000/office/

Tests: `.venv/bin/python manage.py test`

## Before you open for business

`seed` loads **starter** prices, stock, delivery fees and discounts. Replace them in the office:

- **Rice**: price per kg, stock in kg, and untick "on sale" for anything you can't supply.
- **Delivery zones** and **Counties**: fees and times.
- **Volume tiers**: bulk discounts.

Running `seed` again refreshes the variety descriptions from `shop/data/catalogue.json` and never
changes prices or stock you have set. Descriptions edited in the office are overwritten by it.

Move orders along with the actions menu on the Orders list. Cancelling returns the rice to stock.

## Settings (environment variables)

| Name | Purpose |
|---|---|
| `SITE_NAME`, `CONTACT_PHONE`, `CONTACT_EMAIL` | Shown on the site |
| `MPESA_TILL`, `BANK_DETAILS` | Shown to buyers when they pay |
| `DJANGO_ENV=production` | Turns off debug and turns on HTTPS-only security |
| `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` | Required in production; hosts are comma-separated |
| `SQLITE_PATH` | Where the database file lives; keep it on a persistent disk |

In production run `manage.py migrate`, `manage.py collectstatic --noinput`, then
`gunicorn config.wsgi`, behind a proxy that sets `X-Forwarded-Proto`.

## Not included yet

- Automatic M-Pesa (Daraja STK push). Buyers type in their M-Pesa code and the office checks it
  against the till before ticking "paid".
- SMS or email alerts, and password reset by email. Check the office for new orders and quotes.
