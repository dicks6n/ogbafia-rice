import random

from django import template
from django.contrib.humanize.templatetags.humanize import intcomma

register = template.Library()


@register.filter
def ksh(value):
    return f"KSh {intcomma(value)}"


@register.filter
def times(a, b):
    return a * b


@register.inclusion_tag("shop/_sack.html")
def sack(rice, kg=50):
    """Draw a printed rice sack. The grains spilling at its foot follow the variety's grain."""
    rng = random.Random(rice.slug)
    rx = {"long": 9.5, "broken": 4}.get(rice.grain, 7.5)
    grains = [{"x": rng.randint(8, 232), "y": 300 - abs(rng.gauss(0, 7)), "a": rng.randint(-35, 35)}
              for _ in range(46)]
    return {"rice": rice, "kg": kg, "grains": grains, "rx": rx, "ry": 2.3 if rice.grain == "long" else 2.9}


@register.inclusion_tag("shop/_field.html")
def field(bound):
    return {"f": bound}
