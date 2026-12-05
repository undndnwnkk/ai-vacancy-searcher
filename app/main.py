from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from anthropic import Anthropic, APIError
from dotenv import load_dotenv
from pydantic import BaseModel
import json
from fastapi.responses import StreamingResponse

load_dotenv()

client = Anthropic(max_retries=3)

MODEL = "claude-sonnet-5-5"
SYSTEM = """Ты - карьерный ассистент разработчика. Помогаешь искать работу в IT: 
разбирать вакансии, готовиться к собеседованиям, писать сопроводительный письма.
Пиши по-русски, коротко и по делу.
"""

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
            with client.messages.stream(
                model=MODEL,
                max_tokens=1024,
                system=SYSTEM,
                messages=req.messages
            ) as stream:
                for text in stream.text_stream:
                    yield event({"type": "text", "text": text}) 
        except APIError as e:
            yield event({"type": "error", "message":f"Ошибка модели: {e.message}"})
        yield event({"type":"done"})
    return StreamingResponse(events(), media_type="text\event-stream")

app.mount("/", StaticFiles(directory="web", html=True), name="web")