"""
EDLGP - Evolutionary Deep Learning Genetic Programming Framework

A complete object-oriented framework for genetic programming-based
evolutionary deep learning, optimized for data-efficient image classification.

Modules:
  - interfaces: Object-oriented abstractions and base classes
  - operators: Concrete operator implementations (to be added)
  - gp_engine: Genetic programming evolutionary algorithm (to be added)
  - utils: Utility functions and helpers (to be added)
"""

__version__ = "0.1.0"
__author__ = "EDLGP Development Team"

# Import main interfaces
from edlgp.interfaces import (
    # Core nodes
    GPNode,
    TerminalNode,
    FunctionNode,
    NodeType,
    NodeOutput,
    
    # Operators
    FilterOperator,
    FeatureExtractorOperator,
    ConcatenationOperator,
    CascadeOperator,
    ClassificationOperator,
    SummationOperator,
    
    # Tree
    GPTree,
    TreeValidator,
)

__all__ = [
    # Core abstractions
    'GPNode',
    'TerminalNode',
    'FunctionNode',
    'NodeType',
    'NodeOutput',
    
    # Operators
    'FilterOperator',
    'FeatureExtractorOperator',
    'ConcatenationOperator',
    'CascadeOperator',
    'ClassificationOperator',
    'SummationOperator',
    
    # Tree
    'GPTree',
    'TreeValidator',
]
