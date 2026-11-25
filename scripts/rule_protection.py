"""
İçe aktarıcıların elle düzeltilmiş kural dosyalarını ezmemesi için ortak koruma kuralı.

Bir dosya aşağıdakilerden biri doğruysa KORUNUR (üzerine yazılmaz):
- status 'draft' değil (auto_checked / human_verified),
- notes alanı tam olarak "Otomatik aktarım (" ile başlamıyor
  (ör. "Otomatik aktarım sonrası ... yapılandırıldı" gibi elle yazılmış notlar),
- içe aktarıcıların hiç üretmediği bir alan var (elle eklenmiş demektir).
"""

AUTO_PREFIX = "Otomatik aktarım ("

MANUAL_ONLY_FIELDS = (
    "unrepresentable_conditions",
    "warnings",
    "conditions",
    "exceptions",
    "related_rules",
    "label_requirement",
)


def protection_reason(existing: dict) -> str | None:
    """Dosya korunacaksa nedenini, korunmayacaksa None döndürür."""
    status = existing.get("status")
    if status != "draft":
        return f"status={status}"
    notes = existing.get("notes", "") or ""
    if not notes.startswith(AUTO_PREFIX):
        return "notes otomatik aktarım kalıbında değil"
    for field in MANUAL_ONLY_FIELDS:
        if field in existing:
            return f"elle eklenmiş alan: {field}"
    for lim in existing.get("limits", []) or []:
        if "original_value" in lim:
            return "elle eklenmiş alan: limits.original_value"
    return None


def is_protected(existing: dict) -> bool:
    return protection_reason(existing) is not None
