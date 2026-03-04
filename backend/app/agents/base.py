from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    name: str
    description: str
    
    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}
    
    @abstractmethod
    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        pass
    
    def validate_input(self, input_data: dict[str, Any], required_fields: list[str]) -> None:
        missing = [f for f in required_fields if f not in input_data]
        if missing:
            raise ValueError(f"Missing required fields: {missing}")
