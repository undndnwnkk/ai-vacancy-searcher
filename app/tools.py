import json
from app.store import RESUME, VACANCIES, APPLICATIONS, short_salary

TOOLS = [
    {
        "name": "filter_vacancies",
        "description": "Отфильтровать вакансии из базы по точным условиям: минимальная зарплата, валюта, формат работы, слово в тексте",
        "input_schema": {
            "type": "object",
            "properties": {
                "min_salary": {"type": "integer", "description": "Нижняя граница зарплаты в валюте currency"},
                "currency": {"type": "string", "enum": ["RUB", "USD", "EUR"]},
                "format": {"type": "string", "enum": ["удалённо", "офис", "гибрид"]},
                "keyword": {"type": "string", "description": "Слово которое должно быть в названии или тексте, например Go или RAG"}
            }
        }
    }, 
    {
        "name": "get_resume",
        "description": "Вернуть резюме пользователя. Вызывай, когда нужно сравнить вакансию с опытом пользователя или написать сопроводительное письмо",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_vacancy",
        "description": "Вернуть полный текст вакансии по id.",
        "input_schema": {
            "type": "object",
            "properties": {"vacancy_id": {"type": "integer"}},
            "required": ["vacancy_id"]
        }
    }, 
    {
        "name": "add_application",
        "description": "Добавить отклик в трекер откликов. Вызывай, только когда пользователь попросил откликнуться или добавить вакансию в трекер.",
        "input_schema": {
            "type": "object",
            "properties": {
                "company": {"type": "string"},
                "position": {"type": "string"},
                "vacancy_id": {"type": "integer", "description": "id вакансии из базы, если она там есть."},
                "note": {"type": "string", "description": "Коротка записка: почему подходит, на что обратить внимание."}
            },
            "required": ["company", "position"]
        }
    },
    {
        "name": "list_applications",
        "description": "Показать все отклики пользователя из трекера.",
        "input_schema": {"type": "object", "properties": {}}
    },
    {
        "name": "update_application_status",
        "description": "Поменять статус отклика. На выбор: sent, interview, offer, rejected.",
        "input_schema": {
            "type": "object",
            "properties": {
                "application_id": {"type": "integer"},
                "status": {"type": "string", "enum": ["sent", "interview", "offer", "rejected"]}
            }
        }
    },
    {
        "name": "delete_application",
        "description": "Удалить отклик по его id, вызывай только после прямой просьбы пользователя.",
        "input_schema": {
            "type": "object",
            "properties": {
                "application_id": {"type": "integer"}
            }
        }
    }
]

def filter_vacancies(min_salary=None, currency=None, format=None, keyword=None):
    result = []
    for v in VACANCIES:
        if min_salary is not None and min_salary > v["salary_to"]:
            continue
        if currency and v["currency"] != currency:
            continue
        if format and v["format"] != format:
            continue
        if keyword and keyword.lower() not in (v["title"] + v["text"]).lower():
            continue

        result.append({"id": v["id"], "title": v["title"], "format": v["format"], "salary": short_salary(v)})
    return result

def get_resume():
    return RESUME

def get_vacancy(vacancy_id: int):
    for v in VACANCIES:
        if v["id"] == vacancy_id:
            return v["text"]
    return "Вакансия не найдена"

def add_application(company, position, vacancy_id=None, note=None):
    for a in APPLICATIONS:
        if a["company"] == company and a["vacancy_id"] == vacancy_id:
            return {"already_exists": a}

    app = {"id": len(APPLICATIONS) + 1, "company": company, "position": position, "vacancy_id": vacancy_id, "status": "sent", "note": note}
    APPLICATIONS.append(app)
    return {"added": app}

def list_applciations():
    return APPLICATIONS

def update_application_status(application_id, status):
    for a in APPLICATIONS:
        if a["id"] == application_id:
            a["status"] = status
            return {"application": a}

    return "Отклик не найден"

def delete_application(application_id):
    for a in APPLICATIONS:
        if a["id"] == application_id:
            APPLICATIONS.remove(a)
            return "Отклик удален"
    return "Отклик не найден"

FUNCTIONS = {
    "filter_vacancies": filter_vacancies,
    "get_resume": get_resume,
    "get_vacancy": get_vacancy,
    "add_application": add_application,
    "list_applications": list_applciations,
    "update_application_status": update_application_status,
    "delete_application": delete_application
}

def run_tool(name: str, args: dict) -> str:
    result = FUNCTIONS[name](**args)
    return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)