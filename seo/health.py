from collections import Counter
import csv
from urllib.parse import urlsplit
from django.db import models


class AuditRun(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=255)
    metrics = models.JSONField(default=dict)
    findings = models.JSONField(default=dict)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} · {self.source}"


def inspect_inventory(stream):
    rows = list(csv.DictReader(stream))
    listed = [r for r in rows if r["in_sitemap"] == "True"]
    findings = {}
    for key in ("title", "description"):
        counts = Counter(r[key] for r in listed if r[key])
        findings["missing_" + key] = [r["url"] for r in listed if not r[key]]
        findings["duplicate_" + key] = {v: n for v, n in counts.items() if n > 1}
    findings["sitemap_errors"] = [
        r["url"]
        for r in listed
        if r["url"] != r["canonical"]
        or r["status"] != "200"
        or "noindex" in (r["robots"] + r["x_robots"]).lower()
    ]
    findings["broken_links"] = [
        r["url"] for r in rows if int(r["status"]) >= 400 and int(r["inlinks"]) > 0
    ]
    findings["unreachable_sitemap_pages"] = [r["url"] for r in listed if r["depth"] == ""]
    findings["missing_alt"] = [r["url"] for r in listed if int(r["missing_alt"])]
    findings["invalid_json_ld"] = [r["url"] for r in listed if int(r["invalid_json_ld"])]
    findings["missing_schema"] = [r["url"] for r in listed if not r["schema"]]
    findings["request_errors"] = [r["url"] for r in rows if r["status"] == "0"]
    required = {"/boat-rides/":"Service","/journal/":"Article","/blog/":"BlogPosting"}
    missing = []
    for row in listed:
        path = urlsplit(row["url"]).path
        expected = next((kind for prefix,kind in required.items() if path.startswith(prefix) and path != prefix),None)
        if path == "/questions/":
            expected = "FAQPage"
        if expected and expected not in row["schema"].split(";"):
            missing.append({"url":row["url"],"expected":expected})
    findings["missing_required_schema"] = missing
    return {
        "inventory_rows": len(rows),
        "in_sitemap": len(listed),
        **{k: len(v) for k, v in findings.items()},
    }, findings
