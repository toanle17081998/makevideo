import json
from typing import Protocol

import httpx

from backend.core.models import Action, Model, PlanRequest, Project, Scene, Voice
from backend.providers.configuration import local_endpoint, secret, settings


class Plan(Model):
    title: str
    scenes: list[Scene]


class Director(Protocol):
    def generate(self, prompt: str) -> dict: ...


class OpenAIDirector:
    def __init__(self, model: str, base_url: str = "https://api.openai.com/v1"):
        self.model = model
        self.base_url = base_url

    def generate(self, prompt: str) -> dict:
        from openai import OpenAI
        key = secret("openai")
        if not key:
            raise ValueError("Configure an OpenAI API key in Settings")
        with OpenAI(api_key=key, base_url=self.base_url, timeout=90, max_retries=1) as client:
            result = client.chat.completions.create(
                model=self.model, response_format={"type": "json_object"},
                max_completion_tokens=2400,
                messages=[{"role": "system", "content": "You are a mascot video director. Output JSON only."},
                          {"role": "user", "content": prompt}])
        return json.loads(result.choices[0].message.content or "{}")


class GeminiDirector:
    def __init__(self, model: str):
        self.model = model

    def generate(self, prompt: str) -> dict:
        from google import genai
        key = secret("gemini")
        if not key:
            raise ValueError("Configure a Gemini API key in Settings")
        with genai.Client(api_key=key) as client:
            response = client.models.generate_content(
                model=self.model, contents=prompt,
                config={"response_mime_type": "application/json", "max_output_tokens": 3000})
        return json.loads(response.text or "{}")


class OllamaDirector:
    def __init__(self, endpoint: str, model: str):
        self.endpoint = local_endpoint(endpoint)
        self.model = model

    def generate(self, prompt: str) -> dict:
        with httpx.Client(timeout=180, trust_env=False, follow_redirects=False) as client:
            response = client.post(self.endpoint + "/api/generate", json={
                "model": self.model, "prompt": prompt, "stream": False, "format": "json",
                "options": {"num_predict": 2400}})
            response.raise_for_status()
        return json.loads(response.json()["response"])


def create_plan(storage, request: PlanRequest) -> Project:
    character = storage.get("characters", request.characterId)
    if request.provider in ("openai", "gemini") and not request.allowExternal:
        raise ValueError("External AI requires explicit data-sharing permission")
    if request.provider == "manual":
        paragraphs = [line.strip() for line in request.prompt.splitlines() if line.strip()]
        if not paragraphs:
            raise ValueError("Enter at least one non-empty script line")
        if len(paragraphs) > 30 or request.targetDuration / len(paragraphs) < 0.5:
            raise ValueError("Manual script: at most 30 lines and at least 0.5 second per scene")
        plan = Plan(title="Kịch bản nhập tay", scenes=[
            Scene(title=f"Cảnh {index + 1}", dialogue=text,
                  duration=request.targetDuration / len(paragraphs),
                  action=Action.wave if index == 0 else Action.talk)
            for index, text in enumerate(paragraphs)
        ])
    elif request.provider == "demo":
        plan = Plan(title="OFFLINE FIXTURE · fixed script, not AI", scenes=[
            Scene(title="Xin chào!", dialogue="Đây là kịch bản mẫu cố định để kiểm thử, không phải nội dung AI.",
                  action="wave", duration=request.targetDuration / 3),
            Scene(title="Chuyển động từ layer", dialogue="Hãy duyệt layer và căn chỉnh gương mặt trước khi xuất bản.",
                  action="talk", duration=request.targetDuration / 3, background="#213650"),
            Scene(title="Cùng bắt đầu", dialogue="Nhập API key hoặc chọn Ollama để tạo kịch bản thực tế.",
                  action="point", duration=request.targetDuration / 3, background="#2c3e38"),
        ])
    else:
        config = settings(storage)
        providers = {
            "openai": lambda: OpenAIDirector(config.openaiModel, config.openaiBaseUrl),
            "gemini": lambda: GeminiDirector(config.geminiModel),
            "ollama": lambda: OllamaDirector(config.ollamaEndpoint, config.ollamaModel),
        }
        instruction = (
            f"Create a {request.targetDuration}-second mascot video, language={request.language}. "
            "At least 3 and at most 10 scenes. Use ONLY idle,talk,wave,point,nod actions. "
            "wave/point require an arm layer; use nod/talk otherwise. "
            f"Available arm: {any(l['role'] == 'arm' for l in character['layers'])}. "
            "Respond with {\"title\":\"...\",\"scenes\":[{\"title\":\"...\",\"dialogue\":\"...\","
            "\"duration\":5,\"action\":\"wave\",\"background\":\"#173841\",\"camera\":\"static\"}]}. "
            "Short narration suitable for the duration; no invented university facts. "
            f"Character identity: {character['description'][:2000]}. Brief: {request.prompt}"
        )
        plan = Plan.model_validate(providers[request.provider]().generate(instruction))
        if not 3 <= len(plan.scenes) <= 10:
            raise ValueError("AI plan must contain 3–10 scenes")
    has_arm = any(layer["role"] == "arm" for layer in character["layers"])
    for scene in plan.scenes:
        if not has_arm and scene.action in ("wave", "point"):
            scene.action = Action.nod
    project = Project(title=plan.title, prompt=request.prompt, language=request.language,
                      width=request.width, height=request.height, targetDuration=request.targetDuration,
                      characterId=request.characterId, scenes=plan.scenes,
                      allowExternal=request.allowExternal,
                      isDemo=request.provider == "demo" or character["isDemo"],
                      voice=Voice(provider="demo" if request.provider == "demo" else "import"))
    return storage.save_project(project, create=True)
