from django.core.exceptions import ValidationError
from django.db import models


class EditorialRevision(models.Model):
    """A private change proposal for a real URL, including targets outside the journal."""

    asset_id = models.CharField(unique=True, max_length=12)
    target_path = models.CharField(max_length=255)
    article = models.ForeignKey(
        "content.GuideArticle",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="revisions",
    )
    title = models.CharField(max_length=220)
    manuscript = models.TextField()
    source_notes = models.TextField(blank=True)
    published_html = models.TextField(blank=True, editable=False)
    reviewer = models.CharField(max_length=120, blank=True)
    reviewed_on = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=16,
        choices=[("draft", "Draft"), ("review", "In review"), ("approved", "Editorially approved"), ("published", "Published")],
        default="draft",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.asset_id} · {self.title}"

    def clean(self):
        if self.status in ("approved", "published") and not (
            self.reviewer.strip() and self.reviewed_on and self.source_notes.strip()
        ):
            raise ValidationError(
                {
                    "status": "Record a real reviewer, review date and factual checks before approval."
                }
            )
        if not self.target_path.startswith("/") or self.target_path.startswith("//"):
            raise ValidationError({"target_path": "Use an internal URL path."})
