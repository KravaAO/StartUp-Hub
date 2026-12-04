from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render

from projects.models import Project
from teams.models import TeamMembership

from .models import Task


def _has_board_access(user, project) -> bool:
  if not user.is_authenticated:
    return False
  if project.owner_id == user.id:
    return True
  return TeamMembership.objects.filter(project=project, user=user).exists()


@login_required
def board_view(request, project_id):
  project = get_object_or_404(Project, id=project_id)

  if not _has_board_access(request.user, project):
    raise PermissionDenied(
        'У вас немає доступу до робочого простору цього проєкту.'
    )

  tasks = Task.objects.filter(project=project).select_related(
      'assignee', 'created_by'
  )

  context = {
      'project': project,
      'planned_tasks': tasks.filter(status=Task.Status.PLANNED),
      'in_progress_tasks': tasks.filter(status=Task.Status.IN_PROGRESS),
      'done_tasks': tasks.filter(status=Task.Status.DONE),
  }

  return render(request, 'workspace/board.html', context)