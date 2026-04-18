#!/usr/bin/env python3
"""
向数据库中插入测试胶囊数据用于 TC-FE-02 测试。

数据分布：
- 30个胶囊属于用户 17676523302
- 10个胶囊属于其他用户且公开
- 10个胶囊属于其他用户且私密
- 所有胶囊位于同济大学嘉定校区内
- 覆盖各种属性值（状态、可见性、解锁类型、标签等）
"""

import asyncio
import random
from datetime import datetime, timedelta, timezone
from geoalchemy2 import WKTElement

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine
from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility
from app.models.user import User

# 同济大学嘉定校区坐标范围（GCJ-02）
# 大致范围：经度 121.2100 - 121.2200, 纬度 31.2800 - 31.2900
JIAING_CAMPUS_BOUNDS = {
    "min_lng": 121.2100,
    "max_lng": 121.2200,
    "min_lat": 31.2800,
    "max_lat": 31.2900,
}

# 测试数据模板
CAPULE_TITLES = [
    "图书馆的午后时光",
    "宿舍楼的初次相遇",
    "操场的夜晚星空",
    "食堂的招牌菜",
    "教室的第一次演讲",
    "实验室的深夜攻关",
    "嘉定校区的樱花季",
    "地铁站的匆忙早八",
    "图书馆闭馆的时刻",
    "宿舍楼下的告别",
]

CAPULE_CONTENTS = [
    "还记得那个阳光明媚的下午吗？我们在图书馆一起复习，阳光透过窗户洒在书桌上，那种专注而宁静的感觉，至今仍然温暖着我。",
    "第一次在宿舍楼下见到你，你背着书包，笑容灿烂。那一刻，我仿佛看到了整个青春的序章。",
    "操场的夜晚总是那么迷人，星空下我们畅谈未来，梦想在那个夜晚显得格外清晰和触手可及。",
    "食堂的二楼，那个窗口的红烧肉总是排队的人最多。每次吃到都觉得像是家的味道。",
    "第一次在教室里做演讲，手心出汗，声音发抖。但看到你们鼓励的眼神，我突然有了勇气。",
    "实验室的灯光总是亮到深夜，那些失败的实验，那些成功的瞬间，都是我们共同奋斗的见证。",
    "嘉定的樱花季总是来得那么突然，一夜之间，粉色的花瓣铺满了小径，像是童话世界。",
    "每天早八的地铁总是那么拥挤，但只要看到熟悉的面孔，拥挤也变成了一种温暖。",
    "图书馆闭馆的音乐响起，那是我们一天中最不舍的时刻。收拾书本，走出大门，星空下，我们笑着告别。",
    "宿舍楼下的那个夏天，蝉鸣声声，冰棍融化，我们在树荫下，聊着永远不会结束的话题。",
]

TAGS_LIST = [
    ["毕业", "纪念", "青春"],
    ["图书馆", "学习", "回忆"],
    ["宿舍", "友情", "青春"],
    ["食堂", "美食", "日常"],
    ["运动", "操场", "夜晚"],
    ["实验室", "科研", "奋斗"],
    ["樱花", "春天", "美景"],
    ["地铁", "早八", "日常"],
    ["演讲", "课堂", "成长"],
    ["告别", "毕业", "不舍"],
    ["友情", "聚会", "快乐"],
    ["独处", "思考", "成长"],
    ["嘉定", "校区", "同济"],
    ["夜晚", "星空", "浪漫"],
    ["美食", "食堂", "回忆"],
]


def generate_random_point():
    """生成同济大学嘉定校区内的随机坐标"""
    lng = random.uniform(JIAING_CAMPUS_BOUNDS["min_lng"], JIAING_CAMPUS_BOUNDS["max_lng"])
    lat = random.uniform(JIAING_CAMPUS_BOUNDS["min_lat"], JIAING_CAMPUS_BOUNDS["max_lat"])
    return f"POINT({lng} {lat})"


