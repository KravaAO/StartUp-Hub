from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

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


class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@gmail.com',
            password='12345678'
        )


    #1. Check create users
    def test_user_ctreation(self):
        self.assertEqual(self.user.username, 'testuser')
    #2. Check testuser without login
    def test_profile_redirect(self):
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 302)
    #3. Check testuser with login
    def test_profile_access(self):
        self.client.login(
            username = 'testuser',
            password = '12345678'
        )
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 200)
    #4. check show username users
    def test_profile_username(self):
        self.client.login(
            username = 'testuser',
            password = '12345678'
        )
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'testuser')
