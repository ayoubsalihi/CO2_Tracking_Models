"""Client for an Ollama server on the benchmark machine."""

import json
from http.client import HTTPConnection
from time import perf_counter
from urllib.parse import urlsplit


class OllamaClient:
    def __init__(self, endpoint: str, timeout: float):
        url = urlsplit(endpoint)
        if (
            url.scheme != "http"
            or url.hostname not in {"localhost", "127.0.0.1", "::1"}
            or url.path not in {"", "/"}
            or url.username is not None
            or url.query
            or url.fragment
        ):
            raise ValueError("Ollama endpoint must be a loopback HTTP URL.")
        self.host = url.hostname
        self.port = url.port or 80
        self.timeout = timeout

    def request(self, path: str, payload: dict | None = None) -> dict:
        connection = HTTPConnection(self.host, self.port, timeout=self.timeout)
        try:
            if payload is None:
                connection.request("GET", path)
            else:
                connection.request(
                    "POST", path, json.dumps(payload), {"Content-Type": "application/json"}
                )
            response = connection.getresponse()
            data = response.read()
            if response.status != 200:
                detail = data.decode("utf-8", errors="replace")
                raise RuntimeError(f"Ollama {path} returned HTTP {response.status}: {detail}")
            result = json.loads(data)
            if not isinstance(result, dict):
                raise RuntimeError(f"Ollama {path} returned an unexpected JSON response.")
            return result
        except OSError as error:
            raise RuntimeError(f"Ollama at {self.host}:{self.port} failed: {error}") from error
        finally:
            connection.close()

    def set_residency(self, model: str, keep_alive: str | int, options: dict) -> dict:
        return self.request(
            "/api/generate",
            {"model": model, "keep_alive": keep_alive, "options": options, "stream": False},
        )

    def chat(
        self, model: str, instructions: str, question: str, settings: dict
    ) -> tuple[dict, float]:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": question},
            ],
            "stream": False,
            "keep_alive": settings["keep_alive"],
            "options": settings["options"],
        }
        if settings.get("think") is not None:
            payload["think"] = settings["think"]
        started = perf_counter()
        response = self.request("/api/chat", payload)
        elapsed = perf_counter() - started
        if response.get("done") is not True or not isinstance(
            response.get("message", {}).get("content"), str
        ):
            raise RuntimeError(f"Ollama returned an incomplete response for {model}.")
        return response, elapsed
