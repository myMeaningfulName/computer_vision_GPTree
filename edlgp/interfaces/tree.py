"""
GP Tree interface and implementation.

A GPTree is the main structure that represents a complete model
for image classification in EDLGP.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Union, Tuple, Dict, Any
import numpy as np
from copy import deepcopy
from .node import GPNode, NodeType, NodeOutput


class GPTree:
    """
    Represents a complete GP tree for image classification.
    
    The tree consists of a root node and follows a strict 9-layer conceptual
    structure:
    
    1. INPUT layer: Image channels and parameters
    2. IMAGE_FILTERING layer: Image filtering operations
    3. FEATURE_EXTRACTION layer: Feature extraction operations
    4. CONCATENATION layer: Feature concatenation (optional)
    5. CLASSIFICATION_CASCADE layer: Cascading classifiers (optional)
    6. CONCATENATION layer: Another feature concatenation (optional)
    7. CLASSIFICATION layer: Final classifiers
    8. SUMMATION layer: Combining multiple classifier outputs
    9. OUTPUT layer: Final class prediction via majority voting
    
    The INPUT, FEATURE_EXTRACTION, CLASSIFICATION, SUMMATION, and OUTPUT
    layers are FIXED (must appear in every tree).
    
    The IMAGE_FILTERING, CONCATENATION, and CLASSIFICATION_CASCADE layers
    are FLEXIBLE (optional, can appear multiple times).
    
    Attributes:
        root: The root node of the tree
        depth: Maximum depth of the tree
        size: Total number of nodes in the tree
        fitness: Fitness value of this tree (e.g., accuracy)
    """
    
    def __init__(self, root: Optional[GPNode] = None):
        """
        Initialize a GP tree.
        
        Args:
            root: Optional root node. If None, tree is empty.
        """
        self.root = root
        self.fitness: Optional[float] = None
        self.training_accuracy: Optional[float] = None
        self.test_accuracy: Optional[float] = None
        self._depth_cache = None
        self._size_cache = None
    
    @property
    def depth(self) -> int:
        """
        Get the depth of the tree (max distance from root to leaf).
        
        Returns:
            Depth of the tree (0 if empty, 1 if only root)
        """
        if self.root is None:
            return 0
        return self._calculate_depth(self.root)
    
    @property
    def size(self) -> int:
        """
        Get the total number of nodes in the tree.
        
        Returns:
            Number of nodes in the tree
        """
        if self.root is None:
            return 0
        return self._calculate_size(self.root)
    
    def _calculate_depth(self, node: GPNode) -> int:
        """
        Recursively calculate tree depth from a given node.
        
        Args:
            node: Node to start from
        
        Returns:
            Depth from this node
        """
        if not node.children:
            return 1
        return 1 + max(self._calculate_depth(child) for child in node.children)
    
    def _calculate_size(self, node: GPNode) -> int:
        """
        Recursively calculate tree size from a given node.
        
        Args:
            node: Node to start from
        
        Returns:
            Number of nodes in subtree
        """
        return 1 + sum(self._calculate_size(child) for child in node.children)
    
    def evaluate(self, image: np.ndarray) -> np.ndarray:
        """
        Evaluate the tree on an image to get class probabilities.
        
        Args:
            image: Input image (2D for grayscale, 3D for color)
        
        Returns:
            Class probabilities (1D numpy array)
        
        Raises:
            ValueError: If tree is empty or root is invalid
        """
        if self.root is None:
            raise ValueError("Cannot evaluate empty tree")
        
        return self.root.evaluate(image)
    
    def predict(self, image: np.ndarray) -> int:
        """
        Predict class label for an image.
        
        Args:
            image: Input image
        
        Returns:
            Predicted class label (argmax of probabilities)
        """
        probabilities = self.evaluate(image)
        return np.argmax(probabilities)
    
    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate the tree structure.
        
        Checks:
        - Root is not None
        - All nodes are valid
        - All nodes have correct number of children
        - All output types are compatible
        - Tree follows conceptual layer constraints
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if self.root is None:
            errors.append("Tree root is None")
            return False, errors
        
        # Recursively validate all nodes
        self._validate_node(self.root, errors)
        
        return len(errors) == 0, errors
    
    def _validate_node(self, node: GPNode, errors: List[str]) -> None:
        """
        Recursively validate a node and its children.
        
        Args:
            node: Node to validate
            errors: List to accumulate error messages
        """
        # Check that node can have children it has
        if not node.validate_children():
            errors.append(
                f"Node {node.name} (id={node.node_id}): "
                f"Invalid children configuration"
            )
        
        # Recursively validate children
        for child in node.children:
            self._validate_node(child, errors)
    
    def copy(self) -> 'GPTree':
        """
        Create a deep copy of this tree.
        
        Returns:
            A new GPTree with copied structure
        """
        if self.root is None:
            return GPTree(None)
        
        new_root = self._copy_node(self.root)
        new_tree = GPTree(new_root)
        new_tree.fitness = self.fitness
        new_tree.training_accuracy = self.training_accuracy
        new_tree.test_accuracy = self.test_accuracy
        return new_tree
    
    def _copy_node(self, node: GPNode) -> GPNode:
        """
        Recursively copy a node and its children.
        
        Args:
            node: Node to copy
        
        Returns:
            New copied node
        """
        # Copy the node
        new_node = node.copy()
        
        # Recursively copy and attach children
        for child in node.children:
            new_child = self._copy_node(child)
            new_node.add_child(new_child)
        
        return new_node
    
    def get_subtree(self, node_id: str) -> Optional[GPNode]:
        """
        Get a subtree rooted at a specific node.
        
        Args:
            node_id: ID of the node to find
        
        Returns:
            The node with given ID, or None if not found
        """
        if self.root is None:
            return None
        return self._find_node(self.root, node_id)
    
    def _find_node(self, node: GPNode, node_id: str) -> Optional[GPNode]:
        """
        Recursively find a node by ID.
        
        Args:
            node: Current node
            node_id: ID to search for
        
        Returns:
            Found node or None
        """
        if node.node_id == node_id:
            return node
        
        for child in node.children:
            result = self._find_node(child, node_id)
            if result is not None:
                return result
        
        return None
    
    def get_nodes_by_type(self, node_type: NodeType) -> List[GPNode]:
        """
        Get all nodes of a specific type in the tree.
        
        Args:
            node_type: Type of nodes to find
        
        Returns:
            List of nodes with the specified type
        """
        if self.root is None:
            return []
        
        nodes = []
        self._collect_nodes_by_type(self.root, node_type, nodes)
        return nodes
    
    def _collect_nodes_by_type(
        self,
        node: GPNode,
        node_type: NodeType,
        nodes: List[GPNode],
    ) -> None:
        """
        Recursively collect nodes of a specific type.
        
        Args:
            node: Current node
            node_type: Type to match
            nodes: List to accumulate matching nodes
        """
        if node.node_type == node_type:
            nodes.append(node)
        
        for child in node.children:
            self._collect_nodes_by_type(child, node_type, nodes)
    
    def replace_subtree(self, parent_node_id: str, child_index: int, new_subtree_root: GPNode) -> bool:
        """
        Replace a subtree rooted at a specific child of a node.
        
        Args:
            parent_node_id: ID of the parent node
            child_index: Index of the child to replace
            new_subtree_root: Root of the new subtree
        
        Returns:
            True if replacement was successful, False otherwise
        """
        parent = self.get_subtree(parent_node_id)
        if parent is None:
            return False
        
        if child_index < 0 or child_index >= len(parent.children):
            return False
        
        old_child = parent.children[child_index]
        parent.children[child_index] = new_subtree_root
        new_subtree_root.parent = parent
        
        return True
    
    def __repr__(self) -> str:
        """String representation of the tree."""
        return (
            f"GPTree(depth={self.depth}, size={self.size}, "
            f"fitness={self.fitness:.4f if self.fitness else None})"
        )
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get a summary of tree statistics.
        
        Returns:
            Dictionary with tree statistics
        """
        return {
            'depth': self.depth,
            'size': self.size,
            'fitness': self.fitness,
            'training_accuracy': self.training_accuracy,
            'test_accuracy': self.test_accuracy,
            'node_types': {
                node_type.name: len(self.get_nodes_by_type(node_type))
                for node_type in NodeType
            },
        }


