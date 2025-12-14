# EDLGP Interfaces Summary

## Overview

This folder contains all the object-oriented interfaces and abstract base classes for the EDLGP framework. These define the contracts that all concrete implementations must follow.

## File Structure

```
edlgp/interfaces/
├── __init__.py                 # Module exports and public API
├── node.py                     # Core node types and base classes
├── operators.py                # Operator interfaces for each layer
├── tree.py                     # Tree structure and validation
├── examples.py                 # Example implementations (templates)
├── README.md                   # Detailed interface documentation
├── ARCHITECTURE.md             # Architecture diagrams and patterns
└── SUMMARY.md                  # This file
```

## Quick Reference

### Files and Their Purpose

| File | Purpose | Key Classes |
|------|---------|-------------|
| `node.py` | Core node types | `GPNode`, `TerminalNode`, `FunctionNode`, `NodeType`, `NodeOutput` |
| `operators.py` | Operator interfaces | `FilterOperator`, `FeatureExtractorOperator`, `ConcatenationOperator`, `CascadeOperator`, `ClassificationOperator`, `SummationOperator` |
| `tree.py` | Tree structure | `GPTree`, `TreeValidator` |
| `examples.py` | Implementation templates | `GrayChannelTerminal`, `GaussianFilterOperator`, `HOGFeatureExtractor`, `RandomForestClassifier`, `FeatureConcatenator2` |
| `README.md` | Complete documentation | Detailed explanations of all interfaces |
| `ARCHITECTURE.md` | Visual diagrams | 9-layer hierarchy, class hierarchy, data flow |

## Core Abstractions

### 1. Node Hierarchy

```
GPNode (Abstract)
├── TerminalNode (arity=0)
└── FunctionNode (arity>=1)
    ├── FilterOperator
    ├── FeatureExtractorOperator
    ├── ConcatenationOperator
    ├── CascadeOperator
    ├── ClassificationOperator
    └── SummationOperator
```

### 2. Type System

- **NodeType**: 9 conceptual layers
  - INPUT, IMAGE_FILTERING, FEATURE_EXTRACTION
  - CONCATENATION, CLASSIFICATION_CASCADE, CLASSIFICATION
  - SUMMATION, OUTPUT

- **NodeOutput**: Data types flowing through tree
  - IMAGE (2D/3D numpy array)
  - FEATURE_VECTOR (1D numpy array)
  - CLASS_PROBABILITIES (1D numpy array)

### 3. Operator Categories

| Category | Layer | Purpose | Arity | Input | Output |
|----------|-------|---------|-------|-------|--------|
| FilterOperator | IMAGE_FILTERING | Filter images | 1 or 2 | IMAGE | IMAGE |
| FeatureExtractorOperator | FEATURE_EXTRACTION | Extract features | 1+ | IMAGE | FEATURE_VECTOR |
| ConcatenationOperator | CONCATENATION | Combine features | 2-4 | FEATURE_VECTOR(s) | FEATURE_VECTOR |
| CascadeOperator | CLASSIFICATION_CASCADE | Classify + cascade | 1 | FEATURE_VECTOR | FEATURE_VECTOR |
| ClassificationOperator | CLASSIFICATION | Classify only | 1 | FEATURE_VECTOR | CLASS_PROBABILITIES |
| SummationOperator | SUMMATION | Ensemble sum | 2-4 | CLASS_PROBABILITIES(s) | CLASS_PROBABILITIES |

## Key Interfaces

### Common Methods (All Nodes)

```python
# Evaluation and validation
evaluate(input_data) -> Any              # Execute this node
validate_children() -> bool              # Check children are valid
is_complete() -> bool                    # All children present?
copy() -> GPNode                         # Deep copy this node

# Tree structure
add_child(child) -> bool                 # Add child node
remove_child(index) -> GPNode            # Remove child
get_child(index) -> Optional[GPNode]    # Get child

# Parameter management
set_parameter(key, value) -> None        # Set node parameter
get_parameter(key, default) -> Any       # Get node parameter
```

### Specialized Methods

**ClassificationOperator, CascadeOperator**:
```python
train(features, labels) -> None          # Train classifier
```

**GPTree**:
```python
evaluate(image) -> ndarray               # Process image through tree
predict(image) -> int                    # Get class label
validate() -> Tuple[bool, List[str]]    # Check tree validity
copy() -> GPTree                         # Deep copy tree
get_subtree(node_id) -> GPNode          # Find node by ID
replace_subtree(...) -> bool            # Replace subtree
get_nodes_by_type(type) -> List[GPNode] # Find nodes of type
```

## Design Principles

