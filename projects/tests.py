from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import TestCase, override_settings
from django.urls import include, path, reverse

from . import views_roles
from .forms_roles import ProjectRoleForm
from .models import Project, ProjectRole

User = get_user_model()


def dummy_project_detail(request, pk):
    return HttpResponse(f'Project {pk}')


projects_patterns = [
    path('<int:pk>/', dummy_project_detail, name='detail'),
    path('<int:project_id>/roles/create/', views_roles.role_create, name='role_create'),
    path('roles/<int:role_id>/edit/', views_roles.role_edit, name='role_edit'),
    path('roles/<int:role_id>/close/', views_roles.role_close, name='role_close'),
]

urlpatterns = [
    path('projects/', include((projects_patterns, 'projects'), namespace='projects')),
]


@override_settings(ROOT_URLCONF=__name__)
class ProjectRoleTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', password='password123')
        self.other_user = User.objects.create_user(username='other', password='password123')
        self.project = Project.objects.create(
            owner=self.owner,
            title='StartUp Idea',
            short_description='Short desc',
            description='Full description',
        )
        self.role = ProjectRole.objects.create(
            project=self.project,
            title='Backend Developer',
            description='Python / Django',
            slots=2,
            is_open=True,
        )

    def test_form_rejects_slots_less_than_one(self):
        form_zero = ProjectRoleForm(data={
            'title': 'Frontend',
            'description': 'UI',
            'slots': 0,
            'is_open': True,
        })
        self.assertFalse(form_zero.is_valid())
        self.assertIn('slots', form_zero.errors)

        form_valid = ProjectRoleForm(data={
            'title': 'Frontend',
            'description': 'UI',
            'slots': 1,
            'is_open': True,
        })
        self.assertTrue(form_valid.is_valid())

    def test_owner_can_create_edit_and_close_role(self):
        self.client.force_login(self.owner)

        create_url = reverse('projects:role_create', kwargs={'project_id': self.project.pk})
        resp_create = self.client.post(create_url, {
            'title': 'Designer',
            'description': 'Figma',
            'slots': 1,
            'is_open': True,
        })
        self.assertEqual(resp_create.status_code, 302)
        self.assertEqual(resp_create['Location'], reverse('projects:detail', kwargs={'pk': self.project.pk}))
        self.assertTrue(ProjectRole.objects.filter(project=self.project, title='Designer').exists())

        edit_url = reverse('projects:role_edit', kwargs={'role_id': self.role.pk})
        resp_edit = self.client.post(edit_url, {
            'title': 'Senior Backend',
            'description': 'Django + PostgreSQL',
            'slots': 3,
            'is_open': True,
        })
        self.assertEqual(resp_edit.status_code, 302)
        self.assertEqual(resp_edit['Location'], reverse('projects:detail', kwargs={'pk': self.project.pk}))
        self.role.refresh_from_db()
        self.assertEqual(self.role.title, 'Senior Backend')
        self.assertEqual(self.role.slots, 3)

        close_url = reverse('projects:role_close', kwargs={'role_id': self.role.pk})
        resp_close_get = self.client.get(close_url)
        self.assertEqual(resp_close_get.status_code, 405)

        resp_close = self.client.post(close_url)
        self.assertEqual(resp_close.status_code, 302)
        self.assertEqual(resp_close['Location'], reverse('projects:detail', kwargs={'pk': self.project.pk}))
        self.role.refresh_from_db()
        self.assertFalse(self.role.is_open)

    def test_non_owner_cannot_create_edit_or_close_role(self):
        self.client.force_login(self.other_user)

        resp_create = self.client.post(
            reverse('projects:role_create', kwargs={'project_id': self.project.pk}),
            {'title': 'Hacker Role', 'description': 'Test', 'slots': 1, 'is_open': True},
        )
        self.assertEqual(resp_create.status_code, 404)

        resp_edit = self.client.post(
            reverse('projects:role_edit', kwargs={'role_id': self.role.pk}),
            {'title': 'Changed', 'description': 'Test', 'slots': 1, 'is_open': True},
        )
        self.assertEqual(resp_edit.status_code, 404)

        resp_close = self.client.post(reverse('projects:role_close', kwargs={'role_id': self.role.pk}))
        self.assertEqual(resp_close.status_code, 404)
        self.role.refresh_from_db()
        self.assertTrue(self.role.is_open)

    def test_role_create_rejects_negative_slots(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse('projects:role_create', kwargs={'project_id': self.project.pk}),
            {'title': 'Invalid Role', 'description': 'Test', 'slots': -1, 'is_open': True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('slots', response.context['form'].errors)
        self.assertFalse(ProjectRole.objects.filter(project=self.project, title='Invalid Role').exists())


class ProjectTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='project-owner', password='password123')
        self.other_user = User.objects.create_user(username='project-other', password='password123')
        self.client.force_login(self.owner)

    def create_project(self, **overrides):
        data = {
            'title': 'A New Project Idea',
            'short_description': 'A concise project summary',
            'description': 'A detailed project description',
        }
        data.update(overrides)
        return self.client.post(reverse('projects:create'), data)

    def test_new_project_is_saved_as_private_draft(self):
        response = self.create_project()
        self.assertEqual(response.status_code, 302)

        project = Project.objects.get(title='A New Project Idea')
        self.assertEqual(project.status, Project.Status.DRAFT)
        self.assertFalse(project.is_public)
        self.assertEqual(project.owner, self.owner)

    def test_draft_is_hidden_until_project_is_published(self):
        self.create_project()
        project = Project.objects.get(title='A New Project Idea')
        list_url = reverse('projects:list')

        response = self.client.get(list_url)
        self.assertNotContains(response, project.title)

        ProjectRole.objects.create(
            project=project,
            title='First role',
            description='Help build the project',
        )
        publish_response = self.client.post(reverse('projects:publish', kwargs={'pk': project.pk}))
        self.assertEqual(publish_response.status_code, 302)

        response = self.client.get(list_url)
        self.assertContains(response, project.title)

    def test_search_finds_published_project(self):
        matching_project = Project.objects.create(
            owner=self.owner,
            title='Searchable Idea',
            short_description='Matching summary',
            description='Matching description',
            status=Project.Status.RECRUITING,
            is_public=True,
        )
        Project.objects.create(
            owner=self.owner,
            title='Unrelated Idea',
            short_description='Other summary',
            description='Other description',
            status=Project.Status.RECRUITING,
            is_public=True,
        )

        response = self.client.get(reverse('projects:list'), {'q': 'Searchable'})
        self.assertContains(response, matching_project.title)
        self.assertNotContains(response, 'Unrelated Idea')

    def test_non_owner_cannot_edit_or_publish_project(self):
        project = Project.objects.create(
            owner=self.owner,
            title='Private Idea',
            short_description='Private summary',
            description='Private description',
        )
        self.client.force_login(self.other_user)

        edit_response = self.client.get(reverse('projects:edit', kwargs={'pk': project.pk}))
        publish_response = self.client.post(reverse('projects:publish', kwargs={'pk': project.pk}))

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(publish_response.status_code, 404)

    def test_project_without_open_role_is_not_published(self):
        project = Project.objects.create(
            owner=self.owner,
            title='No Roles Yet',
            short_description='A summary',
            description='A description',
        )

        response = self.client.post(reverse('projects:publish', kwargs={'pk': project.pk}))

        self.assertEqual(response.status_code, 302)
        project.refresh_from_db()
        self.assertFalse(project.is_public)
        self.assertEqual(project.status, Project.Status.DRAFT)

    def test_project_budget_is_not_rendered(self):
        project = Project.objects.create(
            owner=self.owner,
            title='Budgeted Project',
            short_description='A summary',
            description='A description',
            budget='987654.32',
        )

        response = self.client.get(reverse('projects:edit', kwargs={'pk': project.pk}))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '987654.32')
        self.assertNotContains(response, 'budget')

    def test_project_without_category_saves(self):
        response = self.create_project(title='Uncategorized Idea')
        self.assertEqual(response.status_code, 302)

        project = Project.objects.get(title='Uncategorized Idea')
        self.assertIsNone(project.category)