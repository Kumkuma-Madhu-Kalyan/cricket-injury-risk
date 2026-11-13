"""Talk to a local model through Ollama. Nothing leaves your laptop."""
from __future__ import annotations


class OllamaChat:
    """chat(messages, schema) -> the model's reply text, constrained to the JSON schema."""

    def __init__(self, model: str = "llama3.1:8b", host: str | None = None, temperature: float = 0.2,
                 num_ctx: int = 4096, client=None, timeout_s: float = 300.0):
        if client is None:
            import ollama
            client = ollama.Client(host=host, timeout=timeout_s) if host else ollama.Client(timeout=timeout_s)
        self.client, self.model, self.temperature, self.num_ctx = client, model, temperature, num_ctx

    def __call__(self, messages: list[dict], schema: dict | None = None) -> str:
        resp = self.client.chat(model=self.model, messages=messages, format=schema,
                                options={"temperature": self.temperature, "num_ctx": self.num_ctx})
        return resp["message"]["content"] if isinstance(resp, dict) else resp.message.content

    def check(self) -> tuple[bool, str]:
        """(ok, message): is the server up and is the model downloaded?"""
        try:
            listing = self.client.list()
            models = listing["models"] if isinstance(listing, dict) else listing.models
            names = {(m["model"] if isinstance(m, dict) else m.model) for m in models}
        except Exception as e:
            return False, f"Ollama is not reachable ({type(e).__name__}). Start the Ollama app, then retry."
        have = any(n == self.model or n.split(":")[0] == self.model for n in names)
        return (True, f"{self.model} is ready") if have else (False, f"{self.model} is not downloaded. Run: ollama pull {self.model}")
