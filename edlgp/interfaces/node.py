"""
Core node interfaces and abstract base classes for the GP tree structure.
"""

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import List, Optional, Any, Union, Tuple
import numpy as np


class NodeType(Enum):
    """Enumeration of different node types in the GP tree."""
    
    # Layer types
    INPUT = auto()
    IMAGE_FILTERING = auto()
    FEATURE_EXTRACTION = auto()
    CONCATENATION = auto()
    CLASSIFICATION_CASCADE = auto()
    CLASSIFICATION = auto()
    SUMMATION = auto()
    OUTPUT = auto()


class NodeOutput(Enum):
    """Enumeration of possible output types from nodes."""
    
    IMAGE = auto()  # 2D or 3D numpy array
    FEATURE_VECTOR = auto()  # 1D numpy array
    CLASS_PROBABILITIES = auto()  # 1D numpy array of probabilities


class GPNode(ABC):
    """
    Abstract base class for all nodes in the GP tree.
    
    This class defines the interface that all nodes must implement.
    Each node can have 0 to n children depending on its arity.
    
    Attributes:
        node_id (str): Unique identifier for this node
        node_type (NodeType): Type of this node (which conceptual layer it belongs to)
        output_type (NodeOutput): Type of output this node produces
        children (List[GPNode]): Child nodes
        parent (Optional[GPNode]): Parent node
    """
    
    _node_counter = 0
    
    def __init__(
        self,
        node_type: NodeType,
        output_type: NodeOutput,
        arity: int = 0,
        name: str = "",
    ):
        """
        Initialize a GP node.
        
        Args:
            node_type: Type of node (which conceptual layer)
            output_type: Type of output this node produces
            arity: Expected number of children (0 for terminal nodes)
            name: Human-readable name of this node
        """
        GPNode._node_counter += 1
        self.node_id: str = f"node_{GPNode._node_counter}"
        self.node_type: NodeType = node_type
        self.output_type: NodeOutput = output_type
        self.arity: int = arity
        self.name: str = name or self.__class__.__name__
        self.children: List[GPNode] = []
        self.parent: Optional[GPNode] = None
        self.parameters: dict = {}  # Dynamic parameters specific to node type
    
    @abstractmethod
    def evaluate(self, input_data: Any) -> Any:
        """
        Evaluate this node given input data.
        
        The input_data type depends on the conceptual layer:
        - INPUT layer: dict with image channels and parameters
        - IMAGE_FILTERING layer: numpy array (image)
        - FEATURE_EXTRACTION layer: numpy array (image)
        - CONCATENATION layer: list of numpy arrays
        - CLASSIFICATION_CASCADE layer: numpy array (features)
        - CLASSIFICATION layer: numpy array (features)
        - SUMMATION layer: list of class probability vectors
        - OUTPUT layer: list of class probability vectors
        
        Args:
            input_data: Input data (type depends on node context)
            
        Returns:
            Output data (type specified by self.output_type)
        """
        pass
    
    @abstractmethod
    def get_arity(self) -> int:
        """
        Get the arity (number of children) expected by this node.
        
        Returns:
            Number of child nodes expected
        """
        pass
    
    @abstractmethod
    def validate_children(self) -> bool:
        """
        Validate that this node has the correct number of children
        and that their output types match expected inputs.
        
        Returns:
            True if valid, False otherwise
        """
        pass
    
    def add_child(self, child: 'GPNode') -> bool:
        """
        Add a child node to this node.
        
        Args:
            child: The child node to add
            
        Returns:
            True if child was added successfully, False if arity exceeded
        """
        if len(self.children) >= self.arity:
            raise ValueError(
                f"Node {self.name} (arity={self.arity}) already has "
                f"{len(self.children)} children. Cannot add more."
            )
        
        self.children.append(child)
        child.parent = self
        return True
    
    def remove_child(self, index: int) -> GPNode:
        """
        Remove a child node at the specified index.
        
        Args:
            index: Index of child to remove
            
        Returns:
            The removed child node
        """
        if index < 0 or index >= len(self.children):
            raise IndexError(f"Child index {index} out of range")
        
        child = self.children.pop(index)
        child.parent = None
        return child
    
    def get_child(self, index: int) -> Optional[GPNode]:
        """
        Get child node at specified index.
        
        Args:
            index: Index of child
            
        Returns:
            Child node or None if index out of range
        """
        if 0 <= index < len(self.children):
            return self.children[index]
        return None
    
    def num_children(self) -> int:
        """Get the current number of children."""
        return len(self.children)
    
    def is_terminal(self) -> bool:
        """Check if this is a terminal node (leaf node with no children)."""
        return self.arity == 0 or len(self.children) == 0
    
    def is_complete(self) -> bool:
        """Check if this node has all required children."""
        return len(self.children) == self.arity
    
    def set_parameter(self, key: str, value: Any) -> None:
        """
        Set a parameter for this node.
        
        Args:
            key: Parameter name
            value: Parameter value
        """
        self.parameters[key] = value
    
    def get_parameter(self, key: str, default: Any = None) -> Any:
        """
        Get a parameter value for this node.
        
        Args:
            key: Parameter name
            default: Default value if parameter not found
            
        Returns:
            Parameter value or default
        """
        return self.parameters.get(key, default)
    
    def copy(self) -> 'GPNode':
        """
        Create a deep copy of this node and its children.
        
        Returns:
            A new GPNode instance with the same configuration
        """
        raise NotImplementedError(f"copy() not implemented for {self.__class__.__name__}")
    
    def __repr__(self) -> str:
        """String representation of this node."""
        return (
            f"{self.__class__.__name__}("
            f"id={self.node_id}, name={self.name}, "
            f"type={self.node_type.name}, children={len(self.children)})"
        )
    
    @staticmethod
    def reset_counter():
        """Reset the node counter (useful for testing)."""
        GPNode._node_counter = 0


class TerminalNode(GPNode):
    """
    Abstract base class for terminal nodes (leaf nodes with no children).
    
    Terminal nodes represent inputs like image channels or parameters.
    They have arity 0 and cannot have children.
    """
    
    def __init__(
        self,
        node_type: NodeType,
        output_type: NodeOutput,
        name: str = "",
    ):
        """Initialize a terminal node."""
        super().__init__(node_type, output_type, arity=0, name=name)
    
    def get_arity(self) -> int:
        """Terminal nodes have arity 0."""
        return 0
    
    def validate_children(self) -> bool:
        """Terminal nodes should have no children."""
        return len(self.children) == 0
    
    def add_child(self, child: 'GPNode') -> bool:
        """Terminal nodes cannot have children."""
        raise ValueError(f"Terminal node {self.name} cannot have children")


class FunctionNode(GPNode):
    """
    Abstract base class for function nodes (non-leaf nodes).
    
    Function nodes perform operations on their children's outputs.
    They have arity >= 1 and expect a specific number of children.
    """
    
    def __init__(
        self,
        node_type: NodeType,
        output_type: NodeOutput,
        arity: int,
        name: str = "",
    ):
        """Initialize a function node."""
        if arity < 1:
            raise ValueError(f"Function node must have arity >= 1, got {arity}")
        super().__init__(node_type, output_type, arity, name)
    
    def get_arity(self) -> int:
        """Get the expected arity of this function node."""
        return self.arity
    
    def validate_children(self) -> bool:
        """
        Validate that this node has the correct number of children
        and that all children have valid output types.
        
        Should be overridden by subclasses for specific validation.
        
        Returns:
            True if valid, False otherwise
        """
        if len(self.children) != self.arity:
            return False
        
        # Check that all children validate themselves
        return all(child.validate_children() for child in self.children)