class TreeValidator:
    """
    Utility class for validating tree structure constraints.
    
    This class provides static methods for checking various tree constraints
    according to the EDLGP specification.
    """
    
    @staticmethod
    def check_conceptual_layers(tree: GPTree) -> Tuple[bool, List[str]]:
        """
        Check that tree follows conceptual layer constraints.
        
        Fixed layers that must appear: INPUT, FEATURE_EXTRACTION, CLASSIFICATION,
        SUMMATION, OUTPUT
        
        Args:
            tree: Tree to validate
        
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        required_types = {
            NodeType.INPUT,
            NodeType.FEATURE_EXTRACTION,
            NodeType.CLASSIFICATION,
            NodeType.SUMMATION,
            NodeType.OUTPUT,
        }
        
        found_types = {node.node_type for node in tree.get_nodes_by_type(node.node_type) for node in [tree.root] if tree.root}
        
        missing_types = required_types - found_types
        if missing_types:
            errors.append(f"Missing required node types: {missing_types}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def check_depth_limit(tree: GPTree, max_depth: int) -> bool:
        """
        Check that tree depth does not exceed maximum.
        
        Args:
            tree: Tree to check
            max_depth: Maximum allowed depth
        
        Returns:
            True if tree depth <= max_depth
        """
        return tree.depth <= max_depth
    
    @staticmethod
    def check_size_limit(tree: GPTree, max_size: int) -> bool:
        """
        Check that tree size does not exceed maximum.
        
        Args:
            tree: Tree to check
            max_size: Maximum allowed nodes
        
        Returns:
            True if tree size <= max_size
        """
        return tree.size <= max_size
