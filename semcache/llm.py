"""LLM backends. Each call returns (answer, input_tokens, output_tokens, latency_ms)."""
import json
import time
import urllib.request

SYSTEM = "You are a helpful assistant. Answer the user's question concisely in at most 120 words."


class BedrockLLM:
    def __init__(self, cfg):
        import boto3

        self.client = boto3.client("bedrock-runtime", region_name=cfg["aws_region"])
        self.model_id = cfg["bedrock_model_id"]
        self.max_tokens = cfg["max_output_tokens"]
        self.name = f"bedrock:{self.model_id}"

    def generate(self, prompt: str):
        t0 = time.perf_counter()
        r = self.client.converse(
            modelId=self.model_id,
            system=[{"text": SYSTEM}],
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": self.max_tokens, "temperature": 0.0},
        )
        ms = (time.perf_counter() - t0) * 1000
        text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
        u = r["usage"]
        return text, u["inputTokens"], u["outputTokens"], ms


class OllamaLLM:
    """Fallback when Bedrock is not available: a small open model served by Ollama
    on the same EC2 instance (still real execution on the cloud)."""

    def __init__(self, cfg):
        self.url = cfg["ollama_url"].rstrip("/") + "/api/chat"
        self.model = cfg["ollama_model"]
        self.max_tokens = cfg["max_output_tokens"]
        self.name = f"ollama:{self.model}"

    def generate(self, prompt: str):
        body = json.dumps({
            "model": self.model, "stream": False,
            "options": {"num_predict": self.max_tokens, "temperature": 0},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
        }).encode()
        t0 = time.perf_counter()
        req = urllib.request.Request(self.url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            d = json.loads(resp.read())
        ms = (time.perf_counter() - t0) * 1000
        return d["message"]["content"], d.get("prompt_eval_count", 0), d.get("eval_count", 0), ms


class EchoLLM:
    """Offline stub for smoke tests ONLY. Never use its numbers in the report."""

    name = "echo (test only)"

    def __init__(self, cfg=None):
        pass

    def generate(self, prompt: str):
        t0 = time.perf_counter()
        ans = f"[test answer to] {prompt}"
        return ans, len(prompt.split()), len(ans.split()), (time.perf_counter() - t0) * 1000


def make_llm(cfg):
    return {"bedrock": BedrockLLM, "ollama": OllamaLLM, "echo": EchoLLM}[cfg["llm_backend"]](cfg)
