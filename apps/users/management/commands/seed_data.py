from django.core.management.base import BaseCommand
from apps.users.models import Category


CATEGORIES = [
    {'icon': '\u26a1', 'name': 'Elektrik', 'order': 1, 'color': '#f59e0b', 'desc': 'Simlar, rozetka, chiroqlar'},
    {'icon': '\U0001f527', 'name': 'Santexnik', 'order': 2, 'color': '#3b82f6', 'desc': "Trubalar, kran, kanalizatsiya"},
    {'icon': '\U0001f9f1', 'name': 'Kafelchi', 'order': 3, 'color': '#10b981', 'desc': "Pol, devor kafel ishlari"},
    {'icon': '\U0001f3a8', 'name': "Bo'yoqchi", 'order': 4, 'color': '#8b5cf6', 'desc': "Devor, ship bo'yash"},
    {'icon': '\U0001fa9a', 'name': 'Duradgor', 'order': 5, 'color': '#ef4444', 'desc': "Eshik, deraza, mebel"},
    {'icon': '\u2744\ufe0f', 'name': 'Konditsioner ustasi', 'order': 6, 'color': '#06b6d4', 'desc': "O'rnatish va ta'mirlash"},
    {'icon': '\U0001f50c', 'name': 'Elektron usta', 'order': 7, 'color': '#ec4899', 'desc': "TV, kir yuvish mashinasi"},
    {'icon': '\U0001f3d7\ufe0f', 'name': 'Qurilish ustasi', 'order': 8, 'color': '#f97316', 'desc': "Umumiy qurilish ishlari"},
]


class Command(BaseCommand):
    help = "Boshlang'ich kategoriyalarni yaratadi"

    def handle(self, *args, **options):
        for c in CATEGORIES:
            Category.objects.update_or_create(
                name=c['name'],
                defaults={
                    'icon_slug': c['icon'],
                    'sort_order': c['order'],
                    'color': c['color'],
                    'description': c['desc'],
                }
            )
        self.stdout.write(self.style.SUCCESS("Kategoriyalar yangilandi!"))