async def get_user_by_phone(db: AsyncSession, phone: str) -> User | None:
    """根据手机号获取用户"""
    result = await db.execute(select(User).where(User.phone == phone))
    return result.scalar_one_or_none()


async def create_other_test_users(db: AsyncSession) -> list[User]:
    """创建其他测试用户"""
    users = []
    existing_phones = set()

    # 先检查现有用户
    for i in range(5):
        phone = f"139{random.randint(1000, 9999)}{random.randint(1000, 9999)}"
        existing_phones.add(phone)

    for phone in existing_phones:
        existing_user = await get_user_by_phone(db, phone)
        if existing_user:
            users.append(existing_user)
            continue

        user = User(
            phone=phone,
            display_name=f"TestUser{len(users)+1}",
            role="user",
            is_active=True,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        users.append(user)

    return users


async def create_test_capsules(db: AsyncSession, user: User, count: int, visibility: Visibility | None = None) -> list[int]:
    """为指定用户创建测试胶囊"""
    capsule_ids = []

    # 时间范围：过去一年到未来一年
    now = datetime.now(timezone.utc)
    min_time = now - timedelta(days=365)
    max_time = now + timedelta(days=365)

    for i in range(count):
        title = random.choice(CAPULE_TITLES)
        content = random.choice(CAPULE_CONTENTS)
        location = generate_random_point()

        # 随机选择状态和可见性
        status_weights = [
            (CapsuleStatus.published, 0.6),  # 60% 已发布
            (CapsuleStatus.draft, 0.2),      # 20% 草稿
            (CapsuleStatus.pending, 0.1),   # 10% 待发布
            (CapsuleStatus.unlocked, 0.1),   # 10% 已解锁
        ]
        status = random.choices([s for s, _ in status_weights], weights=[w for _, w in status_weights])[0]

        if visibility is None:
            # 随机选择可见性
            if status == CapsuleStatus.draft or status == CapsuleStatus.pending:
                vis = Visibility.private
            elif status == CapsuleStatus.unlocked:
                # 已解锁的胶囊可以公开或仅好友
                vis = random.choice([Visibility.public, Visibility.friends])
            else:
                # 已发布的胶囊可以公开、仅好友或私密
                vis_weights = [(Visibility.public, 0.5), (Visibility.friends, 0.3), (Visibility.private, 0.2)]
                vis = random.choices([v for v, _ in vis_weights], weights=[w for _, w in vis_weights])[0]
        else:
            vis = visibility

        # 解锁类型
        if status == CapsuleStatus.unlocked:
            # 已解锁的胶囊必定有时间或地点解锁条件
            unlock_type = random.choice([UnlockType.time, UnlockType.location])
            if unlock_type == UnlockType.time:
                # 时间解锁：设定为过去某个时间
                unlock_at = min_time + timedelta(days=random.randint(0, 300))
            else:
                # 地点解锁
                unlock_at = None
        elif status == CapsuleStatus.published or status == CapsuleStatus.pending:
            # 已发布或待发布的胶囊可能有解锁条件
            unlock_choices = [UnlockType.none, UnlockType.time, UnlockType.location]
            unlock_weights = [0.5, 0.3, 0.2]
            unlock_type = random.choices(unlock_choices, weights=unlock_weights)[0]

            if unlock_type == UnlockType.time:
                # 时间解锁：设定为未来某个时间
                unlock_at = now + timedelta(days=random.randint(1, 365))
            else:
                unlock_at = None
        else:
            # 草稿没有解锁条件
            unlock_type = UnlockType.none
            unlock_at = None

        # 随机选择标签
        tags = random.choice(TAGS_LIST)

        # 地理围栏半径
        geofence_radius = random.choice([50.0, 100.0, 150.0, 200.0, 300.0, 500.0])

        # 海拔（可选）
        elevation = random.choice([None, 5.0, 10.0, 15.0, 20.0])

        # 计数器（随机设置一些初始值）
        views_count = 0 if status == CapsuleStatus.draft else random.randint(0, 100)
        likes_count = 0 if status == CapsuleStatus.draft else random.randint(0, 50)
        unlocks_count = 0 if status == CapsuleStatus.draft else (random.randint(1, 30) if status == CapsuleStatus.unlocked else 0)

        # 创建时间：在过去一年内随机
        created_at = now - timedelta(days=random.randint(0, 365))

        capsule = Capsule(
            title=f"{title} #{i+1}",
            content=content,
            location=WKTElement(location, srid=4326),
            geofence_radius=geofence_radius,
            unlock_type=unlock_type,
            unlock_at=unlock_at,
            visibility=vis,
            status=status,
            creator_id=user.id,
            tags=tags,
            elevation=elevation,
            views_count=views_count,
            likes_count=likes_count,
            unlocks_count=unlocks_count,
            created_at=created_at,
        )

        db.add(capsule)
        await db.flush()
        await db.refresh(capsule)
        capsule_ids.append(capsule.id)

    return capsule_ids


async def main():
    """主函数：插入测试胶囊数据"""
    print("Starting to insert test capsule data...")

    async with AsyncSession(engine) as db:
        # 1. Get or create user 17676523302
        phone_user = await get_user_by_phone(db, "17676523302")
        if phone_user:
            print(f"Found existing user: {phone_user.display_name} (ID: {phone_user.id})")
        else:
            phone_user = User(
                phone="17676523302",
                display_name="Main Test User",
                role="user",
                is_active=True,
            )
            db.add(phone_user)
            await db.flush()
            await db.refresh(phone_user)
            print(f"Created new user: {phone_user.display_name} (ID: {phone_user.id})")

        # 2. Create other test users
        other_users = await create_other_test_users(db)
        print(f"Created/found {len(other_users)} other test users")

        # 3. Create 30 capsules for user 17676523302
        print("Creating 30 capsules for user 17676523302...")
        phone_user_capsules = await create_test_capsules(db, phone_user, 30)
        print(f"  - Successfully created {len(phone_user_capsules)} capsules")

        # 4. Create 10 public capsules for other users
        print("Creating 10 public capsules for other users...")
        public_capsule_count = 0
        public_capsule_ids = []
        for i, user in enumerate(other_users[:3]):  # Use first 3 users
            count = min(4, 10 - public_capsule_count)
            if count <= 0:
                break
            ids = await create_test_capsules(db, user, count, Visibility.public)
            public_capsule_ids.extend(ids)
            public_capsule_count += len(ids)
            print(f"  - User {user.display_name} created {len(ids)} public capsules")

        # 5. Create 10 private capsules for other users
        print("Creating 10 private capsules for other users...")
        private_capsule_count = 0
        private_capsule_ids = []
        for i, user in enumerate(other_users):
            count = min(3, 10 - private_capsule_count)
            if count <= 0:
                break
            ids = await create_test_capsules(db, user, count, Visibility.private)
            private_capsule_ids.extend(ids)
            private_capsule_count += len(ids)
            print(f"  - User {user.display_name} created {len(ids)} private capsules")

        # Commit all changes
        await db.commit()

        # 6. Statistics
        print("\nData insertion completed! Summary:")
        print(f"  - Total capsules: {len(phone_user_capsules) + len(public_capsule_ids) + len(private_capsule_ids)}")
        print(f"  - User 17676523302 capsules: {len(phone_user_capsules)}")
        print(f"  - Other users' public capsules: {len(public_capsule_ids)}")
        print(f"  - Other users' private capsules: {len(private_capsule_ids)}")

        # 7. Show sample data
        print("\nSample capsule data:")
        result = await db.execute(select(Capsule).limit(5))
        sample_capsules = result.scalars().all()
        for capsule in sample_capsules:
            print(f"  - ID: {capsule.id}, Title: {capsule.title}, Status: {capsule.status}, Visibility: {capsule.visibility}")


if __name__ == "__main__":
    asyncio.run(main())
