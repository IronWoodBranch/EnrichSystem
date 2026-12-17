"""Local transport. No storage, retries, cloud fallback or request logging."""

import httpx


class Ollama:
    def __init__(self, settings, transport=None):
        self.model = settings.ollama_model
        url = httpx.URL(settings.ollama_base_url)
        if url.scheme != "http" or url.host not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Only loopback Ollama is supported")
        if "cloud" in self.model.lower():
            raise ValueError("Cloud models are not supported")
        self.url = url.copy_with(path="/api/chat")
        self.transport = transport

    def chat(self, messages, schema):
        with httpx.Client(
            transport=self.transport, trust_env=False, timeout=120
        ) as client:
            # A loopback Ollama daemon may also expose remote aliases.
            info = client.post(
                self.url.copy_with(path="/api/show"), json={"model": self.model}
            )
            info.raise_for_status()
            descriptor = info.json()
            if (
                not isinstance(descriptor, dict)
                or descriptor.get("remote_model")
                or descriptor.get("remote_host")
            ):
                raise ValueError("Local model required")
            response = client.post(
                self.url,
                json={
                    "model": self.model,
                    "messages": messages,
                    "format": schema,
                    "stream": False,
                    "think": False,
                    "options": {"temperature": 0},
                },
            )
            response.raise_for_status()
            return response.text


class MockClient:
    model = "mock"

    def chat(self, messages, schema):
        import json

        if schema["title"] == "Extraction":
            content = {
                "items": [
                    {"category": "阅读", "description": "虚构阅读", "minutes": 20}
                ]
            }
        elif schema["title"] == "ReadingAdvice":
            facts = json.loads(messages[-1]["content"])["reading_books"]
            content = (
                {"observation": "有书正在阅读", "action": "续读一小节"}
                if facts["reading"]
                else {"observation": "已有读完的书", "action": "回顾读完的内容"}
            )
        else:
            facts = json.loads(messages[-1]["content"])
            content = {
                "focus": next(iter(facts.get("diary_stats", facts)["totals"]), "阅读"),
                "constraint": "信息不足",
                "action": "补充记录",
            }
        return json.dumps({"message": {"content": json.dumps(content)}})
