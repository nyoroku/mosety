from django.urls import path
from django.shortcuts import get_object_or_404, render
from django.core.exceptions import PermissionDenied
from django import forms
from django.contrib import admin
from .models import Captain, GuideArticle, QuestionAnswer, Testimonial


@admin.register(Captain)
class CaptainAdmin(admin.ModelAdmin):
    list_display = ('name', 'years_on_lake', 'specialties', 'languages', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ('is_active',)


class ArticlePublicationForm(forms.ModelForm):
    class Meta:
        model = GuideArticle
        fields = "__all__"

    def clean(self):
        values = super().clean()
        publishing = values.get("is_active") and (self.instance._state.adding or not self.instance.is_active)
        if publishing and not all(values.get(key) for key in ("author_name","reviewer_name","reviewed_on","source_notes","review_notes")):
            self.add_error("is_active","Document the author, sources, review and approval date before publication.")
        return values


@admin.register(GuideArticle)
class GuideArticleAdmin(admin.ModelAdmin):
    form = ArticlePublicationForm
    list_display = ('title', 'content_type', 'author_name', 'published_at', 'is_featured', 'is_active')
    list_filter = ('content_type', 'is_featured', 'is_active')
    search_fields = ('title', 'excerpt', 'body')
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('related_tours','editorial_related')

    def get_urls(self):
        return [path("<int:pk>/preview/", self.admin_site.admin_view(self.preview), name="content_guidearticle_preview")] + super().get_urls()

    def preview(self,request,pk):
        article = get_object_or_404(GuideArticle,pk=pk)
        if not self.has_view_permission(request,article):
            raise PermissionDenied
        response = render(request,"content/journal_detail.html",{"article":article,"published_tours":article.related_tours.filter(is_active=True)})
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response

    def get_changeform_initial_data(self,request):
        return {**super().get_changeform_initial_data(request), "is_active":False, "noindex":True}


@admin.register(QuestionAnswer)
class QuestionAnswerAdmin(admin.ModelAdmin):
    list_display = ('question', 'category', 'related_tour', 'sort_order', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('question', 'answer')


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'rating', 'source', 'review_date', 'is_featured', 'is_active')
    list_filter = ('rating', 'source', 'is_featured', 'is_active')
    search_fields = ('display_name', 'review_text')

from .editorial import EditorialRevision

@admin.register(EditorialRevision)
class EditorialRevisionAdmin(admin.ModelAdmin):
    list_display = ("asset_id","title","target_path","status","reviewer","reviewed_on")
    list_filter = ("status",)
    search_fields = ("asset_id","title","target_path","manuscript")
    readonly_fields = ("updated_at",)
