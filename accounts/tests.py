from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Profile, Skill, UserSkill


User = get_user_model()


class AccountModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alex')
        self.skill = Skill.objects.create(name='Python')

    def test_profile_is_related_to_user(self):
        profile = Profile.objects.create(
            user=self.user,
            bio='Backend developer',
            github_url='https://github.com/alex',
        )

        self.assertEqual(self.user.profile, profile)
        self.assertEqual(profile.github_url, 'https://github.com/alex')
        self.assertEqual(str(profile), 'alex profile')

    def test_skill_string_representation(self):
        self.assertEqual(str(self.skill), 'Python')

    def test_user_skill_level_is_optional(self):
        user_skill = UserSkill.objects.create(user=self.user, skill=self.skill)

        self.assertEqual(user_skill.level, '')
        self.assertEqual(str(user_skill), 'alex - Python')

    def test_user_skill_can_store_level(self):
        user_skill = UserSkill.objects.create(
            user=self.user,
            skill=self.skill,
            level='Advanced',
        )

        self.assertEqual(user_skill.level, 'Advanced')

    def test_user_cannot_add_the_same_skill_twice(self):
        UserSkill.objects.create(user=self.user, skill=self.skill)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserSkill.objects.create(user=self.user, skill=self.skill)