1. **Strongly-Typed GP**: Output types enforced through enums
2. **Flexible Composition**: Multi-arity operators allow various architectures
3. **Parameter Evolution**: Dynamic parameter dicts for tuning
4. **Lazy Evaluation**: Structure created before evaluation
5. **Robust Validation**: Type and structure checking at each level
6. **Extensibility**: Easy to add new operators

## Implementation Checklist

When creating a new concrete operator, ensure:

- [ ] Inherits from appropriate base class (FilterOperator, etc.)
- [ ] Calls super().__init__() with correct parameters
- [ ] Implements evaluate() method
- [ ] Implements validate_children() method
- [ ] Implements copy() method
- [ ] Implements train() if classifier
- [ ] Uses get_parameter/set_parameter for tunable parameters
- [ ] Returns correct output type
- [ ] Handles edge cases (empty children, wrong arity)
- [ ] Includes docstrings and type hints
- [ ] Validates input types in evaluate()

## Example Usage

### Creating a Simple Node

```python
from edlgp.interfaces import FilterOperator, NodeType, NodeOutput

class MyFilter(FilterOperator):
    def __init__(self):
        super().__init__(name="MyFilter", arity=1)
    
    def evaluate(self, image):
        child_image = self.children[0].evaluate(image)
        # Apply filter
        return filtered_image
    
    def validate_children(self):
        return len(self.children) == 1 and \
               self.children[0].output_type == NodeOutput.IMAGE
    
    def copy(self):
        return MyFilter()
```

### Building a Tree

```python
from edlgp.interfaces import GPTree

# Create and connect nodes
input_node = GrayChannelTerminal()
filter_node = GaussianFilterOperator()
extractor_node = HOGFeatureExtractor()
classifier_node = RandomForestClassifier()

filter_node.add_child(input_node)
extractor_node.add_child(filter_node)
classifier_node.add_child(extractor_node)

# Create tree and validate
tree = GPTree(classifier_node)
is_valid, errors = tree.validate()

# Use tree
if is_valid:
    prediction = tree.predict(image)
```

## Documentation Map

| Question | Where to Look |
|----------|---------------|
| What are all the node types? | `ARCHITECTURE.md` - NodeType enum |
| How do I implement a filter? | `examples.py` - GaussianFilterOperator |
| What's the 9-layer hierarchy? | `ARCHITECTURE.md` - Conceptual Layer section |
| How do I train a classifier? | `examples.py` - RandomForestClassifier |
| How do I create multi-arity operators? | `examples.py` - FeatureConcatenator2 |
| What methods must I implement? | `README.md` - Operator Interfaces section |
| How do parameters work? | `node.py` - set_parameter/get_parameter |
| How do I validate a tree? | `tree.py` - validate() method |
| How do I copy a node/tree? | `node.py` / `tree.py` - copy() methods |
| What about cascading? | `operators.py` - CascadeOperator |

## Next Steps

1. **Understand the Interfaces**: Read `README.md` and `ARCHITECTURE.md`
2. **Study Examples**: Look at `examples.py` for concrete implementations
3. **Create Concrete Operators**: Implement filters, extractors, classifiers
4. **Build Collections**: Create sets of operators for function/terminal sets
5. **Implement Genetic Operators**: Crossover, mutation, selection
6. **Create Main Engine**: Orchestrate evolution loop

## File Size Reference

- `node.py`: ~380 lines - Core node types
- `operators.py`: ~480 lines - Operator interfaces
- `tree.py`: ~350 lines - Tree structure
- `examples.py`: ~420 lines - Implementation examples
- `README.md`: ~650 lines - Detailed documentation
- `ARCHITECTURE.md`: ~550 lines - Diagrams and patterns

**Total**: ~2,830 lines of interfaces and documentation

## Importing from Interfaces

```python
# Main interfaces
from edlgp.interfaces import (
    GPNode, TerminalNode, FunctionNode,
    NodeType, NodeOutput,
    GPTree, TreeValidator
)

# Operator interfaces
from edlgp.interfaces import (
    FilterOperator,
    FeatureExtractorOperator,
    ConcatenationOperator,
    CascadeOperator,
    ClassificationOperator,
    SummationOperator
)

# Examples (for reference/testing)
from edlgp.interfaces.examples import (
    GrayChannelTerminal,
    GaussianFilterOperator,
    HOGFeatureExtractor,
    RandomForestClassifier
)
```

## Notes

- All interfaces use abstract base classes (ABC) for enforcement
- Type hints are included throughout
- Docstrings follow NumPy/Sphinx format
- Enums prevent type errors
- Validation is done at multiple levels
- The design supports both shallow and deep tree structures

## Future Extensions

- Add more filter operators (bilateral, morphological, etc.)
- Add more feature extractors (ORB, BRIEF, etc.)
- Add more classifiers (XGBoost, LightGBM, etc.)
- Add visualization tools
- Add performance profiling
- Add parallel evaluation
