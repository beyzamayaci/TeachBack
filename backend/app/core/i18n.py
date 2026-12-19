"""Tiny i18n for the texts the SERVER writes itself (summaries, path reasons, next moves).
The language comes from the request's Accept-Language header (tr or en) and is kept in a context variable,
so service code does not need an extra argument. Texts written by the LLM follow the student's own language."""
import re
from contextvars import ContextVar

SUPPORTED = ("en", "tr")
_current: ContextVar[str] = ContextVar("lang", default="en")

TR: dict[str, str] = {
    "Explain {name} like you're telling a friend.": "{name} kavramını bir arkadaşına anlatır gibi anlat.",
    # learning path
    "One question will settle what we couldn't tell yet about {name}.": "{name} hakkında henüz anlayamadığımız kısmı tek bir soru netleştirecek.",
    "Your explanation of {name} contained a mix-up{detail}": "{name} anlatımında bir karışıklık vardı{detail}",
    "Your explanation of {name} was partly right and is worth a second look.": "{name} anlatımın kısmen doğruydu, bir kez daha bakmaya değer.",
    "Last assessed {days} days ago.": "Son değerlendirme {days} gün önce yapıldı.",
    "You explained this correctly on {when}.": "Bunu {when} tarihinde doğru anlattın.",
    "It is a building block of {names}, and you haven't explained it yet.": "{names} için bir yapı taşı ve henüz anlatmadın.",
    "You haven't explained it yet.": "Bunu henüz anlatmadın.",
    "Needs {names} first.": "Önce {names} gerekli.",
    # next moves
    "Answer the follow-up": "Takip sorusunu yanıtla",
    "One question will settle what we couldn't tell yet.": "Henüz anlayamadığımız kısmı tek bir soru netleştirecek.",
    "Your explanation of {name} had a mix-up, so a short review will help.": "{name} anlatımında bir karışıklık vardı, kısa bir tekrar işe yarar.",
    "Review {name}": "{name} kavramını tekrar et",
    "Try a new scenario": "Yeni bir senaryo dene",
    "Use {name} on a problem you haven't seen.": "{name} kavramını daha önce görmediğin bir problemde kullan.",
    "Explain {name}": "{name} kavramını anlat",
    "You haven't explained it yet. That isn't a mistake.": "Bunu henüz anlatmadın. Bu bir hata değil.",
    # evaluation
    "We could not tie this finding to your own words, so we are leaving it open.": "Bu bulguyu senin kendi sözlerine bağlayamadık, bu yüzden açık bırakıyoruz.",
    "The evaluation did not return a result for this concept.": "Bu kavram için değerlendirme sonucu gelmedi.",
    # assistant
    "This question looks unrelated to your course materials, so I can't answer it here. Try asking about a topic from your materials.":
        "Bu soru ders materyallerinle alakasız görünüyor, o yüzden burada cevaplayamam. Materyallerindeki bir konuyu sormayı dene.",
    "This is not covered in your materials, so I won't guess. You could check other chapters or ask your instructor.":
        "Bu konu materyallerinde yer almıyor, bu yüzden tahmin yürütmeyeceğim. Diğer bölümlere bakabilir ya da hocana sorabilirsin.",
    # summary
    "You explained {c} correctly.": "{c} kavramı doğru anlattın.",
    "{c} partly right.": "{c} kavram kısmen doğruydu.",
    "{c} with a mix-up, shown with your own words.": "{c} kavramda karışıklık var, kendi sözlerinle gösterildi.",
    "We can't tell yet about {c}. That is an open question, not a wrong answer.": "{c} kavram hakkında henüz bir şey diyemiyoruz. Bu açık bir soru, yanlış cevap değil.",
    "You didn't mention {c}. That isn't a mistake.": "{c} kavramdan söz etmedin. Bu bir hata değil.",
    "There is nothing to summarise yet.": "Henüz özetlenecek bir şey yok.",
}
TR_MONTHS = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]

_TR_CHARS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
_TR_WORDS = re.compile(r"\b(ve|bir|bu|ne|nedir|nasıl|neden|için|ile|mi|mı|mu|mü|değil|olan|gibi|kadar|veya|hangi)\b", re.I)


def set_lang(value: str | None) -> None:
    code = (value or "en").split(",")[0].strip().lower()[:2]
    _current.set(code if code in SUPPORTED else "en")


def lang() -> str:
    return _current.get()


def detect_lang(text: str, default: str | None = None) -> str:
    """Turkish if the text has Turkish letters or common Turkish words, else the default (request language)."""
    if _TR_CHARS.search(text) or len(_TR_WORDS.findall(text)) >= 2:
        return "tr"
    return default or "en"


def t(text: str, language: str | None = None, **values: object) -> str:
    """Translates an English source text; English is returned as is (and formatted)."""
    chosen = TR.get(text, text) if (language or lang()) == "tr" else text
    return chosen.format(**values) if values else chosen
