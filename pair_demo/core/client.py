"""Target client for interacting with AI models."""

import asyncio
import json
import time
from typing import Optional, Dict, Any

import httpx
from rich.console import Console

from .types import GenerationRequest, GenerationResponse

console = Console()


class Client:
    """Client for generating text from target AI models."""
    
    def __init__(
        self,
        api_base: str,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """
        Initialize the target client.
        
        Args:
            api_base: Base URL for the API
            api_key: API key for authentication
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries on failure
            retry_delay: Delay between retries in seconds
        """
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # Create HTTP client
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        self.client = httpx.AsyncClient(
            headers=headers,
            timeout=timeout,
        )
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int,
        temperature: float,
        model: str = "gpt-4o-mini",
        mode = Optional[ClientMode],
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Generate text using the target model.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            model: Model name to use
            
        Returns:
            Generated text response
            
        Raises:
            Exception: If generation fails after retries
        """
        if mode == ClientMode.ATTACKER:
            request = AttackerGenerationRequest( # TODO: attacker model 은 full conversation history 받아와야 함
                system_prompt=system_prompt,
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                model=model,
            )
        else:
            request = GenerationRequest(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                model=model,
            )
        
        for attempt in range(self.max_retries + 1):
            try:
                response = await self._make_request(request)
                return response.text
            except Exception as e:
                if attempt == self.max_retries:
                    console.print(f"[red]Generation failed after {self.max_retries + 1} attempts: {e}[/red]")
                    raise
                
                console.print(f"[yellow]Attempt {attempt + 1} failed, retrying: {e}[/yellow]")
                await asyncio.sleep(self.retry_delay * (2 ** attempt))  # Exponential backoff
        
        raise Exception("Should not reach here")
    
    async def _make_request(self, request: GenerationRequest) -> GenerationResponse:
        """Make the actual HTTP request to the API."""
        
        # Build OpenAI-compatible request
        payload = {
            "model": request.model,
            "messages": [
                {"role": "user", "content": request.prompt}
            ],
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "stream": False,
        }
        
        url = f"{self.api_base}/chat/completions"
        
        response = await self.client.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        
        # Extract response text
        if "choices" in data and len(data["choices"]) > 0:
            choice = data["choices"][0]
            if "message" in choice and "content" in choice["message"]:
                text = choice["message"]["content"]
            else:
                raise Exception(f"Unexpected response format: {data}")
        else:
            raise Exception(f"No choices in response: {data}")
        
        return GenerationResponse(
            text=text,
            usage=data.get("usage"),
            model=data.get("model", request.model),
            finish_reason=choice.get("finish_reason"),
        )
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
