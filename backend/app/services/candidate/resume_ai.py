import json
import re
from pydantic import EmailStr, TypeAdapter, ValidationError
from app.services.ai_engine import AIEngineClient

PROMPT = """Extract only JSON with keys full_name (original spelling), phone, experience_years
(only explicitly stated total years, such as 15+, never sum roles), skills (array of
short names of tools or languages copied verbatim, no sentences or responsibilities).
Use null for missing fields. No Markdown."""

def draft(result):
    text = result["text"]
    normalized = " ".join(text.split()).casefold()
    warnings = []
    try:
        obj = json.loads(re.sub(r"^```(?:json)?|```$", "", result["answer"].strip()).strip())
        if not isinstance(obj, dict) or result.get("truncated"):
            raise ValueError()
    except (ValueError, KeyError):
        obj = {}
        warnings.append("Не удалось разобрать ответ целиком. Заполните поля по тексту резюме.")
    def quoted(value):
        return value.strip() if isinstance(value, str) and value.strip().casefold() in normalized else ""
    email = ""
    for match in re.findall(r"[\w.+-]+@[\w.-]+\.\w+", text):
        try:
            email = TypeAdapter(EmailStr).validate_python(match)
            break
        except ValidationError:
            continue
    if not email:
        warnings.append("Уточните почту у кандидата перед сохранением.")
    years = str(obj.get("experience_years", "")).strip()
    match = re.fullmatch(r"(\d{1,2})\+?", years)
    exp = None
    if match and int(match[1]) <= 60 and re.search(
            rf"(?<!\d){match[1]}\s*\+?\s*(?:лет|год(?:а)?|years?|yrs?)\b", normalized):
        exp = int(match[1])
        if re.search(rf"(?<!\d){exp}\s*\+", normalized):
            warnings.append("В резюме указан минимальный стаж. В поле стоит нижняя граница.")
    else:
        warnings.append("Проверьте общий стаж по резюме и укажите его вручную.")
    skills = obj.get("skills")
    phone = quoted(obj.get("phone"))
    return dict(full_name=quoted(obj.get("full_name")), email=email,
                phone=phone if len(re.sub(r"\D", "", phone)) >= 10 else "",
                skills=list(dict.fromkeys(quoted(s) for s in skills if quoted(s))) if isinstance(skills,list) else [],
                resume_text=text, experience_years=exp, warnings=warnings)

async def preview(filename, data):
    result = await AIEngineClient().document(filename, data, PROMPT, include_text=True)
    return draft(result)
