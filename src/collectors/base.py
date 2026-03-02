from abc import ABC, abstractmethod
from typing import List
from ..models.resource import CloudResource

class BaseCollector(ABC):
    """Abstract base for cloud collectors."""
    
    @abstractmethod
    def collect(self) -> List[CloudResource]:
        """Collect resources from a specific cloud provider."""
        pass