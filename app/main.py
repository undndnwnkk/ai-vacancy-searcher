from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from anthropic import APIError
from pydantic import BaseModel
import json
from fastapi.responses import StreamingResponse
from app.store import RESUME, VACANCIES, short_salary
from app.agent import MODEL, client, run_agent
from app.tools import APPLICATIONS

app = FastAPI()

class ChatRequest(BaseModel):
    messages: list[dict]

def event(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

@app.post("/api/chat")
def chat(req: ChatRequest):
    def events():
        # first version without streaming
        #response = client.messages.create(
        #    model=MODEL,
        #    max_tokens=1024,
        #    system=SYSTEM,
        #    messages=req.messages
        #)

        #text="".join(b.text for b in response.content if b.type=="text")
        #yield event({"type": "text", "text": text})
        #yield event({"type": "done"})

        # second version with streaming
        try:
            for e in run_agent(req.messages):
                yield event(e)
        except APIError as e:
            yield event({"type": "error", "message": f"Ошибка модели: {e.message}"})
        yield event({"type": "done"})

    return StreamingResponse(events(), media_type="text\event-stream")

@app.get("/api/vacancies")
def list_vacancies():
    return [
        {"id":v["id"], "title": v["title"], "company": v["company"], "city":v["city"], 
         "format":v["format"], "salary":short_salary(v)} for v in VACANCIES
    ]

@app.get("/api/vacancies/{vacancy_id}")
def get_vacancy(vacancy_id: int):
    for v in VACANCIES:
        if v["id"] == vacancy_id:
            return v
    raise HTTPException(404, "вакансия не найдена")

@app.get("/api/resume")
def get_resume():
    return {"text": RESUME}

@app.get("/api/applications")
def list_applications():
    return APPLICATIONS[::-1]

class Match(BaseModel):
    score: int
    strengths: list[str]
    gaps: list[str]

class VacancyAnalysis(BaseModel):
    title: str
    company: str
    salary_from: int | None
    salary_to: int | None
    currency: str | None
    format: str | None
    skills: list[str]
    match: Match

class AnalyzeRequest(BaseModel):
    text: str

@app.post("/api/vacancies/analyze")
def analyze_vacancy(req: AnalyzeRequest) -> VacancyAnalysis:
    response = client.messages.parse(
        model=MODEL,
        max_tokens=1500,
        messages=[{
            "role": "user",
            "content": "Разбери вакансию и сравни ее с резюме. Оценку score ставь честно.\n\n"
            f"<vacancy>\n{req.text}\n<vacancy>\n\n<resume>\n{RESUME}\n</resume>"
        }],
        output_format=VacancyAnalysis
    )

    return response.parsed_output

app.mount("/", StaticFiles(directory="web", html=True), name="web")