from django.contrib import admin
from .models import UploadJob, ParsedQuestion


class ParsedQuestionInline(admin.TabularInline):
    model  = ParsedQuestion
    extra  = 0
    fields = ('position', 'content', 'correct_answer', 'difficulty', 'is_approved', 'has_error')
    readonly_fields = ('position', 'has_error')
    ordering = ('position',)
    show_change_link = True


@admin.register(UploadJob)
class UploadJobAdmin(admin.ModelAdmin):
    list_display  = ('id', 'file_name', 'uploaded_by', 'status', 'total_parsed',
                      'total_imported', 'created_at')
    list_filter   = ('status', 'file_type')
    search_fields = ('file_name', 'test_title', 'uploaded_by__username')
    readonly_fields = ('created_at', 'updated_at', 'total_parsed', 'total_imported')
    inlines       = [ParsedQuestionInline]

    actions = ['mark_as_review']

    @admin.action(description='Reset selected jobs to Review status')
    def mark_as_review(self, request, queryset):
        queryset.update(status='review')


@admin.register(ParsedQuestion)
class ParsedQuestionAdmin(admin.ModelAdmin):
    list_display  = ('id', 'job', 'position', 'short_content', 'correct_answer',
                      'difficulty', 'is_approved', 'has_error')
    list_filter   = ('difficulty', 'is_approved', 'has_error')
    search_fields = ('content',)
    list_editable = ('is_approved',)

    @admin.display(description='Question (truncated)')
    def short_content(self, obj):
        return obj.content[:80] + ('…' if len(obj.content) > 80 else '')
