from django.core.management.base import BaseCommand

from courses.models import Achievement


ACHIEVEMENTS = [
    {"code": "first_lesson", "name": "初学者", "description": "完成第一个课时学习", "icon": "🌱", "category": "learning", "threshold": 1},
    {"code": "lesson_10", "name": "勤学苦练", "description": "累计完成10个课时", "icon": "📖", "category": "learning", "threshold": 10},
    {"code": "lesson_50", "name": "学霸之路", "description": "累计完成50个课时", "icon": "📚", "category": "learning", "threshold": 50},
    {"code": "lesson_100", "name": "百课达人", "description": "累计完成100个课时", "icon": "🎓", "category": "learning", "threshold": 100},
    {"code": "first_cert", "name": "首张证书", "description": "获得第一张课程证书", "icon": "🏆", "category": "perfect", "threshold": 1},
    {"code": "cert_3", "name": "三证俱全", "description": "获得3张课程证书", "icon": "🥇", "category": "perfect", "threshold": 3},
    {"code": "cert_5", "name": "证书达人", "description": "获得5张课程证书", "icon": "👑", "category": "perfect", "threshold": 5},
    {"code": "first_post", "name": "初次发言", "description": "发表第一条讨论", "icon": "💬", "category": "social", "threshold": 1},
    {"code": "post_10", "name": "活跃讨论者", "description": "发表10条讨论", "icon": "🗣️", "category": "social", "threshold": 10},
    {"code": "first_question", "name": "好奇宝宝", "description": "提出第一个课程问题", "icon": "❓", "category": "social", "threshold": 1},
]


class Command(BaseCommand):
    help = "初始化成就/勋章定义数据"

    def handle(self, *args, **options):
        created = 0
        for data in ACHIEVEMENTS:
            _, is_new = Achievement.objects.get_or_create(
                code=data["code"],
                defaults={
                    "name": data["name"],
                    "description": data["description"],
                    "icon": data["icon"],
                    "category": data["category"],
                    "threshold": data["threshold"],
                },
            )
            if is_new:
                created += 1
        self.stdout.write(self.style.SUCCESS(f"Achievements seeded: {created} new, {len(ACHIEVEMENTS)} total."))
