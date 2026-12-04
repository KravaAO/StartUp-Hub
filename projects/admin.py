from django.contrib import admin

from .models import Category, Project, ProjectRole


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    exclude = ('budget',)
    list_display = ('title', 'owner', 'category', 'status', 'is_public', 'created_at')
    list_filter = ('status', 'is_public', 'category')
    search_fields = ('title', 'short_description', 'description')


admin.site.register(ProjectRole)
