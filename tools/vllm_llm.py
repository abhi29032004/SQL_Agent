"""
vLLM LLM Tool
Handles inference calls to vLLM endpoint for SQL-R1-7B model
"""
import httpx
import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Debug: Print what was loaded
_base_url = os.getenv("VLLM_BASE_URL", "http://localhost:8000")
_model = os.getenv("VLLM_MODEL", "MPX0222forHF/SQL-R1-7B")
print(f"🔍 DEBUG: Loading .env file...")
print(f"🔍 DEBUG: VLLM_BASE_URL from env = {_base_url}")
print(f"🔍 DEBUG: VLLM_MODEL from env = {_model}")


class VLLMClient:
    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        model: str = "MPX0222forHF/SQL-R1-7B",
        timeout: int = 300
    ):
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout, connect=60.0),
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        print(f"🤖 vLLM Client initialized: {base_url}")
        print(f"📦 Model: {model}")
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.1,
        top_p: float = 0.95,
        stop: Optional[list] = None
    ) -> str:
        """
        Generate SQL using vLLM endpoint
        
        Args:
            prompt: The formatted prompt for SQL generation
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (lower = more deterministic)
            top_p: Nucleus sampling parameter
            stop: Stop sequences
            
        Returns:
            Generated SQL query
        """
        endpoint = f"{self.base_url}/v1/completions"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "stop": stop or ["</s>", "User:", "\n\n\n"]
        }
        
        try:
            response = await self.client.post(endpoint, json=payload)
            response.raise_for_status()
            result = response.json()
            
            # Extract generated text
            generated_text = result['choices'][0]['text'].strip()
            return generated_text
            
        except httpx.HTTPError as e:
            raise Exception(f"vLLM API error: {str(e)}")
        except KeyError as e:
            raise Exception(f"Unexpected response format: {str(e)}")
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()


# Global instance
vllm_client = VLLMClient(
    base_url=os.getenv("VLLM_BASE_URL", "http://localhost:8000"),
    model=os.getenv("VLLM_MODEL", "MPX0222forHF/SQL-R1-7B")
)
