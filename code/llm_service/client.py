from typing import Dict, Any, Optional
from dataclasses import dataclass
import json
import os
import time
import logging

# Try to import Hugging Face client.
try:
    from huggingface_hub import InferenceClient, login
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False
    print("Warning: huggingface_hub not available. Install with: pip install huggingface_hub")

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """LLM response container."""
    content: str
    model: str
    tokens_used: int
    finish_reason: str


class LLMClient:
    """
    Abstraction for Hugging Face inference and deterministic mock generation.

    The paper reports the use of Mixtral-8x7B-Instruct-v0.1 through the
    Hugging Face inference API. Mock mode is provided only for deterministic
    local inspection of the replication package.
    """

    def __init__(self, mock: Optional[bool] = None):
        """
        Initialize LLM client.

        Args:
            mock: If True, use mock mode. If None, check MOCK_MODE env var
                  or default to True.
        """
        if mock is None:
            mock = os.getenv("MOCK_MODE", "true").lower() == "true"

        self.mock = mock
        self.mock_counter = 0

        self.hf_client = None
        if not self.mock and HF_AVAILABLE:
            self._init_hf_client()

    def _init_hf_client(self):
        """Initialize Hugging Face Inference Client."""
        hf_token = os.getenv("HF_API_TOKEN", "")
        model = os.getenv("HF_MODEL", "mistralai/Mixtral-8x7B-Instruct-v0.1")

        if not hf_token:
            raise RuntimeError("HF_API_TOKEN not set. Cannot use LLM without API token.")

        try:
            login(token=hf_token)
            self.hf_client = InferenceClient(model=model, token=hf_token)
            logger.info(f"Successfully initialized Hugging Face client with model: {model}")
        except Exception as e:
            raise RuntimeError(
                f"Error initializing Hugging Face client: {e}. "
                "Cannot proceed without LLM."
            )

    def generate(
        self,
        prompt: str,
        *,
        model: str = "mistralai/Mixtral-8x7B-Instruct-v0.1",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        seed: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Generate text using the configured LLM mode.

        Args:
            prompt: Input prompt.
            model: Model name. Ignored in mock mode.
            temperature: Sampling temperature. Ignored in mock mode.
            max_tokens: Maximum tokens. Ignored in mock mode.
            seed: Random seed for reproducibility. Currently ignored in mock mode.

        Returns:
            Dictionary with content, model, tokens_used, and finish_reason.
        """
        if self.mock:
            return self._mock_generate(prompt, seed=seed)
        return self._real_generate(prompt, model, temperature, max_tokens, seed)

    def _mock_generate(self, prompt: str, seed: Optional[int] = None) -> Dict[str, Any]:
        """
        Generate deterministic mock responses with CLI-oriented validation artifacts.

        Mock mode is not intended to reproduce the exact LLM outputs reported in
        the study. It is intended only to support local smoke testing of the
        pipeline without requiring external API access.
        """
        self.mock_counter += 1
        prompt_lower = prompt.lower()

        # Mock response for prompt-object generation.
        if "output as json list with fields" in prompt_lower and "prompt_text" in prompt_lower:
            mock_content = [
                {
                    "test_id": "mock-deployment-health",
                    "prompt_text": (
                        "Validate Kubernetes deployment health using namespace-aware "
                        "kubectl inspection commands."
                    ),
                    "test_type": "Infrastructure",
                    "priority": "high"
                },
                {
                    "test_id": "mock-service-endpoints",
                    "prompt_text": (
                        "Inspect service and endpoint availability for the evolved deployment."
                    ),
                    "test_type": "Integration",
                    "priority": "medium"
                },
                {
                    "test_id": "mock-configuration-check",
                    "prompt_text": (
                        "Inspect ConfigMap and environment-variable configuration associated "
                        "with the deployment change."
                    ),
                    "test_type": "Configuration",
                    "priority": "medium"
                }
            ]

        # Mock response for detailed validation-artifact generation.
        elif "output as json object" in prompt_lower and "cli_commands" in prompt_lower:
            suffix = self.mock_counter
            mock_content = {
                "test_id": f"mock-validation-artifact-{suffix}",
                "name": "Mock Kubernetes validation artifact",
                "goal": (
                    "Validate deployment health and contextual Kubernetes resource availability."
                ),
                "preconditions": [
                    "Kubernetes cluster is reachable",
                    "Application resources are deployed in the target namespace"
                ],
                "steps": [
                    {
                        "step_number": 1,
                        "description": "Inspect deployment status",
                        "cli_command": "kubectl get deployments -n default",
                        "expected_output": "Deployment resources are listed"
                    },
                    {
                        "step_number": 2,
                        "description": "Inspect service endpoints",
                        "cli_command": "kubectl get endpoints -n default",
                        "expected_output": "Endpoint resources are listed"
                    },
                    {
                        "step_number": 3,
                        "description": "Inspect recent pod logs",
                        "cli_command": (
                            "kubectl logs deployment/finsim-django "
                            "-n default --tail=50"
                        ),
                        "expected_output": "Recent logs are available for inspection"
                    }
                ],
                "expected_result": (
                    "Deployment, endpoints, and logs are available for operational inspection."
                ),
                "oracle": (
                    "The commands complete successfully and return Kubernetes resources "
                    "associated with the deployment."
                ),
                "cli_commands": [
                    "kubectl get deployments -n default",
                    "kubectl get endpoints -n default",
                    "kubectl logs deployment/finsim-django -n default --tail=50"
                ]
            }

        # Mock response for metadata/strategy-oriented prompt generation.
        elif "metadata extractor" in prompt_lower or "test ideas" in prompt_lower:
            mock_content = [
                {
                    "test_type": "Infrastructure",
                    "test_idea": "Inspect deployment health and namespace consistency",
                    "rationale": "Core infrastructure validation"
                },
                {
                    "test_type": "Configuration",
                    "test_idea": "Inspect configuration and environment-variable changes",
                    "rationale": "Configuration validation"
                },
                {
                    "test_type": "Security",
                    "test_idea": "Inspect security-related resource changes",
                    "rationale": "Security-oriented validation"
                }
            ]

        else:
            mock_content = {
                "response": "Mock LLM response",
                "content": "Deterministic mock response for replication-package smoke testing."
            }

        content = json.dumps(mock_content, indent=2)

        return {
            "content": content,
            "model": f"mock-model-{self.mock_counter}",
            "tokens_used": len(content.split()),
            "finish_reason": "stop"
        }

    def _real_generate(
        self,
        prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
        seed: Optional[int]
    ) -> Dict[str, Any]:
        """Generate using real LLM via Hugging Face Inference API."""
        if self.hf_client is None:
            raise RuntimeError("HF client not initialized. Cannot generate without LLM.")

        max_retries = 3
        last_error = None

        for attempt in range(max_retries):
            try:
                response = self.hf_client.chat_completion(
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    temperature=temperature
                )

                content = response.choices[0].message.content
                tokens_used = len(content.split())

                return {
                    "content": content,
                    "model": model,
                    "tokens_used": tokens_used,
                    "finish_reason": "stop"
                }

            except Exception as e:
                last_error = e
                logger.error(
                    f"Error calling Hugging Face API "
                    f"(attempt {attempt + 1}/{max_retries}): {e}"
                )
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)

        raise RuntimeError(
            f"Failed to generate response from LLM after {max_retries} attempts. "
            f"Last error: {last_error}. "
            "LLM service is required when MOCK_MODE=false."
        )


def create_client(mock: Optional[bool] = None) -> LLMClient:
    """
    Create LLM client instance.

    Args:
        mock: If None, use MOCK_MODE env var or default to True.

    Returns:
        LLMClient instance.
    """
    if mock is None:
        mock = os.getenv("MOCK_MODE", "true").lower() == "true"

    return LLMClient(mock=mock)
